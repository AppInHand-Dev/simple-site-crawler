#!/usr/bin/env python3
"""
# v1.0.0 03/07/2026
# Author: AppInHand-Dev
"""

import argparse, webbrowser, os, shutil
from datetime import datetime
import functions

def _append_timestamp(name, ts):
    base, ext = os.path.splitext(name)
    return f"{base}{ts}{ext}"

def main():
    parser = argparse.ArgumentParser(description='Simple site crawler')
    parser.add_argument('url', help='Start URL (include http:// or https://)')
    parser.add_argument('--max', type=int, default=1000, help='Max pages to visit')
    parser.add_argument('--delay', type=float, default=0.2, help='Seconds between requests')
    parser.add_argument('--out', default='report_spa.html', help='Output HTML file name (for SPA)')
    parser.add_argument('--out-dir', default='output', help='Base output directory (default: output)')
    parser.add_argument('--reports-dir', default=None, help='Reports directory (default: <out-dir>/reports)')
    parser.add_argument('--csv', action='store_true', help='Export CSV files (internal.csv, external.csv)')
    parser.add_argument('--json', action='store_true', help='Export JSON file (report.json)')
    parser.add_argument('--no-check-external', action='store_true', help='Do not check external link reachability (faster)')
    parser.add_argument('--ignore-robots', action='store_true', help='Ignore robots.txt (not recommended)')
    parser.add_argument('--spa', action='store_true', help='Generate SPA interactive report (report_spa.html)')
    parser.add_argument('--timestamp', action='store_true', help='Append datetime suffix to output filenames to avoid overwriting')
    parser.add_argument('--zip', action='store_true', help='Create a zip archive of the output directory after the run')
    args = parser.parse_args()

    # determine directories
    out_dir = args.out_dir
    reports_dir = args.reports_dir if args.reports_dir else os.path.join(out_dir, 'reports')

    # ensure directories exist
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(reports_dir, exist_ok=True)

    # prepare filename suffix if requested
    ts = ''
    if args.timestamp:
        ts = '_' + datetime.now().strftime('%Y%m%d_%H%M%S')

    print(f'Starting crawl: {args.url}')
    internal, external = functions.crawl(
        args.url,
        max_pages=args.max,
        delay=args.delay,
        check_external=not args.no_check_external,
        respect_robots=not args.ignore_robots
    )
    print(f'Visited {len(internal)} internal pages, found {len(external)} external links')

    # Base names
    html_name = args.out if args.out else 'report_spa.html'
    data_js_name = 'report_data.js'
    app_js_name = 'report_app.js'
    json_name = 'report.json'
    internal_csv_name = 'internal.csv'
    external_csv_name = 'external.csv'

    # Apply timestamp suffix if requested (before extension)
    if args.timestamp:
        html_name = _append_timestamp(html_name, ts)
        data_js_name = _append_timestamp(data_js_name, ts)
        app_js_name = _append_timestamp(app_js_name, ts)
        json_name = _append_timestamp(json_name, ts)
        internal_csv_name = _append_timestamp(internal_csv_name, ts)
        external_csv_name = _append_timestamp(external_csv_name, ts)

    # Generate SPA files (HTML + data JS + app JS) into reports_dir
    out_html_path = functions.write_report_html_spa_files(
        internal, external,
        out_dir=out_dir,
        reports_dir=reports_dir,
        out_html_name=html_name,
        out_data_js_name=data_js_name,
        out_app_js_name=app_js_name,
        title=f'Crawl SPA for {args.url}'
    )

    print(f'Wrote HTML report to {os.path.abspath(out_html_path)}')

    # CSV/JSON exports go into out_dir
    if args.csv:
        int_csv, ext_csv = functions.write_report_csv(
            internal, external,
            out_dir=out_dir,
            out_internal=internal_csv_name,
            out_external=external_csv_name
        )
        print(f'Wrote CSVs: {os.path.abspath(int_csv)}, {os.path.abspath(ext_csv)}')

    if args.json:
        json_path = functions.write_report_json(
            internal, external,
            out_dir=out_dir,
            out_path=json_name
        )
        print(f'Wrote JSON: {os.path.abspath(json_path)}')

    # Optionally create a zip archive of the out_dir
    if args.zip:
        base_name = os.path.abspath(os.path.join(out_dir, os.path.basename(out_dir)))
        archive_path = shutil.make_archive(base_name, 'zip', root_dir=out_dir)
        print(f'Created zip archive: {archive_path}')

    # open the report HTML in the browser (absolute path)
    webbrowser.open('file://' + os.path.abspath(out_html_path))

if __name__ == "__main__":
    main()
