# Setup Notes

## Python environment

Use the same Python environment that Codex/Claude will use to run this skill. If you use Conda, activate the environment first or run through `conda run`.

Default Python environment:

```bash
python -m pip install pymupdf pillow beautifulsoup4 lxml requests pypdf
```

Conda environment, example with `env_3.10`:

```bash
conda activate env_3.10
python -m pip install pymupdf pillow beautifulsoup4 lxml requests pypdf
```

Or without activating:

```bash
conda run -n env_3.10 python -m pip install pymupdf pillow beautifulsoup4 lxml requests pypdf
```

These packages usually coexist without dependency conflicts in a normal Python 3.10+ environment.

## Optional Poppler fallback

Poppler is not a Python package. It provides command-line tools such as `pdftotext`, `pdfimages`, `pdftoppm`, and `pdfinfo`.

macOS Homebrew:

```bash
HOMEBREW_NO_AUTO_UPDATE=1 brew install poppler
```

Conda:

```bash
conda install -c conda-forge poppler
```

Use Homebrew for a machine-wide command-line install. Use Conda when the project should be reproducible inside one environment.

## Config

Preferred initialization:

```bash
python scripts/init_config.py
```

If using Conda, run the initializer in the same environment, for example:

```bash
conda run -n env_3.10 python scripts/init_config.py
```

The initializer asks for:

- `note_output_dir`: required Obsidian note output directory.
- `pdf_download_dir`: required directory for arXiv PDF downloads.
- optional Conda environment name, such as `env_3.10`, or an explicit Python executable path.
- Zotero setup mode: skip, auto-detect default paths, or manually enter paths.

Zotero auto-detection checks common locations such as `~/Zotero/zotero.sqlite` and `~/Zotero/storage`. If Zotero paths are empty or invalid, Zotero lookup is disabled or warns during environment checks; local PDF and arXiv workflows still work.

Non-interactive examples:

```bash
python scripts/init_config.py --note-output-dir /path/to/notes --pdf-download-dir /path/to/pdfs --zotero-mode auto
python scripts/init_config.py --note-output-dir /path/to/notes --pdf-download-dir /path/to/pdfs --zotero-mode skip
python scripts/init_config.py --note-output-dir /path/to/notes --pdf-download-dir /path/to/pdfs --zotero-mode manual --zotero-db /path/to/zotero.sqlite --zotero-storage /path/to/storage
```

Manual initialization:

```bash
cp config.example.json config.local.json
```

Optional fields:

- `assets_dir`: defaults to `{note_output_dir}/assets` if empty.
- `python.conda_env_name`: optional Conda environment name to remind the agent which environment to use.
- `python.executable`: optional explicit Python executable path.
- `zotero_db`: Zotero database path for read-only lookup.
- `zotero_storage`: Zotero storage directory for PDF attachment resolution.
