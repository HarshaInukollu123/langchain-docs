"""Day 09 - Command and loops: update the state AND choose what's next.

ShopDesk scenario
-----------------
ShopDesk's rule is "reply in at most 3 sentences". The first draft has 5. A
REVIEW step checks the length. If it is too long, a REVISE step shortens it
and sends it back to review. Repeat until it passes. That is a LOOP.

No model and no API key are needed today. The nodes are plain Python.

What you will learn
-------------------
1. Command   - one return that updates the state AND names the next node
2. A loop    - an edge that goes BACK to an earlier node
3. A cap     - stop looping after N tries and hand over to a human
4. recursion_limit - LangGraph's safety net for loops that never end

Run it (from the repo root)
---------------------------
    uv run python lessons/day-09-command-loops/lesson.py
"""

import operator
import re
from typing import Annotated, Literal

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command
from typing_extensions import TypedDict

from shared.shopdesk import LONG_DRAFT_REPLY


class ReplyState(TypedDict):
    draft: str
    attempts: int  # how many times we have revised
    max_attempts: int  # stop looping after this many revisions
    max_sentences: int  # the rule: at most this many sentences
    status: str  # "sent" or "escalated"
    path: Annotated[list[str], operator.add]


def count_sentences(text: str) -> int:
    return len([s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s])


# ---- Nodes ---------------------------------------------------------------------
def write_draft(state: ReplyState) -> dict:
    return {"draft": LONG_DRAFT_REPLY, "attempts": 0, "path": ["write_draft"]}


def review(state: ReplyState) -> Command[Literal["revise", "send", "escalate"]]:
    """Check the rule, then decide what happens next, in ONE return."""
    n = count_sentences(state["draft"])
    ok = 1 <= n <= state["max_sentences"]
    print(
        f"  review: {n} sentence(s) (limit {state['max_sentences']}), attempts so far: {state['attempts']}"
    )

    if ok:
        return Command(update={"path": ["review"]}, goto="send")
    if state["attempts"] >= state["max_attempts"]:
        return Command(update={"path": ["review"]}, goto="escalate")
    return Command(update={"path": ["review"]}, goto="revise")


def revise(state: ReplyState) -> dict:
    # Simple rule: drop the LAST sentence (closing filler) and keep the facts.
    sentences = re.split(r"(?<=[.!?])\s+", state["draft"].strip())
    shorter = " ".join(sentences[:-1]) if len(sentences) > 1 else state["draft"]
    return {"draft": shorter, "attempts": state["attempts"] + 1, "path": ["revise"]}


def send(state: ReplyState) -> dict:
    return {"status": "sent", "path": ["send"]}


def escalate(state: ReplyState) -> dict:
    return {"status": "escalated", "path": ["escalate"]}


def build():
    builder = StateGraph(ReplyState)
    for node in (write_draft, review, revise, send, escalate):
        builder.add_node(node)
    builder.add_edge(START, "write_draft")
    builder.add_edge("write_draft", "review")
    builder.add_edge("revise", "review")  # <- the loop: back to review
    builder.add_edge("send", END)
    builder.add_edge("escalate", END)
    return builder.compile()  # no edge leaves "review": its Command chooses


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main() -> None:
    graph = build()

    section("1. The graph (note the arrow from revise back to review)")
    print(graph.get_graph().draw_mermaid())

    # 2. Command + loop: revise until the rule is met ---------------------------
    section("2. Loop until the reply is short enough")
    result = graph.invoke({"max_attempts": 3, "max_sentences": 3, "path": []})
    print("path  :", " -> ".join(result["path"]))
    print("status:", result["status"])
    print("final :", result["draft"])

    # 3. A cap: the rule is impossible here, so we give up and escalate ----------
    section("3. A cap on the loop: 1 sentence is not enough room")
    result = graph.invoke({"max_attempts": 2, "max_sentences": 1, "path": []})
    print("path  :", " -> ".join(result["path"]))
    print("status:", result["status"])

    # 4. The safety net: no cap, impossible rule ---------------------------------
    section("4. recursion_limit: the safety net for a loop that never ends")
    try:
        graph.invoke(
            {"max_attempts": 10_000, "max_sentences": 0, "path": []},
            config={"recursion_limit": 10},
        )
    except GraphRecursionError:
        print("Stopped by LangGraph at recursion_limit=10 (GraphRecursionError).")
        print(
            "The default limit is very high (about 10,000 steps in current LangGraph)."
        )
        print("With a model inside the loop that is a lot of cost. Set your own limit.")

    print("\nDay 10 builds the classic ReAct loop with a ready-made ToolNode.")


if __name__ == "__main__":
    main()
