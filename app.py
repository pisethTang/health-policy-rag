"""Web page for asking questions about the SA Health policies.

Run from the project root:

  uv run streamlit run app.py

Then open the address it prints (usually http://localhost:8501).
The page calls answer() from scripts/answer.py, so it gives exactly the answers the CLI gives.
"""
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))   # lets Python find answer.py and search.py

from answer import answer  # noqa: E402  (must come after the line above)

EXAMPLES = [
    "Are exemptions allowed from the Data Quality Management Policy Directive?",
    "What type of review do ISR 3 and 4 incidents need?",
    "Who appoints SA Health's Responsible AI Officer?",
]

st.set_page_config(page_title="SA Health Policy Assistant", page_icon="📄")
st.title("SA Health Policy Assistant")
st.caption(
    "Unofficial project. Not affiliated with or endorsed by SA Health. "
    "Answers come only from 14 public SA Health policy documents (CC BY 4.0) and may be wrong. "
    "Check the cited page before acting on an answer."
)

# Example buttons fill the question box. st.session_state keeps values between reruns
if "question" not in st.session_state:
    st.session_state.question = ""
st.write("Try an example:")
for example in EXAMPLES:
    if st.button(example):
        st.session_state.question = example

with st.form("ask"):
    question = st.text_input("Your question", key="question")
    submitted = st.form_submit_button("Ask")

if submitted and question.strip():
    with st.spinner("Searching the policies..."):
        result = answer(question.strip())

    if result["answered"]:
        st.markdown(result["answer"])
        st.subheader("Sources")
        for c in result["citations"]:
            label = f"[{c['n']}] {c['title']}, {c['section']}, {c['pages']}"
            with st.expander(label):
                st.text(result["chunks"][c["n"] - 1]["text"])
    else:
        st.warning(result["answer"])