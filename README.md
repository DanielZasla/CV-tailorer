# Job Application AI Agent

A stateful AI agent that automates job applications end-to-end — from parsing a job description to generating a tailored cover letter and role-specific `.docx` CV. Built with LangGraph to demonstrate production-grade agentic patterns: human-in-the-loop checkpointing, conditional routing, and structured LLM outputs.

**Cost per full run: ~$0.001** (Claude Haiku)

---

## What It Does

Paste a job description. The agent:

1. **Extracts** 10–30 structured requirements from the JD
2. **Analyses the gap** between those requirements and your CV — what you match, what you're missing, and a fit score (1–10) with coaching strategy
3. **Pauses for your review** — you see the full analysis before anything is written (HITL checkpoint)
4. **Generates a cover letter** — 3 tight paragraphs, real metrics, no clichés ("passionate", "excited", "team player" are banned)
5. **Produces a tailored `.docx` CV** — relevant bullets selected and reordered for this specific role type

---

## Architecture

Five LangGraph nodes share a single `AgentState` TypedDict:

```
[START]
   ↓
extract_requirements   →  LLM parses JD into a JSON list of requirements
   ↓
analyse_gaps           →  LLM compares JD vs CV → fit score, matches, gaps, strategy
   ↓
request_approval       →  HITL checkpoint — graph pauses, MemorySaver holds state
   ↓  (human_approved = True)
generate_cover_letter  →  LLM writes 280–320 word letter guided by gap strategy
   ↓
generate_tailored_cv   →  LLM selects bullets from profile.md → python-docx renders .docx
   ↓
[END]
```

**Patterns demonstrated:**

| Pattern | Implementation |
|---|---|
| Human-in-the-loop | `interrupt_before=["generate_cover_letter"]` + `MemorySaver` |
| Conditional routing | `add_conditional_edges` on `human_approved` flag |
| Structured LLM output | Prompts request JSON; regex extraction with raw-text fallback |
| Role-adaptive content | `profile.md` content library; Node 5 LLM selects bullets per role type |
| Dual entry points | CLI (`agent.py`) and Streamlit web UI (`app.py`) over the same graph |
| Progress logging | `messages` field in state accumulates per-node status for UI display |

---

## Project Structure

```
LangGraphProj/
├── agent.py          # StateGraph definition + CLI runner
├── app.py            # Streamlit 3-stage wizard (input → analysis → download)
├── nodes.py          # Five node functions
├── state.py          # AgentState TypedDict
├── generate_cv.py    # Programmatic .docx generation (python-docx)
├── profile.md        # Full content library — all CV bullets with role-type tags
├── cv.txt            # Your CV as plain text (the nodes read this)
├── requirements.txt
└── .env              # ANTHROPIC_API_KEY (not committed)
```

---

## Setup

**Requirements:** Python 3.10+, an [Anthropic API key](https://console.anthropic.com)

```bash
git clone <your-repo-url> && cd LangGraphProj

python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows

pip install -r requirements.txt

echo "ANTHROPIC_API_KEY=sk-ant-api03-..." > .env
```

Then add your content:
- `cv.txt` — your CV as plain text
- `profile.md` — full content library with role-type tagged bullets (see existing file for format)

---

## Running

### Web UI
```bash
streamlit run app.py
```
Opens at `http://localhost:8501`. Three stages: paste JD → review analysis → download outputs.

### CLI
```bash
python agent.py
```
Paste JD (double Enter to submit), review gap analysis in terminal, approve to generate.

---

## State Schema

```python
class AgentState(TypedDict):
    job_description: str          # raw JD input
    cv_text: str                  # plain-text CV
    company_name: str             # extracted for output filename
    extracted_requirements: list  # parsed JD requirements
    gap_analysis: str             # JSON: fit_score, strong_matches, gaps, strategy
    human_approved: bool          # HITL routing flag
    cover_letter: str             # generated letter
    cv_docx_path: str             # path to output .docx
    messages: list                # progress log
```

---

## Output Quality

### Cover Letter
- 280–320 words, 3 paragraphs
- Confident tone — no filler phrases, uses numbers/metrics from your CV
- Gap strategy from Node 2 guides what to emphasise and how to address weaknesses

### Tailored CV
- LLM reads the full content library (`profile.md`) + gap analysis
- Selects and reorders bullets by relevance to role type (AI engineer, data analyst, solutions engineer, etc.)
- Adapts the about paragraph framing per role
- Hard constraints: no invented experience, no em-dashes
- Pixel-accurate `.docx` — Calibri fonts, navy/blue palette, right-aligned dates via tab stops, custom `>` bullets

---

## Tech Stack

| Package | Purpose |
|---|---|
| `langgraph` | State machine orchestration |
| `langchain-anthropic` | Claude API (Haiku for all nodes) |
| `streamlit` | Web UI |
| `python-docx` + `lxml` | `.docx` generation and XML styling |
| `python-dotenv` | `.env` loading |

To improve output quality, swap `claude-haiku-4-5` for `claude-sonnet-4-6` in `nodes.py`.

---

## What to Put on Your CV

> **Job Application AI Agent** · Python, LangGraph, Anthropic Claude  
> Stateful 5-node AI agent that extracts JD requirements, performs CV gap analysis, and generates tailored cover letters and `.docx` CVs. Implements human-in-the-loop approval via LangGraph `interrupt_before` and `MemorySaver` checkpointing. Dual interface: Streamlit web app + CLI.

---

## Extending It

- **Persistent storage** — swap `MemorySaver` for `SqliteSaver` to survive restarts and track application history
- **Native tool use** — replace regex JSON parsing with Claude's `tool_use` API for guaranteed structured output
- **Self-evaluation loop** — score the cover letter, iterate until fit ≥ 7/10
- **Multi-job ranking** — run gap analysis on N jobs, sort by fit score, generate only for the top picks
- **PDF output** — render the `.docx` to PDF via `docx2pdf`
- **RAG over CV** — chunk `profile.md` into ChromaDB for semantic bullet retrieval instead of full-context selection

---

## Resources

- [LangGraph docs](https://langchain-ai.github.io/langgraph/)
- [LangGraph HITL guide](https://langchain-ai.github.io/langgraph/how-tos/human_in_the_loop/breakpoints/)
- [Anthropic API docs](https://docs.anthropic.com)
- [Streamlit docs](https://docs.streamlit.io)

---

## Licence

MIT
