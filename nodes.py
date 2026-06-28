# nodes.py
# ---------------------------------------------------------------------------
# This file contains the four "nodes" — the individual steps the agent takes.
# Each node is just a Python function that:
#   - receives the current state (the notepad)
#   - does something (usually calls the LLM)
#   - returns a dictionary of updates to write back to the state
#
# The four nodes are:
#   1. extract_requirements  — pulls the key requirements out of the JD
#   2. analyse_gaps          — compares JD requirements against your CV
#   3. request_human_approval — pauses and waits for you to say yes/no
#   4. generate_cover_letter  — writes the actual cover letter
# ---------------------------------------------------------------------------

import json
import re
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from state import AgentState

# We use Claude Haiku here — it's fast and cheap, perfect for this task.
# It costs roughly $0.001 per full run of this agent.
llm = ChatAnthropic(model="claude-haiku-4-5")


# ── Node 1: Extract requirements from the job description ─────────────────────
def extract_requirements(state: AgentState) -> dict:
    """
    Reads the job description and pulls out a structured list of requirements.
    e.g. ["3+ years Python experience", "Familiarity with REST APIs", ...]
    """
    prompt = f"""You are a job requirements extractor.

Given this job description, extract a clean list of required skills, experience, 
and qualifications. Be specific and concrete.

Return ONLY a JSON array of strings, no other text, no markdown, no explanation.
Example format: ["Requirement 1", "Requirement 2", "Requirement 3"]

Job description:
{state['job_description']}
"""
    response = llm.invoke([HumanMessage(content=prompt)])

    # Try to parse the JSON array from the response
    match = re.search(r'\[.*\]', response.content, re.DOTALL)
    if match:
        try:
            requirements = json.loads(match.group())
        except json.JSONDecodeError:
            requirements = [response.content]  # fallback: treat whole response as one item
    else:
        requirements = [response.content]

    return {
        "extracted_requirements": requirements,
        "messages": state.get("messages", []) + [
            f"✅ Step 1/3: Extracted {len(requirements)} requirements from the job description"
        ]
    }


# ── Node 2: Gap analysis ───────────────────────────────────────────────────────
def analyse_gaps(state: AgentState) -> dict:
    """
    Compares the extracted JD requirements against your CV.
    Produces an honest, structured assessment: what you have, what you're missing,
    and an overall fit score out of 10.
    """
    requirements_str = "\n".join(f"- {r}" for r in state["extracted_requirements"])

    prompt = f"""You are a sharp, experienced recruiter and career coach whose job is to 
advocate for strong candidates. Your goal is to find every credible angle that makes 
this candidate look good for this role, while being accurate.

Job requirements:
{requirements_str}

Candidate CV:
{state['cv_text']}

Return ONLY valid JSON — no markdown, no explanation, just the JSON object:

{{
  "strong_matches": [
    {{"requirement": "requirement text", "evidence": "specific evidence from CV"}}
  ],
  "gaps": [
    {{"requirement": "requirement text", "note": "brief honest note — frame as transferable or learnable where possible"}}
  ],
  "fit_score": 8,
  "fit_score_note": "one sentence justification",
  "strategy": "2-3 sentences: what to lead with in the cover letter and CV, what angle makes this candidate most compelling for this specific role"
}}

Guidelines:
- Be generous but accurate — if a skill is adjacent or transferable, count it as a match
- Gaps should be framed constructively, not as dealbreakers unless they genuinely are
- strategy should be upbeat and specific — this is coaching advice, not a verdict
- fit_score should reflect genuine potential, not just exact keyword matches
"""
    response = llm.invoke([HumanMessage(content=prompt)])

    # Store both raw text and parsed structure
    raw = response.content
    try:
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        parsed = json.loads(match.group()) if match else {}
    except (json.JSONDecodeError, AttributeError):
        parsed = {}

    # Store as JSON string — app.py will parse and render it nicely
    gap_analysis_out = json.dumps(parsed) if parsed else raw

    return {
        "gap_analysis": gap_analysis_out,
        "messages": state.get("messages", []) + [
            "✅ Step 2/4: Gap analysis complete — review below before proceeding"
        ]
    }


# ── Node 3: Human-in-the-loop checkpoint ──────────────────────────────────────
def request_human_approval(state: AgentState) -> dict:
    """
    This node doesn't call the LLM at all.
    It's a checkpoint — the agent pauses here and waits for the user to say
    whether they want to proceed with cover letter generation.
    
    LangGraph's interrupt_before mechanism handles the actual pause.
    This node just adds a message to the log.
    """
    return {
        "messages": state.get("messages", []) + [
            "⏸️  Waiting for your approval — review the gap analysis above, then decide"
        ]
    }


# ── Node 4: Generate cover letter ─────────────────────────────────────────────
def generate_cover_letter(state: AgentState) -> dict:
    """
    Uses the gap analysis to write a tailored, honest cover letter.
    It knows what to emphasise (strong matches) and how to handle gaps
    (acknowledge honestly rather than ignore or oversell).
    """
    requirements_str = "\n".join(f"- {r}" for r in state["extracted_requirements"])

    prompt = f"""You are a top-tier cover letter writer whose job is to make strong 
candidates land interviews. You write with confidence and specificity.

Write a cover letter for Daniel Zaslavsky.

Job requirements:
{requirements_str}

Daniel's CV:
{state['cv_text']}

Strategy from gap analysis:
{state['gap_analysis']}

Cover letter guidelines:
- 3 tight paragraphs, confident and direct — not humble, not grovelling
- Opening: lead with the most relevant and impressive thing Daniel has done — 
  make the reader sit up. No "I am writing to apply for..."
- Middle: 2-3 concrete accomplishments that directly address what this role needs.
  Use numbers and specifics from the CV (hours saved, companies served, etc.)
- Closing: assertive call to action — not "I hope to hear from you"
- Tone: like a senior professional who knows their worth, not a graduate begging for a chance
- Do NOT use: "passionate", "excited to apply", "team player", "think outside the box",
  "would be a great fit", "I believe I"
- Around 280-320 words — tight is better than padded
"""
    response = llm.invoke([HumanMessage(content=prompt)])

    return {
        "cover_letter": response.content,
        "messages": state.get("messages", []) + [
            "✅ Step 3/4: Cover letter generated"
        ]
    }


# ── Node 5: Generate tailored CV (.docx) ──────────────────────────────────────
def generate_tailored_cv(state: AgentState) -> dict:
    """
    Reads profile.md (the full content library), picks the right bullets,
    framing, and projects based on the JD, then calls generate_cv.py to
    produce a tailored one-page .docx CV.
    """
    import json, re, os

    # Load the full profile content library
    profile_path = os.path.join(os.path.dirname(__file__), "profile.md")
    try:
        with open(profile_path, encoding="utf-8") as f:
            profile_text = f.read()
    except FileNotFoundError:
        return {
            "cv_docx_path": "",
            "messages": state.get("messages", []) + [
                "⚠️ profile.md not found — CV generation skipped"
            ]
        }

    requirements_str = "\n".join(f"- {r}" for r in state["extracted_requirements"])

    prompt = f"""You are an expert CV tailoring assistant for Daniel Zaslavsky.
Your job is to make Daniel look as strong as possible for this specific role,
by selecting and ordering his real experience to lead with what matters most.

## Job Description Requirements:
{requirements_str}

## Gap Analysis and Strategy:
{state['gap_analysis']}

## Daniel's Full Profile (content library):
{profile_text}

## Instructions:
1. Determine the role_type: one of ai-engineer, ai-automation, data-analyst, data-engineer, solutions-engineer, general
2. Write a punchy, role-specific "about" paragraph — do NOT just copy the generic one.
   It should feel written for THIS role. 2-3 sentences max.
3. Select and ORDER experience bullets so the most relevant ones lead
4. Reorganise skills clusters to put the most relevant cluster first
5. Extract the company name from the job description
6. Choose a job title that mirrors the JD's language (e.g. if they say "ML Engineer", use that)

Return ONLY valid JSON, no markdown, no explanation:

{{
  "role_type": "ai-engineer",
  "company_name": "Acme Corp",
  "title": "AI Engineer",
  "about": "...(punchy, role-specific about paragraph — NOT the generic one)...",
  "jobs": [
    {{
      "title": "Data Operations Engineer",
      "company": "Wisor.AI",
      "dates": "2025–Present",
      "bullets": ["bullet text 1", "bullet text 2"]
    }},
    {{
      "title": "Data Specialist",
      "company": "Wisor.AI",
      "dates": "2024–2025",
      "bullets": ["bullet text"]
    }},
    {{
      "title": "Munitions Expert",
      "company": "Israel Defense Forces",
      "dates": "2015–2018",
      "bullets": ["Commanded soldiers and managed logistics databases for the Northern District. Awarded three certificates of distinction."]
    }}
  ],
  "projects": [],
  "skills": [
    {{"label": "AI and Agents", "values": "Anthropic API, MCP, ..."}},
    {{"label": "Cloud and Backend", "values": "AWS (Lambda, S3, EC2), ..."}},
    {{"label": "Data and Analytics", "values": "Python (Pandas, NumPy, scikit-learn), ..."}},
    {{"label": "Programming", "values": "Python, Java, Kotlin, C/C++, Git"}}
  ]
}}

HARD RULES:
- Never invent experience Daniel does not have
- No em-dashes in body text — use commas or rewrite
- "Two years" not "2 years"
- LangGraph/LangChain in Skills only — not in experience bullets
- Do not include "Tel Aviv" in any job entry
- About paragraph: 2-3 sentences max, role-specific
- Do not include the RFQ pipeline or file complexity scoring
- projects array should be empty [] unless a project genuinely strengthens this application
"""

    response = llm.invoke([HumanMessage(content=prompt)])

    # Parse JSON
    try:
        text = response.content
        match = re.search(r'\{.*\}', text, re.DOTALL)
        cv_data = json.loads(match.group()) if match else json.loads(text)
    except (json.JSONDecodeError, AttributeError) as e:
        return {
            "cv_docx_path": "",
            "messages": state.get("messages", []) + [
                f"⚠️ CV generation failed (JSON parse error): {e}"
            ]
        }

    # Generate the .docx
    from generate_cv import generate_cv
    company_name = cv_data.get("company_name", "Company").replace(" ", "_")
    output_path = f"Daniel_Zaslavsky_{company_name}.docx"

    try:
        generate_cv(cv_data, output_path)
    except Exception as e:
        return {
            "cv_docx_path": "",
            "messages": state.get("messages", []) + [
                f"⚠️ CV .docx generation failed: {e}"
            ]
        }

    return {
        "cv_docx_path": output_path,
        "company_name": cv_data.get("company_name", ""),
        "messages": state.get("messages", []) + [
            f"✅ Step 4/4: Tailored CV generated — Daniel_Zaslavsky_{company_name}.docx"
        ]
    }