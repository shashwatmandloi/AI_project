"""Web UI for bot.py. Run: python server.py, then open http://localhost:8000"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import bot

def jobs(p):
    out = []
    for jd, text in bot.JDS.items():
        role, firm = text.splitlines()[0].split(": ", 1)[1].split(" at ")
        verdict = bot.eligibility(jd, float(p["cgpa"]), p["branch"], int(p["backlogs"]))
        gap = bot.skill_gap(jd, p["skills"].split(","))
        out.append({"id": jd, "role": role, "firm": firm, "text": text,
                    "ok": verdict.startswith("Meets"), "verdict": verdict,
                    "skills": bot.field(text, "Required skills").split(", "),
                    "missing": gap.splitlines()[0].removeprefix("Missing: ").split(", ")})
    return out

def ask(p):
    q, jd = p["q"].strip(), p["jd"]
    if p.get("define"):
        return bot.define(q)
    me = next(j for j in jobs(p["profile"]) if j["id"] == jd)
    extra = f"Student check: {me['verdict']}\nMissing skills: {', '.join(me['missing'])}"
    return bot.answer(q, jd, p.get("history", [])[-6:], extra)

class Handler(BaseHTTPRequestHandler):
    def send(self, body, kind="application/json", code=200):
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.send(Path("ui.html").read_bytes(), "text/html")

    def do_POST(self):
        try:
            p = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            data = {"/api/jobs": jobs, "/api/ask": ask}[self.path](p)
            self.send(json.dumps(data).encode())
        except Exception as e:
            self.send(json.dumps({"error": str(e)}).encode(), code=400)

if __name__ == "__main__":
    print("Open http://localhost:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
