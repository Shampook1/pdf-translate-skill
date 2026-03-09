---
name: pdf-latex-translate
description: Translate layout-sensitive PDFs by first analyzing reading order and visual structure, then rebuilding the document in LaTeX while keeping figures, tables, formulas, and major layout relationships stable. Use when Codex needs to translate academic papers, reports, manuals, or journal PDFs into another language without compressing the translated text to match the original line breaks or page breaks.
---

# PDF LaTeX Translate

## Overview

Analyze the source PDF before translating anything. Reconstruct the translated document in LaTeX instead of patching the PDF directly. Keep semantic structure and the relative placement of figures, tables, and equations stable, but do not force the translated text to preserve the original line breaks or exact pagination.

Default quality bar: the final PDF should be an editable LaTeX rebuild. Body text, headings, formulas, tables, and references should remain editable. Only real source figures or optional publisher artwork should remain images.

The final output must be a faithful translation, not a summary, commentary, rewrite-for-clarity, or annotated edition. Do not add any explanation, overview, transition, or interpretation that does not exist in the source unless the user explicitly asks for it.

Unless the user narrows the scope, apply this workflow to the whole document, including appendices and references.

## Workflow

1. Run `scripts/analyze_pdf.py` on the source PDF.
2. Read `manifest.json`, `reading-order.md`, and the rendered page PNGs before drafting the translation.
3. Run `scripts/bootstrap_latex_project.py` to create a LaTeX workspace, translation workbook, and starter `.tex` files.
4. Translate block-by-block in reading order, and rebuild the final LaTeX faithfully:
   - Keep title, authors, abstract, section hierarchy, captions, and references in order.
   - Match the source document's dominant column layout: single-column PDFs stay single-column, and two-column PDFs stay two-column.
   - Keep text blocks in the same column mode as the source. If the source abstract is inside the two-column flow, keep it in the two-column flow; do not widen it to a full-width abstract block.
   - Rebuild formulas and tables in native LaTeX by default; do not keep them as screenshots unless the user explicitly allows an exception.
   - Use screenshots only for real images or figure artwork that already exist in the source PDF, plus optional publisher art when the user wants it preserved.
   - Keep figures and tables anchored near the paragraphs that discuss them. Do not let LaTeX float them away to the end of the document or far from their source context.
5. Use `scripts/capture_region.py` to crop screenshots from the original PDF for true figures, diagrams, plots, photos, scans, or decorative journal elements that the user wants preserved.
6. Compile with `scripts/render_latex.py`, then visually compare the rendered PDF against the original page PNGs.

## Editable-first policy

- Treat formulas, tables, headings, captions, and references as editable content by default.
- Use the PDF text layer plus rendered page images as the primary reconstruction source. Prefer `PyMuPDF` text extraction and page renders over OCR.
- Do not introduce OCR as the main path unless the user explicitly asks for it or the document is otherwise unreadable.
- If translation changes text length, let LaTeX reflow naturally. Do not compress or stretch the translated copy to imitate the original line breaks.
- Translate faithfully. Do not summarize, paraphrase beyond what translation requires, add explanatory transitions, or insert any content that is not in the source PDF.

## Content reconstruction rules

- Rebuild displayed math with `equation`, `align`, `aligned`, `cases`, `gather`, or similar environments.
- Preserve equation numbering when the source paper numbers equations.
- Rebuild tables with `table`, `tabular`, `tabularx`, `array`, `booktabs`, or `longtable`.
- Keep references as editable text in their original language by default. For academic papers, preserve bibliography entries as text instead of screenshots.
- If the user wants a translated paper but not translated references, keep the reference content in the source language and only translate the section heading if appropriate.
- When text extraction corrupts names, accents, symbols, or publication details, fix them by checking the rendered source pages manually.

## Image policy

- `\includegraphics` should be reserved for real figures, diagrams, plots, photos, scans, or optional publisher art from the source PDF.
- Do not use screenshots for formulas, tables, or reference pages unless the user explicitly approves that fallback.
- Do not introduce any image that did not exist in the source PDF.
- Crop figure screenshots to the visual figure content only. Exclude surrounding body text, source captions, page numbers, running headers, and neighboring titles.
- Typeset captions in LaTeX even when the figure body itself is kept as an image.
- If a screenshot is only decorative publisher artwork and not a numbered source figure, do not invent a new caption for it.
- Keep figure captions in one-to-one correspondence with the source figure captions. Do not attach a caption to the wrong image or merge unrelated captions into decorative artwork.

## Typography and layout

- Define heading styles explicitly instead of relying on the default `article` appearance.
- Make the paper title, `\section`, `\subsection`, and `\subsubsection` visibly bold.
- Keep caption prefixes clean. Avoid duplicated labels such as `Figure 1: Figure 1`.
- For Chinese output, prefer `Noto Serif SC` for body text with `SimSun` as fallback, and `Noto Sans SC` for headings with `SimHei` as fallback.
- For two-column papers, keep prose in two-column flow unless the source explicitly uses a full-width text block. Do not promote the abstract or ordinary paragraphs to full-width just because the title block is full-width.
- Configure floats conservatively so figures and tables stay near their discussion context. Use local float barriers or stronger placement only when needed to stop drift.

## Translation Rules

- Preserve reading order first. Do not translate from raw text dumps without checking the page renders.
- Preserve structure rather than line breaks. If the translation becomes longer or shorter, let LaTeX reflow naturally.
- Preserve the source column mode. Do not rewrite a single-column paper as two-column for compactness, and do not flatten a two-column paper into one column unless the user explicitly asks for it.
- Preserve the source text layout mode as well. In a two-column paper, ordinary prose should stay in the two-column flow unless the source itself uses a full-width text block.
- Translate accurately and completely. Do not replace paragraphs with summaries, editor notes, previews, or synthesized explanations.
- Formulas should be recreated in LaTeX whenever they belong to the paper's mathematical content. Do not fall back to screenshots just because the page is hard to read.
- Tables should be recreated with `tabular`, `tabularx`, `booktabs`, `longtable`, or similar LaTeX structures. Do not ship table screenshots unless the user explicitly approves that tradeoff.
- Keep formulas, tables, and images close to the paragraphs that discuss them in the original document.
- Avoid float drift. If figures or tables start piling up far from their discussion text, adjust placement or insert local barriers instead of letting them slide to the back.
- Prefer native LaTeX for body text, headings, lists, references, and simple displayed math.
- Screenshots are for real figures, plots, photos, diagrams, or publisher art from the original PDF. Do not introduce any image that did not exist in the source document.
- Do not capture surrounding body text, captions, or page numbers inside figure screenshots; crop to the visual figure content and typeset the caption in LaTeX.
- For journal header art, cover images, or publisher branding, either crop them back into place without adding a new figure caption, or omit them if they are not important to the translated reading experience.
- Use XeLaTeX or LuaLaTeX when the target language needs Unicode or CJK support. Let `render_latex.py` auto-select the best installed engine.

## Validation

- Compile with `scripts/render_latex.py` and inspect the page renders before delivery.
- Confirm that the LaTeX build log contains no undefined-command or encoding errors caused by the reconstruction work.
- Confirm that formulas and tables are editable LaTeX, not screenshot placeholders.
- Confirm that `\includegraphics` is only used for true figure assets from the source PDF.
- Confirm that references are editable text, not page screenshots.
- Confirm that the main title and heading hierarchy are visibly bold.
- Confirm that the abstract and ordinary prose blocks use the same column mode as the source.
- Confirm that no paragraph was replaced by a summary, added explanation, or non-source commentary.
- Confirm that numbered figure captions still map to the correct source figures, and that decorative publisher artwork has no invented caption.
- Confirm that figures and tables remain near the paragraphs that discuss them rather than drifting to the end.
- Confirm that figure crops exclude source captions, page numbers, and unrelated body text.
- Spot-check at least one math-heavy section, several tables, and several figures before delivery.

## Recommended Commands

```powershell
python scripts/analyze_pdf.py --pdf StreamBP.pdf --output work/streambp-analysis
python scripts/bootstrap_latex_project.py --analysis-dir work/streambp-analysis --output-dir work/streambp-latex --language Chinese
python scripts/capture_region.py --pdf StreamBP.pdf --page 3 --bbox 66,263,543,483 --output work/streambp-latex/figures/figure-1.png
python scripts/render_latex.py --project-dir work/streambp-latex
```

## Resources

### `scripts/analyze_pdf.py`

Render each page, infer a reading order, detect text blocks, detect table regions, and crop embedded image blocks. Use this first on every PDF.

### `scripts/bootstrap_latex_project.py`

Create a LaTeX project from the analysis output. It writes:

- `main.tex`
- `translated-body.tex`
- `translation-template.md`
- `project-notes.md`
- `figures/` with copied crops for true source figures from the analysis step

### `scripts/capture_region.py`

Crop arbitrary page regions from the source PDF. Use this for true figures or journal artwork that should stay as screenshots, or for fallback cases the user explicitly approves.

### `scripts/render_latex.py`

Compile the generated LaTeX project with the best installed engine and keep build logs in `build/logs/`.

### `references/rebuild-guidelines.md`

Read this reference when deciding how to rebuild formulas, tables, references, typography, figure crops, and two-column layouts while keeping the output editable.

### `assets/latex/`

Starter LaTeX templates used by `bootstrap_latex_project.py`.
