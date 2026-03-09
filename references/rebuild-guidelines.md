# Rebuild Guidelines

## Core goal

Translate the PDF into the target language while keeping the document readable, clean, and visually familiar. Preserve reading order and visual relationships. Do not force the translated text to occupy the exact same line count or page count as the source.

Preserve the source column layout unless the user explicitly requests a different one. A single-column source should stay single-column, and a two-column source should stay two-column.

Translate faithfully. Do not turn the source into a summary, explanatory rewrite, or annotated adaptation. Unless the user explicitly asks otherwise, every paragraph should be translated rather than replaced with a synthesized overview.

Unless the user narrows the scope, rebuild the whole document, including appendices and references.

## Rebuild strategy

1. Identify the document skeleton first:
   - title
   - authors and affiliations
   - abstract
   - section and subsection headings
   - figures and captions
   - tables and captions
   - references
2. Rebuild text as LaTeX whenever the extracted content is trustworthy.
3. Keep screenshots for content that is visually important but expensive or risky to rebuild:
   - multi-part figures
   - publisher branding or journal header art

For two-column papers, distinguish between full-width front-matter blocks and normal two-column prose. Title and author metadata may span the page if the source does, but the abstract and body text should stay in the same column flow as the source.

Preserve local anchoring, not exact pagination. Text may reflow, but figures, tables, and formulas should stay near the paragraphs that discuss them rather than drifting to the end of the document.

Default rule: formulas and tables are part of the document's editable structure and should be rebuilt in LaTeX. Screenshots are reserved for real source figures, diagrams, plots, photos, or optional publisher artwork.

Primary reconstruction source: use the PDF text layer together with rendered source pages. Treat OCR as a fallback, not the default workflow.

## Formulas

- Recreate formulas in native LaTeX by default.
- Use `equation`, `align`, `aligned`, `cases`, `gather`, or other math environments as needed to keep formulas editable.
- Preserve source equation numbering whenever the paper numbers its equations.
- If symbols are ambiguous, resolve them from surrounding text, page renders, or multiple extraction passes before considering any screenshot fallback.
- Only keep a formula as an image if the user explicitly approves that exception.

## Tables

- Rebuild tables with `tabular`, `tabularx`, `booktabs`, `longtable`, or similar LaTeX structures.
- Dense, merged, or multi-panel tables should still be rebuilt in LaTeX unless the user explicitly allows screenshot fallback.
- Preserve caption order and table numbering.
- Typeset captions in LaTeX. Do not burn captions into image crops.

## References

- Keep references as editable text by default.
- For scholarly translation tasks, preserve bibliography entries in their original language unless the user explicitly asks for translated references.
- Do not keep bibliography pages as screenshots unless the user explicitly approves that fallback.
- Repair corrupted names, accents, and publication details by checking the rendered source pages.

## Figures

- Reuse cropped screenshots for figures unless you already have the original source assets.
- Preserve the caption immediately after the figure.
- Crop screenshots to the figure content only. Do not include surrounding body text, source captions, headers, footers, or page numbers.
- If the original page contains decorative artwork that does not affect understanding, omit it unless the layout looks empty without it.
- If you keep decorative publisher artwork, do not invent a numbered figure caption for it.
- Keep source figure captions in one-to-one correspondence with the correct figures.

## Typography

- Define heading styles explicitly instead of depending on the default LaTeX `article` styling.
- Make the title, section headings, subsection headings, and subsubsection headings visibly bold.
- Keep caption prefixes clean and avoid duplicated labels.
- For Chinese output, prefer `Noto Serif SC` for body text and `Noto Sans SC` for headings, with `SimSun` and `SimHei` as fallbacks.

## Column layout

- Use a single-column LaTeX layout when most body pages are single-column.
- Use a two-column LaTeX layout when most body pages are two-column.
- Do not switch to two-column just to save space after translation.
- Do not flatten a two-column article into one column unless the user explicitly asks for it.
- Within a two-column paper, keep ordinary text in the two-column flow unless the source explicitly uses a full-width text block.
- Do not widen an abstract into a full-width block unless the source abstract is also full-width.
- Use float placement conservatively so tables and figures stay near their discussion context.
- If floats begin to drift, add local barriers or stronger placement controls instead of letting them accumulate at the back.

## Two-column papers

- Use a two-column LaTeX layout when most body pages are two-column.
- Allow the title to span both columns when the source does.
- Allow the abstract to span both columns only when the source abstract is also full-width.
- Keep section headings and figure placement in the same broad order as the source PDF.

## Validation checklist

- Render the LaTeX PDF and inspect the PNG page renders.
- Confirm that the build log contains no undefined-command or encoding errors introduced by the rebuild.
- Confirm that no glyphs are garbled.
- Confirm that formulas and tables are editable LaTeX rather than screenshots.
- Confirm that figures and tables are not missing.
- Confirm that captions follow the correct figures and tables.
- Confirm that bibliography entries are editable text rather than screenshot pages.
- Confirm that headings appear in the same order as the source.
- Confirm that titles and heading levels are visibly bold.
- Confirm that prose blocks, including the abstract, use the same column behavior as the source.
- Confirm that no translated paragraph introduces summary text, interpretation, or commentary not present in the source.
- Confirm that figure captions still correspond to the correct source figures, and that decorative artwork has no invented caption.
- Confirm that figures and tables remain near their discussion text rather than drifting to the end.
- Confirm that screenshots are high enough resolution to read comfortably.
- Confirm that figure crops exclude source captions, unrelated body text, headers, footers, and page numbers.
- Spot-check at least one math-heavy section, several tables, and several figures.
