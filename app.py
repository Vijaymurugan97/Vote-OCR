import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse

from extractor import process_pdf, process_pdf_to_json

STORAGE_ROOT = Path("storage")
STORAGE_UPLOADS = STORAGE_ROOT / "uploads"
STORAGE_JOBS = STORAGE_ROOT / "jobs"

app = FastAPI(title="PDF OCR + Table Extractor")


def sanitize_filename(name: str) -> str:
    safe = "".join(c for c in name if c.isalnum() or c in ("-", "_", "."))
    return safe or "upload.pdf"


@app.post("/extract")
async def extract(
    file: UploadFile = File(...),
    flavor: Literal["lattice", "stream"] = "lattice",
    dpi: int = 300,
    psm: int = 6,
    binarize: bool = False,
    lang: str = "tam+eng",
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF uploads are supported.")
    request_id = uuid.uuid4().hex
    STORAGE_UPLOADS.mkdir(parents=True, exist_ok=True)
    STORAGE_JOBS.mkdir(parents=True, exist_ok=True)
    fallback = "stream" if flavor == "lattice" else "lattice"
    upload_path = STORAGE_UPLOADS / f"{request_id}_{sanitize_filename(file.filename)}"
    job_dir = STORAGE_JOBS / request_id

    try:
        with upload_path.open("wb") as tmp:
            shutil.copyfileobj(file.file, tmp)
        result = process_pdf(
            upload_path,
            job_dir,
            flavor=flavor,
            fallback_flavor=fallback,
            dpi=dpi,
            psm=psm,
            binarize=binarize,
            lang=lang,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        file.file.close()

    return JSONResponse(
        {
            "request_id": request_id,
            "filename": file.filename,
            "text": result["text"],
            "tables": result["table_csv"],
            "table_meta": result["table_meta"],
            "paths": {
                "upload": str(upload_path),
                "text_path": result["text_path"],
                "table_paths": result["table_paths"],
                "job_dir": str(job_dir),
            },
            "params": {
                "flavor": flavor,
                "fallback_flavor": fallback,
                "dpi": dpi,
                "psm": psm,
                "binarize": binarize,
                "lang": lang,
            },
        }
    )


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/webui", response_class=HTMLResponse)
async def webui() -> str:
    # Lightweight HTML UI for uploading a PDF and viewing OCR results.
    return """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>PDF OCR Extractor</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #0f172a;
      --panel: #111827;
      --accent: #38bdf8;
      --text: #e5e7eb;
      --muted: #94a3b8;
      --border: #1f2937;
      --success: #22c55e;
      --error: #ef4444;
    }
    body {
      margin: 0; background: radial-gradient(circle at 20% 20%, #0b1022, #060915 40%), radial-gradient(circle at 80% 0%, #13213d, #060915 45%), #060915;
      color: var(--text); font-family: "Inter", system-ui, -apple-system, sans-serif;
      min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 24px;
    }
    .card {
      background: linear-gradient(145deg, #0d1325, #0a1020);
      border: 1px solid var(--border);
      border-radius: 18px; padding: 20px 22px; max-width: 980px; width: 100%;
      box-shadow: 0 20px 60px rgba(0,0,0,0.45);
    }
    h1 { margin: 0 0 12px 0; font-size: 26px; letter-spacing: 0.3px; }
    p.lead { margin: 0 0 16px 0; color: var(--muted); }
    .row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 12px 0; }
    label { color: var(--muted); font-size: 14px; }
    input, select {
      background: #0f172a; border: 1px solid var(--border); border-radius: 10px;
      padding: 10px 12px; color: var(--text); width: 100%;
    }
    .dropzone {
      border: 1.5px dashed var(--border); border-radius: 14px;
      padding: 24px; text-align: center; cursor: pointer;
      background: #0b1020; transition: border 0.15s ease, background 0.15s ease;
    }
    .dropzone.drag { border-color: var(--accent); background: rgba(56,189,248,0.08); }
    button {
      background: linear-gradient(135deg, #38bdf8, #60a5fa); border: none;
      color: #06101f; font-weight: 700; padding: 12px 16px; border-radius: 12px;
      cursor: pointer; width: 100%; font-size: 15px;
    }
    button:disabled { opacity: 0.6; cursor: not-allowed; }
    .status { margin: 12px 0 4px 0; font-size: 14px; color: var(--muted); min-height: 20px; }
    .status.ok { color: var(--success); }
    .status.err { color: var(--error); }
    .output { margin-top: 18px; border-top: 1px solid var(--border); padding-top: 14px; }
    .section { background: #0c1425; border: 1px solid var(--border); border-radius: 12px; padding: 12px 14px; margin-top: 12px; }
    pre { white-space: pre-wrap; word-wrap: break-word; margin: 0; font-size: 14px; color: #dbeafe; }
    .badge { background: rgba(56,189,248,0.1); color: var(--accent); padding: 4px 8px; border-radius: 999px; font-size: 12px; }
    .table-wrap { margin-top: 8px; }
    .table-card { background: #0a1222; border: 1px solid var(--border); border-radius: 10px; padding: 10px; margin-bottom: 8px; }
    .meta { color: var(--muted); font-size: 13px; }
    .button-row { display: flex; gap: 8px; margin-top: 8px; flex-wrap: wrap; }
    a.btn {
      display: inline-block; padding: 8px 10px; border-radius: 10px; background: #0f172a; border: 1px solid var(--border); color: var(--text); text-decoration: none; font-size: 13px;
    }
    @media (max-width: 720px) { .row { grid-template-columns: 1fr; } body { padding: 16px; } }
  </style>
</head>
<body>
  <div class="card">
    <h1>PDF OCR Extractor</h1>
    <p class="lead">Upload a PDF to extract text and tables. Poppler/Tesseract run on the server.</p>
    <div id="dropzone" class="dropzone">
      <strong>Drop PDF here or click to select</strong>
      <div style="margin-top:6px; color: var(--muted); font-size: 13px;">Only .pdf files are accepted.</div>
      <input id="fileInput" type="file" accept="application/pdf" style="display:none;" />
    </div>
    <div class="row">
      <div>
        <label for="flavor">Table flavor</label>
        <select id="flavor">
          <option value="lattice" selected>lattice (grid-heavy)</option>
          <option value="stream">stream (text-aligned)</option>
        </select>
      </div>
      <div>
        <label for="dpi">DPI (images)</label>
        <input id="dpi" type="number" value="300" min="150" step="50" />
      </div>
      <div>
        <label for="psm">Tesseract PSM</label>
        <input id="psm" type="number" value="6" min="1" max="13" />
      </div>
      <div>
        <label for="lang">Tesseract language(s)</label>
        <input id="lang" type="text" value="tam+eng" />
      </div>
      <div style="display:flex; align-items:center; gap:8px; padding-top:20px;">
        <input id="binarize" type="checkbox" />
        <label for="binarize">Binarize images</label>
      </div>
    </div>
    <button id="submitBtn">Upload & Extract</button>
    <div id="status" class="status"></div>
    <div id="output" class="output" style="display:none;">
      <div class="section">
        <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
          <span class="badge">Text</span>
          <span id="filename" class="meta"></span>
        </div>
        <pre id="text"></pre>
      </div>
      <div class="section">
        <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
          <span class="badge">Tables</span>
          <span id="tableCount" class="meta"></span>
        </div>
        <div id="tables" class="table-wrap"></div>
      </div>
    </div>
  </div>

  <script>
    const dz = document.getElementById('dropzone');
    const fileInput = document.getElementById('fileInput');
    const submitBtn = document.getElementById('submitBtn');
    const statusEl = document.getElementById('status');
    const output = document.getElementById('output');
    const textEl = document.getElementById('text');
    const filenameEl = document.getElementById('filename');
    const tablesEl = document.getElementById('tables');
    const tableCountEl = document.getElementById('tableCount');

    let currentFile = null;

    function setStatus(msg, cls='') {
      statusEl.textContent = msg;
      statusEl.className = 'status ' + cls;
    }

    function enableUI(enable) {
      submitBtn.disabled = !enable;
    }

    dz.addEventListener('click', () => fileInput.click());
    dz.addEventListener('dragover', (e) => { e.preventDefault(); dz.classList.add('drag'); });
    dz.addEventListener('dragleave', () => dz.classList.remove('drag'));
    dz.addEventListener('drop', (e) => {
      e.preventDefault(); dz.classList.remove('drag');
      const file = e.dataTransfer.files[0];
      if (file && file.type === 'application/pdf') {
        currentFile = file;
        setStatus(`Selected: ${file.name}`);
      } else {
        setStatus('Please drop a PDF file.', 'err');
      }
    });

    fileInput.addEventListener('change', (e) => {
      const file = e.target.files[0];
      if (file) {
        currentFile = file;
        setStatus(`Selected: ${file.name}`);
      }
    });

    submitBtn.addEventListener('click', async () => {
      if (!currentFile) {
        setStatus('Select a PDF first.', 'err');
        return;
      }
      const flavor = document.getElementById('flavor').value;
      const dpi = document.getElementById('dpi').value || 300;
      const psm = document.getElementById('psm').value || 6;
      const lang = document.getElementById('lang').value || 'tam+eng';
      const binarize = document.getElementById('binarize').checked;

      const form = new FormData();
      form.append('file', currentFile);

      const url = new URL('/extract', window.location.origin);
      url.searchParams.set('flavor', flavor);
      url.searchParams.set('dpi', dpi);
      url.searchParams.set('psm', psm);
      url.searchParams.set('binarize', binarize);
      url.searchParams.set('lang', lang);

      enableUI(false);
      setStatus('Uploading and processing...', '');
      try {
        const res = await fetch(url, { method: 'POST', body: form });
        if (!res.ok) {
          const text = await res.text();
          throw new Error(`Error ${res.status}: ${text}`);
        }
        const data = await res.json();
        renderResult(data);
        setStatus('Done', 'ok');
      } catch (err) {
        console.error(err);
        setStatus(err.message, 'err');
      } finally {
        enableUI(true);
      }
    });

    function renderResult(data) {
      output.style.display = 'block';
      filenameEl.textContent = data.filename ? `File: ${data.filename}` : '';
      textEl.textContent = data.text || '(no text)';

      tablesEl.innerHTML = '';
      const tables = data.tables || [];
      tableCountEl.textContent = `${tables.length} table(s)`;
      tables.forEach((csv, idx) => {
        const meta = (data.table_meta || [])[idx] || {};
        const card = document.createElement('div');
        card.className = 'table-card';
        const title = document.createElement('div');
        title.innerHTML = `<strong>Table ${idx + 1}</strong> <span class="meta">page ${meta.page || "?"}, shape ${meta.shape || "?"}</span>`;
        const btnRow = document.createElement('div');
        btnRow.className = 'button-row';
        const dl = document.createElement('a');
        dl.className = 'btn';
        dl.textContent = 'Download CSV';
        const blob = new Blob([csv], { type: 'text/csv' });
        dl.href = URL.createObjectURL(blob);
        dl.download = `table_${idx + 1}.csv`;
        btnRow.appendChild(dl);
        const pre = document.createElement('pre');
        pre.textContent = csv;
        card.appendChild(title);
        card.appendChild(btnRow);
        card.appendChild(pre);
        tablesEl.appendChild(card);
      });
    }
  </script>
</body>
</html>
    """

def run():
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":
    run()
