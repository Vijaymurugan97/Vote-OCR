import os
import tempfile
from pathlib import Path
from typing import List, Tuple

import camelot
import pytesseract
from pdf2image import convert_from_path

# Configure pytesseract binary path explicitly for Windows install.
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
TESSERACT_CMD = os.getenv("TESSERACT_CMD")
if TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

# Poppler path (per your install). Update here if you move poppler.
POPPLER_PATH = r"C:\poppler\poppler-25.11.0\Library\bin"


def pdf_to_images(pdf_path: Path, dpi: int = 300, binarize: bool = False) -> List:
    """
    Convert each PDF page to an image. Poppler must be available on PATH.
    Optionally binarize images to improve OCR on low-contrast scans.
    """
    images = convert_from_path(str(pdf_path), dpi=dpi, poppler_path=POPPLER_PATH)
    if not binarize:
        return images
    binarized = []
    for img in images:
        gray = img.convert("L")
        bw = gray.point(lambda x: 0 if x < 180 else 255, "1")
        binarized.append(bw)
    return binarized


def ocr_images(images: List, lang: str = "tam+eng", psm: int = 6) -> str:
    """
    Run OCR on a list of PIL images and concatenate extracted text.
    """
    parts = []
    config = f"--psm {psm}"
    for page_number, img in enumerate(images, start=1):
        text = pytesseract.image_to_string(img, lang=lang, config=config)
        parts.append(f"--- Page {page_number} ---\n{text.strip()}\n")
    return "\n".join(parts)


def extract_tables(pdf_path: Path, flavor: str = "lattice") -> Tuple:
    """
    Extract tables using Camelot. Returns list of DataFrames and capture metadata.
    """
    tables = camelot.read_pdf(str(pdf_path), pages="all", flavor=flavor)
    frames = []
    meta = []
    for idx, table in enumerate(tables):
        frames.append(table.df)
        meta.append(
            {
                "index": idx,
                "page": table.page,
                "shape": table.shape,
                "flavor": flavor,
                "accuracy": getattr(table, "accuracy", None),
            }
        )
    return frames, meta


def process_pdf(
    pdf_path: Path,
    workdir: Path,
    flavor: str = "lattice",
    fallback_flavor: str = "stream",
    dpi: int = 300,
    psm: int = 6,
    binarize: bool = False,
    lang: str = "tam+eng",
) -> dict:
    """
    High-level helper: OCR and table extraction. Writes outputs into workdir.
    Returns text and paths to saved artifacts.
    """
    workdir.mkdir(parents=True, exist_ok=True)

    images = pdf_to_images(pdf_path, dpi=dpi, binarize=binarize)
    text = ocr_images(images, lang=lang, psm=psm)

    text_path = workdir / "ocr_text.txt"
    text_path.write_text(text, encoding="utf-8")

    tables, table_meta = [], []
    try:
        tables, table_meta = extract_tables(pdf_path, flavor=flavor)
    except Exception:
        # Fallback to alternate flavor if first attempt fails.
        tables, table_meta = extract_tables(pdf_path, flavor=fallback_flavor)

    table_paths = []
    table_csv = []
    for idx, df in enumerate(tables):
        table_path = workdir / f"table_{idx + 1}.csv"
        df.to_csv(table_path, index=False, header=True)
        table_paths.append(str(table_path))
        table_csv.append(df.to_csv(index=False))

    return {
        "text": text,
        "text_path": str(text_path),
        "table_paths": table_paths,
        "table_csv": table_csv,
        "table_meta": table_meta,
    }


def process_pdf_to_json(
    pdf_path: Path,
    flavor: str = "lattice",
    fallback_flavor: str = "stream",
    dpi: int = 300,
    psm: int = 6,
    binarize: bool = False,
    lang: str = "tam+eng",
) -> dict:
    """
    In-memory variant used by the API.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        workdir = Path(tmpdir)
        result = process_pdf(
            pdf_path,
            workdir,
            flavor=flavor,
            fallback_flavor=fallback_flavor,
            dpi=dpi,
            psm=psm,
            binarize=binarize,
            lang=lang,
        )
        # Drop paths since temp dir will be deleted.
        return {
            "text": result["text"],
            "tables": result["table_csv"],
            "table_meta": result["table_meta"],
        }
