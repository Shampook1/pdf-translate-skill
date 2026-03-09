#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

import fitz


def parse_bbox(raw_bbox: str) -> tuple[float, float, float, float]:
    parts = [part.strip() for part in raw_bbox.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("bbox must be x0,y0,x1,y1")
    try:
        x0, y0, x1, y1 = [float(part) for part in parts]
    except ValueError as exc:  # pragma: no cover
        raise argparse.ArgumentTypeError("bbox values must be numeric") from exc
    if x1 <= x0 or y1 <= y0:
        raise argparse.ArgumentTypeError("bbox must satisfy x1>x0 and y1>y0")
    return x0, y0, x1, y1


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Crop a region from a PDF page into a PNG.")
    parser.add_argument("--pdf", required=True, type=Path, help="Source PDF path.")
    parser.add_argument("--page", required=True, type=int, help="1-based page number.")
    parser.add_argument("--bbox", required=True, type=parse_bbox, help="x0,y0,x1,y1 in PDF points.")
    parser.add_argument("--output", required=True, type=Path, help="Output PNG path.")
    parser.add_argument("--scale", type=float, default=2.5, help="Render scale. Defaults to 2.5.")
    parser.add_argument("--margin", type=float, default=4.0, help="Extra margin in PDF points.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    doc = fitz.open(args.pdf)
    if args.page < 1 or args.page > doc.page_count:
        raise SystemExit(f"Page {args.page} is out of range for {args.pdf}")

    page = doc.load_page(args.page - 1)
    clip = fitz.Rect(args.bbox) + (-args.margin, -args.margin, args.margin, args.margin)
    clip = clip & page.rect
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pix = page.get_pixmap(matrix=fitz.Matrix(args.scale, args.scale), clip=clip, alpha=False)
    pix.save(args.output)
    print(f"Saved crop to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
