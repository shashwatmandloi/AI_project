"""Placement prep bot. Every answer comes with its source snippet."""
import asyncio, json, os, re, urllib.request
from pathlib import Path
from pypdf import PdfReader

MCP_URL = "https://learn.microsoft.com/api/mcp"
REFUSE = "I can't answer that: it isn't stated in the job descriptions or FAQ. Please ask the placement cell."

def field(text, name):
    return re.search(rf"^{name}: (.+)$", text, re.M).group(1)

JDS = {p.stem: p.read_text() for p in sorted(Path("data/jds").glob("*.md"))}
FAQ = " ".join(" ".join(p.extract_text().split()) for p in PdfReader("data/faq.pdf").pages)
CHUNKS = [("faq.pdf", s) for s in re.split(r"(?<=\.)\s+", FAQ)] + \
         [(f"{k}.md", line) for k, t in JDS.items() for line in t.splitlines()]

STOP = set("a an the is are am i my to of for in on and or what how do does can be with me it".split())
def words(t): return set(re.findall(r"[a-z0-9+#]+", t.lower())) - STOP

def search(q, pool=None, k=3):
    scored = [(len(words(q) & words(t)), s, t) for s, t in (pool or CHUNKS)]
    return [(s, t) for n, s, t in sorted(scored, key=lambda x: -x[0])[:k] if n]

def cite(snips): return "\n".join(f'  [{s}] "{t}"' for s, t in snips)

def guard(q):
    """Refuse salary / date questions unless the documents hold that fact."""
    if re.search(r"\b(sql|query|queries|table|code|program)\b", q, re.I): return None
    checks = [(r"\b(salary|salaries|ctc|lpa|stipend)\b|how much.*\bpay\b|\bpackage\b.*\b(offer\w*|company|role|job|jd\d\d)\b|\boffer\w*\b.*\bpackage\b",
               r"₹|\bLPA\b|\bCTC\b|salary|stipend"),
              (r"\bwhen\b.*\b(interview|drive)\b|\b(interview|drive|test) (date|schedule|timing)s?\b|\bdate of\b.*\b(interview|drive|test)\b",
               r"interview.*\b(\d{1,2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)|\d{4}-\d\d-\d\d)")]
    for asked, evidence in checks:
        if re.search(asked, q, re.I) and not any(re.search(evidence, t, re.I) for _, t in CHUNKS):
            return REFUSE

def eligibility(jd, cgpa, branch, backlogs):
    t = JDS[jd]
    need, br, mb = float(field(t,"Minimum CGPA")), field(t,"Eligible branches"), int(field(t,"Maximum active backlogs"))
    fails = [m for ok, m in [(cgpa >= need, f"CGPA {cgpa} is below {need}"),
             (branch.upper() in br.split(", "), f"branch {branch} is not listed"),
             (backlogs <= mb, f"{backlogs} backlogs exceeds {mb}")] if not ok]
    head = "Not eligible: " + "; ".join(fails) if fails else "Meets the CGPA, branch and backlog criteria."
    src = [(f"{jd}.md", l) for l in t.splitlines() if l.startswith(("Minimum","Eligible","Maximum"))]
    return f"{head}\n{cite(src + search('graduating batch register', k=1))}\nAlso confirm your batch against the FAQ."

def skill_gap(jd, have):
    need = field(JDS[jd], "Required skills")
    mine = {s.strip().lower() for s in have}
    gap = [s for s in need.split(", ") if s.lower() not in mine]
    return f"Missing: {', '.join(gap) or 'none'}\n{cite([(jd+'.md', 'Required skills: '+need)])}"

async def _define(term):
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client
    async with streamablehttp_client(MCP_URL) as (r, w, _):
        async with ClientSession(r, w) as s:
            await s.initialize()
            res = await s.call_tool("microsoft_docs_search", {"query": f"What is {term}?"})
            return "".join(c.text for c in res.content if c.type == "text")

def define(term):
    """Live definition over MCP, kept separate from placement-document facts."""
    import json
    try:
        data = json.loads(asyncio.run(asyncio.wait_for(_define(term), 20)))
        hit = (data.get("results", data) if isinstance(data, dict) else data)[0]
        text = " ".join(hit["content"].split())[:300]
        return f'External definition (not placement policy):\n  [{hit.get("contentUrl", MCP_URL)}] "{text}..."'
    except Exception as e:
        return f"No external definition available for {term} ({type(e).__name__})."

def load_env():
    if Path(".env").exists():
        for line in Path(".env").read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

load_env()

def llm(messages):
    key = os.getenv("GROQ_API_KEY") or os.getenv("GROK_API_KEY")
    body = {"model": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), "messages": messages,
            "max_completion_tokens": 3000}
    req = urllib.request.Request("https://api.groq.com/openai/v1/chat/completions", json.dumps(body).encode(),
        {"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "placement-bot"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["choices"][0]["message"]["content"]

SYSTEM = f"""You are a placement and interview prep coach. Answer any general preparation question fully
(SQL, Java, OOP, DSA, projects, HR questions), with examples and fenced code where useful.
Facts about these companies, jobs, eligibility or process must come only from CONTEXT. If such a fact
(for example salary or interview date) is not in CONTEXT, reply exactly: {REFUSE}
Start your reply with [docs] if it states facts from CONTEXT, otherwise [general]."""

def answer(q, jd=None, history=(), extra=""):
    if refused := guard(q): return refused
    named = re.search(r"JD\d\d", q, re.I)
    jd = named[0].upper() if named else jd
    context = f"{JDS.get(jd, '')}\nFAQ: {FAQ}\n{extra}"
    snips = search(q, [c for c in CHUNKS if c[0] in ("faq.pdf", f"{jd}.md")] if jd else None)
    if not (os.getenv("GROQ_API_KEY") or os.getenv("GROK_API_KEY")):
        return "Add GROQ_API_KEY to .env for general answers." + (f"\nMatching passages:\n{cite(snips)}" if snips else "")
    try:
        text = llm([{"role": "system", "content": f"{SYSTEM}\nCONTEXT:\n{context}"},
                    *history, {"role": "user", "content": q}]).strip()
    except Exception as e:
        return f"The language model request failed ({getattr(e, 'code', type(e).__name__)}). Check your key, model and internet."
    if REFUSE in text: return REFUSE
    grounded = text.startswith("[docs]")
    text = re.sub(r"^\[(docs|general)\]\s*", "", text)
    if grounded and snips: return f"{text}\n\nSources:\n{cite(snips)}"
    return text if grounded else f"{text}\n\nGeneral knowledge, not from the placement documents."

if __name__ == "__main__":
    print("Commands: eligible JD01 7.2 CSE 0 | gap JD01 java,sql | define Terraform | any question | quit")
    while (q := input("\n> ").strip()) != "quit":
        p = q.split(maxsplit=2)
        try:
            if p and p[0] == "eligible":
                _, jd, c, b, n = q.split(); print(eligibility(jd.upper(), float(c), b, int(n)))
            elif p and p[0] == "gap": print(skill_gap(p[1].upper(), p[2].split(",")))
            elif p and p[0] == "define": print(define(q[7:]))
            elif q: print(answer(q))
        except (KeyError, ValueError, IndexError):
            print("Check the command format and JD number.")
