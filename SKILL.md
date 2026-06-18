---
name: paper-scribe
description: Use when the user asks in Chinese or English to read, deep-read, analyze, summarize, translate, or make notes for a paper, especially phrases like "读一下这篇论文", "读一下这个", "读一下这篇", "帮我读这篇paper", "论文笔记", "读论文", or when the user provides an arXiv link, local PDF path, Zotero PDF attachment, Zotero title query, DOI/title-like paper reference, or asks to download/read an arXiv paper. Generates an Obsidian Markdown note following the paper section structure, with Chinese translation, per-block summaries, preserved formulas, local figures/tables, read-only Zotero lookup, and arXiv PDF/source download. Does not modify Zotero.
---

# PaperScribe

## Trigger Phrases

This skill should trigger naturally without requiring the user to say `paper-scribe`. Treat these as direct requests to use this skill:

- `读一下这篇论文`
- `读一下这个` followed by an arXiv link, PDF path, or paper title
- `读一下这篇` followed by paper context
- `帮我读这篇 paper`
- `论文笔记` / `深度读论文` / `分析这篇论文`
- Any arXiv link or local PDF path when the surrounding request is about reading or making notes for a paper

PaperScribe deep-reads one academic paper and creates an Obsidian Markdown note. This skill is optimized for English arXiv-style papers, text-based PDFs, Zotero local attachments, and section-by-section Chinese reading notes.

## Hard Requirements

Before doing any paper work:

1. Load `config.local.json` from this skill directory. If missing, run `python scripts/init_config.py` in the Python environment chosen by the user, or ask for `note_output_dir`, `pdf_download_dir`, optional Conda/Python settings, and Zotero mode: skip, auto-detect, or manual paths.
2. Require `note_output_dir` and `pdf_download_dir`. Stop if either is empty or invalid.
3. Use `assets_dir` from config if present; otherwise use `{note_output_dir}/assets`.
4. If `python.conda_env_name` is set, run bundled scripts as `conda run -n {conda_env_name} python ...` unless the user overrides it. If `python.executable` is set and no Conda env is set, use that executable. Otherwise use `python`.
5. Zotero paths may be empty, auto-detected, or user-provided. If configured paths are invalid, warn the user and disable Zotero lookup until fixed; do not block local PDF or arXiv reading.
6. Never modify Zotero databases. Zotero integration is read-only: copy `zotero.sqlite` to a temporary location before querying.
7. Do not support OCR/scanned PDFs. If extracted text is too sparse, stop and ask for an arXiv link, source PDF, or OCRed PDF.

Recommended dependencies, installed in the same Python environment used to run the skill:

```bash
python -m pip install pymupdf pillow beautifulsoup4 lxml requests pypdf
```

If using Conda, ask the user for the environment name or read `python.conda_env_name` from config, then use e.g. `conda run -n env_3.10 python -m pip install ...` or activate that environment first.

Optional fallback tools: Poppler (`pdftotext`, `pdfimages`, `pdftoppm`, `pdfinfo`). Do not require OCR tools.

## Input Resolution

Accept these input forms:

| Input | Action |
|---|---|
| Local `.pdf` path | Validate the file and read it directly. |
| arXiv abs/pdf URL or arXiv ID | Download PDF to `pdf_download_dir`; record the arXiv URL in the note; try arXiv HTML/source for figures and captions. |
| Zotero title query | Search Zotero read-only; if multiple matches, list candidates and ask the user to choose an ItemID. |
| Zotero ItemID | Resolve the PDF attachment path from Zotero read-only and read it. |

When resolving arXiv input, prefer canonical `https://arxiv.org/abs/{id}` for metadata and `https://arxiv.org/pdf/{id}` for PDF download. Keep the original user-provided arXiv link in the note frontmatter.

## Note Output Contract

Write one Markdown file to `note_output_dir` named with a filesystem-safe version of the paper title. Use the exact paper title as the first Markdown heading.

Start every note with YAML frontmatter:

```yaml
---
title: "Exact Paper Title"
source: "local-pdf | arxiv | zotero"
arxiv: "https://arxiv.org/abs/..."
pdf_path: "/absolute/path/to/paper.pdf"
created: "YYYY-MM-DD"
tags:
  - paper
  - deep-reading
status: "draft"
---
```

Omit `arxiv` only when unknown. Use absolute `pdf_path` when available.

Then write:

```markdown
# Exact Paper Title

## 摘要解读

用中文概括：这篇论文主要做了什么、解决了什么问题、核心方法和贡献是什么。
```

After that, follow the paper body structure until References. Do not translate References. Do not fully translate appendices unless a body section explicitly references them.

## Section Heading Rules

Map paper headings to Markdown headings by numeric depth:

- Paper title -> `# Exact Paper Title`
- `1 Introduction` -> `## 1 Introduction`
- `1.1 Background` -> `### 1.1 Background`
- `1.1.1 Detail` -> `#### 1.1.1 Detail`
- `1.1.1.1` or deeper -> bold line, not a heading: `**1.1.1.1 Detail**`

Keep headings primarily in English. If the English heading has more than three words, optionally append a Chinese translation in parentheses, e.g. `## 2 Method Overview（方法概览）`.

If the paper has unnumbered but clear top-level headings, map them to `##`. Preserve common headings such as `Abstract`, `Introduction`, `Related Work`, `Method`, `Experiments`, `Conclusion`, but do not create a References section.


## Mandatory Block Extraction

For arXiv source or any LaTeX source, first run `scripts/parse_latex_blocks.py` to create a blocks JSON file. Do not draft the note from memory after reading whole source files. The writing loop must consume the JSON section-by-section and block-by-block.

Example:

```bash
python scripts/parse_latex_blocks.py /path/to/source --output /tmp/paper_blocks.json
python scripts/block_cursor.py /tmp/paper_blocks.json reset
python scripts/block_cursor.py /tmp/paper_blocks.json next --output /tmp/current_block.md
```

Use the JSON fields as the source of truth:

- `sections[].title`, `sections[].level`, `sections[].file`, `sections[].line` determine Markdown headings.
- `sections[].blocks[].paragraphs[].raw_latex` contains the source paragraphs to translate.
- `word_count` and `source_range` help track chunk size and coverage.
- `figures[]` maps labels, image paths, captions, and source lines.

Always use `scripts/block_cursor.py` to fetch blocks. Translate only the current block file produced by `block_cursor.py`, write its styled HTML summary, then call `block_cursor.py ... next` for the next block. Do not manually write ad-hoc Python to select blocks. Do not draft from memory or from a whole-section impression. If a block is too large, split only between paragraphs; never split a paragraph.

## Dynamic Reading Blocks

The note must be written block-by-block. Do not compress the whole paper into a high-level review. The main body of the note should be the per-block Chinese translation / detailed explanation, not summaries.

Use the paper's finest meaningful section level as the reading unit:

- If `1.1` contains no `1.1.x` subsections, process `1.1` as a section unit.
- If `1.1` immediately contains `1.1.1`, `1.1.2`, etc., process those child subsections as units and avoid duplicating the parent text.
- If a section has introductory text before child subsections, process that introductory text under the parent heading before the child headings.

Inside each section unit, split work by natural paragraphs:

- Never split one natural paragraph in the middle.
- One translation block contains at most 3 natural paragraphs.
- Keep adding paragraphs while the accumulated block is under about 270 English words and fewer than 3 paragraphs.
- After adding a paragraph, if the block reaches about 450 English words or 3 paragraphs, stop the block.
- If a single paragraph exceeds 450 English words, keep it as one intact block.

For each block, output in this exact order:

1. The paper heading mapped by the heading rules when this is a new section/subsection.
2. Directly write the Chinese translation. Do not add a `译文` heading. Do not write a high-level paraphrase or condensed review. Translate the block closely, preserving the original sentence-level information, logical order, examples, caveats, variables, and claims.
3. Preserve formulas, equation numbers, math symbols, and LaTeX exactly where possible.
4. Remove parenthetical citation text from the output, such as `(Smith et al., 2024)` or `(Ye et al., 2020)`. Do not translate or reproduce those citation parentheses.
5. Add the block summary using HTML, not Markdown separators:

```markdown
> [!note]+ 内容总结
> - **核心机制**：总结这个 block 的机制结构或论证链。
> - **关键变量/公式**：解释公式、变量或符号的作用；没有公式时可省略。
> - **方法作用/结论**：总结方法意义、实验结论、优缺点或可复用启发。
```

Use an Obsidian/Markdown-compatible note callout for summaries. Do not use `---` around summaries. Do not use Markdown headings such as `#### 内容总结`. Do not add personal `注:` comments unless the user explicitly asks in that run.


## Source Reading Policy

For arXiv source, do not load the entire source tree into context. Use scripts or targeted grep to build a structure map first:

- `\section`, `\subsection`, `\subsubsection`, `\paragraph`
- `\input`, `\include`
- `\includegraphics`, `\caption`, `\label`, `\ref`, `\cref`, `\autoref`
- `\bibliography`, `\begin{thebibliography}`, `\appendix`

Then read only the current dynamic block plus nearby figure/table captions. Appendix source is read only when the main body explicitly references it.

## Formula Rules

- Preserve displayed equations as `$$...$$` when possible.
- Preserve inline math as `$...$`.
- Do not rewrite formulas into prose only.
- If PDF extraction damages a formula, recover it from arXiv source/HTML when available. If recovery fails, include the best readable form and mark `TODO: 公式需人工校对`.
- When generating Markdown through scripts, use raw strings or escaped backslashes so LaTeX commands are not corrupted. Before finalizing, scan for common broken patterns such as `ext{`, `ightarrow`, `mathcal{`, `rac{`, `egin{`, and fix them to `\text{`, `\rightarrow`, `\mathcal{`, `\frac{`, `\begin{`.

## Figures, Tables, And Appendices

Resource directory for one paper:

```text
{assets_dir}/{Safe Paper Title}/
```

Name resources as:

- `fig-01.png`, `fig-02.png`
- `table-01.png`, `table-02.png`
- `appendix-a-fig-01.png`

Figure/Table extraction strategy:

1. For arXiv input, first try arXiv HTML/source to recover figures, tables, and captions.
2. For local PDF or failed arXiv extraction, use PDF rendering/cropping or embedded-image extraction as best effort.
3. If extraction fails, insert a clear TODO placeholder and continue the note.

Placement:

- When the text mentions Figure/Table N, insert the matching resource near that paragraph, choosing the nearest natural location above or below the translated paragraph.
- Treat tables as images unless a clean Markdown table can be recovered without losing meaning.
- Translate figure/table captions into Chinese.
- Use centered HTML by default:

```html
<div align="center">
  <img src="../assets/Safe Paper Title/fig-01.png" alt="Figure 1" />
  <br>
  <span>图 1：中文 caption。</span>
</div>
```

Adjust the relative path from the note file to the asset file. If unsure, use a relative path that works from `note_output_dir` to `assets_dir`.

Appendix policy:

- Do not translate appendices by default.
- If the main body explicitly refers to Appendix A/B/etc., add a short nearby excerpt or explanation of the relevant appendix content.
- Include appendix formulas/figures only when needed to understand the main-body point.

## Quality Checklist

Before finalizing the note, verify:

- The note starts with valid YAML frontmatter and `# Exact Paper Title`.
- The arXiv link is present when the input was arXiv.
- The body stops before References.
- Headings follow the paper's numbering and Markdown depth rules.
- Translation blocks preserve natural paragraphs and do not exceed the block policy unless a single paragraph is long.
- Every dynamic block has a note callout summary: `> [!note]+ 内容总结` followed by blockquoted bullet points.
- Never use `---` separators for content summaries. The summary should be knowledge-point oriented: mechanisms, formulas, variables, experimental conclusions, method advantages/limitations, and reusable takeaways, not just one sentence restating the block topic.
- Never use `#### 内容总结`; `内容总结` is not a Markdown heading.
- The note is not a paper-level summary; it follows `blocks.json` block-by-block with close Chinese translation as the majority of content.
- There is no `译文` heading in normal blocks.
- Do not replace block translation with broad paraphrase. Translate from each `raw_latex` block in `blocks.json`, preserving sentence-level information, logical order, examples, caveats, variables, and claims while omitting citation commands/parentheses.
- Formulas do not contain broken escaped commands such as `ext{` or `ightarrow`.
- Formulas are preserved, not paraphrased away.
- Citation parentheses are removed from translated output.
- Mentioned figures/tables are inserted, or explicit TODO placeholders are present.
- No Zotero database was modified.

## Helper Scripts

Use scripts in this skill directory when useful:

- `scripts/init_config.py` creates `config.local.json`, prompts for the two required directories, and auto-detects common Zotero paths.
- `scripts/check_environment.py` checks Python dependencies, optional Poppler commands, and config validity.
- `scripts/arxiv_fetch.py` downloads an arXiv PDF and optionally source bundle.
- `scripts/zotero_readonly.py` searches Zotero and resolves PDF attachments without modifying Zotero.
- `scripts/safe_names.py` normalizes filenames and asset directory names.
- `scripts/pdf_tools.py` inspects text density, extracts text, renders pages, and extracts embedded images for best-effort figure/table work.
- `scripts/parse_latex_blocks.py` expands LaTeX inputs and writes a section/block JSON for strict block-by-block translation.
- `scripts/block_cursor.py` reads that JSON one block at a time with a cursor state; use it instead of ad-hoc Python snippets.

Scripts support the workflow; the model remains responsible for reading, translating, summarizing, and writing the final note.
