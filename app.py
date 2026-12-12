"""Optional web form. Run with:  streamlit run app.py
Uses exactly the same pipeline as the CLI, so behaviour is identical."""
import json
from dataclasses import replace
from pathlib import Path

import streamlit as st

from faq_builder import DEFAULT_SETTINGS, run
from faq_builder.backends import BACKEND_NAMES
from faq_builder.cli import to_csv, to_jsonl
from faq_builder.prompt import available_versions

SAMPLES = Path(__file__).parent / "samples"

st.set_page_config(page_title="FAQ Dataset Builder", page_icon="❓", layout="wide")
st.title("FAQ Dataset Builder")
st.caption("Approved support notes in, deduplicated and validated Q&A pairs out.")

VERSIONS = available_versions()
if not VERSIONS:
    st.error("No prompt files found. Upload the 'prompts' folder (faq_prompt_v1.txt, faq_prompt_v2.txt) to the repository next to app.py.")
    st.stop()

with st.sidebar:
    backend = st.selectbox("Model backend", BACKEND_NAMES, help="mock runs offline; ollama and gemini need setup (see README)")
    version = st.selectbox("Prompt version", VERSIONS, index=len(VERSIONS) - 1)
    choice = st.selectbox("Load a sample", ["(none)"] + sorted(p.stem for p in SAMPLES.glob("*.json")))

default = (SAMPLES / f"{choice}.json").read_text() if choice != "(none)" else '{"notes": [{"id": "N1", "text": "Issue: How do I reset my password? Resolution: Use the Forgot Password link on the sign-in page."}]}'
raw = st.text_area("Support notes (JSON)", value=default, height=260)

if st.button("Build FAQ", type="primary"):
    result = run(raw, backend, replace(DEFAULT_SETTINGS, prompt_version=version))
    {"ok": st.success, "partial": st.warning, "error": st.error}[result.status](f"Status: {result.status}")
    for line in result.errors:
        st.error(line)
    for line in result.warnings:
        st.warning(line)
    if result.faqs:
        st.subheader("FAQ dataset")
        st.dataframe([f.model_dump() for f in result.faqs])
        c1, c2 = st.columns(2)
        c1.download_button("Download JSONL", to_jsonl(result), "faq.jsonl")
        c2.download_button("Download CSV", to_csv(result), "faq.csv")
    with st.expander("Merged duplicates and rejected items"):
        st.json({"merged": [m.model_dump() for m in result.merged], "rejected": [r.model_dump() for r in result.rejected]})
    with st.expander("Full result (JSON) and model settings"):
        st.json(json.loads(result.model_dump_json()))
