import argparse
from pathlib import Path

from extractor import process_pdf


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="OCR a PDF and extract tables to CSV. Requires tesseract + poppler."
    )
    parser.add_argument("pdf", type=Path, help="Path to PDF to extract.")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("extracted_output"),
        help="Directory to store extracted files.",
    )
    parser.add_argument(
        "--flavor",
        choices=["lattice", "stream"],
        default="lattice",
        help="Camelot flavor to try first.",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="DPI for PDF to image conversion (higher can improve OCR).",
    )
    parser.add_argument(
        "--psm",
        type=int,
        default=6,
        help="Tesseract page segmentation mode.",
    )
    parser.add_argument(
        "--binarize",
        action="store_true",
        help="Binarize images before OCR (can help noisy scans).",
    )
    parser.add_argument(
        "--lang",
        default="tam+eng",
        help="Tesseract language(s) to use, e.g., tam, tam+eng.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = process_pdf(
        args.pdf,
        args.output,
        flavor=args.flavor,
        fallback_flavor="stream" if args.flavor == "lattice" else "lattice",
        dpi=args.dpi,
        psm=args.psm,
        binarize=args.binarize,
        lang=args.lang,
    )
    print("OCR text saved to:", result["text_path"])
    if result["table_paths"]:
        print("Tables saved to:")
        for path in result["table_paths"]:
            print(" -", path)
    else:
        print("No tables found.")
    if result["table_meta"]:
        print("Table metadata:", result["table_meta"])


if __name__ == "__main__":
    main()
