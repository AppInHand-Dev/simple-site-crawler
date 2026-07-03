#!/usr/bin/env python3
"""
# v1.0.0 03/07/2026
# Author: AppInHand-Dev
"""

# functions.py
"""
Utility functions for simple_site_crawler project.
"""

import requests, time, json, csv, html, os
from collections import deque
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin, urlunparse
import urllib.robotparser

def is_same_domain(base, url):
    return urlparse(base).netloc == urlparse(url).netloc

def normalize(url):
    p = url.split('#')[0].strip()
    return p.rstrip('/')

def _check_url(session, url, timeout=6):
    try:
        resp = session.head(url, allow_redirects=True, timeout=timeout)
        code = resp.status_code
        if code in (405, 501):
            resp = session.get(url, allow_redirects=True, timeout=timeout)
            code = resp.status_code
        return code, 200 <= code < 400
    except Exception:
        return None, False

def _load_robots(start_url, session, user_agent='SimpleCrawler'):
    parsed = urlparse(start_url)
    robots_url = urlunparse((parsed.scheme, parsed.netloc, '/robots.txt', '', '', ''))
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.set_url(robots_url)
        rp.read()
    except Exception:
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(['User-agent: *', 'Disallow:'])
    return rp

def crawl(start_url, max_pages=1000, delay=0.2, check_external=True, respect_robots=True, user_agent='SimpleCrawler/1.0'):
    start_url = normalize(start_url)
    q = deque([start_url])
    visited = set()
    internal = {}
    external = {}

    session = requests.Session()
    session.headers.update({'User-Agent': user_agent})

    rp = None
    if respect_robots:
        try:
            rp = _load_robots(start_url, session, user_agent=user_agent)
        except Exception:
            rp = None

    while q and len(visited) < max_pages:
        url = q.popleft()
        if url in visited:
            continue

        if respect_robots and rp is not None:
            try:
                allowed = rp.can_fetch(user_agent, url)
            except Exception:
                allowed = True
            if not allowed:
                internal[url] = {
                    'title': '',
                    'status_code': None,
                    'reachable': False,
                    'out_links_count': 0,
                    'note': 'blocked_by_robots'
                }
                visited.add(url)
                time.sleep(delay)
                continue

        try:
            status_code, reachable = _check_url(session, url)
            if not reachable:
                internal[url] = {
                    'title': '',
                    'status_code': status_code,
                    'reachable': False,
                    'out_links_count': 0
                }
                visited.add(url)
                time.sleep(delay)
                continue

            resp = session.get(url, timeout=10)
            content_type = resp.headers.get('Content-Type','')
            if resp.status_code != 200 or 'html' not in content_type:
                internal[url] = {
                    'title': '',
                    'status_code': resp.status_code,
                    'reachable': False,
                    'out_links_count': 0
                }
                visited.add(url)
                time.sleep(delay)
                continue

            soup = BeautifulSoup(resp.text, 'html.parser')
            title_tag = soup.title.string.strip() if soup.title and soup.title.string else ''
            out_links = set()
            out_count = 0

            for a in soup.find_all('a', href=True):
                href = a['href'].strip()
                joined = urljoin(url, href)
                joined = normalize(joined)
                if not joined.startswith(('http://','https://')):
                    continue
                out_count += 1
                out_links.add(joined)
                if is_same_domain(start_url, joined):
                    if joined not in visited and joined not in q:
                        q.append(joined)
                else:
                    if joined not in external:
                        if check_external:
                            sc, ok = _check_url(session, joined)
                            external[joined] = {'status_code': sc, 'reachable': ok}
                        else:
                            external[joined] = {'status_code': None, 'reachable': None}

            internal[url] = {
                'title': title_tag,
                'status_code': resp.status_code,
                'reachable': True,
                'out_links_count': out_count
            }
            visited.add(url)
        except Exception:
            internal[url] = {
                'title': '',
                'status_code': None,
                'reachable': False,
                'out_links_count': 0
            }
            visited.add(url)
        time.sleep(delay)
    return internal, external

# ---------------------------------------------------------------------
# Report writers (accept output directories)
# ---------------------------------------------------------------------

def write_report_html_spa_files(internal_dict, external_dict,
                                out_dir='output',
                                reports_dir=None,
                                out_html_name='report_spa.html',
                                out_data_js_name='report_data.js',
                                out_app_js_name='report_app.js',
                                title='Site Crawl Report (SPA)'):
    """
    Generate three files:
      - HTML (out_html_name) saved into reports_dir
      - data JS (out_data_js_name) saved into reports_dir
      - app JS (out_app_js_name) saved into reports_dir

    If reports_dir is None, it defaults to os.path.join(out_dir, 'reports').
    Returns the absolute path to the generated HTML file.
    """
    if reports_dir is None:
        reports_dir = os.path.join(out_dir, 'reports')

    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(reports_dir, exist_ok=True)

    def esc(s): return html.escape(str(s or ''))
    data = {
        'internal': internal_dict,
        'external': external_dict
    }
    json_blob = json.dumps(data, ensure_ascii=False)

    # 1) write data JS (in reports_dir)
    data_js_path = os.path.join(reports_dir, out_data_js_name)
    with open(data_js_path, 'w', encoding='utf-8') as f:
        f.write(f'const DATA = {json_blob};\n')

    # 2) write app JS (in reports_dir)
    app_js_path = os.path.join(reports_dir, out_app_js_name)
    app_js = r"""
/* report_app.js - client-side SPA logic (includes status sorting) */
const PAGE_SIZE = 25;
let page = 1;

function toRows(list){
  const rows = [];
  for(const [url, info] of Object.entries(list)){
    rows.push(Object.assign({url}, info));
  }
  return rows;
}

function getActiveList(){
  const scope = document.getElementById('scope').value;
  return scope === 'internal' ? toRows(DATA.internal) : toRows(DATA.external);
}

function render(){
  const q = document.getElementById('q').value.toLowerCase().trim();
  const filter = document.getElementById('filter').value;
  const sort = document.getElementById('sort').value;
  let rows = getActiveList();

  rows = rows.filter(r => {
    if(q){
      const inUrl = (r.url||'').toLowerCase().includes(q);
      const inTitle = (r.title||'').toLowerCase().includes(q);
      if(!(inUrl || inTitle)) return false;
    }
    if(filter === 'reachable') return r.reachable === true;
    if(filter === 'unreachable') return r.reachable === false;
    return true;
  });

  rows.sort((a,b) => {
    if(sort === 'url') return a.url.localeCompare(b.url);
    if(sort === 'title') return (a.title||'').localeCompare(b.title||'');
    if(sort === 'links') return (b.out_links_count||0) - (a.out_links_count||0);
    if(sort === 'status'){
      // sort by status_code (null last), then reachable (reachable first)
      const sa = (a.status_code === null || a.status_code === undefined) ? -1 : a.status_code;
      const sb = (b.status_code === null || b.status_code === undefined) ? -1 : b.status_code;
      if(sa !== sb) return sb - sa; // higher status codes first (e.g., 200 before 404)
      // tie-breaker: reachable true first
      if((a.reachable === true) !== (b.reachable === true)) return (a.reachable === true) ? -1 : 1;
      return a.url.localeCompare(b.url);
    }
    return 0;
  });

  const total = rows.length;
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  if(page > pages) page = pages;
  const start = (page-1)*PAGE_SIZE;
  const pageRows = rows.slice(start, start+PAGE_SIZE);

  const tbody = document.querySelector('#results tbody');
  tbody.innerHTML = '';
  for(const r of pageRows){
    const tr = document.createElement('tr');
    tr.className = r.reachable ? 'reachable' : 'unreachable';
    const titleOrMeta = r.title ? r.title : (r.note ? r.note : '');
    tr.innerHTML = `
      <td class="mono"><a href="${r.url}" target="_blank" rel="noopener noreferrer">${r.url}</a></td>
      <td>${escapeHtml(titleOrMeta)}</td>
      <td class="small">${r.status_code === null ? '—' : r.status_code} ${r.reachable ? '✅' : '❌'}</td>
      <td class="small">${r.out_links_count || 0}</td>
      <td>
        <button onclick="openTab('${r.url}')">Apri</button>
        <button onclick="copy('${r.url}', this)">Copia</button>
      </td>
    `;
    tbody.appendChild(tr);
  }

  document.getElementById('summary').innerText = `Risultati: ${total} — pagina ${page}/${pages}`;
  document.getElementById('pageInfo').innerText = `${page}/${pages}`;
}

function escapeHtml(s){ return String(s||'').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function openTab(url){ window.open(url, '_blank', 'noopener'); }
function copy(text, btn){
  navigator.clipboard.writeText(text).then(()=> {
    const old = btn.innerText;
    btn.innerText = '✅';
    setTimeout(()=> btn.innerText = old, 900);
  }).catch(()=> alert('Copia non riuscita'));
}

document.addEventListener('DOMContentLoaded', ()=> {
  document.getElementById('q').addEventListener('input', ()=> { page = 1; render(); });
  document.getElementById('filter').addEventListener('change', ()=> { page = 1; render(); });
  document.getElementById('scope').addEventListener('change', ()=> { page = 1; render(); });
  document.getElementById('sort').addEventListener('change', ()=> { render(); });
  document.getElementById('reset').addEventListener('click', ()=> {
    document.getElementById('q').value = '';
    document.getElementById('filter').value = 'all';
    document.getElementById('scope').value = 'internal';
    document.getElementById('sort').value = 'url';
    page = 1; render();
  });
  document.getElementById('prev').addEventListener('click', ()=> { if(page>1){ page--; render(); }});
  document.getElementById('next').addEventListener('click', ()=> { page++; render(); });

  document.getElementById('exportJson').addEventListener('click', ()=> {
    const blob = new Blob([JSON.stringify(DATA, null, 2)], {type:'application/json;charset=utf-8'});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a'); a.href = url; a.download = 'report.json'; a.click(); URL.revokeObjectURL(url);
  });

  document.getElementById('exportCsv').addEventListener('click', ()=> {
    let csv = 'type,url,title,status_code,reachable,out_links_count\n';
    for(const [u,info] of Object.entries(DATA.internal)){
      csv += `internal,"${u.replace(/"/g,'""')}","${(info.title||'').replace(/"/g,'""')}",${info.status_code||''},${info.reachable},${info.out_links_count||0}\n`;
    }
    for(const [u,info] of Object.entries(DATA.external)){
      csv += `external,"${u.replace(/"/g,'""')}",,"${info.status_code||''}",${info.reachable},\n`;
    }
    const blob = new Blob([csv], {type:'text/csv;charset=utf-8'});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a'); a.href = url; a.download = 'report_combined.csv'; a.click(); URL.revokeObjectURL(url);
  });

  render();
});
"""
    with open(app_js_path, 'w', encoding='utf-8') as f:
        f.write(app_js)

    # 3) write HTML that references the two JS files (both in same reports_dir)
    html_template = """<!doctype html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>__TITLE__</title>
  <style>
    body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Helvetica,Arial;padding:18px}
    header{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
    input[type="search"]{padding:8px;border-radius:8px;border:1px solid #ccc;width:320px}
    select, button{padding:8px;border-radius:8px;border:1px solid #ccc;background:#fff}
    table{width:100%;border-collapse:collapse;margin-top:12px}
    th,td{padding:8px;border-bottom:1px solid #eee;text-align:left}
    th{cursor:pointer;background:#fafafa}
    tr.reachable{background:linear-gradient(90deg,#f7fff7,#ffffff);}
    tr.unreachable{background:linear-gradient(90deg,#fff7f7,#ffffff);}
    .mono{font-family:monospace;color:#0645ad;max-width:420px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
    .small{font-size:0.9em;color:#666}
    .controls{display:flex;gap:8px;align-items:center}
    .pager{margin-top:10px;display:flex;gap:8px;align-items:center}
  </style>
</head>
<body>
  <header>
    <h1>__TITLE__</h1>
    <div class="controls">
      <input id="q" type="search" placeholder="Cerca per URL o title">
      <select id="filter">
        <option value="all">Tutti</option>
        <option value="reachable">Raggiungibili</option>
        <option value="unreachable">Non raggiungibili</option>
      </select>
      <select id="scope">
        <option value="internal">Internal</option>
        <option value="external">External</option>
      </select>
      <select id="sort">
        <option value="url">Ordina per URL</option>
        <option value="title">Ordina per Title</option>
        <option value="links">Ordina per #links (internal)</option>
        <option value="status">Ordina per Status</option>
      </select>
      <button id="reset">Reset</button>
    </div>
  </header>

  <div id="summary" class="small" style="margin-top:8px"></div>

  <table id="results" aria-live="polite">
    <thead>
      <tr>
        <th>URL</th>
        <th>Title / Meta</th>
        <th>Status</th>
        <th>Links</th>
        <th>Azioni</th>
      </tr>
    </thead>
    <tbody></tbody>
  </table>

  <div class="pager">
    <button id="prev">◀ Prev</button>
    <span id="pageInfo"></span>
    <button id="next">Next ▶</button>
    <div style="margin-left:auto">
      <button id="exportJson">Esporta JSON</button>
      <button id="exportCsv">Esporta CSV</button>
    </div>
  </div>

  <script src="./__DATA_JS__"></script>
  <script src="./__APP_JS__"></script>
</body>
</html>
"""
    html_content = html_template.replace('__TITLE__', esc(title)).replace('__DATA_JS__', out_data_js_name).replace('__APP_JS__', out_app_js_name)
    out_html_path = os.path.join(reports_dir, out_html_name)
    with open(out_html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)

    return out_html_path

def write_report_json(internal_dict, external_dict, out_dir='output', out_path='report.json'):
    """
    Write report.json into out_dir (default 'output').
    Returns the path to the JSON file.
    """
    os.makedirs(out_dir, exist_ok=True)
    data = {
        'internal': internal_dict,
        'external': external_dict
    }
    full_path = os.path.join(out_dir, out_path)
    with open(full_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return full_path

def write_report_csv(internal_dict, external_dict, out_dir='output', out_internal='internal.csv', out_external='external.csv'):
    """
    Write internal.csv and external.csv into out_dir.
    Returns tuple of (internal_csv_path, external_csv_path).
    Results are sorted by status_code (descending) then URL to make 'status' ordering available in exports.
    """
    os.makedirs(out_dir, exist_ok=True)
    int_path = os.path.join(out_dir, out_internal)
    ext_path = os.path.join(out_dir, out_external)

    # Sort internal by status_code (None last), then URL
    def sort_key_internal(item):
        url, info = item
        sc = info.get('status_code')
        sc_val = sc if sc is not None else -1
        return (-sc_val, url)

    for_write_internal = sorted(internal_dict.items(), key=sort_key_internal)

    with open(int_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['url','title','status_code','reachable','out_links_count'])
        for url, info in for_write_internal:
            writer.writerow([url, info.get('title',''), info.get('status_code'), info.get('reachable'), info.get('out_links_count',0)])

    # Sort external by status_code (None last), then URL
    def sort_key_external(item):
        url, info = item
        sc = info.get('status_code')
        sc_val = sc if sc is not None else -1
        return (-sc_val, url)

    for_write_external = sorted(external_dict.items(), key=sort_key_external)

    with open(ext_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['url','status_code','reachable'])
        for url, info in for_write_external:
            writer.writerow([url, info.get('status_code'), info.get('reachable')])

    return int_path, ext_path
