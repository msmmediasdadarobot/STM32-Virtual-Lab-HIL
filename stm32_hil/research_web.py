"""Loopback-only aggregate research viewer; no HIL control or LAN exposure."""
import argparse
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from http.cookies import SimpleCookie,CookieError
from pathlib import Path
import secrets
from html import escape
from urllib.parse import urlsplit,parse_qs
from .research import list_entries
from .research_report import html_report

def create_server(database,port=8765):
    """Return local server and a bootstrap capability. Database remains read-only."""
    token=secrets.token_urlsafe(32)
    cookie_name="nucleolab_research"
    def matches(candidate):
        return isinstance(candidate,str) and candidate.isascii() and secrets.compare_digest(candidate,token)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def end_headers(self):
            self.send_header("Cache-Control","no-store")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'")
            super().end_headers()
        def do_GET(self):
            if self.headers.get("Host")!=f"127.0.0.1:{self.server.server_port}":
                self.send_error(403);return
            try:q=urlsplit(self.path);params=parse_qs(q.query,max_num_fields=8)
            except ValueError:self.send_error(400);return
            if q.path=="/" and "key" in params:
                if len(params["key"])!=1 or not matches(params["key"][0]):self.send_error(403);return
                self.send_response(303);self.send_header("Location","/")
                self.send_header("Set-Cookie",f"{cookie_name}={token}; Path=/; HttpOnly; SameSite=Strict")
                self.end_headers();return
            try:
                c=SimpleCookie();c.load(self.headers.get("Cookie",""));m=c.get(cookie_name)
            except CookieError:m=None
            if m is None or not matches(m.value):self.send_error(403);return
            if q.path not in ("/","/report"):self.send_error(404);return
            try:entries=list_entries(database)
            except Exception:self.send_error(503,"Registre indisponible ou invalide");return
            if q.path=="/report":
                try:
                    id_=int(params["id"][0])
                    body=html_report(dict(entries)[id_])
                except (ValueError,KeyError,IndexError):self.send_error(404);return
            else:
                body='<!doctype html><html lang="fr"><meta charset="utf-8"><title>NucleoLab · Recherche locale</title><h1>NucleoLab · Recherche locale</h1><ul>'+''.join(f'<li><a href="/report?id={id_}">{escape(r["study"]+" · "+r["source_kind"]+" · "+r["analysis_utc"])}</a></li>' for id_,r in entries)+'</ul></html>'
            data=body.encode("utf-8")
            self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
        def do_POST(self):
            self.send_error(405)
    return ThreadingHTTPServer(("127.0.0.1",port),Handler),token

def serve(database,port=8765):
    server,token=create_server(database,port)
    with server:
        print(f"http://127.0.0.1:{server.server_port}/?key={token}",flush=True)
        server.serve_forever()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--database",default=str(Path.home()/".stm32_hil"/"sessions.sqlite3"));p.add_argument("--port",type=int,default=8765)
    a=p.parse_args();serve(a.database,a.port)
if __name__=="__main__":main()
