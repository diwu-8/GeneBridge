"""GeneBridge - educational prototype. Run: streamlit run App.py --theme.base dark"""
import base64, html, io, math, re
from pathlib import Path
import numpy as np
import streamlit as st
from PIL import Image, ImageFilter

st.set_page_config(page_title="GeneBridge", page_icon="🧬", layout="wide")
LIME, VIOLET, MINT, TEAL = "#D4FF8A", "#B79CFF", "#EFFFD6", "#A6E36A"
S = st.session_state
S.setdefault("page", "Cover")
S.setdefault("report", None)
S.setdefault("verified", False)
APP = ["Dashboard", "Upload Report", "Report Review", "Variant Analysis", "Explanation", "History"]

st.markdown(f"""<style>
.stApp {{background:#000;color:#F2F7E8;isolation:isolate}}
header[data-testid="stHeader"] {{background:transparent}}
.block-container {{max-width:1360px;padding-top:2.5rem}}
h1,h2,h3,h4 {{color:{LIME} !important}}
.card {{background:rgba(17,21,9,.88);border:1px solid #2E3A18;border-radius:12px;padding:20px;margin-bottom:14px;color:#F2F7E8}}
.badge {{display:inline-block;border-radius:99px;padding:3px 12px;font-size:13px;font-weight:600;color:#fff}}
.teal {{background:#10200F;border-left:5px solid {LIME}}}
.amber {{background:#271F05;border-left:5px solid #FFCF4D}}
.red {{background:#2B0F0E;border-left:5px solid #FF7168}}
.violet {{background:#18112B;border-left:5px solid {VIOLET}}}
.alert {{border-radius:12px;padding:14px 18px;margin-bottom:12px}}
.stButton>button {{border-radius:10px;background:#000;border:1px solid {LIME};color:{LIME};font-weight:600}}
.stButton>button:hover {{box-shadow:0 0 18px rgba(212,255,138,.45);color:{LIME}}}
.stButton>button[kind="primary"] {{background:{LIME};color:#000}}
.stButton>button[kind="primary"] p {{color:#000 !important}}
[data-testid="stSidebar"] {{background:#0A0D05;border-right:1px solid #2E3A18}}
.dna {{position:fixed;left:0;top:0;height:96vh;z-index:-1;pointer-events:none;animation:travel 24s linear infinite}}
.dna.photo {{mix-blend-mode:screen;-webkit-mask-image:radial-gradient(closest-side,#000 60%,transparent);
  mask-image:radial-gradient(closest-side,#000 60%,transparent)}}
@keyframes travel {{
  0% {{transform:translate(-20vw,75vh) rotate(38deg);opacity:0}}
  12%, 88% {{opacity:.9}}
  100% {{transform:translate(95vw,-60vh) rotate(38deg);opacity:0}}
}}
@media (prefers-reduced-motion:reduce) {{.dna {{animation:none;transform:translate(8vw,30vh) rotate(38deg);opacity:.6}}}}
.title {{text-align:center;color:{LIME};font-size:clamp(54px,10vw,132px);font-weight:800;line-height:1;margin:24vh 0 36px}}
.quote {{text-align:center;color:{LIME};font-size:19px;margin-top:20vh}}
.st-key-proceed button {{background:{LIME};border-radius:999px;padding:14px 28px}}
.st-key-proceed button p {{color:#000;font-size:20px;font-weight:700}}
.bokeh i {{position:fixed;border-radius:50%;z-index:-1;pointer-events:none;filter:blur(8px);
  animation:drift 14s ease-in-out infinite alternate}}
@keyframes drift {{to {{transform:translate(40px,-60px)}}}}
@media (prefers-reduced-motion:reduce) {{.bokeh i {{animation:none}}}}
.conds {{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px;margin-bottom:20px;align-items:start}}
.cond {{background:linear-gradient(160deg,#151C0A,#0B0810);border:1px solid #2E3A18;border-radius:20px;padding:24px;
  transition:transform .2s,box-shadow .2s,border-color .2s}}
.cond:hover {{transform:translateY(-5px);border-color:{LIME};box-shadow:0 10px 30px rgba(212,255,138,.18)}}
.cond h4 {{margin:0 0 10px}}
.chip {{display:inline-block;border-radius:99px;padding:2px 11px;margin:0 6px 8px 0;font-size:12px;font-weight:700;background:{LIME};color:#000}}
.chip.v {{background:{VIOLET}}}
.cond summary {{cursor:pointer;color:{LIME};font-weight:600}}
.step {{position:relative;margin-left:22px;padding:0 0 28px 38px;border-left:2px solid #4A5E22;max-width:720px}}
.step b {{position:absolute;left:-20px;top:0;width:38px;height:38px;line-height:38px;text-align:center;
  border-radius:50%;background:{LIME};color:#000}}
.step h4 {{margin:0;padding-top:4px}}
.step.you b {{background:{VIOLET};box-shadow:0 0 20px {VIOLET}}}
</style>""", unsafe_allow_html=True)


def go(page):
    S.page = page


def md(x):
    st.markdown(x, unsafe_allow_html=True)


def card(title, body, cls=""):
    md(f'<div class="card {cls}"><h4>{title}</h4><div>{body}</div></div>')


def alert(cls, icon, text):
    md(f'<div class="alert {cls}">{icon} {text}</div>')


def grid(items, n=3, cls=""):
    for i in range(0, len(items), n):
        for col, (t, b) in zip(st.columns(n), items[i:i + n]):
            with col:
                card(t, b, cls)


# ---------- realistic rotating DNA (cover page) ----------
def sphere(r, color):
    """One glossy bead, lit from the top left."""
    n = 2 * r + 1
    y, x = np.mgrid[-r:r + 1, -r:r + 1] / max(r, 1)
    z = np.sqrt(np.clip(1 - x**2 - y**2, 0, 1))
    light = np.clip(-0.45 * x - 0.55 * y + 0.7 * z, 0, 1)
    rgb = np.array(color) * (0.18 + 0.95 * light[..., None]) + 255 * (light**14)[..., None]
    alpha = np.clip((1 - np.sqrt(x**2 + y**2)) * r, 0, 1) * 255
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha.reshape(n, n)]).astype("uint8"), "RGBA")


@st.cache_data(show_spinner=False)
def dna_animation():
    W, H, FRAMES = 240, 920, 30
    rng = np.random.default_rng(7)
    colors = [(150, 70, 255), (105, 80, 245), (195, 95, 245), (80, 120, 255), (225, 165, 255)]
    beads = []  # (strand angle, height, radius offset, size, colour, position across a rung)
    for strand in (0, math.pi):
        for t in np.linspace(0, 1, 420):
            for _ in range(3):
                beads.append((strand + rng.normal(0, .07), t + rng.normal(0, .004), rng.normal(0, 6),
                              int(rng.integers(3, 8)), colors[rng.integers(5)], 1.0))
    for t in np.linspace(.02, .98, 32):
        for u in np.linspace(-.9, .9, 24):
            beads.append((0, t + rng.normal(0, .002), 0, int(rng.integers(3, 7)), colors[rng.integers(5)], u))
    cache, frames = {}, []
    for f in range(FRAMES):
        turn = math.pi * f / FRAMES  # half a turn loops seamlessly: the strands are twins
        placed = []
        for angle, t, dr, size, color, u in beads:
            a = angle + turn + t * 5.6 * math.pi
            radius = (72 + dr) * u
            depth = math.sin(a) * u
            placed.append((depth, W / 2 + radius * math.cos(a), 20 + t * (H - 40), size, color))
        img = Image.new("RGBA", (W, H))
        for depth, x, y, size, color in sorted(placed, key=lambda b: b[0]):
            r = max(2, round(size * (1 + .6 * depth)))
            shade = round(.65 + .35 * depth, 1)
            key = (r, color, shade)
            if key not in cache:
                cache[key] = sphere(r, [c * shade for c in color])
            img.alpha_composite(cache[key], (max(0, int(x) - r), max(0, int(y) - r)))
        glow = img.filter(ImageFilter.GaussianBlur(9))
        glow.alpha_composite(img)
        frames.append(glow)
    out = io.BytesIO()
    frames[0].save(out, "WEBP", save_all=True, append_images=frames[1:], duration=110, loop=0, quality=80)
    return base64.b64encode(out.getvalue()).decode()


# ---------- logo ----------
def helix(x0, x1, mid, amp, arch, turns=2):
    a, b, rungs = [], [], ""
    for i in range(81):
        t = i / 80
        x = x0 + (x1 - x0) * t
        y = mid - arch * math.sin(math.pi * t)
        d = amp * math.sin(2 * math.pi * turns * t)
        a.append(f"{x:.1f},{y+d:.1f}")
        b.append(f"{x:.1f},{y-d:.1f}")
        if i % 4 == 2:
            rungs += f'<line x1="{x:.1f}" y1="{y+d:.1f}" x2="{x:.1f}" y2="{y-d:.1f}" stroke="{MINT}" stroke-width="3"/>'
    lines = "".join(f'<polyline points="{" ".join(p)}" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round"/>'
                    for p, c in ((a, TEAL), (b, VIOLET)))
    return rungs + lines


def logo(color, width="100%"):
    words = (f'<g font-family="Inter,Arial" font-size="52" font-weight="800" fill="{color}">'
             '<text x="162" y="92" text-anchor="end">Gene</text><text x="358" y="92">Bridge</text></g>')
    s = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 110">{helix(160, 362, 76, 13, 46)}{words}</svg>'
    return f'<img style="width:{width}" alt="GeneBridge" src="data:image/svg+xml;base64,{base64.b64encode(s.encode()).decode()}">'


# ---------- cover ----------
if S.page == "Cover":
    photo = Path(__file__).parent / "dna.jpg"
    if photo.exists():  # a real picture: its black background disappears with "screen" blending
        md(f'<img class="dna photo" alt="" src="data:image/jpeg;base64,{base64.b64encode(photo.read_bytes()).decode()}">')
    else:
        md(f'<img class="dna" alt="" src="data:image/webp;base64,{dna_animation()}">')
    md('<div class="title">GeneBridge</div>')
    _, mid, _ = st.columns([1.3, 1, 1.3])
    mid.button("Proceed to website", key="proceed", on_click=go, args=("Home",), use_container_width=True)
    md('<div class="quote">“Your genes tell a story. You deserve to understand it.”</div>')
    st.stop()


# ---------- navigation ----------
cols = st.columns([2.2, 1, 1.3, 1, 1, 1.3])
cols[0].markdown(logo(LIME, "230px"), unsafe_allow_html=True)
for col, (label, target) in zip(cols[1:], [("🏠 Home", "Home"), ("🧭 How It Works", "How It Works"),
                                           ("📚 Learn", "Learn"), ("ℹ️ About", "About"), ("🧬 Get Started", "Upload Report")]):
    col.button(label, on_click=go, args=(target,), use_container_width=True,
               type="primary" if S.page == target else "secondary")
if S.page in APP + ["About"]:
    with st.sidebar:
        md(logo(LIME))
        for p in APP + ["About"]:
            st.button(p, key=f"side_{p}", on_click=go, args=(p,), use_container_width=True,
                      type="primary" if S.page == p else "secondary")

DISEASES = {  # name: (gene, inheritance, overview, signs, testing, slug)
    "Sickle Cell Disease": ("HBB", "Autosomal recessive", "Haemoglobin changes make red cells stiff and sickle-shaped.", "Anaemia, pain episodes, infections", "Blood tests (HPLC), DNA testing", "condition/sickle-cell-disease"),
    "Beta Thalassemia": ("HBB", "Autosomal recessive", "The body makes too little beta-globin. (Alpha thalassemia involves HBA1/HBA2.)", "Anaemia, tiredness, poor growth", "Blood count, HPLC, DNA testing", "condition/beta-thalassemia"),
    "Cystic Fibrosis": ("CFTR", "Autosomal recessive", "Thick mucus affects the lungs and digestion.", "Cough, lung infections, poor weight gain", "Newborn screen, sweat test, DNA testing", "condition/cystic-fibrosis"),
    "Huntington's Disease": ("HTT", "Autosomal dominant", "A repeat expansion gradually damages nerve cells.", "Movement, mood and thinking changes", "DNA repeat test with counselling", "condition/huntingtons-disease"),
    "Duchenne Muscular Dystrophy": ("DMD", "X-linked recessive", "Lack of dystrophin causes progressive muscle weakness.", "Delayed walking, frequent falls, large calves", "Creatine kinase, DNA testing", "condition/duchenne-and-becker-muscular-dystrophy"),
    "BRCA-related Hereditary Cancer": ("BRCA1 / BRCA2", "Autosomal dominant", "Inherited variants raise the risk of breast, ovarian and other cancers. They do not mean cancer is certain.", "Often none; family history can be a clue", "Germline DNA testing with counselling", "gene/brca1"),
}
SCALE = ["Benign", "Likely Benign", "Uncertain Significance", "Likely Pathogenic", "Pathogenic"]


def extract(data):
    import fitz  # PyMuPDF
    with fitz.open(stream=data, filetype="pdf") as doc:
        text = " ".join(page.get_text() for page in doc)
    if not text.strip():
        raise ValueError("No readable text. Scanned reports are not supported yet.")

    def find(pattern, flags=0):
        m = re.search(pattern, text, flags)
        return m.group(0) if m else "Not found in report"

    return {"Gene": find(r"\bBRCA[12]\b"), "Transcript": find(r"NM_\d+\.\d+"),
            "Variant": find(r"c\.[\w>+\-*]+(\s*\(p\.\w+\))?"), "Condition": "Not found in report",
            "Lab classification": find(r"\b(Likely pathogenic|Likely benign|Pathogenic|Benign|Uncertain significance)\b", re.I),
            "Genomic coordinates": find(r"chr\w+:g?\.?\d+[\w>]*")}


def is_demo():
    r = S.report
    return bool(r) and r["Gene"] == "BRCA1" and r["Variant"].startswith("c.68_69del")


def need_verified():
    if not (S.report and S.verified):
        alert("amber", "⚠️", "Upload and verify a report first. Verify before you explain.")
        st.button("Go to Upload Report", on_click=go, args=("Upload Report",))
        st.stop()


# ---------- pages ----------
p = S.page
if p == "Home":
    dots = [(5,20,90), (14,72,46), (27,40,24), (38,85,110), (49,12,38), (58,62,20),
            (67,30,70), (76,80,34), (85,15,120), (92,55,52), (33,8,18), (72,48,16)]  # left %, top %, size px
    md('<div class="bokeh">' + "".join(
        f'<i style="left:{x}%;top:{y}%;width:{d}px;height:{d}px;background:{LIME if n % 2 else VIOLET};'
        f'opacity:.28;animation-delay:-{n * 2}s"></i>' for n, (x, y, d) in enumerate(dots)) + '</div>')
    st.title("Start with your report")
    left, right = st.columns([1, 1.1], gap="large")
    with left, st.container(border=True):
        st.subheader("Add your report")
        st.write("Upload a text-based PDF.")
        st.button("Upload a report", type="primary", on_click=go, args=("Upload Report",), use_container_width=True)
    with right, st.container(border=True):
        st.subheader("Your data")
        if S.report:
            st.table([{"Detail": k, "Value": v} for k, v in S.report.items()])
            st.button("Check these details", type="primary", on_click=go, args=("Report Review",))
        else:
            st.write("Nothing yet. The details read from your report will appear here.")
    st.header("Explore a condition")
    st.caption("Open a card to see common signs and testing.")
    cards = "".join(
        f'<div class="cond"><h4>{name}</h4>'
        f'<span class="chip">{d[0]}</span><span class="chip v">{d[1]}</span><p>{d[2]}</p>'
        f'<details><summary>Signs and testing</summary><p><b>Signs:</b> {d[3]}<br><b>Testing:</b> {d[4]}</p></details></div>'
        for name, d in DISEASES.items())
    md(f'<div class="conds">{cards}</div>')
    st.button("Open the full library", on_click=go, args=("Learn",))

elif p == "How It Works":
    st.title("You check it before we explain it")
    st.write("Five steps take you from a PDF to an explanation. Step 3 is yours.")
    steps = [("Extract", "Key details are read from your PDF.", ""),
             ("Validate", "Missing fields are flagged.", ""),
             ("Verify", "You compare every detail with your original report and correct it.", "you"),
             ("Compare", "Your lab's finding sits beside public evidence (demo data in this prototype).", ""),
             ("Explain", "Plain language, with sources and limits.", "")]
    md("".join(f'<div class="step {c}"><b>{n}</b><h4>{t}</h4>{d}</div>' for n, (t, d, c) in enumerate(steps, 1)))
    st.button("Upload a report", type="primary", on_click=go, args=("Upload Report",))

elif p == "Dashboard":
    st.title("Welcome to GeneBridge")
    st.button("➕ Start New Analysis", type="primary", on_click=go, args=("Upload Report",), use_container_width=True)
    grid([("Genes supported", "BRCA1 and BRCA2"), ("Evidence source", "ClinVar"), ("Mode", "Prototype")])
    st.subheader("Recent activity (Demo)")
    st.table([{"Report": "Demo Report A", "Gene": "BRCA1", "Status": "✅ Completed"},
              {"Report": "Demo Report B", "Gene": "BRCA2", "Status": "🕒 Needs Review"},
              {"Report": "Demo Report C", "Gene": "BRCA1", "Status": "⚠️ Evidence Conflict"}])
    st.subheader("Learn About Genetic Diseases")
    grid([(n, d[1]) for n, d in list(DISEASES.items())[:3]])
    st.button("Open the library", on_click=go, args=("Learn",))

elif p == "Upload Report":
    st.title("Upload Your Genetic Report")
    grid([("1. Upload", "Choose a text-based PDF."), ("2. Review", "Check what was read."), ("3. Understand", "See evidence and explanation.")])
    alert("violet", "🔒", "Privacy: the app reads your file in memory and does not save it. It is sent to the computer or server running this app.")
    f = st.file_uploader("Drag and drop your PDF here, or Browse Files", type=["pdf"])
    if not f:
        st.caption("No file yet.")
    elif S.get("file_id") != f.file_id:
        try:
            with st.spinner("Reading your report…"):
                result = extract(f.getvalue())
            S.report, S.verified, S.file_id = result, False, f.file_id
        except Exception as e:
            S.report = None
            alert("red", "❌", f"Could not read this PDF. {html.escape(str(e))}")
    if f and S.get("file_id") == f.file_id:
        alert("teal", "✅", "Report read successfully.")
    st.button("Continue to Review", type="primary", disabled=not S.report, on_click=go, args=("Report Review",))

elif p == "Report Review":
    st.progress(0.4, "✓ Extract → ✓ Validate → ● Verify → Compare → Explain")
    st.title("Review Extracted Information")
    if not S.report:
        alert("amber", "⚠️", "No report yet. Upload one first.")
        st.stop()
    alert("teal" if S.verified else "amber", "✅" if S.verified else "🕒", "Verified by you" if S.verified else "Awaiting your verification")
    edited = {}
    for k, v in S.report.items():
        missing = v == "Not found in report"
        edited[k] = st.text_input(f"{k}  ⚠️ Review needed" if missing else k, v)
    if "Not found in report" in edited.values():
        alert("amber", "⚠️", "Some fields were not found. Check your original report; do not guess.")
    ok = st.checkbox("I have compared these details with my original report")
    if st.button("Confirm Information", type="primary", disabled=not ok):
        S.report, S.verified = edited, True
        go("Variant Analysis")
        st.rerun()

elif p == "Variant Analysis":
    need_verified()
    r = {k: html.escape(v) for k, v in S.report.items()}
    st.title("Variant Analysis")
    card(f"{r['Gene']} · {r['Variant']}", f"{r['Transcript']} · {r['Condition']}<br><span class='badge amber'>🧪 Lab: {r['Lab classification']}</span>", "violet")
    t1, t2, t3 = st.tabs(["Your variant", "Demo: conflicting", "Demo: no match"])
    with t1:
        alert("amber", "🔍", "Not checked: this prototype has no live ClinVar connection. Search ClinVar yourself. No result here does not mean the variant is harmless.")
        st.link_button("Search ClinVar", "https://www.ncbi.nlm.nih.gov/clinvar/")
    with t2:
        alert("red", "⚠️", "<b>Conflicting interpretations</b> for fictional variant c.0000A&gt;G (Demo)")
        st.table([{"Submitter": "Demo Lab A", "Classification": "Likely Pathogenic"}, {"Submitter": "Demo Lab B", "Classification": "Uncertain Significance"}])
    with t3:
        alert("amber", "🔍", "<b>No exact match</b> (Demo). This is not the same as benign. Check the spelling and transcript.")
    st.button("Understand This Variant", type="primary", on_click=go, args=("Explanation",))

elif p == "Explanation":
    need_verified()
    r = S.report
    st.title("Understanding your variant")
    card("Selected variant", html.escape(f"{r['Gene']} {r['Variant']}"), "violet")
    st.subheader("What does this mean?")
    if is_demo():
        st.write("This change removes two DNA letters from BRCA1. That shifts how the instructions are read, so the protein is cut short. "
                 "BRCA1 normally helps repair damaged DNA. Harmful BRCA1 variants raise the risk of certain cancers.")
    else:
        st.write("A tailored explanation is not available for this variant yet. Ask a genetic counsellor to interpret it.")
    for col, level in zip(st.columns(5), SCALE):
        chosen = level.lower() == r["Lab classification"].lower()
        col.markdown(f'<div class="card {"violet" if chosen else ""}" style="text-align:center">{"📍 " if chosen else ""}{level}</div>', unsafe_allow_html=True)
    st.subheader("What does the evidence say?")
    st.write("The marker shows your report's classification. Check current submissions in ClinVar; this prototype does not fetch them.")
    st.subheader("What remains uncertain?")
    st.write("A classification cannot say whether or when you will develop a condition. Interpretations can change as evidence grows.")
    for col, (n, u) in zip(st.columns(3), [("ClinVar", "https://www.ncbi.nlm.nih.gov/clinvar/"), ("NCBI", "https://www.ncbi.nlm.nih.gov/"), ("MedlinePlus Genetics", "https://medlineplus.gov/genetics/")]):
        col.link_button(f"🔗 {n}", u, use_container_width=True)
    alert("teal", "🧑‍⚕️", "A classification is not a diagnosis. Discuss results with a genetic counsellor before making decisions.")

elif p == "History":
    st.title("History")
    rows = [("Demo Report A", "BRCA1", "c.68_69del", "2026-12-01", "Completed"), ("Demo Report B", "BRCA2", "c.0000A>G (Demo)", "2026-12-08", "Needs Review"),
            ("Demo Report C", "BRCA1", "c.0000C>T (Demo)", "2026-12-15", "Evidence Conflict"), ("Demo Report D", "BRCA2", "Not found", "2026-12-20", "Incomplete")]
    a, b, c, d = st.columns(4)
    q = a.text_input("Search")
    gene = b.selectbox("Gene", ["All", "BRCA1", "BRCA2"])
    since = c.date_input("From date", value=None)
    status = d.selectbox("Status", ["All", "Completed", "Needs Review", "Evidence Conflict", "Incomplete"])
    shown = [x for x in rows if q.lower() in " ".join(x).lower() and gene in ("All", x[1]) and status in ("All", x[4]) and (not since or x[3] >= str(since))]
    if not shown:
        alert("violet", "🗃️", "No records match. Clear a filter or start a new analysis.")
    for x in shown:
        cs = st.columns([2, 1, 2, 1.3, 1.6, 1])
        for col, val in zip(cs, x):
            col.write(val)
        if cs[5].button("View", key=x[0]):
            st.info(f"{x[0]} (Demo): {x[1]}, {x[2]}, {x[4]}")

elif p == "Learn":
    st.title("Learn about genetic diseases")
    a, b = st.columns([2, 1])
    q = a.text_input("Search diseases or genes")
    kind = b.selectbox("Inheritance pattern", ["All"] + sorted({d[1] for d in DISEASES.values()}))
    names = [n for n, d in DISEASES.items() if q.lower() in f"{n} {d[0]}".lower() and kind in ("All", d[1])]
    if not names:
        alert("violet", "🔍", "No diseases match. Try another search.")
        st.stop()
    grid([(n, f"{DISEASES[n][0]} · {DISEASES[n][1]}") for n in names])
    name = st.selectbox("Open details", names)
    gene, inh, about, signs, test, slug = DISEASES[name]
    card(name, f"{about}<br><br><b>Affected gene:</b> {gene}<br><b>Common signs:</b> {signs}<br><b>Testing options:</b> {test}")
    diagram = {"Autosomal recessive": "Carrier + Carrier → each child: 25% affected · 50% carrier · 25% neither",
               "Autosomal dominant": "One parent with the variant → each child: 50% chance of inheriting it",
               "X-linked recessive": "Carrier mother → each son: 50% affected · each daughter: 50% carrier"}[inh]
    card(f"Inheritance: {inh}", f"👩 👨 ⟶ 🧒<br>{diagram}", "violet")
    alert("teal", "🧑‍⚕️", "See a genetic counsellor if you have a family history, a positive or unclear result, or are planning a pregnancy.")
    st.link_button("Reference: MedlinePlus Genetics", f"https://medlineplus.gov/genetics/{slug}/")

elif p == "About":
    st.title("Connecting Genetic Information with Scientific Understanding")
    grid([("🧩 The Problem", "Genetic reports are technical and easy to misread."), ("🌉 Our Solution", "A guided path from report to plain-language explanation."),
          ("💡 Our Innovation", "Verify Before You Explain: people confirm the data first."), ("📣 Disease Awareness", "Clear information on inherited conditions."),
          ("⚙️ Technology", "Python, Streamlit, PyMuPDF. ClinVar lookup and AI explanation are planned."), ("🔭 Vision", "Genetic knowledge that is understandable to everyone.")])
    alert("violet", "🧬", "Extract → Validate → Verify → Compare → Explain")
    alert("amber", "⚠️", "<b>Limitations:</b> BRCA1/BRCA2 report reading only, no scanned PDFs, no live ClinVar data, simple text matching that can be wrong. Not for medical decisions.")

st.divider()
st.caption("Educational prototype. Not a medical diagnosis.")
