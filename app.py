import re
import pymupdf
import requests
import streamlit as st

st.set_page_config(page_title="GeneBridge", page_icon="🧬", layout="wide")
st.markdown("""<style>
.hero{background:linear-gradient(130deg,#142D4E,#4A2D91 65%,#6D4BC0);color:#fff;padding:48px;border-radius:8px 56px 8px 56px}
.hero h1{color:#fff}
.stripe{height:8px;margin-bottom:16px;background:repeating-linear-gradient(90deg,#7963C8 0 28px,#16A6A1 28px 40px,#D9649F 40px 52px,#142D4E 52px 60px,#DDF4EA 60px 76px)}
</style><div class="stripe"></div>""", unsafe_allow_html=True)
state = st.session_state
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"

def cards(items):
    for col, (title, text) in zip(st.columns(len(items)), items):
        with col.container(border=True):
            st.subheader(title)
            st.write(text)

def extract(pdf_bytes):
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        text = " ".join(page.get_text() for page in doc)
    def find(pattern):
        m = re.search(pattern, text, re.I)
        return m.group(0) if m else ""
    return {"gene": find(r"\bBRCA[12]\b").upper(),
            "transcript": find(r"NM_\d+\.\d+"),
            "variant": find(r"c\.[0-9_+\-*]+(?:del|dup|ins|[ACGT]>[ACGT])[ACGT]*"),
            "classification": find(r"likely pathogenic|likely benign|uncertain significance|pathogenic|benign").capitalize()}

@st.cache_data(ttl=3600)
def clinvar(gene, transcript, variant):
    """Return only a record whose title matches transcript, gene and variant exactly."""
    r = requests.get(EUTILS + "esearch.fcgi", timeout=20, params={
        "db": "clinvar", "term": f'{gene}[gene] AND "{variant}"', "retmode": "json", "retmax": 50})
    r.raise_for_status()
    ids = r.json()["esearchresult"]["idlist"]
    if not ids:
        return None
    r = requests.get(EUTILS + "esummary.fcgi", timeout=20,
                     params={"db": "clinvar", "id": ",".join(ids), "retmode": "json"})
    r.raise_for_status()
    result = r.json()["result"]
    exact = re.compile(re.escape(f"{transcript}({gene}):{variant}") + r"(\s|$)")
    for i in result["uids"]:
        if exact.match(result[i].get("title", "")):
            return result[i]
    return None

def home():
    st.markdown('<div class="hero"><h1>Understand your genes, one clear step at a time.</h1>'
                '<p>Bridging genetic data and scientific understanding.</p></div>', unsafe_allow_html=True)
    if st.button("Get Started", type="primary"):
        st.switch_page(P["dash"])
    cards([("Sickle cell disease", "An HBB gene change that alters red blood cells."),
           ("Thalassemia", "Reduced haemoglobin chain production, causing anaemia."),
           ("Cystic fibrosis", "CFTR changes that affect the lungs and digestion.")])

def dashboard():
    st.title("Welcome to GeneBridge")
    cards([("Genes", "BRCA1 and BRCA2"), ("Evidence", "NCBI ClinVar"), ("Mode", "Prototype")])
    if st.button("Start new analysis", type="primary"):
        st.switch_page(P["upload"])

def upload():
    st.title("Upload your genetic report")
    st.warning("Prototype only. Do not upload real patient reports.")
    f = st.file_uploader("PDF report", type="pdf")
    if f and st.button("Extract information", type="primary"):
        try:
            state.data, state.name = extract(f.getvalue()), f.name
        except Exception:
            st.error("This PDF could not be read. Try another file.")
            return
        state.pop("confirmed", None)
        st.switch_page(P["review"])

def review():
    st.title("Review extracted information")
    if "data" not in state:
        st.info("Upload a report first.")
        return
    labels = {"gene": "Gene", "transcript": "Transcript", "variant": "Coding variant",
              "classification": "Laboratory classification"}
    with st.form("review"):
        d = {k: st.text_input(v, state.data[k]).strip() for k, v in labels.items()}
        ok = st.checkbox("I checked these details against my report")
        if st.form_submit_button("Confirm information", type="primary"):
            if ok and all(d.values()) and d["gene"] in ("BRCA1", "BRCA2"):
                state.confirmed = d
                st.switch_page(P["analysis"])
            st.error("Fill every field, use BRCA1 or BRCA2, and tick the box.")

def analysis():
    st.title("Variant analysis")
    d = state.get("confirmed")
    if not d:
        st.info("Confirm your report details first.")
        return
    state.record = None
    try:
        with st.spinner("Searching ClinVar..."):
            rec = clinvar(d["gene"], d["transcript"], d["variant"])
    except (requests.RequestException, KeyError, ValueError):
        st.error("ClinVar could not be reached. Try again shortly.")
        return
    if not rec:
        st.warning("No exact match found. This does not mean the variant is harmless.")
        return
    state.record = rec
    g = rec.get("germline_classification", {})
    public = g.get("description", "Not provided")
    left, right = st.columns(2)
    left.metric("Laboratory report", d["classification"])
    right.metric("ClinVar", public)
    if "conflicting" in public.lower():
        st.warning("ClinVar submitters disagree. Further review is required.")
    elif public.lower() == d["classification"].lower():
        st.success("Evidence appears consistent.")
    else:
        st.warning("The classifications differ. Further review is required.")
    st.write("Record:", rec.get("title"))
    st.write("Accession:", rec.get("accession"))
    st.write("Review status:", g.get("review_status", "Not provided"))
    st.write("Last evaluated:", g.get("last_evaluated", "Not provided"))
    st.link_button("Open in ClinVar", f"https://www.ncbi.nlm.nih.gov/clinvar/variation/{rec['uid']}/")
    if st.button("Understand this variant", type="primary"):
        st.switch_page(P["explain"])

MEANING = {"pathogenic": "There is strong evidence this variant causes increased disease risk.",
           "likely pathogenic": "The evidence suggests this variant probably increases disease risk.",
           "uncertain significance": "There is not enough evidence to say whether it affects health.",
           "likely benign": "The evidence suggests it probably does not cause disease.",
           "benign": "There is strong evidence it does not cause disease."}

def explanation():
    st.title("Understanding your genetic information")
    rec, d = state.get("record"), state.get("confirmed")
    if not rec or not d:
        st.info("Run a variant analysis with an exact ClinVar match first.")
        return
    public = rec.get("germline_classification", {}).get("description", "")
    st.subheader(f"{d['gene']} {d['variant']}")
    st.write(f"ClinVar classification: **{public or 'Not provided'}**")
    st.write(MEANING.get(public.lower(), "ClinVar does not give a single simple category here. Please review the record with a professional."))
    st.link_button("Read the evidence", f"https://www.ncbi.nlm.nih.gov/clinvar/variation/{rec['uid']}/")
    st.warning("A classification is not a diagnosis. Discuss results with a genetic counsellor.")

def history():
    st.title("Analysis history")
    st.caption("Demo records")
    st.dataframe([{"Report": "Demo_A.pdf", "Gene": "BRCA1", "Status": "Completed"},
                  {"Report": "Demo_B.pdf", "Gene": "BRCA2", "Status": "Needs review"}], hide_index=True)

def about():
    st.title("About GeneBridge")
    cards([("Purpose", "Awareness, education and clearer genetic reports."),
           ("Technology", "Python, Streamlit, PyMuPDF and NCBI ClinVar."),
           ("Limitations", "Educational prototype, not a diagnostic tool.")])

P = {"home": st.Page(home, title="Home", default=True),
     "dash": st.Page(dashboard, title="Dashboard"),
     "upload": st.Page(upload, title="Upload report"),
     "review": st.Page(review, title="Report review"),
     "analysis": st.Page(analysis, title="Variant analysis"),
     "explain": st.Page(explanation, title="Explanation"),
     "history": st.Page(history, title="History"),
     "about": st.Page(about, title="About")}
st.navigation(list(P.values())).run()
