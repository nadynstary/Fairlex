import re
from pathlib import Path
import streamlit as st
from scripts.categorization import CATEGORIES_PROMPTS
from scripts.summarizer import summarizer
from scripts.extractor import read_file
from scripts.url_extractor import extract_text_url
from RAG.fairlex_RAG import analyze_document


st.set_page_config(page_title="FairLex", page_icon="⚖️", layout="wide")
st.markdown(f"<style>{Path('style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

st.markdown("""
<div class="topbar">
  <div><span>FairLex</span><span>Powered by Gemini</span></div>
</div>
<h1 class="hero">FairLex</h1>
""", unsafe_allow_html=True)

URL_RE = re.compile(r"^https?://\S+$")

text_in = st.text_area("input", placeholder="Paste Text or URL to Summarize…",
                       label_visibility="collapsed", height=90)
uploaded = st.file_uploader("Upload a document", type=None)
if uploaded and uploaded.size > 3 * 1024 * 1024:
    st.error("File is larger than 3MB.")
    uploaded = None
category = st.selectbox("Document type", list(CATEGORIES_PROMPTS.keys()),
                        index=list(CATEGORIES_PROMPTS.keys()).index("Other"))
import base64

@st.cache_data
def bg_css(filename: str) -> str:
    path = Path(__file__).parent / "assets" / filename
    base = ".stApp { background: radial-gradient(circle at 70% 20%, #3a3a3d 0%, #161616 60%); }"
    if not path.exists():
        return base
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    data = base64.b64encode(path.read_bytes()).decode()
    return base + f"""
    .stApp::before {{
        content: "";
        position: fixed;
        top: 5px; right: 0;
        width: 45vw;
        height: 100vh;
        background: url("data:{mime};base64,{data}") center / cover no-repeat;
        opacity: .75;
        -webkit-mask-image: linear-gradient(to left, black 40%, transparent);
        mask-image: linear-gradient(to left, black 40%, transparent);
        pointer-events: none;
        z-index: 0;
    }}
    .block-container {{ position: relative; z-index: 1; }}
    """
st.markdown(f"<style>{bg_css('assets/background.jpg')}</style>", unsafe_allow_html=True)

if st.button("Summarize", type="primary"):
    try:
        with st.spinner("Reading and summarizing..."):
            if uploaded:
                text = read_file(uploaded)
            elif URL_RE.match(text_in.strip()):
                text = extract_text_url(text_in.strip())
            else:
                text = text_in
            if not text.strip():
                st.warning("Paste some text or a link, or upload a file.")
            else:
                st.session_state["doc_text"] = text
                st.session_state["summary"] = summarizer(text, category)
                st.session_state.pop("legal", None)
    except Exception as e:
        st.error(f"Something went wrong: {e}")
if "summary" in st.session_state:
    with st.container(border=True):
        st.subheader("Summary..")
        st.markdown(st.session_state["summary"])

    if st.button("Check key clauses against the law"):
        with st.spinner("Matching clauses to the law..."):
            st.session_state["legal"] = analyze_document(st.session_state["doc_text"])

if "legal" in st.session_state:
    st.caption("Laws covered: GDPR (EU), Bahrain PDPL, Saudi PDPL, EU Unfair Terms Directive. "
               "They may not apply where you live. Treat this as information, not legal advice.")
    if not st.session_state["legal"]:
        st.info("I couldn't pick out clauses to check in this document.")
    for item in st.session_state["legal"]:
        with st.expander(item["clause"][:90] + "..."):
            st.markdown(item["answer"])
