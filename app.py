# app.py
# ---------------------------------------------------------------------------
# The Streamlit web UI for the Job Application AI Agent.
#
# Run it with:  streamlit run app.py
#
# This gives you a clean browser-based interface instead of the terminal.
# Streamlit works by re-running this entire script every time the user
# interacts with the page — so all state is stored in st.session_state.
# ---------------------------------------------------------------------------

import streamlit as st
import json
from dotenv import load_dotenv
from agent import build_graph

load_dotenv()  # loads ANTHROPIC_API_KEY from .env

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Job Application AI Agent",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom styling ────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Overall background */
    .stApp {
        background-color: #0f1117;
        color: #e8e8e8;
    }

    /* Main container padding */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1100px;
    }

    /* Text areas */
    .stTextArea textarea {
        background-color: #1e2130;
        color: #e8e8e8;
        border: 1px solid #3a3f5c;
        border-radius: 8px;
        font-family: 'JetBrains Mono', 'Courier New', monospace;
        font-size: 13px;
    }

    /* Primary button */
    .stButton > button[kind="primary"] {
        background-color: #4f8ef7;
        color: white;
        border: none;
        border-radius: 6px;
        font-weight: 600;
        padding: 0.5rem 1.5rem;
    }

    .stButton > button[kind="primary"]:hover {
        background-color: #3a7aed;
    }

    /* Secondary button */
    .stButton > button[kind="secondary"] {
        background-color: transparent;
        color: #9ca3af;
        border: 1px solid #3a3f5c;
        border-radius: 6px;
    }

    /* Step indicators */
    .step-badge {
        display: inline-block;
        background: #1e2130;
        border: 1px solid #3a3f5c;
        border-radius: 20px;
        padding: 4px 14px;
        font-size: 12px;
        color: #9ca3af;
        margin-bottom: 1rem;
    }

    /* Progress message */
    .progress-msg {
        background: #1a2035;
        border-left: 3px solid #4f8ef7;
        padding: 8px 14px;
        border-radius: 0 6px 6px 0;
        margin: 4px 0;
        font-size: 13px;
        color: #a8b4c8;
    }

    /* Gap analysis box */
    .analysis-box {
        background: #1e2130;
        border: 1px solid #3a3f5c;
        border-radius: 10px;
        padding: 1.5rem;
        margin: 1rem 0;
        line-height: 1.7;
    }

    /* Cover letter box */
    .letter-box {
        background: #1a2420;
        border: 1px solid #2d4a3e;
        border-radius: 10px;
        padding: 1.5rem;
        margin: 1rem 0;
        font-family: Georgia, serif;
        line-height: 1.8;
        white-space: pre-wrap;
    }

    /* Requirements tags */
    .req-tag {
        display: inline-block;
        background: #1e2540;
        border: 1px solid #3a4a7c;
        border-radius: 14px;
        padding: 3px 10px;
        font-size: 12px;
        color: #8ab4f8;
        margin: 3px;
    }

    /* Divider */
    hr { border-color: #2a2f45; }
</style>
""", unsafe_allow_html=True)


# ── Initialize session state ───────────────────────────────────────────────────
# st.session_state persists between Streamlit reruns within the same browser tab
if "graph" not in st.session_state:
    st.session_state.graph = build_graph()
    st.session_state.config = {"configurable": {"thread_id": "streamlit-session-1"}}
    st.session_state.stage = "input"       # Stages: input → analysis → done
    st.session_state.progress_msgs = []


# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("# 📄 Job Application AI Agent")
st.markdown("*Paste your CV and a job description — the agent extracts requirements, analyses your fit, and writes a tailored cover letter.*")
st.markdown("---")


# ═══════════════════════════════════════════════════════════════════════════════
# STAGE 1: Input — just the job description (CV is read from cv.txt)
# ═══════════════════════════════════════════════════════════════════════════════
if st.session_state.stage == "input":
    st.markdown('<div class="step-badge">Step 1 of 3 — Paste the job description</div>', unsafe_allow_html=True)

    # Load CV from file — no need for the user to paste it every time
    try:
        with open("cv.txt", encoding="utf-8") as f:
            cv_text = f.read()
        st.caption("✅ CV loaded from cv.txt")
    except FileNotFoundError:
        st.error("❌ cv.txt not found. Make sure cv.txt is in the same folder as app.py.")
        st.stop()

    st.markdown("#### 🏢 Job Description")
    st.caption("Paste the full job description from the company's listing.")
    job_desc = st.text_area(
        label="jd_input",
        label_visibility="collapsed",
        placeholder="Paste the job description here...\n\nExample:\nSoftware Engineer — Acme Corp\n\nWe are looking for a backend engineer with:\n- 3+ years of Python experience\n- Experience with cloud platforms (AWS/GCP)...",
        height=450,
        key="jd_input",
    )

    st.markdown("")

    col_btn, col_info = st.columns([2, 5])
    with col_btn:
        analyse_clicked = st.button("🔍 Analyse →", type="primary", use_container_width=True)

    with col_info:
        if not job_desc:
            st.caption("⬅️ Paste a job description to continue")

    if analyse_clicked:
        if not job_desc.strip():
            st.error("Please paste the job description before continuing.")
        else:
            # Reset graph state for a fresh run
            st.session_state.graph = build_graph()
            st.session_state.config = {"configurable": {"thread_id": "streamlit-session-1"}}
            st.session_state.progress_msgs = []

            initial_state = {
                "job_description": job_desc,
                "cv_text": cv_text,
                "human_approved": False,
                "messages": [],
            }

            with st.spinner("🤖 Extracting requirements and analysing your CV..."):
                # Run the graph up to the interrupt (stops before generate_cover_letter)
                for event in st.session_state.graph.stream(initial_state, st.session_state.config):
                    for key, value in event.items():
                        if isinstance(value, dict) and "messages" in value:
                            msgs = value["messages"]
                            if msgs:
                                st.session_state.progress_msgs.append(msgs[-1])

            st.session_state.stage = "analysis"
            st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# STAGE 2: Analysis — show gap analysis and ask for approval
# ═══════════════════════════════════════════════════════════════════════════════
elif st.session_state.stage == "analysis":
    st.markdown('<div class="step-badge">Step 2 of 3 — Review the analysis, then decide</div>', unsafe_allow_html=True)

    graph_state = st.session_state.graph.get_state(st.session_state.config).values

    for msg in st.session_state.progress_msgs:
        st.markdown(f'<div class="progress-msg">{msg}</div>', unsafe_allow_html=True)

    st.markdown("")

    # Show extracted requirements as tags
    requirements = graph_state.get("extracted_requirements", [])
    if requirements:
        st.markdown("#### 🔍 Extracted Requirements")
        st.caption(f"{len(requirements)} requirements found in the job description")
        tags_html = " ".join(f'<span class="req-tag">{r}</span>' for r in requirements)
        st.markdown(tags_html, unsafe_allow_html=True)
        st.markdown("")

    # Render gap analysis — try structured JSON first, fall back to raw text
    gap_raw = graph_state.get("gap_analysis", "")
    if gap_raw:
        st.markdown("#### 📊 Gap Analysis")

        try:
            gap = json.loads(gap_raw)

            # Fit score banner
            score = gap.get("fit_score", "?")
            score_note = gap.get("fit_score_note", "")
            score_color = "#2d6e3e" if isinstance(score, int) and score >= 7 else "#7a5c1e" if isinstance(score, int) and score >= 5 else "#7a2e2e"
            st.markdown(f"""
            <div style="background:{score_color}22; border:1px solid {score_color}55; border-radius:8px;
                        padding:12px 18px; margin-bottom:1rem; display:flex; align-items:center; gap:16px;">
                <span style="font-size:2rem; font-weight:700; color:{score_color};">{score}/10</span>
                <span style="color:#ccc; font-size:0.9rem;">{score_note}</span>
            </div>
            """, unsafe_allow_html=True)

            col_l, col_r = st.columns(2)

            with col_l:
                matches = gap.get("strong_matches", [])
                st.markdown(f"**✅ Strong Matches** ({len(matches)})")
                for m in matches:
                    st.markdown(f"""
                    <div style="background:#1a2e1a; border-left:3px solid #3a7a3a; padding:8px 12px;
                                border-radius:0 6px 6px 0; margin:4px 0;">
                        <div style="color:#e8e8e8; font-size:0.85rem; font-weight:600;">{m.get('requirement','')}</div>
                        <div style="color:#9cb89c; font-size:0.8rem; margin-top:2px;">{m.get('evidence','')}</div>
                    </div>
                    """, unsafe_allow_html=True)

            with col_r:
                gaps = gap.get("gaps", [])
                st.markdown(f"**⚠️ Gaps** ({len(gaps)})")
                for g in gaps:
                    st.markdown(f"""
                    <div style="background:#2a2010; border-left:3px solid #7a6020; padding:8px 12px;
                                border-radius:0 6px 6px 0; margin:4px 0;">
                        <div style="color:#e8e8e8; font-size:0.85rem; font-weight:600;">{g.get('requirement','')}</div>
                        <div style="color:#c8a860; font-size:0.8rem; margin-top:2px;">{g.get('note','')}</div>
                    </div>
                    """, unsafe_allow_html=True)

            strategy = gap.get("strategy", "")
            if strategy:
                st.markdown("")
                st.markdown(f"""
                <div style="background:#1a2035; border:1px solid #3a4a7c; border-radius:8px;
                            padding:12px 16px; margin-top:0.5rem;">
                    <div style="color:#8ab4f8; font-size:0.8rem; font-weight:600; margin-bottom:4px;">💡 STRATEGY</div>
                    <div style="color:#ccc; font-size:0.875rem; line-height:1.6;">{strategy}</div>
                </div>
                """, unsafe_allow_html=True)

        except (json.JSONDecodeError, TypeError):
            # Fallback: render raw text
            st.markdown(f'<div class="analysis-box">{gap_raw.replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)

    st.markdown("")
    st.markdown("---")
    st.markdown("#### What do you want to generate?")

    col1, col2, col3 = st.columns([3, 3, 2])

    with col1:
        if st.button("✍️ Cover letter + CV →", type="primary", use_container_width=True):
            st.session_state.graph.update_state(
                st.session_state.config,
                {"human_approved": True}
            )
            with st.spinner("Generating cover letter and tailored CV..."):
                for event in st.session_state.graph.stream(None, st.session_state.config):
                    for key, value in event.items():
                        if isinstance(value, dict) and "messages" in value:
                            msgs = value["messages"]
                            if msgs:
                                st.session_state.progress_msgs.append(msgs[-1])
            st.session_state.stage = "done"
            st.rerun()

    with col2:
        if st.button("📄 CV only →", type="secondary", use_container_width=True):
            st.session_state.graph.update_state(
                st.session_state.config,
                {"human_approved": True, "cover_letter": "__skip__"}
            )
            with st.spinner("Generating tailored CV..."):
                for event in st.session_state.graph.stream(None, st.session_state.config):
                    for key, value in event.items():
                        if isinstance(value, dict) and "messages" in value:
                            msgs = value["messages"]
                            if msgs:
                                st.session_state.progress_msgs.append(msgs[-1])
            st.session_state.stage = "done"
            st.rerun()

    with col3:
        if st.button("← Start Over", type="secondary", use_container_width=True):
            st.session_state.stage = "input"
            st.session_state.progress_msgs = []
            st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# STAGE 3: Done — show cover letter + tailored CV download
# ═══════════════════════════════════════════════════════════════════════════════
elif st.session_state.stage == "done":
    st.markdown('<div class="step-badge">Step 3 of 3 — Your cover letter and tailored CV are ready</div>', unsafe_allow_html=True)

    # Show all progress messages
    for msg in st.session_state.progress_msgs:
        st.markdown(f'<div class="progress-msg">{msg}</div>', unsafe_allow_html=True)

    st.markdown("")

    final_state = st.session_state.graph.get_state(st.session_state.config).values
    cover_letter = final_state.get("cover_letter", "")
    cv_docx_path = final_state.get("cv_docx_path", "")
    company_name = final_state.get("company_name", "Company")
    cv_only_mode = cover_letter == "__skip__"

    # CV download button (always shown if available)
    def render_cv_download():
        if cv_docx_path:
            try:
                with open(cv_docx_path, "rb") as f:
                    docx_bytes = f.read()
                st.download_button(
                    label="⬇️ Download tailored CV (.docx)",
                    data=docx_bytes,
                    file_name=cv_docx_path,
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True,
                    type="primary",
                )
            except FileNotFoundError:
                st.warning("CV file not found on disk.")
        else:
            st.caption("⚠️ CV generation failed — see messages above")

    if cv_only_mode:
        st.markdown("#### 📄 Your Tailored CV")
        st.caption(f"Tailored for {company_name}")
        render_cv_download()
        st.markdown("")
        col1, col2 = st.columns([2, 5])
        with col1:
            if st.button("🔄 Start Over", type="secondary", use_container_width=True):
                st.session_state.stage = "input"
                st.session_state.progress_msgs = []
                st.rerun()

    elif cover_letter:
        st.markdown("#### 📝 Cover Letter")
        st.markdown(f'<div class="letter-box">{cover_letter}</div>', unsafe_allow_html=True)

        st.markdown("")
        col1, col2, col3 = st.columns([2, 2, 3])

        with col1:
            st.download_button(
                label="⬇️ Download cover letter (.txt)",
                data=cover_letter,
                file_name="cover_letter.txt",
                mime="text/plain",
                use_container_width=True,
            )

        with col2:
            render_cv_download()

        with col3:
            if st.button("🔄 Start Over", type="secondary", use_container_width=True):
                st.session_state.stage = "input"
                st.session_state.progress_msgs = []
                st.rerun()

    else:
        st.error("Something went wrong. Please start over.")
        if st.button("← Start Over"):
            st.session_state.stage = "input"
            st.rerun()