# agent.py
# ---------------------------------------------------------------------------
# The LangGraph state machine. Wires together all 5 nodes.
#
# Flow:
#   extract_requirements → analyse_gaps → request_approval
#   → generate_cover_letter → generate_tailored_cv → END
#
# Run CLI:  python agent.py
# Run UI:   python -m streamlit run app.py
# ---------------------------------------------------------------------------

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from state import AgentState
from nodes import (
    extract_requirements,
    analyse_gaps,
    request_human_approval,
    generate_cover_letter,
    generate_tailored_cv,
)


def should_generate(state: AgentState) -> str:
    if state.get("human_approved", False):
        return "generate"
    return "wait"


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("extract_requirements", extract_requirements)
    graph.add_node("analyse_gaps", analyse_gaps)
    graph.add_node("request_approval", request_human_approval)
    graph.add_node("generate_cover_letter", generate_cover_letter)
    graph.add_node("generate_tailored_cv", generate_tailored_cv)

    graph.set_entry_point("extract_requirements")
    graph.add_edge("extract_requirements", "analyse_gaps")
    graph.add_edge("analyse_gaps", "request_approval")

    graph.add_conditional_edges(
        "request_approval",
        should_generate,
        {
            "generate": "generate_cover_letter",
            "wait": END,
        },
    )
    graph.add_edge("generate_cover_letter", "generate_tailored_cv")
    graph.add_edge("generate_tailored_cv", END)

    memory = MemorySaver()
    return graph.compile(
        checkpointer=memory,
        interrupt_before=["generate_cover_letter"],
    )


if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    load_dotenv()

    app = build_graph()

    try:
        with open("cv.txt") as f:
            cv_text = f.read()
    except FileNotFoundError:
        print("❌ cv.txt not found.")
        exit(1)

    print("\n" + "=" * 60)
    print("JOB APPLICATION AI AGENT")
    print("=" * 60)
    print("\nPaste the job description. Press Enter twice when done:\n")

    lines = []
    blank_count = 0
    while blank_count < 2:
        line = input()
        if line == "":
            blank_count += 1
        else:
            blank_count = 0
        lines.append(line)
    job_description = "\n".join(lines).strip()

    config = {"configurable": {"thread_id": "cli-session"}}
    initial_state = {
        "job_description": job_description,
        "cv_text": cv_text,
        "human_approved": False,
        "messages": [],
    }

    print("\n⏳ Analysing...\n")
    for event in app.stream(initial_state, config):
        for key, value in event.items():
            if isinstance(value, dict) and "messages" in value:
                msgs = value["messages"]
                if msgs:
                    print(msgs[-1])

    state = app.get_state(config)
    print("\n" + "=" * 60)
    print("GAP ANALYSIS")
    print("=" * 60)
    print(state.values.get("gap_analysis", ""))

    approval = input("\nProceed with cover letter + tailored CV? (yes/no): ").strip().lower()
    if approval in ("yes", "y"):
        app.update_state(config, {"human_approved": True})
        print("\n⏳ Generating...\n")
        for event in app.stream(None, config):
            for key, value in event.items():
                if isinstance(value, dict) and "messages" in value:
                    msgs = value["messages"]
                    if msgs:
                        print(msgs[-1])

        final = app.get_state(config).values
        print("\n" + "=" * 60)
        print("COVER LETTER")
        print("=" * 60)
        print(final.get("cover_letter", ""))

        cv_path = final.get("cv_docx_path", "")
        if cv_path:
            print(f"\n✅ Tailored CV saved to: {cv_path}")
    else:
        print("\nCancelled.")