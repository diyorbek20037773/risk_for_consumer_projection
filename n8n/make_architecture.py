"""Generate n8n/workflows/04_architecture.json: the platform diagram (ingestion → graph/risk → investigation) as a runnable n8n canvas."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CD = "cd /d D:\\myprojects\\hackathon_consumer_protection && set PYTHONIOENCODING=utf-8 && .venv\\Scripts\\python.exe "
PARSE = "const line = ($json.stdout || '').trim().split('\\n').pop();\n"

nodes, conns = [], {}


def node(name, typ, ver, x, y, params=None, **extra):
    n = {"id": f"n{len(nodes)}", "name": name, "type": typ, "typeVersion": ver, "position": [x, y], "parameters": params or {}}
    n.update(extra)
    nodes.append(n)
    return name


def link(a, b, out_i=0, in_i=0):
    conns.setdefault(a, {"main": []})
    while len(conns[a]["main"]) <= out_i:
        conns[a]["main"].append([])
    conns[a]["main"][out_i].append({"node": b, "type": "main", "index": in_i})


def cmd(name, x, y, command, once=False):
    extra = {"executeOnce": True} if once else {}
    return node(name, "n8n-nodes-base.executeCommand", 1, x, y, {"command": CD + command}, **extra)


def code(name, x, y, js):
    return node(name, "n8n-nodes-base.code", 2, x, y, {"jsCode": js})


def sticky(name, x, y, w, h, color, content):
    node(name, "n8n-nodes-base.stickyNote", 1, x, y, {"width": w, "height": h, "color": color, "content": content})


# ---- frames -----------------------------------------------------------------
sticky("Sarlavha", 700, -420, 1700, 150, 7,
       "# Risk — AI Tender Monitoring Platform (n8n + AI)\n"
       "Til biriktiriş va affillanganlik signallari · natija faqat **\"tekşiruvga tavsiya etiladi\"**, qarorni inson qiladi")
sticky("1 · Ingestion & Enrichment", -80, -240, 1360, 1080, 5,
       "## 1 · Ingestion & Enrichment\nMa'lumotlarni yiğiş va boyitiş (keşdagi oçiq ma'lumot, saytlarga yuklama yöq)")
sticky("2 · Graph Analysis Engine", 1320, -240, 1440, 1080, 4,
       "## 2 · Graph Analysis Engine\nBoğliqlik tahlili va risk baholaş")
sticky("Tahlil indikatorlari", 1560, -110, 760, 230, 7,
       "### Tahlil indikatorlari\n✅ Umumiy ta'sisçilik · ✅ Umumiy rahbar · ✅ Umumiy manzil / telefon\n"
       "✅ Narx naqşlari · ✅ Ğoliblik rotatsiyasi (rad etiş zanjiri) · ✅ Yangi juftlik\n"
       "⏳ Tarixiy özgarişlar (Adliya tarixi) · ⏳ Işlab çiqariş quvvati — integratsiyadan keyin")
sticky("3 · Investigation Agent", 2800, -240, 1100, 1080, 6,
       "## 3 · Investigation Agent\nTahlilçi yordamçisi · hozir: shablon + VM-653 (lokal, LLM yöq)\n"
       "Qwen / Gemma (lokal) — keyingi bosqich")

# ---- 1. ingestion -----------------------------------------------------------
manual = node("Ishga tushirish (demo)", "n8n-nodes-base.manualTrigger", 1, -20, 260)
sched = node("Schedule Trigger", "n8n-nodes-base.scheduleTrigger", 1.2, -20, 460,
             {"rule": {"interval": [{"field": "hours", "hoursInterval": 6}]}})
srcs = [
    ("OrgInfo — kompaniyalar, rahbarlar", "orginfo", 0),
    ("eTender / dxarid — lotlar, ğoliblar", "etender", 200),
    ("Bayonnomalar (PDF) — takliflar", "protocols", 400),
    ("Gemini API — qöşimça kontekst", "gemini", 600),
]
merge = node("Merge", "n8n-nodes-base.merge", 3.2, 560, 300, {"mode": "append", "numberInputs": 4})
for i, (label, key, dy) in enumerate(srcs):
    n = cmd(label, 260, dy, f"n8n\\steps.py source {key}")
    link(manual, n)
    link(sched, n)
    link(n, merge, 0, i)
norm = code("Code (Normalize)", 800, 300,
            "// stdout of each source -> one clean JSON item\nreturn $input.all().map(i => {\n"
            "  const line = (i.json.stdout || '').trim().split('\\n').pop();\n"
            "  return { json: JSON.parse(line) };\n});")
link(merge, norm)
store = cmd("Markaziy baza (Parquet + DuckDB)", 1040, 300, "n8n\\steps.py store", once=True)
link(norm, store)

# ---- 2. graph + risk --------------------------------------------------------
graph = cmd("Python (NetworkX) — boğliqlik grafi", 1400, 300, "n8n\\steps.py graph", once=True)
link(store, graph)
risk = cmd("Risk baholaş — AI agent (replay)", 1640, 300, "-m agent.run --mode replay --n 6 --delay 0", once=True)
link(graph, risk)
res = cmd("Natijalar (lotlar)", 1880, 300, "n8n\\steps.py cases", once=True)
link(risk, res)
split = code("Lotlarga ajratiş", 2120, 300,
             PARSE + "const d = JSON.parse(line);\nreturn d.cases.map(c => ({ json: c }));")
link(res, split)
iff = node("Risk ≥ chegara?", "n8n-nodes-base.if", 2.2, 2360, 300, {
    "conditions": {
        "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
        "conditions": [{"id": "c1", "leftValue": "={{ $json.status }}", "rightValue": "agent_recommended",
                        "operator": {"type": "string", "operation": "equals"}}],
        "combinator": "and"},
    "options": {}})
link(split, iff)
case = code("Create Case", 2600, 180,
            "return $input.all().map(i => ({ json: {\n  case_id: 'CASE-' + i.json.trade_id,\n  trade_id: i.json.trade_id,\n"
            "  title: i.json.title,\n  customer: i.json.customer,\n  score: i.json.score,\n  status: 'tekşiruvga tavsiya etiladi',\n"
            "  evidence: i.json.evidence_uz,\n  checks: i.json.checks_uz,\n  vm653: i.json.vm653,\n  sources: i.json.source_urls\n} }));")
mon = node("Monitoring (doimiy nazorat)", "n8n-nodes-base.noOp", 1, 2600, 460)
link(iff, case, 0)
link(iff, mon, 1)

# ---- 3. investigation -------------------------------------------------------
agent = code("AI Agent (Investigation Copilot)", 2880, 180,
             "// Case dossier from verified evidence only (templates, no LLM). Never an accusation.\n"
             "return $input.all().map(i => { const c = i.json; return { json: {\n"
             "  case_id: c.case_id,\n  xulosa: `Lot ${c.trade_id}: risk balli ${c.score}/100 — tekşiruvga tavsiya etiladi.`,\n"
             "  dalillar: c.evidence || [],\n  tekshiruv_savollari: c.checks || [],\n  vm653: c.vm653 || [],\n"
             "  manbalar: c.sources || [],\n  eslatma: 'Bu ayblov emas. Xulosani inspektor chiqaradi.',\n"
             "  model: 'shablon + VM-653 (lokal, LLM yöq)'\n} }; });")
link(case, agent)
tofile = node("Case Dossier (JSON)", "n8n-nodes-base.convertToFile", 1.1, 3120, 180,
              {"operation": "toJson", "options": {"fileName": "case_dossiers.json"}})
link(agent, tofile)
save = node("Saqlaş: case_dossiers.json", "n8n-nodes-base.readWriteFile", 1, 3360, 180,
            {"operation": "write", "fileName": "D:/myprojects/hackathon_consumer_protection/data/agent/case_dossiers.json", "options": {}})
link(tofile, save)
insp = node("Inspektor uçun tayyor iş paketi", "n8n-nodes-base.noOp", 1, 3600, 180)
link(save, insp)

wf = {"id": "riskArchitect001", "name": "Risk — platforma sxemasi (n8n)", "active": False,
      "settings": {"executionOrder": "v1", "errorWorkflow": "riskErrors000001"},
      "nodes": nodes, "connections": conns, "pinData": {}}
(ROOT / "n8n" / "workflows" / "04_architecture.json").write_text(json.dumps(wf, ensure_ascii=False, indent=1), encoding="utf-8")
print("written", len(nodes), "nodes")
