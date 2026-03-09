#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import shutil
from pathlib import Path


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def pt_to_in(value: float) -> float:
    return round(value / 72.0, 3)


def latex_escape(text: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    for source, target in replacements.items():
        text = text.replace(source, target)
    return text


def latex_comment_lines(text: str) -> str:
    return "\n".join(f"% {line}" if line else "%" for line in text.splitlines())


def infer_geometry(manifest: dict) -> dict[str, float | bool]:
    page_width = manifest["page_size_pt"]["width"]
    page_height = manifest["page_size_pt"]["height"]

    usable_blocks = []
    for page in manifest["pages"][: min(5, len(manifest["pages"]))]:
        for block in page["text_blocks"]:
            if block["role"] == "margin-note":
                continue
            if len(block["text"]) < 15:
                continue
            usable_blocks.append(block["bbox"])

    if usable_blocks:
        min_x0 = min(block["x0"] for block in usable_blocks)
        max_x1 = max(block["x1"] for block in usable_blocks)
        min_y0 = min(block["y0"] for block in usable_blocks)
        max_y1 = max(block["y1"] for block in usable_blocks)
    else:
        min_x0, max_x1, min_y0, max_y1 = 54.0, page_width - 54.0, 54.0, page_height - 54.0

    column_gaps = []
    for page in manifest["pages"]:
        if page.get("column_count") != 2:
            continue
        left_blocks = [
            block["bbox"]
            for block in page["text_blocks"]
            if block["role"] != "margin-note"
            and block["bbox"]["width"] < page_width * 0.75
            and (block["bbox"]["x0"] + block["bbox"]["x1"]) / 2.0 < page_width / 2.0
        ]
        right_blocks = [
            block["bbox"]
            for block in page["text_blocks"]
            if block["role"] != "margin-note"
            and block["bbox"]["width"] < page_width * 0.75
            and (block["bbox"]["x0"] + block["bbox"]["x1"]) / 2.0 >= page_width / 2.0
        ]
        if left_blocks and right_blocks:
            gap = min(block["x0"] for block in right_blocks) - max(block["x1"] for block in left_blocks)
            if gap > 8:
                column_gaps.append(gap)

    column_gap_pt = round(sum(column_gaps) / len(column_gaps), 2) if column_gaps else 18.0

    return {
        "paper_width_in": pt_to_in(page_width),
        "paper_height_in": pt_to_in(page_height),
        "left_margin_in": pt_to_in(max(min_x0, 36.0)),
        "right_margin_in": pt_to_in(max(page_width - max_x1, 36.0)),
        "top_margin_in": pt_to_in(max(min_y0, 36.0)),
        "bottom_margin_in": pt_to_in(max(page_height - max_y1, 36.0)),
        "column_sep_in": pt_to_in(column_gap_pt),
        "two_column": sum(page.get("column_count", 1) == 2 for page in manifest["pages"]) >= max(
            1, math.ceil(manifest["page_count"] / 2.0)
        ),
    }


def front_matter(manifest: dict) -> dict[str, object]:
    first_page = manifest["pages"][0]
    title = ""
    author_lines: list[str] = []
    abstract_parts: list[str] = []
    abstract_bboxes: list[dict] = []

    for block in first_page["text_blocks"]:
        if block["role"] == "title" and not title:
            title = " ".join(block["text"].split())
        elif block["role"] in {"authors", "affiliation"}:
            author_lines.append(" ".join(block["text"].split()))
        elif block["role"] in {"abstract", "abstract-body"}:
            abstract_parts.append(block["text"])
            abstract_bboxes.append(block["bbox"])

    abstract = "\n\n".join(part for part in abstract_parts if part.strip())
    if abstract.lower().startswith("abstract"):
        abstract = abstract[len("abstract") :].lstrip(" :\n")

    if not title:
        title = "TODO translated title"
    if not author_lines:
        author_lines = ["TODO translated authors and affiliations"]
    if not abstract:
        abstract = "TODO translated abstract."

    page_width = manifest["page_size_pt"]["width"]
    abstract_spans_columns = any(bbox["width"] >= page_width * 0.7 for bbox in abstract_bboxes)

    return {
        "title": title,
        "author": r" \\ ".join(author_lines),
        "abstract": abstract,
        "abstract_spans_columns": abstract_spans_columns,
    }


def render_main_template(
    template_path: Path,
    output_path: Path,
    manifest: dict,
    language: str,
    body_filename: str,
) -> None:
    geometry = infer_geometry(manifest)
    front = front_matter(manifest)

    geometry_options = (
        f"paperwidth={geometry['paper_width_in']}in,"
        f"paperheight={geometry['paper_height_in']}in,"
        f"top={geometry['top_margin_in']}in,"
        f"bottom={geometry['bottom_margin_in']}in,"
        f"left={geometry['left_margin_in']}in,"
        f"right={geometry['right_margin_in']}in"
    )
    document_options = "10pt,twocolumn" if geometry["two_column"] else "10pt"
    title_notes = (
        f"Target language: {language}. "
        f"Match the source column mode: {'two-column' if geometry['two_column'] else 'single-column'}. "
        "Keep figures, tables, and equations near their original discussion order. "
        "Keep floats locally anchored instead of letting them drift to the end. "
        "Translate faithfully without adding summary text or commentary. "
        "Rebuild formulas and tables in native LaTeX by default. "
        "Keep references as editable text in the source language unless the user asks otherwise. "
        "Use screenshots only for true source figures or optional publisher artwork, cropped without source captions or page furniture. "
        "Do not squeeze translated text to match the source pagination."
    )

    content = template_path.read_text(encoding="utf-8")
    abstract_placeholder = latex_escape("TODO translated abstract.")
    abstract_fullwidth_block = ""
    abstract_flowed_block = ""
    if not geometry["two_column"] or front["abstract_spans_columns"]:
        abstract_fullwidth_block = "\n".join(
            [
                r"\begin{abstract}",
                abstract_placeholder,
                r"\end{abstract}",
                r"\vspace{1em}",
            ]
        )
    else:
        abstract_flowed_block = "\n".join(
            [
                r"\section*{Abstract}",
                abstract_placeholder,
                r"\vspace{1em}",
            ]
        )

    replacements = {
        "__DOCUMENT_CLASS_OPTIONS__": document_options,
        "__GEOMETRY_OPTIONS__": geometry_options,
        "__COLUMN_SEP_IN__": f"{geometry['column_sep_in']}",
        "__TITLE_PLACEHOLDER__": latex_escape("TODO translated title"),
        "__AUTHOR_PLACEHOLDER__": latex_escape("TODO translated authors and affiliations"),
        "__BODY_FILE__": body_filename,
        "__SOURCE_PDF__": manifest["source_pdf"],
        "__TITLE_NOTES__": title_notes,
        "__TITLE_BLOCK_BEGIN__": "\\twocolumn[" if geometry["two_column"] else "",
        "__TITLE_BLOCK_END__": "]" if geometry["two_column"] else "",
        "__ABSTRACT_FULLWIDTH_BLOCK__": abstract_fullwidth_block,
        "__ABSTRACT_FLOWED_BLOCK__": abstract_flowed_block,
    }
    for source, target in replacements.items():
        content = content.replace(source, target)

    front_comments = "\n".join(
        [
            "% Original front matter extracted from page 1:",
            latex_comment_lines(f"Title: {front['title']}"),
            latex_comment_lines(f"Author lines: {front['author']}"),
            latex_comment_lines(f"Abstract: {front['abstract']}"),
        ]
    )
    content = content.replace("% Notes:\n% __TITLE_NOTES__", f"% Notes:\n{latex_comment_lines(title_notes)}")
    content = content.replace("% __FRONT_COMMENTS__", front_comments)
    output_path.write_text(content, encoding="utf-8")


def build_body_tex(manifest: dict, output_path: Path) -> None:
    lines: list[str] = []
    lines.append("% Generated from manifest.json.")
    lines.append("% Translate each block faithfully while keeping the reading order stable.")
    lines.append("% Rebuild formulas, tables, and references as editable LaTeX by default.")
    lines.append("% Use screenshots from ./figures only for true source figures or artwork the user wants preserved.")
    lines.append("% Do not use screenshots for formulas, tables, or references unless the user explicitly approves that fallback.")
    lines.append("% Do not summarize, explain, or insert commentary that does not appear in the source PDF.")
    lines.append("% Keep figures and tables near the paragraphs that discuss them. If floats drift, add local barriers or stronger placement.")
    lines.append("")

    current_page = None
    for page in manifest["pages"]:
        if current_page != page["page_number"]:
            current_page = page["page_number"]
            lines.append(f"% ===== Page {current_page} =====")
            crop_names = [Path(item["crop_path"]).name for item in page["image_blocks"]]
            if crop_names:
                lines.append("% Available crops on this page:")
                for crop_name in crop_names:
                    lines.append(f"% - figures/{crop_name}")
            lines.append("")

        for block in page["text_blocks"]:
            if block["role"] in {
                "margin-note",
                "authors",
                "affiliation",
                "abstract",
                "abstract-body",
                "title",
                "figure-label",
                "page-number",
            }:
                continue

            lines.append(f"% Block {block['id']} [{block['role']}]")
            lines.append(latex_comment_lines(block["text"]))

            if block["role"] == "section-heading":
                lines.append(r"\section{TODO translated heading}")
                lines.append("% Replace the heading above using the commented source block.")
            elif block["role"] == "equation-fragment":
                lines.append("% TODO: recreate this equation in LaTeX. Do not use a screenshot unless the user explicitly approves that fallback.")
                lines.append(r"\begin{equation}")
                lines.append(r"% TODO translated equation")
                lines.append(r"\end{equation}")
            elif block["role"] == "caption":
                lines.append("% TODO: rewrite the caption near its figure or table.")
            elif block["role"] == "footnote":
                lines.append("% TODO: keep or rewrite this footnote only if it matters in the translation.")
            else:
                lines.append("TODO faithful translation paragraph.")
            lines.append("")

    if len(lines) <= 4:
        lines.append(r"\section{TODO translated section title}")
        lines.append("")
        lines.append("TODO faithful translation paragraph.")

    output_path.write_text("\n".join(lines), encoding="utf-8")


def build_translation_template(manifest: dict, output_path: Path, language: str) -> None:
    lines: list[str] = []
    lines.append("# Translation Template")
    lines.append("")
    lines.append(f"- Target language: {language}")
    lines.append(f"- Source PDF: `{manifest['source_pdf']}`")
    lines.append("- Fill the Translation field, then rewrite the final result in `translated-body.tex`.")
    lines.append("- Default scope is the whole document, including appendices and references, unless the user narrows it.")
    lines.append("- Translate faithfully. Do not replace source paragraphs with summaries or added explanations.")
    lines.append("- Keep text blocks in the same column flow as the source, including the abstract.")
    lines.append("- Rebuild formulas, tables, and references as editable LaTeX by default.")
    lines.append("- Use screenshots only for true source figures or optional publisher artwork.")
    lines.append("- Keep floats locally anchored. Do not let figures or tables drift to the back of the document.")
    lines.append("")

    for page in manifest["pages"]:
        lines.append(f"## Page {page['page_number']}")
        lines.append("")
        for block in page["text_blocks"]:
            lines.append(f"### {block['id']} [{block['role']}]")
            lines.append("")
            lines.append("Original:")
            lines.append("")
            lines.append("```text")
            lines.append(block["text"])
            lines.append("```")
            lines.append("")
            lines.append("Translation:")
            lines.append("")
            lines.append("```text")
            lines.append("")
            lines.append("```")
            lines.append("")
            lines.append("Notes:")
            lines.append("")
            lines.append("- Keep or omit?")
            lines.append("- Translate faithfully or is there any missing source meaning?")
            lines.append("- Use native LaTeX or, for true figures only, a tightly cropped screenshot?")
            lines.append("")

    output_path.write_text("\n".join(lines), encoding="utf-8")


def write_project_notes(manifest: dict, output_path: Path, language: str) -> None:
    geometry = infer_geometry(manifest)
    lines = [
        "# Project Notes",
        "",
        f"- Target language: {language}",
        f"- Source PDF: `{manifest['source_pdf']}`",
        f"- Pages: {manifest['page_count']}",
        f"- Estimated body font: {manifest['estimated_body_font_pt']} pt",
        f"- Suggested document mode: {'two-column' if geometry['two_column'] else 'single-column'}",
        f"- Suggested column gap: {geometry['column_sep_in']} in",
        "- Keep the same dominant column layout as the source PDF unless the user explicitly asks for a different layout.",
        "- Keep prose in the same column flow as the source. In two-column papers, do not widen the abstract or ordinary paragraphs unless the source does.",
        "- Default scope is the whole document, including appendices and references, unless the user narrows it.",
        "- Translate faithfully and completely. Do not add summaries, explanatory transitions, or commentary not present in the source.",
        "- Rebuild formulas and tables in native LaTeX by default.",
        "- Keep references as editable text by default.",
        "- Keep only true source figures as images, cropped without source captions, page numbers, or surrounding body text.",
        "- Decorative publisher artwork may remain as images, but do not invent captions for it and do not break caption-to-figure correspondence.",
        "- Keep figures and tables anchored near their discussion text; if needed, use local float barriers instead of letting them drift to the back.",
        "- For Chinese output, make the title and heading hierarchy explicitly bold and prefer Noto Serif SC/Noto Sans SC with SimSun/SimHei fallbacks.",
        "",
        "## Recommended workflow",
        "",
        "1. Read `reading-order.md` and the page PNGs from the analysis output.",
        "2. Use the PDF text layer plus rendered pages as the main reconstruction source; do not default to OCR.",
        "3. Translate in `translation-template.md` or directly in `translated-body.tex`, preserving source meaning paragraph by paragraph.",
        "4. Rebuild formulas, tables, and references as editable LaTeX.",
        "5. Use screenshots in `figures/` only for true source figures or optional publisher artwork, and keep captions mapped only to the correct source figures.",
        "6. Compile with `python scripts/render_latex.py --project-dir <this folder>` and visually compare the result against the source renders, checking column behavior for abstract and prose and checking that floats stay near their discussion text.",
        "",
    ]
    output_path.write_text("\n".join(lines), encoding="utf-8")


def copy_crops(manifest: dict, analysis_dir: Path, output_dir: Path) -> None:
    source_dir = analysis_dir / "crops"
    target_dir = output_dir / "figures"
    target_dir.mkdir(parents=True, exist_ok=True)
    if not source_dir.exists():
        return
    image_crop_names = {
        Path(item["crop_path"]).name
        for page in manifest["pages"]
        for item in page.get("image_blocks", [])
        if item.get("crop_path")
    }
    for crop_name in sorted(image_crop_names):
        source = source_dir / crop_name
        if source.exists():
            shutil.copy2(source, target_dir / source.name)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a LaTeX translation workspace from analyze_pdf.py output."
    )
    parser.add_argument("--analysis-dir", required=True, type=Path, help="Directory containing manifest.json.")
    parser.add_argument("--output-dir", required=True, type=Path, help="Output LaTeX project directory.")
    parser.add_argument("--language", default="Chinese", help="Target language label.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    analysis_dir = args.analysis_dir
    output_dir = args.output_dir
    manifest = load_json(analysis_dir / "manifest.json")

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "build").mkdir(parents=True, exist_ok=True)
    (output_dir / "build" / "logs").mkdir(parents=True, exist_ok=True)

    repo_root = Path(__file__).resolve().parents[1]
    template_dir = repo_root / "assets" / "latex"

    copy_crops(manifest, analysis_dir, output_dir)
    render_main_template(
        template_dir / "main_template.tex",
        output_dir / "main.tex",
        manifest,
        args.language,
        "translated-body.tex",
    )
    build_body_tex(manifest, output_dir / "translated-body.tex")
    build_translation_template(manifest, output_dir / "translation-template.md", args.language)
    write_project_notes(manifest, output_dir / "project-notes.md", args.language)

    shutil.copy2(analysis_dir / "reading-order.md", output_dir / "reading-order.md")
    shutil.copy2(analysis_dir / "manifest.json", output_dir / "manifest.json")
    print(f"Bootstrapped LaTeX project into {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
