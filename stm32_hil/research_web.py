"""Loopback-only aggregate research viewer; no HIL control or LAN exposure."""
import argparse
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import secrets
from html import escape
from urllib.parse import urlsplit,parse_qs
from .research import list_runs
from .research_report import html_report

def serve(database,port=8765):
    token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_GET(self):
            q=urlsplit(self.path)
            if self.headers.get("Host")!=f"127.0.0.1:{self.server.server_port}" or not secrets.compare_digest(parse_qs(q.query).get("key",[""])[0],token):
                self.send_error(403);return
            if q.path not in ("/","/report"):self.send_error(404);return
            runs=list_runs(database)
            if q.path=="/report":
                try:
                    i=int(parse_qs(q.query)["i"][0])
                    if i<0:raise ValueError()
                    body=html_report(runs[i])
                except (ValueError,KeyError,IndexError):self.send_error(404);return
            else:
                body='<meta charset="utf-8"><h1>NucleoLab · Recherche locale</h1><ul>'+''.join(f'<li><a href="/report?key={token}&amp;i={i}">{escape(r["study"]+" · "+r["source_kind"]+" · "+r["analysis_utc"])}</a></li>' for i,r in enumerate(runs))+'</ul>'
            data=body.encode("utf-8")
            self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Cache-Control","no-store");self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'")
            self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
    with ThreadingHTTPServer(("127.0.0.1",port),Handler) as server:
        print(f"http://127.0.0.1:{server.server_port}/?key={token}",flush=True)
        server.serve_forever()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--database",default=str(Path.home()/".stm32_hil"/"sessions.sqlite3"));p.add_argument("--port",type=int,default=8765)
    a=p.parse_args();serve(a.database,a.port)
if __name__=="__main__":main()
