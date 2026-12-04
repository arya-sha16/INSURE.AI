import json
from pathlib import Path

import requests
import streamlit as st

API_BASE = st.secrets.get(
    "API_BASE",
    "http://127.0.0.1:8000"
).rstrip("/")
TIMEOUT = 240

st.set_page_config(
    page_title="INSURE.AI | Vehicle Claim Audit",
    page_icon="🚘",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root { color-scheme: dark; }
.stApp { background:#090a0c; color:#f4f5f7; font-family:Inter,sans-serif; }
[data-testid="stHeader"] { background:#090a0c; }
.block-container { max-width:1600px; padding-top:1.5rem; padding-bottom:2rem; }
[data-testid="stSidebar"] { background:#111216; border-right:1px solid #292a30; }
[data-testid="stSidebar"] .block-container { padding-top:2rem; }
h1,h2,h3,p,label { color:#f4f5f7; }
h1 { letter-spacing:-1px; }
.small-muted { color:#999da7; font-size:12px; }
.brand { font-size:14px; font-weight:800; letter-spacing:2px; color:#f5f6f8; }
.hero-kicker { color:#7f9cff; font-size:11px; font-weight:700; letter-spacing:1.8px; }
div[data-testid="stMetric"] { background:#17191e; border:1px solid #2a2d35; padding:14px; border-radius:12px; }
div[data-testid="stMetric"] label { color:#aeb3bf; }
div[data-testid="stMetric"] [data-testid="stMetricValue"] { color:#fff; }
div[data-testid="stFileUploader"] { background:#14161b; border:1px dashed #454b59; border-radius:12px; padding:10px; }
div.stButton > button, div.stDownloadButton > button { border-radius:9px; min-height:42px; font-weight:650; }
div.stButton > button[kind="primary"] { background:#3159df; border-color:#3159df; }
div[data-testid="stExpander"] { background:#15171c; border:1px solid #2a2d35; border-radius:10px; }
hr { border-color:#292c33; }
</style>
""", unsafe_allow_html=True)


def api_health():
    try:
        response = requests.get(f"{API_BASE}/health", timeout=4)
        response.raise_for_status()
        return response.json(), None
    except requests.RequestException as exc:
        return None, str(exc)


def upload_file(endpoint, uploaded, mime):
    return requests.post(
        f"{API_BASE}{endpoint}",
        files={"file": (uploaded.name, uploaded.getvalue(), mime)},
        timeout=TIMEOUT,
    )


def detail(response):
    try:
        return response.json().get("detail", response.text)
    except Exception:
        return response.text


# Sidebar
with st.sidebar:
    st.markdown('<div class="brand">◉ INSURE.AI</div>', unsafe_allow_html=True)
    st.markdown("## 🚘 Claim workspace")
    st.caption("Morph_Coders · GLA University")
    st.divider()
    page = st.radio(
        "NAVIGATION",
        ["Damage assessment", "Claim documents", "AI claim audit", "Audit history", "Settings"],
        label_visibility="visible",
    )
    st.divider()
    st.markdown("### System status")
    health, health_error = api_health()
    if health:
        st.success("API connected")
        st.caption("YOLO: " + ("Loaded" if health.get("yolo_loaded") else "Not loaded"))
        st.caption("Local AI: " + str(health.get("ollama_model", "Unknown")))
    else:
        st.error("API disconnected")
        st.caption("FastAPI health check failed.")
        st.code("http://127.0.0.1:8000/health")
    st.divider()
    st.caption("PRIVATE · LOCAL PROCESSING")
    st.caption("AI output supports human review; it does not prove fraud.")


# Shared title
st.markdown('<div class="hero-kicker">INSURANCE FORENSICS WORKSPACE</div>', unsafe_allow_html=True)
st.title({
    "Damage assessment": "Vehicle damage assessment",
    "Claim documents": "Repair invoice extraction",
    "AI claim audit": "AI claim cross-audit",
    "Audit history": "Audit history",
    "Settings": "System settings",
}[page])
st.caption("Computer vision · Invoice intelligence · Local language model · Human review")

if page == "Damage assessment":
    damages = st.session_state.get("damage_results", [])
    total_damages = sum(int(x.get("total_damages", 0) or 0) for x in damages)
    invoice_data = st.session_state.get("invoice_result")
    audit_data = st.session_state.get("audit_result", {})

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Claim amount", "—", "Extract from invoice")
    m2.metric("Detected damage", total_damages)
    m3.metric("Invoice status", "Extracted" if invoice_data else "Pending")
    m4.metric("AI review", audit_data.get("claim_fraud_risk", "Pending"))

    st.divider()
    left, right = st.columns([1.65, 1], gap="large")

    with left:
        st.subheader("01 · Vehicle inspection")
        st.caption("Upload one or more clear vehicle photographs. YOLOv8-seg will identify visible damage.")
        confidence = st.slider("Detection confidence threshold", 0.10, 0.90, 0.25, 0.05)
        photos = st.file_uploader(
            "Vehicle photographs",
            type=["jpg", "jpeg", "png"],
            accept_multiple_files=True,
            key="damage_photos",
        )

        if photos:
            preview_cols = st.columns(min(3, len(photos)))
            for index, photo in enumerate(photos[:3]):
                with preview_cols[index]:
                    st.image(photo, caption=photo.name, use_container_width=True)
            if len(photos) > 3:
                st.caption(f"{len(photos) - 3} more image(s) selected.")

        if st.button("Run YOLOv8 damage detection", type="primary", use_container_width=True, disabled=not photos):
            collected = []
            progress = st.progress(0)
            for index, photo in enumerate(photos):
                try:
                    response = requests.post(
                        f"{API_BASE}/detect-damage",
                        files={"file": (photo.name, photo.getvalue(), photo.type or "image/jpeg")},
                        data={"confidence": str(confidence)},
                        timeout=TIMEOUT,
                    )
                    if response.ok:
                        collected.append({"image_name": photo.name, **response.json()})
                    else:
                        st.error(f"{photo.name}: {detail(response)}")
                except requests.RequestException as exc:
                    st.error(f"{photo.name}: {exc}")
                progress.progress((index + 1) / len(photos))
            st.session_state["damage_results"] = collected
            st.success(f"Analysis finished. {sum(x.get('total_damages', 0) for x in collected)} damage instance(s) detected.")
            st.rerun()

        st.subheader("Detection results")
        if damages:
            for result in damages:
                with st.expander(result.get("image_name", "Image result"), expanded=True):
                    st.metric("Damage instances", result.get("total_damages", 0))
                    detections = result.get("detections", [])
                    if detections:
                        st.dataframe(detections, use_container_width=True, hide_index=True)
                    else:
                        st.info("No damage instances were returned for this image.")
                    annotated_url = result.get("annotated_image_url")

                    if annotated_url:
                        try:
                            image_response = requests.get(
                                f"{API_BASE}{annotated_url}",
                                timeout=TIMEOUT
                            )
                            image_response.raise_for_status()

                            st.image(
                                image_response.content,
                                caption="YOLOv8 annotated output",
                                use_container_width=True
                            )
                        except requests.RequestException as exc:
                            st.warning(f"Could not load annotated image: {exc}")
        else:
            st.info("No analysis yet. Upload vehicle photos and run damage detection.")

    with right:
        st.subheader("02 · Claim information")
        claim_id = st.text_input("Claim reference", value=st.session_state.get("claim_id", "CLAIM-NEW"))
        vehicle = st.text_input("Vehicle make / model / year", placeholder="e.g. Hyundai i20, 2022")
        registration = st.text_input("Registration number", placeholder="e.g. UP-XX-AB-1234")
        st.session_state["claim_meta"] = {
            "claim_id": claim_id,
            "vehicle": vehicle,
            "registration": registration,
        }
        st.divider()
        st.subheader("03 · Mechanic repair invoice")
        invoice = st.file_uploader("Upload repair estimate PDF", type=["pdf"], key="damage_invoice")
        if invoice and st.button("Extract invoice with backend", use_container_width=True):
            with st.spinner("Extracting invoice text and line items..."):
                try:
                    response = upload_file("/extract-invoice", invoice, "application/pdf")
                    if response.ok:
                        st.session_state["invoice_result"] = response.json()
                        st.success("Invoice extraction completed.")
                        st.rerun()
                    else:
                        st.error(detail(response))
                except requests.RequestException as exc:
                    st.error(str(exc))

        extracted = st.session_state.get("invoice_result")
        if extracted:
            st.success(extracted.get("ocr_status", "Invoice available"))
            if extracted.get("line_items"):
                st.dataframe(extracted["line_items"], use_container_width=True, hide_index=True)
            with st.expander("View extracted invoice text"):
                st.text(extracted.get("extracted_text", "No text returned."))

    st.divider()
    st.subheader("04 · Cross-audit claim")
    st.write("Compare the detected damage evidence with the extracted repair items using the local Qwen model.")
    if st.button("Generate AI claim risk assessment", type="primary", use_container_width=True):
        current_damage = st.session_state.get("damage_results", [])
        current_invoice = st.session_state.get("invoice_result")
        if not current_damage or not current_invoice:
            st.warning("Complete damage detection and invoice extraction first.")
        else:
            payload = {
                "damage": [
                    {"image_name": item.get("image_name"), "detections": item.get("detections", [])}
                    for item in current_damage
                ],
                "invoice": current_invoice.get("line_items", []),
            }
            with st.spinner("Qwen is reviewing the claim evidence..."):
                try:
                    response = requests.post(f"{API_BASE}/audit", json=payload, timeout=TIMEOUT)
                    if response.ok:
                        st.session_state["audit_result"] = response.json().get("audit", {})
                        st.rerun()
                    else:
                        st.error(detail(response))
                except requests.RequestException as exc:
                    st.error(f"Audit request failed: {exc}")

    audit = st.session_state.get("audit_result")
    if audit:
        risk = str(audit.get("claim_fraud_risk", "NOT ASSESSED")).upper()
        if risk == "HIGH":
            st.error(f"Risk level: {risk} — manual investigation recommended")
        elif risk == "MEDIUM":
            st.warning(f"Risk level: {risk} — verify repair estimate")
        else:
            st.info(f"Risk level: {risk}")
        a, b = st.columns(2)
        a.metric("Risk score", audit.get("risk_score", "Not supplied"))
        b.metric("Manual review required", str(audit.get("manual_review_required", "Not supplied")))
        st.write(audit.get("rationale", "No explanation returned."))
        report = {
            "claim": st.session_state.get("claim_meta", {}),
            "damage_results": st.session_state.get("damage_results", []),
            "invoice_result": st.session_state.get("invoice_result"),
            "audit_result": audit,
            "disclaimer": "AI-generated decision support only. A risk score is not proof of fraud and must not automatically reject a claim.",
        }
        st.download_button(
            "Download complete claim audit (JSON)",
            data=json.dumps(report, indent=2, ensure_ascii=False),
            file_name="insure_ai_claim_audit.json",
            mime="application/json",
            use_container_width=True,
        )

elif page == "Claim documents":
    st.subheader("Repair invoice document")
    pdf = st.file_uploader("Upload mechanic invoice PDF", type=["pdf"], key="documents_pdf")
    if pdf and st.button("Extract invoice details", type="primary"):
        with st.spinner("Processing PDF..."):
            try:
                response = upload_file("/extract-invoice", pdf, "application/pdf")
                if response.ok:
                    st.session_state["invoice_result"] = response.json()
                    st.success("Extraction complete.")
                else:
                    st.error(detail(response))
            except requests.RequestException as exc:
                st.error(str(exc))
    data = st.session_state.get("invoice_result")
    if data:
        st.subheader("Extracted line items")
        st.dataframe(data.get("line_items", []), use_container_width=True, hide_index=True)
        st.text_area("Extracted document text", data.get("extracted_text", ""), height=260)

elif page == "AI claim audit":
    st.subheader("Evidence cross-check")
    st.write("The audit uses the latest saved damage detections and invoice extraction from this Streamlit session.")
    if st.button("Run local Qwen audit", type="primary"):
        damage_data = st.session_state.get("damage_results", [])
        invoice_data = st.session_state.get("invoice_result")
        if not damage_data or not invoice_data:
            st.warning("Run damage detection and extract an invoice first on the Damage assessment page.")
        else:
            payload = {
                "damage": [{"image_name": x.get("image_name"), "detections": x.get("detections", [])} for x in damage_data],
                "invoice": invoice_data.get("line_items", []),
            }
            try:
                with st.spinner("Calling local Qwen model..."):
                    response = requests.post(f"{API_BASE}/audit", json=payload, timeout=TIMEOUT)
                if response.ok:
                    st.session_state["audit_result"] = response.json().get("audit", {})
                    st.success("Audit completed.")
                else:
                    st.error(detail(response))
            except requests.RequestException as exc:
                st.error(str(exc))
    audit = st.session_state.get("audit_result")
    if audit:
        st.json(audit)

elif page == "Audit history":
    st.subheader("Saved claim audits")

    try:
        response = requests.get(
            f"{API_BASE}/audit-history",
            timeout=TIMEOUT
        )
        response.raise_for_status()

        history_data = response.json()
        history = history_data.get("history", [])

        st.metric("Total saved audits", history_data.get("total_audits", 0))

        if history:
            for item in history:
                audit_id = item.get("audit_id", "Unknown ID")
                created_at = item.get("created_at", "Unknown date")

                with st.expander(f"Audit: {audit_id} | {created_at}"):
                    st.json(item.get("result", {}))
        else:
            st.info("No saved audits yet.")

    except requests.RequestException as exc:
        st.error(f"Could not load audit history: {exc}")

else:
    st.subheader("Application configuration")
    st.write("**FastAPI endpoint**")
    st.code(API_BASE)
    st.write("**Segmentation model**")
    st.code("models/cardd_yolov8n_seg_final.pt")
    st.write("**Local language model**")
    st.code("Ollama · qwen2.5:3b")
    st.write("**Runtime**")
    st.code("Streamlit frontend · FastAPI backend · ONNX Runtime packages installed")
    if health:
        st.success("Backend health check passed.")
    else:
        st.error(f"Backend health check failed: {health_error}")

st.divider()
st.caption("INSURE.AI · Morph_Coders · GLA University · Human-in-the-loop claim assessment")
