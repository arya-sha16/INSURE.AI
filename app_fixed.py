import html
import json
import re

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

# ----------------------------------------------------------------------------
# Theme
# ----------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap');
:root{
  --bg:#060912; --surface:rgba(15,21,36,.72); --surface-2:rgba(255,255,255,.035);
  --line:rgba(148,163,184,.16); --text:#e7eefb; --muted:#8c9ab4; --faint:#5b6881;
  --cyan:#22d3ee; --violet:#8b5cf6; --ok:#34d399; --warn:#fbbf24; --bad:#f87171;
  --grad:linear-gradient(135deg,#22d3ee,#6366f1 55%,#a855f7);
}
html, body, .stApp, [class*="css"] { font-family:'Inter',system-ui,sans-serif; }
.stApp{
  color:var(--text);
  background:
    radial-gradient(900px 520px at 18% -8%, rgba(59,130,246,.20), transparent 60%),
    radial-gradient(700px 520px at 100% 28%, rgba(124,58,237,.16), transparent 60%),
    radial-gradient(600px 400px at 40% 100%, rgba(8,145,178,.12), transparent 60%),
    var(--bg);
}
[data-testid="stHeader"]{ background:transparent; }
footer{ visibility:hidden; }
.block-container{ max-width:1500px; padding:2rem 2.5rem 3rem; }
h1,h2,h3,p,label,span{ color:inherit; }
::selection{ background:rgba(34,211,238,.3); }

/* ---- sidebar ---- */
[data-testid="stSidebar"]{
  background:rgba(8,12,22,.88); backdrop-filter:blur(18px);
  border-right:1px solid var(--line);
}
[data-testid="stSidebar"] .block-container{ padding-top:1.6rem; }
.brand-row{ display:flex; align-items:center; gap:12px; padding-bottom:14px; }
.logo{
  width:42px; height:42px; border-radius:12px; background:var(--grad);
  display:grid; place-items:center; font-size:21px;
  box-shadow:0 0 24px -2px rgba(99,102,241,.7);
}
.brand-name{ font-weight:800; letter-spacing:.4px; font-size:17px; line-height:1.15; }
.brand-sub{ font-size:12px; color:var(--muted); }
.nav-label{ font-size:11px; font-weight:600; letter-spacing:.14em; color:var(--faint); margin:6px 0 2px; }
[data-testid="stSidebar"] [role="radiogroup"]{ gap:4px; }
[data-testid="stSidebar"] [role="radiogroup"] label{
  padding:10px 12px; border-radius:12px; width:100%;
  border:1px solid transparent; transition:.18s; cursor:pointer;
}
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child{ display:none; }
[data-testid="stSidebar"] [role="radiogroup"] label p{ color:var(--muted); font-weight:500; font-size:14px; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover{ background:var(--surface-2); }
[data-testid="stSidebar"] [role="radiogroup"] label:hover p{ color:var(--text); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){
  background:linear-gradient(90deg,rgba(34,211,238,.16),rgba(139,92,246,.10));
  border-color:rgba(34,211,238,.28);
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p{ color:#fff; font-weight:600; }
[data-testid="stSidebar"] hr{ margin:14px 0; }
.status-title{ font-size:15px; font-weight:700; margin-bottom:8px; }

/* ---- pills ---- */
.pill{
  display:inline-flex; align-items:center; gap:8px; padding:7px 14px; border-radius:999px;
  font-size:13px; font-weight:600; border:1px solid var(--line); background:var(--surface-2);
}
.pill i{ width:8px; height:8px; border-radius:50%; background:var(--faint); display:inline-block; }
.pill.ok{ color:var(--ok); border-color:rgba(52,211,153,.35); background:rgba(52,211,153,.08); }
.pill.ok i{ background:var(--ok); box-shadow:0 0 10px var(--ok); }
.pill.bad{ color:var(--bad); border-color:rgba(248,113,113,.35); background:rgba(248,113,113,.08); }
.pill.bad i{ background:var(--bad); box-shadow:0 0 10px var(--bad); }
.chip{
  display:inline-block; padding:4px 11px; margin:0 6px 6px 0; border-radius:999px;
  font-size:12px; font-weight:600; color:var(--text); background:var(--surface-2); border:1px solid var(--line);
}
.chip b{ color:var(--cyan); font-family:'JetBrains Mono',monospace; margin-left:6px; }

/* ---- hero ---- */
.kicker{ color:var(--cyan); font-size:11px; font-weight:700; letter-spacing:.2em; }
.hero-title{
  font-size:40px; font-weight:800; letter-spacing:-1.2px; line-height:1.1; margin:6px 0 8px;
  background:linear-gradient(90deg,#fff 30%,#a5b4fc); -webkit-background-clip:text; background-clip:text; color:transparent;
}
.hero-sub{ color:var(--muted); font-size:14px; margin-bottom:22px; }

/* ---- stat cards ---- */
.stat{
  background:var(--surface); border:1px solid var(--line); border-radius:18px; padding:18px 20px;
  backdrop-filter:blur(14px); min-height:128px; position:relative; overflow:hidden;
}
.stat::before{ content:""; position:absolute; left:0; top:0; right:0; height:2px; background:var(--grad); opacity:.55; }
.stat.ok::before{ background:var(--ok); opacity:.9; }
.stat.warn::before{ background:var(--warn); opacity:.9; }
.stat.bad::before{ background:var(--bad); opacity:.9; }
.stat-l{ color:var(--muted); font-size:13px; font-weight:500; }
.stat-v{ font-size:30px; font-weight:800; letter-spacing:-.5px; margin:6px 0 2px; line-height:1.15; }
.stat.ok .stat-v{ color:var(--ok); } .stat.warn .stat-v{ color:var(--warn); } .stat.bad .stat-v{ color:var(--bad); }
.stat-s{ color:var(--faint); font-size:12px; }

/* ---- pipeline ---- */
.pipe{ display:grid; grid-template-columns:repeat(3,1fr); gap:14px; margin:18px 0 8px; }
.step{
  display:flex; align-items:center; gap:14px; padding:14px 16px; border-radius:16px;
  background:var(--surface-2); border:1px solid var(--line);
}
.step .dot{
  width:34px; height:34px; border-radius:10px; display:grid; place-items:center; flex:none;
  background:rgba(148,163,184,.10); color:var(--muted); font-weight:700; font-size:14px;
}
.step b{ display:block; font-size:14px; } .step span{ font-size:12px; color:var(--muted); }
.step em{ margin-left:auto; font-style:normal; font-size:10.5px; letter-spacing:.14em; font-weight:700; color:var(--faint); }
.step.done{ border-color:rgba(52,211,153,.35); background:rgba(52,211,153,.06); }
.step.done .dot{ background:rgba(52,211,153,.18); color:var(--ok); }
.step.done em{ color:var(--ok); }
.step.next{ border-color:rgba(34,211,238,.4); background:rgba(34,211,238,.06); }
.step.next .dot{ background:rgba(34,211,238,.18); color:var(--cyan); }
.step.next em{ color:var(--cyan); }

/* ---- section cards ---- */
[class*="st-key-card"]{
  background:var(--surface); border:1px solid var(--line) !important; border-radius:20px !important;
  padding:6px 8px; backdrop-filter:blur(14px);
}
.sec{ display:flex; align-items:center; gap:12px; margin:4px 0 12px; }
.sec-n{
  width:34px; height:34px; border-radius:10px; display:grid; place-items:center; flex:none;
  background:rgba(34,211,238,.10); border:1px solid rgba(34,211,238,.28);
  color:var(--cyan); font-family:'JetBrains Mono',monospace; font-weight:600; font-size:13px;
}
.sec-t{ font-size:19px; font-weight:700; letter-spacing:-.2px; line-height:1.2; }
.sec-s{ font-size:13px; color:var(--muted); margin-top:1px; }
.empty{
  padding:18px; border-radius:14px; border:1px dashed var(--line); color:var(--muted);
  text-align:center; font-size:14px; background:var(--surface-2);
}

/* ---- risk banner ---- */
.risk{
  display:flex; align-items:center; gap:22px; padding:20px 24px; border-radius:18px;
  border:1px solid var(--line); background:var(--surface-2); margin:6px 0 14px;
}
.risk .score{ font-family:'JetBrains Mono',monospace; font-size:44px; font-weight:600; line-height:1; }
.risk .score small{ font-size:14px; color:var(--muted); margin-left:4px; }
.risk .lvl{ font-size:11px; letter-spacing:.16em; font-weight:700; }
.risk .msg{ color:var(--muted); font-size:14px; margin-top:2px; }
.risk .bar{ height:8px; border-radius:99px; background:rgba(255,255,255,.07); margin-top:10px; overflow:hidden; width:260px; max-width:100%; }
.risk .bar i{ display:block; height:100%; border-radius:99px; }
.risk.HIGH{ border-color:rgba(248,113,113,.4); background:rgba(248,113,113,.07); }
.risk.MEDIUM{ border-color:rgba(251,191,36,.4); background:rgba(251,191,36,.06); }
.risk.LOW{ border-color:rgba(52,211,153,.4); background:rgba(52,211,153,.06); }
.risk.HIGH .score,.risk.HIGH .lvl{ color:var(--bad); } .risk.HIGH .bar i{ background:var(--bad); }
.risk.MEDIUM .score,.risk.MEDIUM .lvl{ color:var(--warn); } .risk.MEDIUM .bar i{ background:var(--warn); }
.risk.LOW .score,.risk.LOW .lvl{ color:var(--ok); } .risk.LOW .bar i{ background:var(--ok); }
.finding{
  padding:12px 14px; border-radius:12px; margin-bottom:8px; border:1px solid var(--line);
  border-left:3px solid var(--ok); background:var(--surface-2);
}
.finding.warn{ border-left-color:var(--warn); } .finding.bad{ border-left-color:var(--bad); }
.finding b{ display:block; font-size:14px; } .finding span{ color:var(--muted); font-size:13px; }

/* ---- native widgets ---- */
div[data-testid="stFileUploader"] section{
  background:rgba(255,255,255,.025); border:1px dashed rgba(148,163,184,.35); border-radius:14px;
}
div[data-testid="stFileUploader"] section:hover{ border-color:var(--cyan); }
div[data-baseweb="input"], div[data-baseweb="base-input"]{ background:rgba(6,9,18,.6) !important; border-radius:12px !important; }
div[data-baseweb="input"] input{ color:var(--text); }
div.stButton > button, div.stDownloadButton > button{
  border-radius:12px; min-height:44px; font-weight:650; border:1px solid var(--line);
  background:var(--surface-2); color:var(--text); transition:.18s;
}
div.stButton > button:hover, div.stDownloadButton > button:hover{ border-color:var(--cyan); color:#fff; transform:translateY(-1px); }
button[kind="primary"], button[data-testid="stBaseButton-primary"]{
  background:var(--grad) !important; border:none !important; color:#fff !important;
  box-shadow:0 8px 24px -8px rgba(99,102,241,.7);
}
button[kind="primary"]:disabled, button[data-testid="stBaseButton-primary"]:disabled{ opacity:.45; box-shadow:none; }
div[data-testid="stExpander"]{ background:var(--surface-2); border:1px solid var(--line); border-radius:14px; }
div[data-testid="stMetric"]{ background:var(--surface-2); border:1px solid var(--line); padding:14px; border-radius:14px; }
div[data-testid="stDataFrame"]{ border:1px solid var(--line); border-radius:12px; overflow:hidden; }
div[data-testid="stSlider"] [role="slider"]{ background:var(--cyan); }
hr{ border-color:var(--line); }
.foot{ color:var(--faint); font-size:12px; text-align:center; margin-top:10px; }
@media (max-width:900px){ .pipe{ grid-template-columns:1fr; } .hero-title{ font-size:30px; } .block-container{ padding:1.2rem; } }
</style>
""", unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Helpers (API + formatting)
# ----------------------------------------------------------------------------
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


def esc(value):
    return html.escape(str(value))


def to_number(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"-?\d[\d,]*\.?\d*", str(value))
    if match:
        try:
            return float(match.group(0).replace(",", ""))
        except ValueError:
            return None
    return None


def inr(value):
    number = to_number(value)
    return "—" if number is None else f"₹{number:,.0f}"


def pretty(value):
    return str(value or "Unknown").replace("_", " ").replace("-", " ").title()


def invoice_total(invoice):
    if not invoice:
        return None
    parsed = to_number(invoice.get("invoice_total_from_parsed_items"))
    if parsed is not None:
        return parsed
    amounts = [to_number(item.get("amount")) for item in invoice.get("line_items", []) if isinstance(item, dict)]
    amounts = [a for a in amounts if a is not None]
    return sum(amounts) if amounts else None


# ----------------------------------------------------------------------------
# Helpers (UI blocks)
# ----------------------------------------------------------------------------
def card(key):
    """Bordered container; gets a CSS hook (st-key-card_*) on Streamlit >= 1.39."""
    try:
        return st.container(border=True, key=f"card_{key}")
    except TypeError:
        return st.container(border=True)


def section(num, title, sub=""):
    sub_html = f'<div class="sec-s">{esc(sub)}</div>' if sub else ""
    st.markdown(
        f'<div class="sec"><div class="sec-n">{esc(num)}</div>'
        f'<div><div class="sec-t">{esc(title)}</div>{sub_html}</div></div>',
        unsafe_allow_html=True,
    )


def stat_card(label, value, sub="", tone=""):
    st.markdown(
        f'<div class="stat {tone}"><div class="stat-l">{esc(label)}</div>'
        f'<div class="stat-v">{esc(value)}</div><div class="stat-s">{esc(sub)}</div></div>',
        unsafe_allow_html=True,
    )


def empty_state(text):
    st.markdown(f'<div class="empty">{esc(text)}</div>', unsafe_allow_html=True)


def pipeline(done_flags):
    steps = [
        ("1", "Vehicle inspection", "YOLOv8-seg damage detection"),
        ("2", "Invoice extraction", "Repair estimate line items"),
        ("3", "AI cross-audit", "Local Qwen risk review"),
    ]
    first_open = next((i for i, d in enumerate(done_flags) if not d), None)
    out = []
    for i, (num, title, sub) in enumerate(steps):
        if done_flags[i]:
            cls, label, mark = "done", "DONE", "✓"
        elif i == first_open:
            cls, label, mark = "next", "NEXT", num
        else:
            cls, label, mark = "", "WAITING", num
        out.append(
            f'<div class="step {cls}"><div class="dot">{mark}</div>'
            f'<div><b>{title}</b><span>{sub}</span></div><em>{label}</em></div>'
        )
    st.markdown(f'<div class="pipe">{"".join(out)}</div>', unsafe_allow_html=True)


def risk_level(audit):
    return str((audit or {}).get("claim_fraud_risk", "")).upper()


def render_audit(audit):
    risk = risk_level(audit) or "NOT ASSESSED"
    css = risk if risk in ("HIGH", "MEDIUM", "LOW") else ""
    messages = {
        "HIGH": "Manual investigation recommended",
        "MEDIUM": "Verify the repair estimate",
        "LOW": "No strong inconsistency found",
    }
    score = to_number(audit.get("risk_score"))
    score_html = (
        f'<div class="score">{score:.0f}<small>/ 100</small></div>' if score is not None else '<div class="score">—</div>'
    )
    bar_html = (
        f'<div class="bar"><i style="width:{max(0, min(100, score)):.0f}%"></i></div>' if score is not None else ""
    )
    st.markdown(
        f'<div class="risk {css}">{score_html}<div><div class="lvl">RISK LEVEL · {esc(risk)}</div>'
        f'<div class="msg">{esc(messages.get(risk, "Review the details below"))}</div>{bar_html}</div></div>',
        unsafe_allow_html=True,
    )

    findings = []
    if audit.get("visual_damage_type"):
        findings.append(("", "Visual damage identified", audit["visual_damage_type"]))
    if audit.get("billed_repair"):
        findings.append(("", "Billed repair summary", audit["billed_repair"]))
    if audit.get("cost_discrepancy_delta") is not None:
        findings.append(("warn", f"Estimated cost discrepancy: {inr(audit['cost_discrepancy_delta'])}",
                         "Review the flagged difference against the garage estimate."))
    evidence = audit.get("evidence")
    if isinstance(evidence, list):
        for note in evidence:
            text = note if isinstance(note, str) else json.dumps(note, ensure_ascii=False)
            findings.append(("bad" if risk == "HIGH" else "warn", "Evidence note", text))
    if audit.get("manual_review_required"):
        findings.append(("warn", "Human adjuster review recommended",
                         "AI output is decision support only and does not prove fraud."))
    for tone, title, text in findings:
        st.markdown(
            f'<div class="finding {tone}"><b>{esc(title)}</b><span>{esc(text)}</span></div>',
            unsafe_allow_html=True,
        )

    if audit.get("rationale"):
        st.write(audit["rationale"])
    with st.expander("Raw audit JSON"):
        st.json(audit)


def render_detections(damages):
    for result in damages:
        detections = result.get("detections", [])
        with st.expander(f"{result.get('image_name', 'Image result')} · {result.get('total_damages', len(detections))} region(s)", expanded=True):
            if detections:
                counts = {}
                for d in detections:
                    label = pretty(d.get("damage_type"))
                    counts[label] = counts.get(label, 0) + 1
                st.markdown(
                    "".join(f'<span class="chip">{esc(k)}<b>{v}</b></span>' for k, v in counts.items()),
                    unsafe_allow_html=True,
                )
                rows = []
                for d in detections:
                    conf = to_number(d.get("confidence")) or 0
                    rows.append({
                        "Damage type": pretty(d.get("damage_type")),
                        "Confidence": conf * 100 if conf <= 1 else conf,
                        "Area % of image": d.get("damage_area_percentage_of_image"),
                        "Mask pixels": d.get("mask_area_pixels"),
                    })
                st.dataframe(
                    rows,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Confidence": st.column_config.ProgressColumn(
                            "Confidence", min_value=0, max_value=100, format="%.0f%%"
                        )
                    },
                )
            else:
                st.info("No damage instances were returned for this image.")

            annotated_url = result.get("annotated_image_url")
            if annotated_url:
                try:
                    image_response = requests.get(f"{API_BASE}{annotated_url}", timeout=TIMEOUT)
                    image_response.raise_for_status()
                    st.image(image_response.content, caption="YOLOv8 annotated output", use_container_width=True)
                except requests.RequestException as exc:
                    st.warning(f"Could not load annotated image: {exc}")


def run_audit():
    """Call /audit with the stored damage + invoice results. Returns True on success."""
    damage_data = st.session_state.get("damage_results", [])
    invoice_data = st.session_state.get("invoice_result")
    if not damage_data or not invoice_data:
        st.warning("Complete damage detection and invoice extraction first.")
        return False
    payload = {
        "damage": [
            {"image_name": item.get("image_name"), "detections": item.get("detections", [])}
            for item in damage_data
        ],
        "invoice": invoice_data.get("line_items", []),
    }
    with st.spinner("Qwen is reviewing the claim evidence..."):
        try:
            response = requests.post(f"{API_BASE}/audit", json=payload, timeout=TIMEOUT)
        except requests.RequestException as exc:
            st.error(f"Audit request failed: {exc}")
            return False
    if response.ok:
        st.session_state["audit_result"] = response.json().get("audit", {})
        return True
    st.error(detail(response))
    return False


def render_invoice(extracted):
    st.success(extracted.get("ocr_status", "Invoice available"))
    if extracted.get("line_items"):
        st.dataframe(extracted["line_items"], use_container_width=True, hide_index=True)
    with st.expander("View extracted invoice text"):
        st.text(extracted.get("extracted_text", "No text returned."))


# ----------------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------------
PAGES = ["Damage assessment", "Claim documents", "AI claim audit", "Audit history", "Settings"]
ICONS = {
    "Damage assessment": "🚘",
    "Claim documents": "📄",
    "AI claim audit": "🛡️",
    "Audit history": "🕘",
    "Settings": "⚙️",
}

with st.sidebar:
    st.markdown(
        '<div class="brand-row"><div class="logo">🚘</div><div>'
        '<div class="brand-name">INSURE.AI</div><div class="brand-sub">Claim forensics suite</div>'
        '</div></div>',
        unsafe_allow_html=True,
    )
    st.caption("Morph_Coders · GLA University")
    st.divider()
    st.markdown('<div class="nav-label">WORKSPACE</div>', unsafe_allow_html=True)
    page = st.radio(
        "Navigation",
        PAGES,
        format_func=lambda p: f"{ICONS[p]}  {p}",
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown('<div class="status-title">System status</div>', unsafe_allow_html=True)
    health, health_error = api_health()
    if health:
        st.markdown('<span class="pill ok"><i></i>API connected</span>', unsafe_allow_html=True)
        st.caption("YOLO: " + ("Loaded" if health.get("yolo_loaded") else "Not loaded"))
        st.caption("Local AI: " + str(health.get("ollama_model", "Unknown")))
    else:
        st.markdown('<span class="pill bad"><i></i>API disconnected</span>', unsafe_allow_html=True)
        st.caption("FastAPI health check failed.")
        st.code(f"{API_BASE}/health")
    st.divider()
    st.caption("PRIVATE · LOCAL PROCESSING")
    st.caption("AI output supports human review; it does not prove fraud.")


# ----------------------------------------------------------------------------
# Header
# ----------------------------------------------------------------------------
TITLES = {
    "Damage assessment": "Vehicle damage assessment",
    "Claim documents": "Repair invoice extraction",
    "AI claim audit": "AI claim cross-audit",
    "Audit history": "Audit history",
    "Settings": "System settings",
}
st.markdown(
    f'<div class="kicker">INSURANCE FORENSICS WORKSPACE</div>'
    f'<div class="hero-title">{TITLES[page]}</div>'
    f'<div class="hero-sub">Computer vision · Invoice intelligence · Local language model · Human review</div>',
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------
if page == "Damage assessment":
    damages = st.session_state.get("damage_results", [])
    total_damages = sum(int(x.get("total_damages", 0) or 0) for x in damages)
    invoice_data = st.session_state.get("invoice_result")
    audit_data = st.session_state.get("audit_result", {})
    total = invoice_total(invoice_data)
    level = risk_level(audit_data)

    m1, m2, m3, m4 = st.columns(4, gap="medium")
    with m1:
        if total is not None:
            stat_card("Claim amount", inr(total), "Parsed from invoice line items", "ok")
        else:
            stat_card("Claim amount", "—", "Extract from invoice")
    with m2:
        if damages:
            stat_card("Detected damage", total_damages, f"Across {len(damages)} photo(s)", "warn" if total_damages else "ok")
        else:
            stat_card("Detected damage", 0, "Awaiting photo analysis")
    with m3:
        if invoice_data:
            stat_card("Invoice status", "Extracted", f"{len(invoice_data.get('line_items', []))} line item(s)", "ok")
        else:
            stat_card("Invoice status", "Pending", "Upload repair estimate")
    with m4:
        tone = {"HIGH": "bad", "MEDIUM": "warn", "LOW": "ok"}.get(level, "")
        if audit_data:
            stat_card("AI review", level or "Done", f"Risk score {audit_data.get('risk_score', '—')}", tone)
        else:
            stat_card("AI review", "Pending", "Run the cross-audit")

    pipeline([bool(damages), bool(invoice_data), bool(audit_data)])
    st.write("")

    left, right = st.columns([1.65, 1], gap="large")

    with left:
        with card("inspect"):
            section("01", "Vehicle inspection", "Upload one or more clear vehicle photographs. YOLOv8-seg will identify visible damage.")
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

        with card("results"):
            section("◎", "Detection results", "Segmented damage regions and confidence per photo")
            if damages:
                render_detections(damages)
            else:
                empty_state("No analysis yet. Upload vehicle photos and run damage detection.")

    with right:
        with card("claim"):
            section("02", "Claim information", "Attached to the exported audit report")
            claim_id = st.text_input("Claim reference", value=st.session_state.get("claim_id", "CLAIM-NEW"))
            vehicle = st.text_input("Vehicle make / model / year", placeholder="e.g. Hyundai i20, 2022")
            registration = st.text_input("Registration number", placeholder="e.g. UP-XX-AB-1234")
            st.session_state["claim_meta"] = {
                "claim_id": claim_id,
                "vehicle": vehicle,
                "registration": registration,
            }

        with card("invoice"):
            section("03", "Mechanic repair invoice", "Upload the garage estimate as a PDF")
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
                render_invoice(extracted)

    with card("audit"):
        section("04", "Cross-audit claim", "Compare detected damage with the extracted repair items using the local Qwen model.")
        if st.button("Generate AI claim risk assessment", type="primary", use_container_width=True):
            if run_audit():
                st.rerun()

        audit = st.session_state.get("audit_result")
        if audit:
            render_audit(audit)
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
        else:
            empty_state("No audit yet. Finish steps 01 and 03, then generate the risk assessment.")

elif page == "Claim documents":
    with card("docs"):
        section("📄", "Repair invoice document", "Upload the mechanic invoice and extract its line items")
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
            total = invoice_total(data)
            if total is not None:
                st.markdown(
                    f'<span class="chip">Parsed total<b>{esc(inr(total))}</b></span>'
                    f'<span class="chip">Line items<b>{len(data.get("line_items", []))}</b></span>',
                    unsafe_allow_html=True,
                )
            st.markdown("##### Extracted line items")
            st.dataframe(data.get("line_items", []), use_container_width=True, hide_index=True)
            st.text_area("Extracted document text", data.get("extracted_text", ""), height=260)
        else:
            empty_state("No invoice extracted yet.")

elif page == "AI claim audit":
    with card("auditpage"):
        section("🛡️", "Evidence cross-check", "Uses the latest damage detections and invoice extraction from this session.")
        if st.button("Run local Qwen audit", type="primary"):
            if run_audit():
                st.success("Audit completed.")
        audit = st.session_state.get("audit_result")
        if audit:
            render_audit(audit)
        else:
            empty_state("No audit yet. Run damage detection and extract an invoice on the Damage assessment page first.")

elif page == "Audit history":
    with card("history"):
        section("🕘", "Saved claim audits", "Every audit stored by the backend")
        try:
            response = requests.get(f"{API_BASE}/audit-history", timeout=TIMEOUT)
            response.raise_for_status()

            history_data = response.json()
            history = history_data.get("history", [])

            st.markdown(
                f'<span class="chip">Total saved audits<b>{history_data.get("total_audits", 0)}</b></span>',
                unsafe_allow_html=True,
            )

            if history:
                for item in history:
                    audit_id = item.get("audit_id", "Unknown ID")
                    created_at = item.get("created_at", "Unknown date")
                    result = item.get("result", {})
                    risk = risk_level(result)
                    badge = {"HIGH": "🔴", "MEDIUM": "🟠", "LOW": "🟢"}.get(risk, "⚪")
                    with st.expander(f"{badge} {audit_id} · {created_at}"):
                        st.json(result)
            else:
                empty_state("No saved audits yet.")
        except requests.RequestException as exc:
            st.error(f"Could not load audit history: {exc}")

else:
    with card("settings"):
        section("⚙️", "Application configuration", "Backend endpoint and model setup")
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

st.markdown(
    '<div class="foot">INSURE.AI · Morph_Coders · GLA University · Human-in-the-loop claim assessment</div>',
    unsafe_allow_html=True,
)
