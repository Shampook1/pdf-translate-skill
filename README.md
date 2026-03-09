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
- `Codex CLI`：
  - 把这个文件夹放到当前项目的 `.agents/skills/pdf-latex-translate/`，或放到用户目录的 `~/.agents/skills/pdf-latex-translate/`。
  - 重新启动 `Codex`；如果没有立即出现，重启后会重新扫描 skill。
- `Codex App`：
  - 把这个文件夹放到当前工作区的 `.agents/skills/pdf-latex-translate/`，或放到用户目录的 `~/.agents/skills/pdf-latex-translate/`。
  - 重新打开 `Codex App` 或开启一个新会话后使用这个 skill。

说明：
- 本地自定义 skill 一般不需要单独的 `codex` 导入命令，放到 skill 目录即可。
- 某些较旧或本地定制环境也可能仍然使用 `~/.codex/skills/` 作为用户级 skill 目录。
- 让 Codex 使用这个 skill 时，请以 [SKILL.md](C:/Users/Hibik1/Documents/GitHub/pdf-translate-skill/SKILL.md) 为入口。
