"""GeneBridge - educational prototype. Run: streamlit run app.py"""
import base64, html, math, re, time
import streamlit as st

st.set_page_config(page_title="GeneBridge", page_icon="🧬", layout="wide")
NAVY, TEAL, VIOLET, MINT, CREAM, TEXT, MUTED = "#142D4E", "#16A6A1", "#7963C8", "#DDF4EA", "#FBF6EC", "#243449", "#66758A"
S = st.session_state
S.setdefault("page", "Home")
S.setdefault("report", None)
S.setdefault("verified", False)
APP = ["Dashboard", "Upload Report", "Report Review", "Variant Analysis", "Explanation", "History"]

st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, .stApp, p, h1, h2, h3, h4, label, button, input {{font-family:'Inter',sans-serif !important}}
.stApp {{background:{CREAM};color:{TEXT}}}
header[data-testid="stHeader"] {{background:transparent}}
.block-container {{max-width:1360px;padding-top:2.5rem}}
h1,h2,h3,h4 {{color:{NAVY} !important}}
.card {{background:#FFFDF8;border:1px solid #E6E0D2;border-radius:12px;padding:20px;box-shadow:0 4px 16px rgba(20,45,78,.06);margin-bottom:14px}}
.badge {{display:inline-block;border-radius:99px;padding:3px 12px;font-size:13px;font-weight:600;color:{NAVY}}}
.teal {{background:{MINT};border-left:5px solid {TEAL}}}
.amber {{background:#FFF0CC;border-left:5px solid #D99A06}}
.red {{background:#FDE3E1;border-left:5px solid #C8423B}}
.violet {{background:#EEE9FA;border-left:5px solid {VIOLET}}}
.alert {{border-radius:12px;padding:14px 18px;margin-bottom:12px}}
.stButton>button {{border-radius:10px;border:1px solid {TEAL};color:{NAVY};background:#FFFDF8;font-weight:600}}
.stButton>button[kind="primary"] {{background:{NAVY};border-color:{NAVY};color:white}}
.stButton>button[kind="primary"] p {{color:white}}
[data-testid="stSidebar"] {{background:{NAVY}}}
[data-testid="stSidebar"] p {{color:white}}
[data-testid="stSidebar"] .stButton>button {{background:transparent;border-color:#35507A}}
[data-testid="stSidebar"] .stButton>button[kind="primary"] {{background:{TEAL};border-color:{TEAL}}}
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


def helix(x0, x1, mid, amp, arch, turns=2):
    """Two DNA strands with rungs; arch > 0 bends them into a bridge."""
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


def svg(body, w, h, width="100%"):
    s = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{body}</svg>'
    return f'<img style="width:{width}" alt="DNA bridge" src="data:image/svg+xml;base64,{base64.b64encode(s.encode()).decode()}">'


def logo(color, width="100%"):
    words = (f'<g font-family="Inter,Arial" font-size="52" font-weight="800" fill="{color}">'
             '<text x="162" y="92" text-anchor="end">Gene</text><text x="358" y="92">Bridge</text></g>')
    return svg(helix(160, 362, 76, 13, 46) + words, 540, 110, width)


# ---------- navigation ----------
cols = st.columns([2.2, 1, 1.3, 1, 1, 1.3])
cols[0].markdown(logo(NAVY, "230px"), unsafe_allow_html=True)
for col, (label, target) in zip(cols[1:], [("🏠 Home", "Home"), ("🧭 How It Works", "How It Works"),
                                           ("📚 Learn", "Learn"), ("ℹ️ About", "About"), ("🧬 Get Started", "Upload Report")]):
    col.button(label, on_click=go, args=(target,), use_container_width=True,
               type="primary" if S.page == target else "secondary")
if S.page in APP + ["About"]:
    with st.sidebar:
        md(logo("white"))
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
DEMO = {"Gene": "BRCA1", "Transcript": "NM_007294.4", "Variant": "c.68_69del (p.Glu23ValfsTer17)",
        "Condition": "Hereditary Breast and Ovarian Cancer", "Lab classification": "Pathogenic",
        "Genomic coordinates": "Not found in report"}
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
    left, right = st.columns([1.1, 1], vertical_alignment="center")
    left.markdown(f'<div style="background:linear-gradient(155deg,{NAVY},{VIOLET});border-radius:24px;padding:48px;min-height:520px">'
                  f'{logo("white")}<h1 style="color:white !important;font-size:42px">Understand Your Genes, One Clear Step at a Time</h1>'
                  '<p style="color:white;font-size:18px">Bridging Genetic Data and Scientific Understanding.</p>'
                  '<p style="color:#DDF4EA">Learn about genetic diseases and make sense of your report with evidence you can check.</p></div>',
                  unsafe_allow_html=True)
    with right:
        md(svg(helix(20, 580, 250, 55, 130, 3), 600, 340))
        a, b = st.columns(2)
        a.button("Get Started", type="primary", on_click=go, args=("Upload Report",), use_container_width=True)
        b.button("Explore Diseases", on_click=go, args=("Learn",), use_container_width=True)
    st.header("Why genetic reports are hard to read")
    grid([("🔤 Dense notation", "Codes like c.68_69del are not everyday language."),
          ("⚖️ Uncertainty", "Some variants have unknown or disputed meaning."),
          ("🗂️ Scattered evidence", "Databases and laboratories may not agree.")])
    st.header("Disease awareness")
    grid([(n, d[2]) for n, d in DISEASES.items()])
    alert("violet", "🛡️", "<b>Verify Before You Explain.</b> You confirm every extracted detail first.")

elif p == "How It Works":
    st.title("How it works")
    grid([("1. Extract", "Upload a PDF; key details are read from it."), ("2. Validate", "Missing or unclear fields are flagged."),
          ("3. Verify", "You check them against your report."), ("4. Compare", "Laboratory findings sit beside public evidence."),
          ("5. Explain", "Plain language, with sources and limits.")], 5)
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
    md('<div class="card" style="text-align:center;font-size:22px">📄 PDF &nbsp;⟶&nbsp; 🧬 &nbsp;⟶&nbsp; 📋 Structured data</div>')
    f = st.file_uploader("Drag and drop your PDF here, or Browse Files")
    if not f:
        st.caption("No file yet.")
    elif not f.name.lower().endswith(".pdf"):
        alert("red", "❌", "Wrong file type. Please upload a PDF.")
    elif S.get("file_id") != f.file_id:
        bar = st.progress(0, "Uploading and reading…")
        try:
            result = extract(f.getvalue())
            for i in range(0, 101, 20):
                bar.progress(i, "Uploading and reading…")
                time.sleep(0.1)
            S.report, S.verified, S.file_id = result, False, f.file_id
        except Exception as e:
            S.report = None
            alert("red", "❌", f"Could not read this PDF. {html.escape(str(e))}")
    if f and S.get("file_id") == f.file_id:
        alert("teal", "✅", "Report read successfully.")
    a, b = st.columns(2)
    if a.button("Use a demo report"):
        S.report, S.verified = dict(DEMO), False
    b.button("Continue to Review", type="primary", disabled=not S.report, on_click=go, args=("Report Review",))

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
        if is_demo():
            card("ClinVar match (Demo placeholders)", "Match: ✅ Demo match<br>Variation ID: DEMO-0000<br>Accession: VCV-DEMO<br>Review status: Demo status<br>Evaluation date: DD-MM-YYYY")
            st.link_button("Check the real record on ClinVar", "https://www.ncbi.nlm.nih.gov/clinvar/")
            a, mid, b = st.columns([2, 1.2, 2])
            with a:
                card("Laboratory Report", r["Lab classification"])
            with mid:
                same = r["Lab classification"].lower() == "pathogenic"
                alert("teal" if same else "red", "✅" if same else "❌", "Match (Demo)" if same else "Mismatch (Demo)")
            with b:
                card("Public Database Evidence", "Pathogenic (Demo)")
            st.table([{"Submitter": f"Demo Lab {x}", "Classification": "Pathogenic", "Review": "Demo", "Date": "Demo"} for x in "ABC"])
        else:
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
