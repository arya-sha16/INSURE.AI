
import re
import pymupdf
from pathlib import Path
from paddleocr import PaddleOCR


# Initialize OCR engine only when needed
_ocr_engine = None


def get_ocr_engine():
    global _ocr_engine

    if _ocr_engine is None:
        _ocr_engine = PaddleOCR(
            lang="en",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False
        )

    return _ocr_engine


def extract_pdf_text(pdf_path):
    """Extract text directly from a digital PDF."""

    document = pymupdf.open(pdf_path)

    pages = []

    for page in document:
        pages.append(page.get_text())

    document.close()

    return "\n".join(pages).strip()


def extract_ocr_text(pdf_path):
    """Extract text from scanned PDF pages using OCR."""

    import numpy as np

    document = pymupdf.open(pdf_path)
    ocr = get_ocr_engine()

    extracted_pages = []

    for page in document:
        pix = page.get_pixmap(
            matrix=pymupdf.Matrix(2, 2),
            alpha=False
        )

        image = np.frombuffer(
            pix.samples,
            dtype=np.uint8
        ).reshape(
            pix.height,
            pix.width,
            pix.n
        )

        result = ocr.predict(image)

        for page_result in result:
            data = page_result.json

            if callable(data):
                data = data()

            if isinstance(data, dict):
                res = data.get("res", data)
                texts = res.get("rec_texts", [])

                extracted_pages.extend(texts)

    document.close()

    return "\n".join(extracted_pages).strip()


def clean_invoice_text(text):
    """Normalize extracted invoice text."""

    text = text.replace("₹", "Rs.")
    text = text.replace(",", "")
    text = re.sub(r"[ \t]+", " ", text)

    return text.strip()


def process_invoice(pdf_path):
    """Use direct extraction first, then OCR if necessary."""

    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"Invoice not found: {pdf_path}"
        )

    text = extract_pdf_text(pdf_path)

    if len(text.strip()) < 20:
        text = extract_ocr_text(pdf_path)
        extraction_method = "OCR"
    else:
        extraction_method = "Digital PDF"

    return {
        "file_name": pdf_path.name,
        "extraction_method": extraction_method,
        "raw_text": text,
        "cleaned_text": clean_invoice_text(text)
    }


def extract_invoice_details(text):
    """Extract basic invoice metadata."""

    patterns = {
        "invoice_number": r"Invoice\s*(?:No\.?|Number|#)\s*[:\-]?\s*([A-Z0-9\-\/]+)",
        "date": r"Date\s*[:\-]?\s*([0-9]{1,2}[-/][0-9]{1,2}[-/][0-9]{2,4})",
        "vehicle": r"^\s*Vehicle\s*[:\-]\s*([^\n]+)",
        "registration": r"Registration\s*[:\-]?\s*([A-Z0-9\-]+)"
    }

    details = {}

    for key, pattern in patterns.items():
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE | re.MULTILINE
        )

        details[key] = (
            match.group(1).strip()
            if match else None
        )

    return details


def extract_repair_items(text):
    """Extract numbered repair descriptions and amounts."""

    items = []

    pattern = (
        r"^\s*\d+\s*[\.\)]\s*"
        r"(.+?)\s+"
        r"(?:Rs\.?|INR)\s*"
        r"(\d+(?:\.\d{1,2})?)\s*$"
    )

    for line in text.splitlines():
        match = re.search(
            pattern,
            line,
            flags=re.IGNORECASE | re.MULTILINE
        )

        if match:
            items.append({
                "description": match.group(1).strip(),
                "amount": float(match.group(2))
            })

    return items


def extract_invoice_total(text):
    """Extract the stated invoice total."""

    patterns = [
        r"(?:Grand\s+Total|Invoice\s+Total|Total\s+Amount|Net\s+Payable|Total)\s*[:\-]?\s*(?:Rs\.?|INR)?\s*(\d+(?:\.\d{1,2})?)"
    ]

    for pattern in patterns:
        matches = re.findall(
            pattern,
            text,
            flags=re.IGNORECASE | re.MULTILINE
        )

        if matches:
            return float(matches[-1])

    return None


def validate_invoice_total(items, stated_total):
    """Compare calculated item total with stated invoice total."""

    calculated_total = round(
        sum(item["amount"] for item in items),
        2
    )

    if stated_total is None:
        return {
            "calculated_total": calculated_total,
            "stated_total": None,
            "matches": False,
            "message": "Invoice total could not be extracted."
        }

    matches = abs(
        calculated_total - stated_total
    ) < 0.01

    return {
        "calculated_total": calculated_total,
        "stated_total": stated_total,
        "matches": matches,
        "message": (
            "Invoice total matches."
            if matches
            else "Invoice total mismatch detected."
        )
    }


def build_invoice_record(pdf_path):
    """Run the complete invoice extraction pipeline."""

    result = process_invoice(pdf_path)

    text = result["cleaned_text"]

    details = extract_invoice_details(text)
    items = extract_repair_items(text)
    stated_total = extract_invoice_total(text)

    validation = validate_invoice_total(
        items,
        stated_total
    )

    return {
        "file_name": result["file_name"],
        "extraction_method": result["extraction_method"],
        "invoice_details": details,
        "repair_items": items,
        "total_validation": validation,
        "raw_text": result["raw_text"]
    }
