<div align="center">

<img src="assets/paperscribe-hero.svg" alt="PaperScribe" width="820">

# PaperScribe

> An AI paper scribe for real deep paper reading: it reads papers block by block, follows the original structure, translates, inserts figures, summarizes knowledge points, and writes reviewable Obsidian notes.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Codex](https://img.shields.io/badge/Codex-Skill-black)
![Claude Code](https://img.shields.io/badge/Claude%20Code-Compatible-555)
![Obsidian](https://img.shields.io/badge/Obsidian-Markdown-7C3AED?logo=obsidian&logoColor=white)
![Zotero](https://img.shields.io/badge/Zotero-Read--only-red)
![arXiv](https://img.shields.io/badge/arXiv-Source%2FPDF-B31B1B?logo=arxiv&logoColor=white)

[中文文档](README.md)

`Paper` means research papers, and `Scribe` means a note-taking clerk. PaperScribe is not a one-paragraph summarizer. It asks an LLM to follow the original paper structure and organize the text, formulas, figures, and knowledge points into your knowledge base.

PaperScribe is built for researchers and students who want to read papers carefully and preserve formulas, figures, tables, and reusable ideas.

Long papers are easy to skim but hard to truly digest.  
A generic “summarize this” prompt often produces only a few vague paragraphs.  
PDF extraction can break formulas, lose figures, and flatten section hierarchy.  
Zotero stores the PDF, but finding and passing the path is still annoying.  
arXiv often provides LaTeX source, but most reading workflows do not use it well.

PaperScribe aims to solve this workflow:
**locate paper → parse source/PDF → split into structured blocks → read and translate block by block → insert figures/tables → write knowledge-point summaries → export an Obsidian Markdown note.**

A `block` is the smallest unit used for actual deep reading. It is usually 1–3 natural paragraphs under a paper section, or a paragraph group near a formula, figure, or table that should be handled together. PaperScribe reads and writes one block at a time, so it does not collapse the whole paper into a memory-based summary and miss details.

[Installation](#installation) · [Dependencies](#dependencies) · [Usage](#usage) · [Output Format](#output-format) · [Features](#features) · [Configuration](#configuration) · [Scripts](#scripts)

</div>

---

## Installation

### Codex

```bash
# Install into the current project, from the root of a git repository
mkdir -p .agents/skills
git clone https://github.com/zy150/PaperScribe .agents/skills/paper-scribe

# Or install globally for all projects
git clone https://github.com/zy150/PaperScribe ~/.codex/skills/paper-scribe
```

Restart Codex, then say something like “read this paper” to trigger the skill.

### Claude Code

```bash
# Install into the current project, from the root of a git repository
mkdir -p .claude/skills
git clone https://github.com/zy150/PaperScribe .claude/skills/paper-scribe

# Or install globally for all projects
git clone https://github.com/zy150/PaperScribe ~/.claude/skills/paper-scribe
```

Restart Claude Code after installation.

**Ask an LLM to install it**

You can also give the repository URL directly to Codex or Claude Code and let it install the skill for you:

```text
Please install this skill: https://github.com/zy150/PaperScribe
```

---

## Dependencies

Install the Python packages in the same Python environment used by the agent:

```bash
python -m pip install pymupdf pillow beautifulsoup4 lxml requests pypdf
```

If you use Conda, for example with an environment named `env_3.10`:

```bash
conda run -n env_3.10 python -m pip install pymupdf pillow beautifulsoup4 lxml requests pypdf
```

During first-time initialization, you can save the Conda environment name, such as `env_3.10`, into the config. PaperScribe will then prefer that environment when running its bundled scripts.

Optional Poppler fallback:

```bash
# macOS Homebrew
brew install poppler

# Conda
conda install -c conda-forge poppler
```

---

## Usage

### arXiv Paper

```text
读一下这篇论文：https://arxiv.org/abs/2604.08377
```

On first use, PaperScribe guides local initialization, including:

- note output directory
- PDF download directory
- Python environment: optional Conda environment name or Python executable path
- Zotero mode: skip, auto-detect, or manual paths
- proxy setting: disabled by default; can be configured for Clash or other local proxies

### Local PDF

```text
读一下这个 PDF：/path/to/paper.pdf
```

### Zotero

```text
读一下 Zotero 里的 DAPO
```

Zotero is read-only. PaperScribe copies `zotero.sqlite` to a temporary directory before querying and never modifies your Zotero database.

---

## Output Format

PaperScribe outputs Obsidian Markdown notes.

Each paper block roughly follows this structure:

```markdown
### 2.1 From Isolated Sessions to Shared Evidence（从孤立会话到共享证据）

The current block is translated closely here, without adding a separate “Translation” heading. Formulas such as $\mathcal{S}$ and $\Phi(\mathcal{S}, \mathcal{T})$ are preserved as much as possible.

> [!note]+ 内容总结
> - **核心机制**：Summarize the mechanism or argument chain of this block.
> - **关键变量/公式**：Explain important formulas, variables, or symbols.
> - **方法作用/结论**：Summarize the method’s role, experimental conclusion, limitation, or reusable takeaway.
```

Figures and tables are saved into the note directory’s assets folder and inserted near the corresponding references in the text.

---

## Features

- Supports arXiv links and arXiv IDs.
- Supports local PDF paths.
- Supports read-only lookup from a local Zotero database.
- Downloads arXiv PDFs and LaTeX source.
- Parses LaTeX source for sections, paragraphs, figures, captions, and labels.
- Uses cursor-based block reading to avoid memory-based whole-paper summaries.
- Saves figures and tables into an Obsidian assets directory.
- Uses Obsidian `note` callouts for block-level knowledge summaries.
- Supports Clash or other local proxy configuration for arXiv downloads.

Not supported yet:

- OCR for scanned PDFs.
- Writing to or modifying Zotero databases.
- Perfect parsing for every complex custom LaTeX macro.

---

## Configuration

First use automatically guides initialization. Most users do not need to edit config files manually.

For manual configuration, see:

```text
config.example.json
```

Common fields:

- `note_output_dir`: output directory for notes
- `pdf_download_dir`: directory for downloaded PDFs
- `assets_dir`: directory for figures and tables; if empty, defaults to `assets/` under the note directory
- `python.conda_env_name`: optional Conda environment name, for example `env_3.10`
- `python.executable`: optional Python executable path
- `zotero_db`: Zotero database path
- `zotero_storage`: Zotero attachment storage directory
- `network.use_proxy`: whether to enable proxy, default `false`
- `network.http_proxy` / `network.https_proxy`: Clash or other local proxy endpoints

The open-source repository does not include `config.local.json`. Do not commit your local path configuration.

---

## Scripts

These scripts are used internally by the skill. Regular users usually do not need to run them manually.

| Script | Purpose |
| ------ | ------- |
| `scripts/init_config.py` | Initialize local config on first use |
| `scripts/arxiv_fetch.py` | Download arXiv PDF / source |
| `scripts/parse_latex_blocks.py` | Parse LaTeX source into blocks JSON |
| `scripts/block_cursor.py` | Read one block at a time to enforce block-by-block translation |
| `scripts/zotero_readonly.py` | Query Zotero items and PDF attachments read-only |
| `scripts/pdf_tools.py` | Fallback PDF text/image extraction |
| `scripts/safe_names.py` | Clean filenames |

Internal workflow:

```text
arXiv / PDF / Zotero
        ↓
Download or locate PDF
        ↓
Parse LaTeX source / PDF
        ↓
Generate blocks.json
        ↓
Read raw_latex block by block
        ↓
Translate + summarize + insert figures
        ↓
Save Markdown note
```
