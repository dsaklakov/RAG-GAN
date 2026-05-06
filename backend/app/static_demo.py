from __future__ import annotations

def demo_html() -> str:
    return """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Awareness RAG Demo</title>
  <style>
    :root { color-scheme: dark; font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
    body { margin: 0; background: #0f172a; color: #e2e8f0; }
    header { padding: 24px; border-bottom: 1px solid #334155; background: #020617; }
    main { padding: 24px; max-width: 1400px; margin: auto; }
    h1 { margin: 0; color: #7dd3fc; }
    .subtitle { color: #cbd5e1; max-width: 980px; }
    .grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
    .wide { grid-column: 1 / -1; }
    .panel { border: 1px solid #334155; background: rgba(15, 23, 42, .88); border-radius: 14px; padding: 16px; }
    label, .label { display: block; color: #38bdf8; font-size: 12px; text-transform: uppercase; letter-spacing: .08em; margin-bottom: 8px; }
    textarea, select, input { box-sizing: border-box; width: 100%; border: 1px solid #475569; border-radius: 10px; background: #020617; color: #e2e8f0; padding: 10px; }
    textarea { min-height: 130px; }
    button { border: 0; border-radius: 10px; background: #38bdf8; color: #082f49; font-weight: 700; padding: 10px 14px; cursor: pointer; }
    button.secondary { background: #334155; color: #e2e8f0; }
    pre { white-space: pre-wrap; word-break: break-word; max-height: 380px; overflow: auto; font-size: 12px; }
    .ok { color: #86efac; } .warn { color: #fcd34d; } .muted { color: #94a3b8; }
    .stack { display: grid; gap: 10px; }
    @media (max-width: 1000px) { .grid { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
  <header>
    <h1>Awareness RAG</h1>
    <p class="subtitle">A source-bound personal knowledge workspace where raw AI output cannot render unless it compiles into an awareness-bound artifact.</p>
  </header>
  <main class="grid">
    <section class="panel">
      <div class="label">1. Upload evidence</div>
      <div class="stack">
        <input id="file" type="file" />
        <select id="sourceClass">
          <option>uploaded_doc</option><option>uploaded_pdf</option><option>court_email</option><option>court_filing</option><option>settlement_document</option><option>poa</option><option>payment_record</option><option>web_source</option>
        </select>
        <button onclick="uploadDocument()">Upload document</button>
        <button class="secondary" onclick="loadDocuments()">Refresh documents</button>
        <pre id="documents">No documents loaded yet.</pre>
      </div>
    </section>
    <section class="panel">
      <div class="label">2. User request</div>
      <div class="stack">
        <textarea id="query">What do my documents say about the POA in Bergen case 13014?</textarea>
        <select id="mode"><option>personal_memory</option><option selected>legal</option><option>research</option><option>current_fact</option><option>factcheck</option></select>
        <button onclick="ask()">Compile pinned artifact</button>
        <button class="secondary" onclick="timeDemo()">Try current-time demo</button>
        <p class="muted">Raw model output is saved only as candidate material in the audit trace; it is never rendered as the final answer.</p>
      </div>
    </section>
    <section class="panel">
      <div class="label">3. Compiled artifact</div>
      <pre id="artifact">No artifact compiled yet.</pre>
    </section>
    <section class="panel"><div class="label">Awareness State rt</div><pre id="rt">Waiting for request.</pre></section>
    <section class="panel"><div class="label">Verified Claims</div><pre id="verified">[]</pre></section>
    <section class="panel"><div class="label">Rejected Claims</div><pre id="rejected">[]</pre></section>
    <section class="panel"><div class="label">Retrieved Source Atoms</div><pre id="atoms">[]</pre></section>
    <section class="panel"><div class="label">Confidence Ledger</div><pre id="ledger">{}</pre></section>
    <section class="panel"><div class="label">Audit Trace</div><pre id="audit">[]</pre></section>
  </main>
<script>
const $ = (id) => document.getElementById(id);
const j = (value) => JSON.stringify(value, null, 2);
async function loadDocuments() {
  const res = await fetch('/api/documents');
  $('documents').textContent = j(await res.json());
}
async function uploadDocument() {
  const file = $('file').files[0];
  if (!file) { alert('Choose a file first.'); return; }
  const form = new FormData();
  form.append('file', file);
  form.append('source_class', $('sourceClass').value);
  const res = await fetch('/api/documents/upload', { method: 'POST', body: form });
  $('documents').textContent = j(await res.json());
}
function renderResult(data) {
  $('artifact').textContent = data.artifact.render_allowed ? data.artifact.body : data.artifact.body;
  $('rt').textContent = j(data.rt);
  $('verified').textContent = j(data.verified_claims);
  $('rejected').textContent = j(data.rejected_claims);
  $('atoms').textContent = j(data.source_atoms);
  $('ledger').textContent = j(data.confidence_ledger);
  $('audit').textContent = j(data.audit_trace);
}
async function ask() {
  const res = await fetch('/api/ask', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ query: $('query').value, mode: $('mode').value, selected_document_ids: [] }) });
  renderResult(await res.json());
}
function timeDemo() {
  $('query').value = 'What time is it in San Francisco?';
  $('mode').value = 'current_fact';
  ask();
}
loadDocuments();
</script>
</body>
</html>
        """


def demo_page():
    from fastapi.responses import HTMLResponse
    return HTMLResponse(demo_html())
