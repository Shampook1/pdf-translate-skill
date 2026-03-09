# PDF LaTeX Translate

这是一个用于 `Codex` 的 PDF 翻译 skill。

它能干什么：
- 分析 PDF 的阅读顺序、栏位和版面结构。
- 用 LaTeX 重建翻译后的 PDF。
- 正文、公式、表格、参考文献默认用 LaTeX 写，图片从原 PDF 裁切保留。
- 单栏保持单栏，双栏保持双栏。
- 输出以忠实翻译为目标，不添加总结或额外加工内容。

它需要什么：
- Python 3.10+
- `PyMuPDF`（`fitz`）
- 一种可用的 LaTeX 引擎：`xelatex`、`lualatex`、`tectonic` 或 `pdflatex`
- 如需中文排版，建议安装 `Noto Serif SC`、`Noto Sans SC`，或 `SimSun`、`SimHei`

怎么用：
- 把这个文件夹作为一个 skill 提供给 `Codex`。
- 让 `Codex` 使用这个 skill 去翻译目标 PDF。
- `Codex` 会自动完成 PDF 分析、LaTeX 重建、图片裁切和最终编译。

说明：
- 仓库里的 `scripts/` 是这个 skill 的内部实现，一般不需要手动调用。
- 让 Codex 使用这个 skill 时，请以 [SKILL.md](C:/Users/Hibik1/Documents/GitHub/pdf-translate-skill/SKILL.md) 为入口。
