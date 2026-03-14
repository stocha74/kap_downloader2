# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Web scraping automation tool that downloads financial tables from the Turkish Capital Markets Board (KAP) website (`https://www.kap.org.tr/tr`) using Selenium with Chrome.

## Running the Project

```bash
python main.py          # Run the full download pipeline
jupyter notebook        # Interactive development via rpa.ipynb
```

No build, lint, or test framework is configured.

## Architecture

Four modules with a clear separation of concerns:

- **`config.py`** — All constants: `SIRKET_LISTESI` (list of 36 company codes), `DOWNLOAD_DIR`, and timing constants (`SAYFA_BEKLEME`, `ELEMENT_BEKLEME`, `INDIRME_BEKLEME`).
- **`utils.py`** — Three helpers: `klasor_olustur()` (mkdir), `tarayici_ac()` (Chrome WebDriver factory with anti-detection), and `element_bul()` (multi-selector element finder that saves `debug_page.html` on failure).
- **`scraper.py`** — Core logic in `finansal_tablolari_indir()`: navigates KAP, searches each company, iterates years in descending order, selects "Tüm Dönemler", and triggers ZIP download per year.
- **`main.py`** — Thin orchestrator: creates download dir, initializes driver, calls scraper, handles top-level exceptions.

## Key Patterns

**Multi-selector fallback**: `element_bul()` accepts a list of CSS selectors/XPaths and tries each in sequence. When adding new interactions, pass all known selector variants to handle KAP UI changes.

**Anti-detection**: `tarayici_ac()` removes webdriver flags, spoofs user-agent (Chrome 120 / Windows 10), and injects CDP scripts. Do not simplify these — they are required for the site to function normally.

**Download directory**: Each company gets its own subdirectory under `DOWNLOAD_DIR`. Paths use `os.path.abspath()` and are passed to Chrome's download preferences so files land in the right place automatically.

**Timing**: Waits are hardcoded constants from `config.py`. `INDIRME_BEKLEME` (20s) is the post-click wait for ZIP downloads — increase if downloads are timing out.

## Dependencies

No `requirements.txt` exists. Required packages:
- `selenium`
- Chrome/Chromium browser + matching ChromeDriver
