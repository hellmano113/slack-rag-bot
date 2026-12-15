"""零成本 Web 入口：标准库 HTTP 服务 + 单页聊天界面，复用知识库检索。
运行: python3 web/server.py [端口]  默认 8765
"""
import json, os, re, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from core import answer

PAGE = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>IT Help 知识库问答</title>
<style>body{font-family:system-ui,sans-serif;max-width:640px;margin:0 auto;padding:16px;background:#f6f7f9}
#log{display:flex;flex-direction:column;gap:8px;min-height:60vh}
.msg{padding:10px 14px;border-radius:14px;max-width:85%;line-height:1.5;white-space:pre-wrap}
.me{align-self:flex-end;background:#2563eb;color:#fff}.bot{align-self:flex-start;background:#fff;border:1px solid #e5e7eb}
form{display:flex;gap:8px;margin-top:12px}input{flex:1;padding:12px;border:1px solid #d1d5db;border-radius:10px;font-size:16px}
button{padding:12px 20px;border:0;border-radius:10px;background:#2563eb;color:#fff;font-size:16px}</style></head>
<body><h2>IT Help 知识库问答</h2><div id="log"></div>
<form id="f"><input id="q" placeholder="例如：我应该如何归还电脑" autocomplete="off"><button>发送</button></form>
<script>
const log=document.getElementById('log');
function add(t,c){const d=document.createElement('div');d.className='msg '+c;d.textContent=t;log.appendChild(d);d.scrollIntoView()}
add('你好，我是 IT Help Bot。有什么问题可以直接问我。','bot');
document.getElementById('f').onsubmit=async e=>{e.preventDefault();const q=document.getElementById('q');const v=q.value.trim();if(!v)return;
add(v,'me');q.value='';
const r=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:v})});
const j=await r.json();add(j.answer,'bot')};
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = PAGE.encode()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        else:
            self.send_response(404); self.end_headers()
    def do_POST(self):
        if self.path != "/api/ask":
            self.send_response(404); self.end_headers(); return
        n = int(self.headers.get("Content-Length", 0))
        try:
            q = json.loads(self.rfile.read(n) or b"{}").get("question", "")
        except Exception:
            q = ""
        body = json.dumps({"answer": answer(q)}, ensure_ascii=False).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"Web 入口已启动: http://127.0.0.1:{port}")
    HTTPServer(("127.0.0.1", port), H).serve_forever()
