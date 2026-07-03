# Simple Site Crawler

A simple command‑line crawler that starts from a given URL, follows **internal links** within the same domain while avoiding cycles, collects page **titles**, separates **external links**, checks reachability, counts outgoing links per page, and produces interactive and exportable reports (SPA, CSV, JSON). Designed for personal use, testing, and small‑to‑medium site analysis.

---

### 🔬 Overview
- **Version**: **1.0.0**
- **Purpose**: map internal and external links of a domain, verify reachability, count links per page, and produce readable interactive reports.
- **Primary outputs**: interactive HTML SPA (`report_spa.html`), `report_data.js`, `report_app.js`, `internal.csv`, `external.csv`, `report.json`.
- **New features (since v1.0.0)**: configurable output directories (`--out-dir`, `--reports-dir`), optional timestamped filenames (`--timestamp`), optional ZIP archive of outputs (`--zip`), and status‑based ordering in exports and SPA (`status` sort).

---

### ✨ Key Features
- **BFS crawler** with a queue and `visited` set to avoid infinite loops.
- **Internal vs external** link separation; external links are recorded but not followed.
- **Reachability checks** using HEAD/GET; report highlights reachable vs unreachable links (color coded).
- **Outgoing link count** per page included in reports and exports.
- **Exports** to **CSV** and **JSON** (with optional status‑based ordering).
- **Interactive SPA report** with client‑side search, filters (reachable / unreachable), sorting (URL, title, links, status), and pagination.
- **Respects robots.txt** by default; option to ignore with a CLI flag.
- **Output organization**: write CSV/JSON into a base output directory and HTML/JS SPA into a reports subfolder.
- **Convenience flags**: `--timestamp` to append a datetime suffix to filenames; `--zip` to create a ZIP archive of the output folder after the run.

---

### Installation and Prerequisites
1. **Clone the repository** and change into the project folder.
2. (Optional) Create and activate a virtual environment.
3. **Install dependencies**:
```bash
pip install -r requirements.txt
# or, if you don't have requirements.txt:
pip install requests beautifulsoup4
```

---

### 🚀 Usage and 🚩 Command Line Options
**Basic command**
```bash
python simple_site_crawler.py https://example.com --spa
```

**Common options**
- `--spa` — generate interactive SPA report (`report_spa.html`, `report_data.js`, `report_app.js`).
- `--out FILE` — set output HTML filename (default `report_spa.html`).
- `--out-dir DIR` — base output directory (default `output`).
- `--reports-dir DIR` — reports directory (default `<out-dir>/reports`).
- `--max N` — maximum pages to visit (default 1000).
- `--delay S` — seconds to wait between requests (default 0.2).
- `--csv` — export `internal.csv` and `external.csv` into `--out-dir`.
- `--json` — export `report.json` into `--out-dir`.
- `--no-check-external` — skip reachability checks for external links (faster).
- `--ignore-robots` — ignore `robots.txt` (not recommended).
- `--timestamp` — append datetime suffix to generated filenames to avoid overwriting.
- `--zip` — create a ZIP archive of the `--out-dir` after the run.

**Example**
```bash
# default output directories
python simple_site_crawler.py https://example.com --spa --csv --json

# custom output directories, timestamped filenames, and zip archive
python simple_site_crawler.py https://example.com --spa \
  --out-dir output --reports-dir output/reports \
  --timestamp --zip --csv --json --max 200 --delay 0.3
```

**Notes on flags**
- `--out-dir` is the base folder where CSV/JSON (and the ZIP) are written. The folder is created if missing.
- `--reports-dir` is where the SPA HTML and its JS files are written; the HTML references the JS with relative paths so it works when opened directly or served.
- `--timestamp` inserts a `_<YYYYMMDD_HHMMSS>` suffix before file extensions (e.g., `report_spa_20260703_114100.html`).
- `--zip` produces a single archive (e.g., `output.zip`) containing the entire `--out-dir`. If you used `--timestamp`, filenames inside the archive will include the timestamp.

---

### 📊 SPA Launch and How to Open the Report
After running the crawler with `--spa`, the SPA files will be generated in the reports directory you specified (default `output/reports`):

- **report_spa.html**
- **report_data.js**
- **report_app.js**

**Open the SPA directly from the file system**

- **Windows**
```powershell
start output/reports/report_spa.html
```
- **macOS**
```bash
open output/reports/report_spa.html
```
- **Linux**
```bash
xdg-open output/reports/report_spa.html
```

**If the browser blocks local resources**
Some browsers restrict loading local `file://` scripts. If the SPA does not load or the console shows errors, start a simple HTTP server in the same folder and open the page via `http://localhost:8000`:

```bash
cd output/reports
python -m http.server 8000
# then open in your browser:
http://localhost:8000/report_spa.html
```

**SPA features**
- **Search** by URL or title.
- **Filters**: all / reachable / unreachable.
- **Sort**: URL, title, number of outgoing links, **status** (status_code + reachable).
- **Pagination** and light export buttons (JSON / combined CSV) in the browser.
- **Open** and **copy** buttons for each URL.

---

### 📁 Output layout and examples
Recommended default layout after a run:
```
project-root/
└─ output/
   ├─ internal.csv
   ├─ external.csv
   ├─ report.json
   └─ reports/
      ├─ report_spa.html
      ├─ report_data.js
      └─ report_app.js
```
- With `--timestamp` the filenames include a datetime suffix.
- With `--zip` you get `output.zip` (or `output_<timestamp>.zip` if you timestamped filenames).

---

### ⚠️ Responsible Use and Limitations
- **Respect robots.txt**: the crawler respects `robots.txt` by default. Use `--ignore-robots` only when you have explicit permission.
- **Rate limiting and politeness**: use `--delay` to avoid overloading target servers. The default delay is conservative but adjustable.
- **Legal and ethical**: do not run aggressive or large‑scale scraping on sites that prohibit it. For frequent or large data collection prefer official APIs with authentication and proper rate‑limit handling.
- **Technical limitations**: the crawler does **not execute JavaScript**; links generated dynamically by client‑side scripts may be missed. For very large sites consider an asynchronous or distributed crawler for performance and memory efficiency.
- **External checks**: verifying external link reachability can slow the crawl; use `--no-check-external` to speed up.

---

### 🚧 Suggested Improvements
- Parse `robots.txt` more fully and honor `Crawl-delay` and `Sitemap`.
- Add an asynchronous mode using `asyncio` for better performance on large sites.
- Support authentication (Basic/Bearer) for protected sites.
- Add a graph visualization of page relationships in the SPA.
- Provide a `--keep-temp` option to control whether intermediate files are preserved when creating ZIP archives.
- Add unit tests and CI for parsing and export logic.

---

### 📜 Provenance and License
- **Provenance**: code was developed and tested by the repository owner with automated assistance for parts of the implementation; the owner reviewed and adapted the result.
- **License**: this project is released under the **MIT License**. See the `[Sembra che non fosse sicuro mostrare il risultato. Cambiamo le cose e facciamo un altro tentativo.]` file for details.

---

### 🤝 Contributing and Contact
Contributions, bug reports, and feature requests are welcome. When contributing, update the README to reflect any changes that affect usage or legal/ethical considerations.

---

## 📌 Final notes
Use the crawler responsibly. For repeated or large‑scale scans prefer API‑based approaches and implement robust rate‑limit handling.