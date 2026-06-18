<div align="center">

<img src="assets/paperscribe-hero.svg" alt="PaperScribe" width="820">

# PaperScribe

> 一位 AI 论文书记员，真正的精度论文，把论文按结构逐 block 精读、翻译、配图、总结，写成可以复习的 Obsidian 笔记。

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Codex](https://img.shields.io/badge/Codex-Skill-black)
![Claude Code](https://img.shields.io/badge/Claude%20Code-Compatible-555)
![Obsidian](https://img.shields.io/badge/Obsidian-Markdown-7C3AED?logo=obsidian&logoColor=white)
![Zotero](https://img.shields.io/badge/Zotero-Read--only-red)
![arXiv](https://img.shields.io/badge/arXiv-Source%2FPDF-B31B1B?logo=arxiv&logoColor=white)

`Paper` 是论文，`Scribe` 是书记员。PaperScribe 不是只给一段摘要，而是让 LLM 顺着论文原始结构，把正文、公式、图表和知识点一起整理进你的知识库。

面向需要认真读论文、整理公式、图表和知识点的科研用户。

论文很长，只看摘要总觉得没读透？  
LLM 一句“总结一下”，结果只给你几段泛泛概括？  
PDF 复制出来公式乱、图表丢、章节层级也乱？  
Zotero 里有 PDF，但每次还要手动找路径？  
arXiv 明明有 LaTeX source，却没有被好好利用？

这个 skill 的目标是：  
**定位论文 → 解析 source/PDF → 按章节切 block → 逐 block 精读翻译 → 插入图表 → 写知识点总结 → 输出 Obsidian Markdown 笔记。**

这里的 `block` 指的是一次实际精读的最小文本单元：通常是论文某个章节下的 1–3 个自然段，或者一个需要单独处理的公式/图表附近段落。PaperScribe 会按 block 逐段读取、逐段写入，避免整篇读完后只凭印象概括，遗漏细节。

[English Documentation](README.en.md)

[安装](#安装) · [依赖](#依赖) · [使用](#使用) · [输出格式](#输出格式) · [当前能力](#当前能力) · [配置](#配置) · [脚本](#脚本)

</div>

---

## 安装

### Codex

```bash
# 安装到当前项目（在 git 仓库根目录执行）
mkdir -p .agents/skills
git clone https://github.com/zy150/PaperScribe .agents/skills/paper-scribe

# 或安装到全局（所有项目都能用）
git clone https://github.com/zy150/PaperScribe ~/.codex/skills/paper-scribe
```

重启 Codex 后，直接说“读一下这篇论文”即可触发。

### Claude Code

```bash
# 安装到当前项目（在 git 仓库根目录执行）
mkdir -p .claude/skills
git clone https://github.com/zy150/PaperScribe .claude/skills/paper-scribe

# 或安装到全局（所有项目都能用）
git clone https://github.com/zy150/PaperScribe ~/.claude/skills/paper-scribe
```

重启 Claude Code 后即可使用。

**让 LLM 帮你安装**

也可以直接把仓库地址丢给 Codex / Claude Code，让它替你安装：

```text
请帮我安装这个 skill：https://github.com/zy150/PaperScribe
```

---

## 依赖

在 agent 实际使用的 Python 环境里安装：

```bash
python -m pip install pymupdf pillow beautifulsoup4 lxml requests pypdf
```

如果使用 Conda，例如环境名是 `env_3.10`：

```bash
conda run -n env_3.10 python -m pip install pymupdf pillow beautifulsoup4 lxml requests pypdf
```

第一次初始化时可以把 Conda 环境名写进配置，例如 `env_3.10`。之后 skill 会优先用这个环境运行内置脚本。

可选安装 Poppler，作为 PDF 解析兜底：

```bash
# macOS Homebrew
brew install poppler

# Conda
conda install -c conda-forge poppler
```

---

## 使用

### arXiv 论文

```text
读一下这篇论文：https://arxiv.org/abs/2604.08377
```

第一次使用时，skill 会引导你初始化本地配置，包括：

- 笔记输出目录
- PDF 下载目录
- Python 环境：可选填写 Conda 环境名或 Python 可执行文件路径
- Zotero 模式：跳过 / 自动探测 / 手动填写
- 是否使用代理：默认关闭，可配置 Clash 端口

### 本地 PDF

```text
读一下这个 PDF：/path/to/paper.pdf
```

### Zotero

```text
读一下 Zotero 里的 DAPO
```

Zotero 只读：skill 会复制 `zotero.sqlite` 到临时目录后查询，不会修改你的 Zotero 数据库。

---

## 输出格式

笔记默认输出为 Obsidian Markdown。

每个论文 block 的结构大致是：

```markdown
### 2.1 From Isolated Sessions to Shared Evidence（从孤立会话到共享证据）

这里直接写当前 block 的中文精读翻译，不加“译文”标题。公式如 $\mathcal{S}$、$\Phi(\mathcal{S}, \mathcal{T})$ 会尽量保留。

> [!note]+ 内容总结
> - **核心机制**：总结这个 block 的机制结构或论证链。
> - **关键变量/公式**：解释公式、变量或符号的作用。
> - **方法作用/结论**：总结方法意义、实验结论、优缺点或可复用启发。
```

图表会保存到笔记目录的 assets 中，并在正文引用附近插入。

---

## 当前能力

- 支持 arXiv 链接 / arXiv ID。
- 支持本地 PDF 路径。
- 支持 Zotero 本地数据库只读查询。
- 支持 arXiv PDF 和 LaTeX source 下载。
- 支持 LaTeX source 解析章节、段落、图表、caption。
- 支持游标式逐 block 阅读，避免整篇读完后凭印象总结。
- 支持图表保存到 Obsidian assets 目录。
- 支持 Obsidian `note` callout 风格内容总结。
- 支持 Clash / 本地代理配置下载 arXiv。

暂不支持：

- 扫描版 PDF OCR。
- 直接写入或修改 Zotero 数据库。
- 保证所有复杂 LaTeX 宏都能完美解析。

---

## 配置

首次使用时会自动引导初始化。一般不需要手动编辑。

如果你想手动配置，可以参考：

```text
config.example.json
```

常见配置项：

- `note_output_dir`：笔记输出目录
- `pdf_download_dir`：PDF 下载目录
- `assets_dir`：图片/表格资源目录，留空时默认放到笔记目录下的 `assets/`
- `python.conda_env_name`：可选 Conda 环境名，例如 `env_3.10`
- `python.executable`：可选 Python 可执行文件路径
- `zotero_db`：Zotero 数据库路径
- `zotero_storage`：Zotero 附件目录
- `network.use_proxy`：是否启用代理，默认 `false`
- `network.http_proxy` / `network.https_proxy`：Clash 或其他代理端口

开源仓库默认不包含 `config.local.json`，不要提交自己的本地路径配置。

---

## 脚本

这些脚本是 skill 内部使用的，普通用户通常不需要手动运行。

| 脚本                              | 作用                             |
| ------------------------------- | ------------------------------ |
| `scripts/init_config.py`        | 首次使用时初始化本地配置                   |
| `scripts/arxiv_fetch.py`        | 下载 arXiv PDF / source          |
| `scripts/parse_latex_blocks.py` | 将 LaTeX source 解析成 blocks JSON |
| `scripts/block_cursor.py`       | 每次读取一个 block，保证逐 block 翻译      |
| `scripts/zotero_readonly.py`    | 只读查询 Zotero 条目和 PDF 附件         |
| `scripts/pdf_tools.py`          | PDF 文本/图片提取兜底                  |
| `scripts/safe_names.py`         | 清洗文件名                          |

内部核心流程：

```text
arXiv / PDF / Zotero
        ↓
下载或定位 PDF
        ↓
解析 LaTeX source / PDF
        ↓
生成 blocks.json
        ↓
逐 block 读取 raw_latex
        ↓
翻译 + 内容总结 + 插图
        ↓
保存 Markdown 笔记
```
