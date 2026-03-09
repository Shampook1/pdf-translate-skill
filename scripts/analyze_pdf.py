#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import statistics
from collections import Counter
from pathlib import Path

import fitz


def clean_text(text: str) -> str:
    text = text.replace("\xa0", " ").replace("\u200b", "")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def rect_to_dict(rect: fitz.Rect | tuple[float, float, float, float]) -> dict[str, float]:
    if not isinstance(rect, fitz.Rect):
        rect = fitz.Rect(rect)
    return {
        "x0": round(rect.x0, 2),
        "y0": round(rect.y0, 2),
        "x1": round(rect.x1, 2),
        "y1": round(rect.y1, 2),
        "width": round(rect.width, 2),
        "height": round(rect.height, 2),
    }


def render_region(
    page: fitz.Page,
    rect: fitz.Rect,
    output_path: Path,
    scale: float,
    margin: float = 4.0,
) -> None:
    clip = rect + (-margin, -margin, margin, margin)
    clip = clip & page.rect
    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), clip=clip, alpha=False)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pix.save(output_path)


def first_text_line(block: dict) -> str:
    for line in block.get("lines", []):
        text = "".join(span.get("text", "") for span in line.get("spans", []))
        text = clean_text(text)
        if text:
            return text
    return ""


def extract_text_block(block: dict, page_rect: fitz.Rect, block_id: str) -> dict | None:
    lines: list[str] = []
    fonts: Counter[str] = Counter()
    sizes: list[float] = []
    directions: list[tuple[float, float]] = []

    for line in block.get("lines", []):
        directions.append(tuple(line.get("dir", (1.0, 0.0))))
        line_text = "".join(span.get("text", "") for span in line.get("spans", []))
        line_text = line_text.rstrip()
        if line_text.strip():
            lines.append(line_text)
        for span in line.get("spans", []):
            span_text = span.get("text", "")
            if span_text.strip():
                fonts[span.get("font", "unknown")] += max(1, len(span_text.strip()))
                sizes.append(float(span.get("size", 0.0)))

    text = clean_text("\n".join(lines))
    if not text:
        return None

    bbox = fitz.Rect(block["bbox"])
    direction = directions[0] if directions else (1.0, 0.0)
    is_rotated = abs(direction[0]) < 0.2 and abs(direction[1]) > 0.8
    is_margin_note = is_rotated or (
        bbox.width < page_rect.width * 0.16
        and (bbox.x0 <= page_rect.width * 0.08 or bbox.x1 >= page_rect.width * 0.92)
    )

    return {
        "id": block_id,
        "kind": "text",
        "bbox": rect_to_dict(bbox),
        "text": text,
        "font_size_pt": round(statistics.median(sizes), 2) if sizes else 0.0,
        "font_names": [name for name, _ in fonts.most_common(3)],
        "line_count": len(lines),
        "is_rotated": is_rotated,
        "is_margin_note": is_margin_note,
        "first_line": first_text_line(block),
        "role": "body",
        "reading_order": None,
    }


def infer_columns(text_blocks: list[dict], page_width: float) -> int:
    candidates = []
    for block in text_blocks:
        if block["is_margin_note"]:
            continue
        if len(block["text"]) < 30:
            continue
        width = block["bbox"]["width"]
        if width >= page_width * 0.9:
            continue
        candidates.append(block)

    if len(candidates) < 4:
        return 1

    left = [b for b in candidates if (b["bbox"]["x0"] + b["bbox"]["x1"]) / 2.0 < page_width / 2.0]
    right = [b for b in candidates if b not in left]
    balanced = len(left) >= 2 and len(right) >= 2
    narrow_ratio = sum(b["bbox"]["width"] < page_width * 0.7 for b in candidates) / len(candidates)
    return 2 if balanced and narrow_ratio >= 0.6 else 1


def guess_role(
    block: dict,
    page_number: int,
    page_width: float,
    page_height: float,
    body_font_pt: float,
    vector_drawing_count: int,
) -> str:
    text = " ".join(block["text"].split())
    lower = text.lower()
    font_size = max(block["font_size_pt"], 0.1)
    y0 = block["bbox"]["y0"]
    non_space_chars = [char for char in text if not char.isspace()]
    symbol_ratio = 0.0
    if non_space_chars:
        symbol_ratio = sum(not char.isalnum() for char in non_space_chars) / len(non_space_chars)

    boldish = any(
        marker in font_name.lower()
        for font_name in block["font_names"]
        for marker in ("bold", "medi", "demi", "black", "heavy")
    )

    if block["is_margin_note"]:
        return "margin-note"

    if (
        len(text) <= 6
        and block["bbox"]["width"] < page_width * 0.12
        and y0 > page_height * 0.9
    ):
        return "page-number"

    if (
        vector_drawing_count > 40
        and y0 < page_height * 0.45
        and len(text) <= 45
        and block["line_count"] <= 2
        and block["bbox"]["width"] < page_width * 0.55
    ):
        return "figure-label"

    if (
        symbol_ratio >= 0.28
        and block["line_count"] <= 4
        and block["bbox"]["width"] < page_width * 0.8
        and any(token in text for token in ("=", "∂", "∇", "λ", "Σ", "Π", "⊤", "→", "←"))
    ):
        return "equation-fragment"

    if page_number == 1 and font_size >= body_font_pt * 1.65 and y0 < page_height * 0.28 and len(text) < 220:
        return "title"

    if lower.startswith("abstract"):
        return "abstract"

    if lower.startswith(("keywords", "index terms")):
        return "keywords"

    if re.match(r"^(figure|fig\.|table)\s+\d", lower):
        return "caption"

    if lower in {"references", "appendix"}:
        return "section-heading"

    if re.match(r"^\d+(\.\d+)*\s+[A-Z]", text):
        return "section-heading"

    if boldish and font_size >= body_font_pt * 1.12 and len(text) < 120:
        return "section-heading"

    if page_number == 1 and y0 < page_height * 0.38 and len(text) < 160:
        if any(token in lower for token in ("university", "institute", "laboratory", ".edu", "@")):
            return "affiliation"
        if sum(part[:1].isupper() for part in text.split()) >= max(2, len(text.split()) // 2):
            return "authors"

    if font_size <= body_font_pt * 0.86 and y0 > page_height * 0.82:
        return "footnote"

    return "body"


def reading_key(block: dict, column_count: int, page_width: float) -> tuple[float, float, float]:
    bbox = block["bbox"]
    center_x = (bbox["x0"] + bbox["x1"]) / 2.0
    full_width = bbox["width"] >= page_width * 0.75

    if block["is_margin_note"]:
        return (9.0, bbox["y0"], bbox["x0"])

    if block["role"] in {"figure-label", "page-number"}:
        return (8.0, bbox["y0"], bbox["x0"])

    if column_count == 2 and not full_width:
        return (1.0 if center_x < page_width / 2.0 else 2.0, bbox["y0"], bbox["x0"])

    return (0.0, bbox["y0"], bbox["x0"])


def build_outline(pages: list[dict]) -> list[dict]:
    outline: list[dict] = []
    for page in pages:
        for block in page["text_blocks"]:
            if block["role"] == "section-heading":
                outline.append(
                    {
                        "block_id": block["id"],
                        "page": page["page_number"],
                        "text": block["text"],
                    }
                )
    return outline


def tag_first_page_abstract(page: dict) -> None:
    saw_abstract_heading = False
    for block in page["text_blocks"]:
        if block["role"] == "abstract":
            saw_abstract_heading = True
            continue
        if not saw_abstract_heading:
            continue
        if block["role"] == "section-heading":
            break
        if block["role"] == "body":
            block["role"] = "abstract-body"


def create_reading_order_report(manifest: dict, output_path: Path) -> None:
    lines: list[str] = []
    lines.append("# PDF Analysis")
    lines.append("")
    lines.append(f"- Source PDF: `{manifest['source_pdf']}`")
    lines.append(f"- Pages: {manifest['page_count']}")
    lines.append(f"- Estimated body font size: {manifest['estimated_body_font_pt']} pt")
    lines.append(
        f"- Page size: {manifest['page_size_pt']['width']} x {manifest['page_size_pt']['height']} pt"
    )
    lines.append("")

    for page in manifest["pages"]:
        lines.append(f"## Page {page['page_number']}")
        lines.append("")
        lines.append(f"- Columns: {page['column_count']}")
        lines.append(f"- Text blocks: {len(page['text_blocks'])}")
        lines.append(f"- Image crops: {len(page['image_blocks'])}")
        lines.append(f"- Table crops: {len(page['tables'])}")
        lines.append(f"- Vector drawing count: {page['vector_drawing_count']}")
        lines.append(f"- Render: `{page['render_path']}`")
        lines.append("")
        for block in page["text_blocks"]:
            preview = " ".join(block["text"].split())
            preview = preview[:140] + ("..." if len(preview) > 140 else "")
            lines.append(
                f"{block['reading_order']}. `{block['id']}` [{block['role']}] "
                f"({block['bbox']['x0']:.1f}, {block['bbox']['y0']:.1f}, "
                f"{block['bbox']['x1']:.1f}, {block['bbox']['y1']:.1f})"
            )
            lines.append(f"   {preview}")
        if page["image_blocks"] or page["tables"]:
            lines.append("")
            for item in page["image_blocks"]:
                lines.append(
                    f"- Image `{item['id']}` -> `{item['crop_path']}` at "
                    f"({item['bbox']['x0']:.1f}, {item['bbox']['y0']:.1f}, "
                    f"{item['bbox']['x1']:.1f}, {item['bbox']['y1']:.1f})"
                )
            for item in page["tables"]:
                lines.append(
                    f"- Table `{item['id']}` -> `{item['crop_path']}` at "
                    f"({item['bbox']['x0']:.1f}, {item['bbox']['y0']:.1f}, "
                    f"{item['bbox']['x1']:.1f}, {item['bbox']['y1']:.1f})"
                )
        lines.append("")

    output_path.write_text("\n".join(lines), encoding="utf-8")


def analyze_pdf(pdf_path: Path, output_dir: Path, render_scale: float) -> dict:
    doc = fitz.open(pdf_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    pages_dir = output_dir / "pages"
    crops_dir = output_dir / "crops"
    pages_dir.mkdir(parents=True, exist_ok=True)
    crops_dir.mkdir(parents=True, exist_ok=True)

    raw_pages: list[dict] = []
    font_candidates: list[float] = []

    for page_index in range(doc.page_count):
        page = doc.load_page(page_index)
        page_number = page_index + 1
        page_id = f"p{page_number:03d}"
        render_rel = f"pages/page-{page_number:03d}.png"
        render_abs = output_dir / render_rel
        page.get_pixmap(matrix=fitz.Matrix(render_scale, render_scale), alpha=False).save(render_abs)

        page_dict = page.get_text("dict")
        text_blocks: list[dict] = []
        image_blocks: list[dict] = []

        text_index = 0
        image_index = 0
        for block in page_dict.get("blocks", []):
            block_type = block.get("type", 0)
            if block_type == 0:
                text_index += 1
                block_id = f"{page_id}-b{text_index:03d}"
                text_block = extract_text_block(block, page.rect, block_id)
                if text_block:
                    text_blocks.append(text_block)
                    if not text_block["is_margin_note"] and len(text_block["text"]) >= 20:
                        font_candidates.append(text_block["font_size_pt"])
            elif block_type == 1:
                image_index += 1
                block_id = f"{page_id}-img{image_index:03d}"
                bbox = fitz.Rect(block["bbox"])
                crop_rel = f"crops/{block_id}.png"
                render_region(page, bbox, output_dir / crop_rel, render_scale)
                image_blocks.append(
                    {
                        "id": block_id,
                        "kind": "image",
                        "bbox": rect_to_dict(bbox),
                        "crop_path": crop_rel,
                    }
                )

        tables: list[dict] = []
        try:
            table_finder = page.find_tables()
            for table_index, table in enumerate(table_finder.tables, start=1):
                block_id = f"{page_id}-tbl{table_index:03d}"
                bbox = fitz.Rect(table.bbox)
                crop_rel = f"crops/{block_id}.png"
                render_region(page, bbox, output_dir / crop_rel, render_scale)
                tables.append(
                    {
                        "id": block_id,
                        "kind": "table",
                        "bbox": rect_to_dict(bbox),
                        "crop_path": crop_rel,
                    }
                )
        except Exception as exc:  # pragma: no cover
            tables.append(
                {
                    "id": f"{page_id}-tbl000",
                    "kind": "table-error",
                    "bbox": rect_to_dict(page.rect),
                    "crop_path": "",
                    "error": str(exc),
                }
            )

        raw_pages.append(
            {
                "page_number": page_number,
                "width_pt": round(page.rect.width, 2),
                "height_pt": round(page.rect.height, 2),
                "render_path": render_rel,
                "text_blocks": text_blocks,
                "image_blocks": image_blocks,
                "tables": tables,
                "vector_drawing_count": len(page.get_drawings()),
            }
        )

    body_font_pt = round(statistics.median(font_candidates), 2) if font_candidates else 10.0

    for page in raw_pages:
        column_count = infer_columns(page["text_blocks"], page["width_pt"])
        page["column_count"] = column_count
        page_height = page["height_pt"]
        for block in page["text_blocks"]:
            block["role"] = guess_role(
                block,
                page["page_number"],
                page["width_pt"],
                page_height,
                body_font_pt,
                page["vector_drawing_count"],
            )

        ordered = sorted(
            page["text_blocks"],
            key=lambda block: reading_key(block, column_count, page["width_pt"]),
        )
        for order_index, block in enumerate(ordered, start=1):
            block["reading_order"] = order_index
        page["text_blocks"] = ordered

    if raw_pages:
        tag_first_page_abstract(raw_pages[0])

    first_page = raw_pages[0]
    manifest = {
        "source_pdf": str(pdf_path.resolve()),
        "page_count": doc.page_count,
        "page_size_pt": {
            "width": first_page["width_pt"],
            "height": first_page["height_pt"],
        },
        "estimated_body_font_pt": body_font_pt,
        "outline": build_outline(raw_pages),
        "pages": raw_pages,
    }

    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    create_reading_order_report(manifest, output_dir / "reading-order.md")
    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze PDF layout for translation-by-LaTeX workflows."
    )
    parser.add_argument("--pdf", required=True, type=Path, help="Source PDF path.")
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Output directory for manifest, crops, and page renders.",
    )
    parser.add_argument(
        "--render-scale",
        type=float,
        default=2.0,
        help="Render scale for PNG outputs. Defaults to 2.0.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    manifest = analyze_pdf(args.pdf, args.output, args.render_scale)
    print(f"Analyzed {manifest['page_count']} pages into {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
