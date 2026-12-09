"""
app.py - Local web UI for the Microsoft Foundry RAG demo.

    pip install flask
    python app.py            -> opens http://127.0.0.1:5000

Uses the same .env and the same functions as rag.py.
The page shows:
  * an animated architecture diagram (ingest flow + query flow)
  * a chat box to ask questions
  * the retrieved chunks, per-step timings, token usage and cost of each answer
  * a "Re-index" button that runs the ingest step
"""

import contextlib
import io
import os
import threading
import time
import webbrowser

from flask import Flask, jsonify, request, Response
from azure.search.documents.models import VectorizedQuery

import rag  # reuses clients + config from rag.py (loads .env)

# Approximate list prices in USD per 1M tokens - override in .env if needed
PRICE_IN = float(os.getenv("PRICE_CHAT_INPUT", "0.40"))
PRICE_OUT = float(os.getenv("PRICE_CHAT_OUTPUT", "1.60"))
PRICE_EMBED = float(os.getenv("PRICE_EMBED", "0.02"))
USD_INR = float(os.getenv("USD_INR", "88"))
PORT = int(os.getenv("PORT", "5000"))

app = Flask(__name__)


# --------------------------------------------------------------------------
# API
# --------------------------------------------------------------------------
@app.get("/api/status")
def status():
    try:
        count = rag.search_client.get_document_count()
        index_ok = True
    except Exception:
        count, index_ok = 0, False
    files = []
    if rag.DATA_DIR.exists():
        files = sorted(p.name for p in rag.DATA_DIR.rglob("*")
                       if p.suffix.lower() in {".txt", ".md", ".pdf"})
    return jsonify(
        index=rag.INDEX_NAME, index_ok=index_ok, chunks=count, files=files,
        chat_model=rag.CHAT_DEPLOYMENT, embed_model=rag.EMBED_DEPLOYMENT,
        top_k=rag.TOP_K, chunk_size=rag.CHUNK_SIZE, overlap=rag.CHUNK_OVERLAP,
    )


@app.post("/api/ask")
def ask():
    question = (request.get_json(silent=True) or {}).get("question", "").strip()
    if not question:
        return jsonify(error="Please type a question."), 400
    try:
        timings = {}

        # 1. Embed the question
        t = time.perf_counter()
        emb = rag.llm.embeddings.create(model=rag.EMBED_DEPLOYMENT, input=[question])
        qvec = emb.data[0].embedding
        embed_tokens = emb.usage.total_tokens if emb.usage else 0
        timings["embed"] = time.perf_counter() - t

        # 2. Hybrid search (keyword + vector) in Azure AI Search
        t = time.perf_counter()
        vq = VectorizedQuery(vector=qvec, k_nearest_neighbors=rag.TOP_K, fields="embedding")
        results = rag.search_client.search(
            search_text=question, vector_queries=[vq],
            select=["content", "source"], top=rag.TOP_K,
        )
        hits = [{"source": r["source"], "content": r["content"],
                 "score": round(r.get("@search.score", 0) or 0, 4)} for r in results]
        timings["search"] = time.perf_counter() - t

        if not hits:
            return jsonify(error="The index is empty. Click 'Re-index documents' first."), 400

        # 3. Generate a grounded answer
        t = time.perf_counter()
        context = "\n\n".join(f"[{h['source']}]\n{h['content']}" for h in hits)
        resp = rag.llm.chat.completions.create(
            model=rag.CHAT_DEPLOYMENT,
            messages=[
                {"role": "system", "content": rag.SYSTEM_PROMPT},
                {"role": "user", "content": f"Sources:\n{context}\n\nQuestion: {question}"},
            ],
            temperature=0.2, max_tokens=600,
        )
        timings["generate"] = time.perf_counter() - t

        u = resp.usage
        cost = (u.prompt_tokens * PRICE_IN + u.completion_tokens * PRICE_OUT
                + embed_tokens * PRICE_EMBED) / 1_000_000
        return jsonify(
            answer=resp.choices[0].message.content,
            hits=hits,
            timings={k: round(v * 1000) for k, v in timings.items()},
            usage={"prompt": u.prompt_tokens, "completion": u.completion_tokens,
                   "embed": embed_tokens},
            cost_usd=cost, cost_inr=cost * USD_INR,
        )
    except Exception as e:  # show the real reason in the UI
        return jsonify(error=f"{type(e).__name__}: {e}"), 500


@app.post("/api/ingest")
def ingest():
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rag.ingest()
        return jsonify(ok=True, log=buf.getvalue())
    except Exception as e:
        return jsonify(ok=False, log=buf.getvalue() + f"\nERROR {type(e).__name__}: {e}"), 500


@app.get("/")
def home():
    return Response(PAGE, mimetype="text/html")


# --------------------------------------------------------------------------
# Page (HTML + CSS + JS in one string, no build step)
# --------------------------------------------------------------------------
PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RAG on Microsoft Foundry</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#0a0f1e; --bg2:#0f1629; --panel:#131c33; --panel2:#18233f; --line:#243154;
  --text:#e7ecf7; --muted:#8b98b8; --dim:#5c6a8c;
  --local:#a78bfa; --foundry:#4f8cff; --search:#22d3ee; --ok:#34d399; --warn:#fbbf24; --err:#f87171;
  --r:14px;
}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;background:
  radial-gradient(1200px 600px at 10% -10%,#1b2a55 0%,transparent 60%),
  radial-gradient(900px 500px at 100% 0%,#0f3a4a 0%,transparent 55%),var(--bg);
  color:var(--text);min-height:100vh;line-height:1.5}
.wrap{max-width:1280px;margin:0 auto;padding:28px 24px 60px}
code,.mono{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:.85em}

/* header */
header{display:flex;justify-content:space-between;align-items:flex-end;gap:20px;flex-wrap:wrap;margin-bottom:26px}
.eyebrow{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--search);font-weight:600}
h1{font-size:30px;font-weight:700;letter-spacing:-.02em;margin-top:4px}
h1 span{background:linear-gradient(90deg,var(--foundry),var(--search));-webkit-background-clip:text;background-clip:text;color:transparent}
.sub{color:var(--muted);margin-top:4px;max-width:640px}
.pills{display:flex;gap:8px;flex-wrap:wrap}
.pill{display:flex;align-items:center;gap:7px;background:var(--panel);border:1px solid var(--line);
  padding:6px 12px;border-radius:999px;font-size:12.5px;color:var(--muted)}
.pill b{color:var(--text);font-weight:600}
.dot{width:8px;height:8px;border-radius:50%;background:var(--dim)}
.dot.ok{background:var(--ok);box-shadow:0 0 10px var(--ok)} .dot.bad{background:var(--err)}

/* cards */
.card{background:linear-gradient(180deg,var(--panel),var(--bg2));border:1px solid var(--line);border-radius:18px;padding:22px}
.card h2{font-size:15px;font-weight:600;display:flex;align-items:center;gap:10px;margin-bottom:4px}
.card .hint{color:var(--muted);font-size:13px;margin-bottom:18px}
.num{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:7px;background:var(--panel2);
  border:1px solid var(--line);font-size:11.5px;color:var(--muted)}

/* architecture */
.arch{overflow-x:auto;padding-bottom:6px}
.flow{display:grid;grid-template-columns:repeat(4,minmax(150px,1fr) 34px) minmax(150px,1fr);
  align-items:center;min-width:1020px;row-gap:0}
.lane{grid-column:1/-1;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--dim);font-weight:600;margin:4px 0 8px}
.node{position:relative;background:var(--panel2);border:1px solid var(--line);border-radius:var(--r);padding:12px 14px;
  min-height:92px;transition:all .35s ease}
.node .svc{font-size:10.5px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;display:flex;align-items:center;gap:6px}
.node .svc::before{content:"";width:7px;height:7px;border-radius:2px;background:currentColor}
.node.local .svc{color:var(--local)} .node.foundry .svc{color:var(--foundry)} .node.search .svc{color:var(--search)}
.node .t{font-weight:600;font-size:14px;margin-top:6px}
.node .d{color:var(--muted);font-size:12px;margin-top:2px}
.node .ms{position:absolute;top:10px;right:10px;font-family:"JetBrains Mono",monospace;font-size:11px;color:var(--ok);opacity:0;transition:opacity .3s}
.node.active{border-color:var(--search);box-shadow:0 0 0 1px var(--search),0 0 28px rgba(34,211,238,.25);transform:translateY(-2px)}
.node.done{border-color:rgba(52,211,153,.55)}
.node.done .ms{opacity:1}
.arrow{height:2px;background:var(--line);position:relative;margin:0 4px;overflow:hidden}
.arrow::after{content:"";position:absolute;right:-1px;top:-4px;border:5px solid transparent;border-left:7px solid var(--line);border-right:0}
.arrow.flowing{background:linear-gradient(90deg,var(--line) 0%,var(--search) 50%,var(--line) 100%);background-size:200% 100%;animation:flow 1s linear infinite}
.arrow.lit{background:var(--ok)}
@keyframes flow{from{background-position:100% 0}to{background-position:-100% 0}}
.legend{grid-row:2;grid-column:9;align-self:stretch;border:1px dashed var(--line);border-radius:var(--r);
  padding:12px 14px;font-size:12.5px;color:var(--muted);display:flex;flex-direction:column;justify-content:center;gap:6px}
.legend div{display:flex;align-items:center;gap:8px}
.sq{width:10px;height:10px;border-radius:3px;display:inline-block}
.vlink{grid-row:3;grid-column:5/8;height:52px;position:relative}
.vlink .e1{position:absolute;left:calc((100% - 34px)/4);right:calc((100% - 34px)/4);top:0;height:50%;
  border-right:2px dashed var(--search);border-bottom:2px dashed var(--search);opacity:.75}
.vlink .e2{position:absolute;left:calc((100% - 34px)/4);top:50%;height:50%;border-left:2px dashed var(--search);opacity:.75}
.vlink .e2::after{content:"";position:absolute;left:-6px;bottom:-1px;border:5px solid transparent;border-top:7px solid var(--search);border-bottom:0}
.vlink span{position:absolute;left:50%;top:calc(50% - 20px);transform:translateX(-50%);font-size:11px;color:var(--search);
  white-space:nowrap;background:var(--panel);padding:0 8px}

/* main grid */
.grid{display:grid;grid-template-columns:1.25fr 1fr;gap:20px;margin-top:20px}
@media(max-width:980px){.grid{grid-template-columns:1fr}}

/* chat */
.chat{display:flex;flex-direction:column;height:620px}
.msgs{flex:1;overflow-y:auto;display:flex;flex-direction:column;gap:14px;padding-right:4px}
.empty{margin:auto;text-align:center;color:var(--muted);max-width:380px}
.empty .big{font-size:40px;opacity:.5;margin-bottom:6px}
.msg{max-width:88%;padding:12px 15px;border-radius:14px;font-size:14.5px;animation:pop .25s ease}
@keyframes pop{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
.msg.user{align-self:flex-end;background:linear-gradient(135deg,#2f5fd0,#2563eb);border-bottom-right-radius:4px}
.msg.bot{align-self:flex-start;background:var(--panel2);border:1px solid var(--line);border-bottom-left-radius:4px}
.msg.err{border-color:rgba(248,113,113,.5);color:#fecaca}
.msg .meta{margin-top:8px;font-size:11.5px;color:var(--dim);display:flex;gap:12px;flex-wrap:wrap}
.cite{display:inline-block;background:rgba(34,211,238,.12);color:var(--search);border:1px solid rgba(34,211,238,.3);
  border-radius:6px;padding:0 6px;font-size:12px;font-family:"JetBrains Mono",monospace;margin:0 1px}
.typing{display:flex;gap:5px;padding:4px 2px}
.typing i{width:7px;height:7px;border-radius:50%;background:var(--muted);animation:b 1s infinite}
.typing i:nth-child(2){animation-delay:.15s}.typing i:nth-child(3){animation-delay:.3s}
@keyframes b{0%,80%,100%{opacity:.3;transform:none}40%{opacity:1;transform:translateY(-3px)}}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}
.chip{background:var(--panel2);border:1px solid var(--line);color:var(--muted);padding:6px 11px;border-radius:999px;
  font-size:12.5px;cursor:pointer;transition:.2s}
.chip:hover{color:var(--text);border-color:var(--foundry)}
form{display:flex;gap:10px}
input[type=text]{flex:1;background:var(--bg);border:1px solid var(--line);color:var(--text);border-radius:12px;
  padding:13px 15px;font:inherit;font-size:14.5px;outline:none;transition:.2s}
input[type=text]:focus{border-color:var(--foundry);box-shadow:0 0 0 3px rgba(79,140,255,.18)}
button{background:linear-gradient(135deg,var(--foundry),#3b6fe0);color:#fff;border:0;border-radius:12px;padding:0 20px;
  font:inherit;font-weight:600;cursor:pointer;transition:.2s}
button:hover{filter:brightness(1.1)} button:disabled{opacity:.5;cursor:not-allowed}
button.ghost{background:var(--panel2);border:1px solid var(--line);color:var(--text);padding:10px 14px;font-weight:500}

/* inspector */
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:16px}
.stat{background:var(--panel2);border:1px solid var(--line);border-radius:12px;padding:10px 12px}
.stat .k{font-size:11px;color:var(--dim);text-transform:uppercase;letter-spacing:.06em}
.stat .v{font-size:17px;font-weight:600;margin-top:2px;font-variant-numeric:tabular-nums}
.bar{display:flex;height:8px;border-radius:99px;overflow:hidden;background:var(--panel2);margin:4px 0 6px}
.bar i{display:block;height:100%}
.barlbl{display:flex;gap:14px;font-size:11.5px;color:var(--muted);margin-bottom:16px;flex-wrap:wrap}
.hits{display:flex;flex-direction:column;gap:10px;max-height:330px;overflow-y:auto;padding-right:4px}
.hit{background:var(--panel2);border:1px solid var(--line);border-radius:12px;padding:10px 12px;font-size:13px}
.hit .top{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;gap:8px}
.hit .rank{font-size:11px;color:var(--dim)}
.hit .score{font-family:"JetBrains Mono",monospace;font-size:11px;color:var(--muted)}
.hit p{color:var(--muted);display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;cursor:pointer}
.hit.open p{-webkit-line-clamp:unset}
.placeholder{color:var(--dim);font-size:13px;text-align:center;padding:40px 10px;border:1px dashed var(--line);border-radius:12px}

/* explain */
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:20px}
@media(max-width:980px){.steps{grid-template-columns:1fr 1fr}}
.step{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:16px}
.step .n{font-family:"JetBrains Mono",monospace;color:var(--search);font-size:12px}
.step h3{font-size:14.5px;margin:4px 0 6px}
.step p{font-size:13px;color:var(--muted)}
.bottom{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:20px}
@media(max-width:980px){.bottom{grid-template-columns:1fr}}
table{width:100%;border-collapse:collapse;font-size:13px}
td,th{padding:8px 6px;border-bottom:1px solid var(--line);text-align:left}
th{color:var(--dim);font-weight:500;font-size:11.5px;text-transform:uppercase;letter-spacing:.05em}
td:last-child,th:last-child{text-align:right}
.files{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 14px}
.file{font-family:"JetBrains Mono",monospace;font-size:12px;background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:4px 8px;color:var(--muted)}
pre.log{background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:10px;font-size:12px;color:var(--muted);
  max-height:160px;overflow:auto;margin-top:12px;white-space:pre-wrap;display:none}
footer{margin-top:30px;text-align:center;color:var(--dim);font-size:12px}
</style>
</head>
<body>
<div class="wrap">

<header>
  <div>
    <div class="eyebrow">Retrieval-Augmented Generation · Demo</div>
    <h1>Ask your documents with <span>Microsoft Foundry</span></h1>
    <p class="sub">Your files are split into chunks, embedded and stored in Azure AI Search. Each question pulls the most relevant chunks and a GPT model answers from them, with citations.</p>
  </div>
  <div class="pills">
    <div class="pill"><span class="dot" id="idxDot"></span>Index <b id="idxName">…</b></div>
    <div class="pill">Chunks <b id="chunkCount">…</b></div>
    <div class="pill">Chat <b id="chatModel">…</b></div>
    <div class="pill">Embed <b id="embedModel">…</b></div>
  </div>
</header>

<!-- ARCHITECTURE -->
<section class="card">
  <h2><span class="num">⌁</span>Architecture &amp; live flow</h2>
  <p class="hint">The bottom lane lights up as your question moves through it, and each box shows how long it took.</p>
  <div class="arch"><div class="flow">
    <div class="lane">① Ingest · run once · <code>python rag.py ingest</code></div>
    <div class="node local"><div class="svc">Your PC</div><div class="t">Documents</div><div class="d">.pdf .txt .md in <code>data/</code></div></div>
    <div class="arrow"></div>
    <div class="node local"><div class="svc">Your PC</div><div class="t">Chunk</div><div class="d"><span id="chunkCfg">~1000 chars, 200 overlap</span></div></div>
    <div class="arrow"></div>
    <div class="node foundry"><div class="svc">Foundry</div><div class="t">Embed chunks</div><div class="d">text → 1,536 numbers</div></div>
    <div class="arrow"></div>
    <div class="node search"><div class="svc">Azure AI Search</div><div class="t">Vector index</div><div class="d">text + vector + source</div></div>
    <div class="legend">
      <div><span class="sq" style="background:var(--local)"></span>Local (Python / browser)</div>
      <div><span class="sq" style="background:var(--foundry)"></span>Foundry models</div>
      <div><span class="sq" style="background:var(--search)"></span>Azure AI Search</div>
    </div>

    <div class="vlink"><div class="e1"></div><div class="e2"></div><span>search reads the same index</span></div>

    <div class="lane" style="grid-row:4">② Query · every question</div>
    <div class="node local" id="n-q" style="grid-row:5"><span class="ms" id="ms-q"></span><div class="svc">Browser</div><div class="t">Question</div><div class="d">what you type below</div></div>
    <div class="arrow" id="a1" style="grid-row:5"></div>
    <div class="node foundry" id="n-embed" style="grid-row:5"><span class="ms" id="ms-embed"></span><div class="svc">Foundry</div><div class="t">Embed question</div><div class="d" id="d-embed">same embedding model</div></div>
    <div class="arrow" id="a2" style="grid-row:5"></div>
    <div class="node search" id="n-search" style="grid-row:5"><span class="ms" id="ms-search"></span><div class="svc">Azure AI Search</div><div class="t">Hybrid search</div><div class="d">keyword + vector → top <span id="topk">5</span></div></div>
    <div class="arrow" id="a3" style="grid-row:5"></div>
    <div class="node foundry" id="n-gen" style="grid-row:5"><span class="ms" id="ms-gen"></span><div class="svc">Foundry</div><div class="t">Generate answer</div><div class="d" id="d-gen">chunks + question → GPT</div></div>
    <div class="arrow" id="a4" style="grid-row:5"></div>
    <div class="node local" id="n-ans" style="grid-row:5"><span class="ms" id="ms-ans"></span><div class="svc">Browser</div><div class="t">Answer + citations</div><div class="d">grounded in your files</div></div>
  </div></div>
</section>

<!-- CHAT + INSPECTOR -->
<div class="grid">
  <section class="card chat">
    <h2><span class="num">?</span>Ask a question</h2>
    <div class="msgs" id="msgs">
      <div class="empty" id="empty"><div class="big">💬</div>Ask anything about the documents in your <code>data/</code> folder. Try one of the suggestions below.</div>
    </div>
    <div class="chips" id="chips"></div>
    <form id="f"><input type="text" id="q" placeholder="e.g. What is the hotel limit in London?" autocomplete="off"><button id="send">Ask</button></form>
  </section>

  <section class="card">
    <h2><span class="num">◎</span>Inside the last answer</h2>
    <p class="hint">What the model was given, how long each step took and what it cost.</p>
    <div class="stats">
      <div class="stat"><div class="k">Total</div><div class="v" id="sTotal">–</div></div>
      <div class="stat"><div class="k">Tokens in</div><div class="v" id="sIn">–</div></div>
      <div class="stat"><div class="k">Tokens out</div><div class="v" id="sOut">–</div></div>
      <div class="stat"><div class="k">Cost</div><div class="v" id="sCost">–</div></div>
    </div>
    <div class="bar" id="bar"></div>
    <div class="barlbl" id="barlbl"></div>
    <div class="hits" id="hits"><div class="placeholder">The retrieved chunks will appear here after you ask something.</div></div>
  </section>
</div>

<!-- HOW IT WORKS -->
<div class="steps">
  <div class="step"><div class="n">01 · CHUNK</div><h3>Split documents</h3><p>Long files are cut into small overlapping pieces, so each piece covers one idea and fits easily in a prompt.</p></div>
  <div class="step"><div class="n">02 · EMBED</div><h3>Turn text into numbers</h3><p>An embedding model maps each chunk to a vector. Texts with similar meanings get vectors that sit close together.</p></div>
  <div class="step"><div class="n">03 · RETRIEVE</div><h3>Find the right chunks</h3><p>Hybrid search combines keyword matching with vector similarity, so it catches exact terms and paraphrases alike.</p></div>
  <div class="step"><div class="n">04 · GENERATE</div><h3>Answer from sources</h3><p>Only the top chunks go to GPT, with an instruction to answer from them and cite them. That keeps answers grounded and cheap.</p></div>
</div>

<div class="bottom">
  <section class="card">
    <h2><span class="num">↻</span>Knowledge base</h2>
    <p class="hint">Files in <code>data/</code>. Add or change files, then re-index.</p>
    <div class="files" id="files"></div>
    <button class="ghost" id="reindex">Re-index documents</button>
    <pre class="log" id="log"></pre>
  </section>
  <section class="card">
    <h2><span class="num">$</span>What does this cost?</h2>
    <p class="hint">Approximate pay-as-you-go list prices. Check the Azure pricing pages before production use.</p>
    <table>
      <tr><th>Component</th><th>Price</th><th>This demo</th></tr>
      <tr><td>Azure AI Search · Free tier</td><td>$0</td><td>$0</td></tr>
      <tr><td>Embeddings · <span class="mono" id="pEmb"></span></td><td>~$0.02 / 1M tokens</td><td>&lt; $0.01</td></tr>
      <tr><td>Chat · <span class="mono" id="pChat"></span></td><td>~$0.40 in / $1.60 out per 1M</td><td>~$0.0005 / question</td></tr>
      <tr><td><b>Session so far</b></td><td></td><td><b id="sessCost">$0.0000</b></td></tr>
    </table>
  </section>
</div>

<footer>Running locally at 127.0.0.1 · data stays in your Azure subscription · built on <code>rag.py</code></footer>
</div>

<script>
const $ = id => document.getElementById(id);
const SUGGEST = ["What is the hotel limit in London?","How many leave days can I carry forward?",
  "I lost my laptop, what should I do?","Is my Azure certification reimbursed?","What is the CEO's salary?"];
let session = 0, busy = false, timers = [];

function esc(s){return s.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function fmt(text){
  return esc(text)
    .replace(/\*\*(.+?)\*\*/g,"<b>$1</b>")
    .replace(/\[([^\]\n]+\.(?:pdf|txt|md))\]/gi,'<span class="cite">$1</span>')
    .replace(/\n/g,"<br>");
}

async function loadStatus(){
  try{
    const s = await (await fetch("/api/status")).json();
    $("idxName").textContent = s.index; $("chunkCount").textContent = s.chunks;
    $("idxDot").className = "dot " + (s.index_ok && s.chunks ? "ok" : "bad");
    $("chatModel").textContent = s.chat_model; $("embedModel").textContent = s.embed_model;
    $("pEmb").textContent = s.embed_model; $("pChat").textContent = s.chat_model;
    $("topk").textContent = s.top_k; $("chunkCfg").textContent = `~${s.chunk_size} chars, ${s.overlap} overlap`;
    $("d-gen").textContent = `top ${s.top_k} chunks → ${s.chat_model}`;
    $("files").innerHTML = s.files.length ? s.files.map(f=>`<span class="file">${esc(f)}</span>`).join("")
      : '<span class="file">no files yet (a sample will be created)</span>';
  }catch(e){ $("idxDot").className="dot bad"; }
}

const NODES=["n-q","n-embed","n-search","n-gen","n-ans"], ARROWS=["a1","a2","a3","a4"];
function resetFlow(){
  timers.forEach(clearTimeout); timers=[];
  NODES.forEach(n=>$(n).classList.remove("active","done")); ARROWS.forEach(a=>$(a).className="arrow");
  ["ms-q","ms-embed","ms-search","ms-gen","ms-ans"].forEach(m=>$(m).textContent="");
}
function animateFlow(){
  resetFlow();
  const seq=[[0,null],[1,0],[2,1],[3,2]];
  seq.forEach(([n,a],i)=>timers.push(setTimeout(()=>{
    if(n>0){$(NODES[n-1]).classList.replace("active","done");}
    if(a!==null){$(ARROWS[a]).className="arrow flowing";}
    $(NODES[n]).classList.add("active");
  }, i*550)));
}
function finishFlow(t, ok){
  timers.forEach(clearTimeout); timers=[];
  NODES.forEach(n=>{$(n).classList.remove("active"); if(ok) $(n).classList.add("done");});
  ARROWS.forEach(a=>$(a).className = ok ? "arrow lit" : "arrow");
  if(ok){ $("ms-embed").textContent=t.embed+" ms"; $("ms-search").textContent=t.search+" ms"; $("ms-gen").textContent=t.generate+" ms"; }
}

function addMsg(html, cls){
  $("empty")?.remove();
  const d=document.createElement("div"); d.className="msg "+cls; d.innerHTML=html;
  $("msgs").appendChild(d); $("msgs").scrollTop=$("msgs").scrollHeight; return d;
}

async function ask(q){
  if(busy || !q.trim()) return;
  busy=true; $("send").disabled=true; $("q").value="";
  addMsg(esc(q),"user");
  const typing=addMsg('<div class="typing"><i></i><i></i><i></i></div>',"bot");
  animateFlow();
  const t0=performance.now();
  try{
    const r=await fetch("/api/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question:q})});
    const j=await r.json();
    if(!r.ok) throw new Error(j.error||"Request failed");
    const total=Math.round(performance.now()-t0);
    finishFlow(j.timings,true);
    session+=j.cost_usd;
    typing.innerHTML = fmt(j.answer) + `<div class="meta"><span>⏱ ${(total/1000).toFixed(2)} s</span>
      <span>${j.usage.prompt} in / ${j.usage.completion} out tokens</span><span>$${j.cost_usd.toFixed(5)} · ₹${j.cost_inr.toFixed(3)}</span></div>`;
    renderInspector(j,total);
  }catch(e){
    finishFlow(null,false);
    typing.classList.add("err"); typing.innerHTML="⚠ "+esc(e.message);
  }
  $("msgs").scrollTop=$("msgs").scrollHeight;
  busy=false; $("send").disabled=false; $("q").focus();
}

function renderInspector(j,total){
  $("sTotal").textContent=(total/1000).toFixed(2)+" s";
  $("sIn").textContent=j.usage.prompt.toLocaleString(); $("sOut").textContent=j.usage.completion.toLocaleString();
  $("sCost").textContent="$"+j.cost_usd.toFixed(5);
  $("sessCost").textContent="$"+session.toFixed(4);
  const t=j.timings, sum=t.embed+t.search+t.generate||1;
  const parts=[["Embed",t.embed,"var(--foundry)"],["Search",t.search,"var(--search)"],["Generate",t.generate,"var(--local)"]];
  $("bar").innerHTML=parts.map(([,v,c])=>`<i style="width:${v/sum*100}%;background:${c}"></i>`).join("");
  $("barlbl").innerHTML=parts.map(([n,v,c])=>`<span><span class="sq" style="background:${c}"></span> ${n} ${v} ms</span>`).join("");
  $("hits").innerHTML=j.hits.map((h,i)=>`<div class="hit"><div class="top"><span class="cite">${esc(h.source)}</span>
    <span><span class="rank">#${i+1}</span> · <span class="score">score ${h.score}</span></span></div><p>${esc(h.content)}</p></div>`).join("");
  document.querySelectorAll(".hit p").forEach(p=>p.onclick=()=>p.parentElement.classList.toggle("open"));
}

$("f").onsubmit=e=>{e.preventDefault(); ask($("q").value);};
$("chips").innerHTML=SUGGEST.map(s=>`<span class="chip">${esc(s)}</span>`).join("");
document.querySelectorAll(".chip").forEach(c=>c.onclick=()=>ask(c.textContent));

$("reindex").onclick=async()=>{
  const b=$("reindex"), log=$("log"); b.disabled=true; b.textContent="Indexing…";
  log.style.display="block"; log.textContent="Running ingest…";
  try{ const j=await (await fetch("/api/ingest",{method:"POST"})).json(); log.textContent=j.log; }
  catch(e){ log.textContent="ERROR "+e.message; }
  b.disabled=false; b.textContent="Re-index documents"; loadStatus();
};

loadStatus(); $("q").focus();
</script>
</body>
</html>
"""

# --------------------------------------------------------------------------
if __name__ == "__main__":
    url = f"http://127.0.0.1:{PORT}"
    print(f"\n  RAG demo UI running at {url}  (Ctrl+C to stop)\n")
    threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=PORT, debug=False)
