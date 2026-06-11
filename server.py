#!/usr/bin/env python3
"""
Unterer Letten Hydro-Server – Cloud Version für Render.com
"""
import json, os
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.request import urlopen, Request
from html.parser import HTMLParser

URL_TEMP = "https://hydroproweb.zh.ch/Listen/AktuelleWerte/AktWassertemp.html"
URL_FLOW = "https://hydroproweb.zh.ch/Listen/AktuelleWerte/aktuelle_werte.html"

class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_cell = False
        self.cells = []
        self.cur_row = []
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == 'tr': self.cur_row = []
        elif tag in ('td','th'): self.in_cell = True; self.cells = []

    def handle_endtag(self, tag):
        if tag in ('td','th'):
            self.in_cell = False
            self.cur_row.append(' '.join(self.cells).strip())
        elif tag == 'tr':
            if self.cur_row: self.rows.append(self.cur_row)

    def handle_data(self, data):
        if self.in_cell:
            d = data.strip()
            if d: self.cells.append(d)

def fetch_html(url):
    req = Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urlopen(req, timeout=10) as r:
        return r.read().decode('utf-8', errors='replace')

def safe_float(v):
    try: return float(v)
    except: return None

def parse_temp(html):
    p = TableParser(); p.feed(html)
    out = []
    for row in p.rows:
        if len(row) < 4: continue
        name = row[0]
        if not name or name in ('Gewässer/See', ''): continue
        cur = safe_float(row[3])
        if cur is None: continue
        out.append({
            "name": name,
            "time": row[2] if len(row) > 2 else "",
            "current": cur,
            "mean24": safe_float(row[6]) if len(row) > 6 else None,
            "max24":  safe_float(row[7]) if len(row) > 7 else None,
            "min24":  safe_float(row[8]) if len(row) > 8 else None,
        })
    return out

def parse_flow(html):
    p = TableParser(); p.feed(html)
    out = []
    for row in p.rows:
        if len(row) < 4: continue
        name = row[0]
        if not name or name in ('Gewässer/See', ''): continue
        cur = safe_float(row[3])
        if cur is None: continue
        out.append({
            "name": name,
            "unit": row[1] if len(row) > 1 else "",
            "time": row[2] if len(row) > 2 else "",
            "current": cur,
            "mean24": safe_float(row[6]) if len(row) > 6 else None,
            "max24":  safe_float(row[7]) if len(row) > 7 else None,
            "min24":  safe_float(row[8]) if len(row) > 8 else None,
        })
    return out

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # CORS für alle Origins erlauben
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET')
        self.end_headers()
        try:
            stations = parse_temp(fetch_html(URL_TEMP))
            flow     = parse_flow(fetch_html(URL_FLOW))
            self.wfile.write(json.dumps({
                "ok": True,
                "stations": stations,
                "flow": flow
            }).encode())
        except Exception as e:
            self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode())

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()

    def log_message(self, *a): pass

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8765))
    print(f"Server läuft auf Port {port}")
    HTTPServer(('0.0.0.0', port), Handler).serve_forever()
