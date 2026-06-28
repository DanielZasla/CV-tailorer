# state.py
# ---------------------------------------------------------------------------
# This file defines the "state" — the object that gets passed from node to
# node as the agent works through its steps.
#
# Think of it like a notepad that every step in the process can read from
# and write to. It starts mostly empty and fills up as the agent runs.
# ---------------------------------------------------------------------------

from typing import TypedDict, Optional, List


class AgentState(TypedDict):
    job_description: str              # The raw job description text the user pastes in
    cv_text: str                      # Daniel's CV as plain text (from cv.txt)
    company_name: str                 # Extracted company name (used in CV filename)
    extracted_requirements: List[str] # JD broken into a list of individual requirements
    gap_analysis: str                 # The LLM's honest assessment of fit
    human_approved: bool              # Has the user said "yes, proceed"?
    cover_letter: str                 # The final cover letter output
    cv_docx_path: str                 # Path to the generated tailored .docx CV
    messages: List[str]               # Progress log shown in the UI