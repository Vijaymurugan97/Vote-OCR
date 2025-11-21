# Vote OCR Extractor

FastAPI web app + CLI that OCRs scanned voter PDFs, extracts tables, and makes the output searchable. Optimized for Tamil voter lists (defaults to `tam+eng` OCR) and ships with a desktop launcher that can be bundled into a single Windows executable.

## Features
- OCR via Tesseract with DPI/PSM/binarization tuning and Tamil language support.
- Table extraction with Camelot (lattice/stream) and CSV export.
- FastAPI upload endpoint, Swagger UI, and a custom `/webui` drag-and-drop front-end.
- CLI script for batch processing.
- `launcher.py` + `build_exe.bat` to create a single EXE that auto-opens the web UI.

## Prerequisites
1. **Python 3.11+** (64-bit recommended).
2. **Tesseract OCR** installed at `C:\Program Files\Tesseract-OCR` with `tam.traineddata` inside `tessdata`. Download extra languages from [tessdata_best](https://github.com/tesseract-ocr/tessdata_best).
3. **Poppler** for Windows installed at `C:\poppler\poppler-25.11.0\Library\bin` (Chocolatey `poppler` package works).
4. Build tools: `pip install pyinstaller` when packaging the EXE.

If you place Poppler or Tesseract elsewhere, update the paths in `extractor.py`.

## Installation
```powershell
git clone https://github.com/<your-user>/vote-ocr.git
cd vote-ocr
python -m venv venv
.\venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

## CLI Usage
```powershell
python ocr_extract.py 127.pdf `
  --flavor lattice `
  --dpi 400 `
  --psm 6 `
  --binarize `
  --lang tam+eng `
  -o extracted_output
```
Outputs live in the chosen directory (`ocr_text.txt`, `table_*.csv`, metadata).

## FastAPI Server
```powershell
.\venv\Scripts\activate
uvicorn app:app --host 0.0.0.0 --port 8000
```
- Health check: `GET /health`
- Swagger UI: `http://127.0.0.1:8000/docs`
- Custom UI: `http://127.0.0.1:8000/webui`
- API example:
  ```powershell
  Invoke-RestMethod -Uri "http://127.0.0.1:8000/extract?lang=tam+eng&dpi=400&psm=6&binarize=true" `
    -Method Post -Form @{ file = Get-Item ".\127.pdf" }
  ```

## Building the EXE (Windows)
1. Ensure prerequisites + virtualenv dependencies are installed.
2. Run:
   ```powershell
   .\venv\Scripts\activate
   pip install pyinstaller
   .\build_exe.bat
   ```
3. Launch `dist\VoteOCR.exe`. It starts the server and opens `/webui`. Closing the console stops the app.

## Repository Setup / Upload
If this folder isn’t a Git repo yet:
```powershell
cd C:\Users\No_Name_Nothing2\Downloads\Vote
git init
git add .
git commit -m "Initial commit: OCR extractor"
git branch -M main
git remote add origin https://github.com/<your-user>/vote-ocr.git
git push -u origin main
```
Replace `<your-user>` with your GitHub username. After pushing, share the repo link.

## Troubleshooting
- **Poppler not found**: verify `POPPLER_PATH` in `extractor.py` or set `POPPLER_PATH` env var.
- **Tesseract not found**: ensure `tesseract.exe` path is correct or set `TESSERACT_CMD`.
- **Tamil OCR garbage**: confirm `tam.traineddata` exists and use `--lang tam+eng`, `--dpi 350+`, `--psm 4/6`, `--binarize`.
- **ASGI import error in EXE**: rebuild after recent `launcher.py` which imports FastAPI app object directly.

## License
MIT (update as needed).
