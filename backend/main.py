import os
import re
import json
import uuid
import sqlite3
import logging
from pathlib import Path
from typing import Optional

import requests
import pymupdf
import numpy as np

from PIL import Image
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from ultralytics import YOLO


# =====================================================
# 1. PROJECT CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = Path(
    os.getenv(
        "MODEL_PATH",
        str(BASE_DIR / "models" / "cardd_yolov8n_seg_final.pt")
    )
)

UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = BASE_DIR / "insure_ai.db"

MAX_FILE_SIZE = 15 * 1024 * 1024

# Ollama configuration
# Local development default:
OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://127.0.0.1:11434/api/generate"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:3b"
)

OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "180"))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("INSURE_AI")


# =====================================================
# 2. FASTAPI INITIALIZATION
# =====================================================

app = FastAPI(
    title="INSURE.AI",
    description="AI Vehicle Damage Detection and Insurance Claim Auditing",
    version="2.0.0"
)

# Restrict this list to your actual frontend origins in production.
allowed_origins = [
    x.strip()
    for x in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8501"
    ).split(",")
    if x.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


# =====================================================
# 3. DATABASE
# =====================================================

def init_database():

    with sqlite3.connect(DB_PATH) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS audits (
                id TEXT PRIMARY KEY,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                result TEXT NOT NULL
            )
        """)

        conn.commit()


init_database()


def save_audit(audit_id, result):

    with sqlite3.connect(DB_PATH) as conn:

        conn.execute(
            "INSERT INTO audits (id, result) VALUES (?, ?)",
            (audit_id, json.dumps(result))
        )

        conn.commit()


# =====================================================
# 4. LOAD YOLO MODEL
# =====================================================

model = None

try:

    if MODEL_PATH.exists():

        model = YOLO(str(MODEL_PATH))

        logger.info("YOLO model loaded successfully")
        logger.info("Model classes: %s", model.names)

    else:

        logger.warning("YOLO model not found: %s", MODEL_PATH)

except Exception:

    logger.exception("YOLO model loading failed")


# =====================================================
# 5. HOME AND HEALTH
# =====================================================

@app.get("/")
def home():

    return {
        "application": "INSURE.AI",
        "status": "running",
        "version": "2.0.0"
    }


@app.get("/health")
def health():

    return {
        "api": "running",
        "yolo_loaded": model is not None,
        "ollama_model": OLLAMA_MODEL,
        "ollama_url_configured": bool(OLLAMA_URL),
        "database": "connected"
    }


# =====================================================
# 6. IMAGE OUTPUT ENDPOINT
# =====================================================

@app.get("/outputs/{filename}")
def get_output(filename: str):

    # Prevent directory traversal.
    if Path(filename).name != filename:
        raise HTTPException(400, "Invalid filename")

    file_path = OUTPUT_DIR / filename

    if not file_path.is_file():
        raise HTTPException(404, "Image not found")

    return FileResponse(
        file_path,
        media_type="image/jpeg"
    )


# =====================================================
# 7. VEHICLE DAMAGE SEGMENTATION
# =====================================================

@app.post("/detect-damage")
async def detect_damage(
    file: UploadFile = File(...),
    confidence: float = Form(0.25, ge=0.05, le=1.0)
):

    if model is None:
        raise HTTPException(503, "YOLO model is unavailable")

    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(400, "Upload a valid image")

    contents = await file.read(MAX_FILE_SIZE + 1)

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(413, "Image exceeds 15 MB limit")

    if not contents:
        raise HTTPException(400, "Empty image")

    image_id = uuid.uuid4().hex

    image_path = UPLOAD_DIR / f"{image_id}.jpg"

    try:

        # Validate image and obtain original dimensions.
        from io import BytesIO

        image = Image.open(BytesIO(contents)).convert("RGB")

        image_width, image_height = image.size
        total_image_pixels = image_width * image_height

        image.save(image_path, format="JPEG")

        results = model.predict(
            source=str(image_path),
            imgsz=640,
            conf=confidence,
            device="cpu",
            retina_masks=True,
            verbose=False
        )

        result = results[0]

        detections = []

        total_damaged_pixels = 0

        if result.boxes is not None:

            for i, box in enumerate(result.boxes):

                class_id = int(box.cls[0])

                class_name = model.names[class_id]

                score = float(box.conf[0])

                area_pixels = 0
                damage_ratio = 0.0

                if (
                    result.masks is not None
                    and i < len(result.masks.data)
                ):

                    mask = result.masks.data[i]

                    # Calculate mask area.
                    area_pixels = int(mask.sum().item())

                    # Normalize mask to original image dimensions
                    # when its dimensions differ.
                    if tuple(mask.shape) != (image_height, image_width):

                        import cv2

                        mask_array = mask.cpu().numpy().astype(
                            np.uint8
                        )

                        mask_array = cv2.resize(
                            mask_array,
                            (image_width, image_height),
                            interpolation=cv2.INTER_NEAREST
                        )

                        area_pixels = int(mask_array.sum())

                    damage_ratio = (
                        area_pixels / total_image_pixels
                    ) * 100

                total_damaged_pixels += area_pixels

                coordinates = box.xyxy[0].tolist()

                detections.append({

                    "damage_type": class_name,

                    "confidence": round(score, 4),

                    "mask_area_pixels": area_pixels,

                    "damage_area_percentage_of_image": round(
                        damage_ratio, 4
                    ),

                    "bounding_box": [
                        round(float(x), 2)
                        for x in coordinates
                    ]

                })

        # Avoid summing overlapping instances as unique damaged pixels.
        # The summed instance area is an approximate aggregate.
        aggregate_ratio = min(
            100.0,
            (total_damaged_pixels / total_image_pixels) * 100
        )

        annotated_filename = f"annotated_{image_id}.jpg"

        annotated_path = OUTPUT_DIR / annotated_filename

        result.save(filename=str(annotated_path))

        return {

            "status": "success",

            "filename": file.filename,

            "image_width": image_width,

            "image_height": image_height,

            "total_image_pixels": total_image_pixels,

            "total_damages": len(detections),

            "detections": detections,

            "aggregate_damage_area_percentage": round(
                aggregate_ratio, 4
            ),

            "annotated_image_url": f"/outputs/{annotated_filename}"

        }

    except HTTPException:
        raise

    except Exception as e:

        logger.exception("Damage detection failed")

        raise HTTPException(
            500,
            detail=f"Damage detection failed: {str(e)}"
        )

    finally:

        if image_path.exists():
            image_path.unlink(missing_ok=True)


# =====================================================
# 8. INVOICE EXTRACTION
# =====================================================

def extract_invoice_line_items(text):

    line_items = []

    patterns = [
        r"(.+?)\s+(?:Rs\.?|INR|₹)\s*([\d,]+(?:\.\d{1,2})?)",
        r"(.+?)\s+([\d,]+\.\d{2})\s*$"
    ]

    for line in text.splitlines():

        line = line.strip()

        if not line:
            continue

        for pattern in patterns:

            match = re.search(
                pattern,
                line,
                re.IGNORECASE
            )

            if match:

                try:

                    amount = float(
                        match.group(2).replace(",", "")
                    )

                    line_items.append({

                        "description": match.group(1).strip(),

                        "amount": amount

                    })

                    break

                except ValueError:
                    continue

    return line_items


def run_paddle_ocr(document):

    """
    Optional OCR fallback for scanned PDFs.

    Requires PaddleOCR and a compatible PaddlePaddle installation.
    """

    try:

        from paddleocr import PaddleOCR

        import tempfile

        ocr = PaddleOCR(
            use_angle_cls=True,
            lang="en"
        )

        extracted = []

        for page in document:

            pix = page.get_pixmap(
                matrix=pymupdf.Matrix(2, 2),
                alpha=False
            )

            with tempfile.NamedTemporaryFile(
                suffix=".png",
                delete=False
            ) as temp:

                temp_path = Path(temp.name)

            try:

                pix.save(str(temp_path))

                result = ocr.ocr(
                    str(temp_path),
                    cls=True
                )

                for page_result in result or []:

                    for item in page_result or []:

                        if item and len(item) > 1:

                            text = item[1][0]

                            extracted.append(text)

            finally:

                temp_path.unlink(missing_ok=True)

        return "\n".join(extracted)

    except Exception as e:

        logger.exception("PaddleOCR unavailable: %s", e)

        return ""


@app.post("/extract-invoice")
async def extract_invoice(
    file: UploadFile = File(...)
):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Upload a PDF invoice")

    contents = await file.read(MAX_FILE_SIZE + 1)

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(413, "PDF exceeds 15 MB limit")

    if not contents:
        raise HTTPException(400, "Empty PDF")

    pdf_path = UPLOAD_DIR / f"{uuid.uuid4().hex}.pdf"

    pdf_path.write_bytes(contents)

    try:

        document = pymupdf.open(str(pdf_path))

        extracted_text = "\n".join(
            page.get_text()
            for page in document
        )

        extraction_method = "PyMuPDF"

        # Scanned PDF fallback.
        if not extracted_text.strip():

            extracted_text = run_paddle_ocr(document)

            extraction_method = (
                "PaddleOCR"
                if extracted_text.strip()
                else "OCR unavailable or no text detected"
            )

        document.close()

        line_items = extract_invoice_line_items(
            extracted_text
        )

        total_amount = round(
            sum(item["amount"] for item in line_items),
            2
        )

        return {

            "status": "success",

            "filename": file.filename,

            "extracted_text": extracted_text,

            "line_items": line_items,

            "invoice_total_from_parsed_items": total_amount,

            "extraction_method": extraction_method,

            "ocr_status": (
                "Text extracted successfully"
                if extracted_text.strip()
                else "No text extracted"
            )

        }

    except Exception as e:

        logger.exception("Invoice extraction failed")

        raise HTTPException(
            500,
            detail=f"Invoice extraction failed: {str(e)}"
        )

    finally:

        pdf_path.unlink(missing_ok=True)


# =====================================================
# 9. AI CLAIM AUDIT
# =====================================================

@app.post("/audit")
def audit_claim(data: dict):

    damage_data = data.get("damage", [])

    invoice_data = data.get("invoice", [])

    if not isinstance(damage_data, list):
        raise HTTPException(400, "Damage must be a list")

    if not isinstance(invoice_data, list):
        raise HTTPException(400, "Invoice must be a list")

    if not damage_data or not invoice_data:

        raise HTTPException(
            400,
            "Both damage and invoice information are required"
        )

    damage_summary = json.dumps(
        damage_data,
        ensure_ascii=False
    )

    invoice_summary = json.dumps(
        invoice_data,
        ensure_ascii=False
    )

    prompt = f"""
You are INSURE.AI, an insurance claim audit assistant.

Analyze the provided vehicle damage segmentation data
and mechanic invoice line items.

DAMAGE DATA:
{damage_summary}

INVOICE DATA:
{invoice_summary}

Your tasks:

1. Identify the detected damage types.
2. Identify the repair services billed.
3. Compare the visual evidence with the billed repairs.
4. Identify possible overcharging or unsupported repair work.
5. Explain uncertainty and missing evidence.

IMPORTANT:
- Never claim fraud is proven.
- Never invent market prices.
- Do not assume that an image shows the entire vehicle.
- A damage area ratio alone does not establish repair cost.
- Do not assume a replacement is unnecessary without sufficient evidence.
- Recommend human review when evidence is insufficient.
- Risk score is a review-priority score, NOT probability of fraud.

Return ONLY valid JSON:

{{
  "claim_fraud_risk": "LOW",
  "risk_score": 0,
  "visual_damage_type": "description",
  "billed_repair": "description",
  "cost_discrepancy_delta": null,
  "rationale": "explanation",
  "evidence": [],
  "manual_review_required": true
}}

Use LOW, MEDIUM or HIGH for claim_fraud_risk.
Use a number from 0 to 100 for risk_score.
Use null for cost_discrepancy_delta if it cannot be established
from the supplied evidence.
"""

    try:

        response = requests.post(

            OLLAMA_URL,

            json={

                "model": OLLAMA_MODEL,

                "prompt": prompt,

                "stream": False,

                "format": "json"

            },

            timeout=OLLAMA_TIMEOUT

        )

        response.raise_for_status()

        raw_response = response.json()["response"]

        audit_result = json.loads(raw_response)

        # Validate the response.
        allowed_risks = ["LOW", "MEDIUM", "HIGH"]

        risk = str(
            audit_result.get("claim_fraud_risk", "MEDIUM")
        ).upper()

        if risk not in allowed_risks:
            risk = "MEDIUM"

        try:

            risk_score = int(
                audit_result.get("risk_score", 50)
            )

        except (ValueError, TypeError):

            risk_score = 50

        risk_score = max(0, min(100, risk_score))

        delta = audit_result.get(
            "cost_discrepancy_delta"
        )

        if delta is not None:

            try:

                delta = round(float(delta), 2)

            except (ValueError, TypeError):

                delta = None

        audit_result["claim_fraud_risk"] = risk

        audit_result["risk_score"] = risk_score

        audit_result["cost_discrepancy_delta"] = delta

        audit_result["manual_review_required"] = (
            bool(audit_result.get("manual_review_required", True))
            or risk == "HIGH"
        )

        audit_id = uuid.uuid4().hex

        final_result = {

            "status": "success",

            "audit_id": audit_id,

            "audit": audit_result

        }

        save_audit(audit_id, final_result)

        return final_result

    except requests.RequestException as e:

        raise HTTPException(
            503,
            detail=(
                "Cannot connect to Ollama. "
                "Check OLLAMA_URL and ensure the Ollama service is reachable."
            )
        )

    except (ValueError, KeyError, TypeError) as e:

        logger.exception("Invalid AI response")

        raise HTTPException(
            500,
            detail=f"Invalid AI response: {str(e)}"
        )


# =====================================================
# 10. AUDIT HISTORY
# =====================================================

@app.get("/audit-history")
def audit_history():

    with sqlite3.connect(DB_PATH) as conn:

        rows = conn.execute("""
            SELECT id, created_at, result
            FROM audits
            ORDER BY created_at DESC
        """).fetchall()

    history = []

    for row in rows:

        history.append({

            "audit_id": row[0],

            "created_at": row[1],

            "result": json.loads(row[2])

        })

    return {

        "total_audits": len(history),

        "history": history

    }


@app.get("/audit-history/{audit_id}")
def get_audit(audit_id: str):

    with sqlite3.connect(DB_PATH) as conn:

        row = conn.execute(
            "SELECT result FROM audits WHERE id = ?",
            (audit_id,)
        ).fetchone()

    if row is None:
        raise HTTPException(404, "Audit not found")

    return json.loads(row[0])