"""Day 07 - State and reducers: LangGraph's shared whiteboard.

ShopDesk scenario
-----------------
A support ticket moves through three steps: classify it, look up the order,
draft a reply. Each step needs to read what the earlier steps found and add
its own findings. In LangGraph that shared space is called STATE.

No model and no API key are needed today. The nodes are plain Python, so you
can see exactly how state works before an AI model joins in.

What you will learn
-------------------
1. State   - a TypedDict that every node can read
2. Nodes   - functions that read state and return a PARTIAL update
3. The default rule: a returned value OVERWRITES the old one
4. Reducers - a rule for MERGING updates (append a list, keep the highest...)
5. add_messages - the reducer behind every chat agent (remember Day 6?)

Run it (from the repo root)
---------------------------
    uv run python lessons/day-07-state-reducers/lesson.py
"""

import operator
import re
from typing import Annotated

from langchain.messages import AIMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict

from shared.shopdesk import CUSTOMER_MESSAGE, ORDERS

# ---- The reducer for urgency is just a function: (old, new) -> merged -------
# Reducers are ordinary functions, so you can write your own rules.
_RANK = {"low": 0, "medium": 1, "high": 2}


def highest_urgency(old: str, new: str) -> str:
    # The very first call receives an EMPTY default as "old" (here: ""),
    # so a reducer must handle "nothing there yet".
    if old not in _RANK:
        return new
    return new if _RANK[new] >= _RANK[old] else old


# ---- Two versions of the SAME state: only the reducers differ ---------------
class PlainState(TypedDict):
    customer_message: str
    order_status: str
    reply: str
    urgency: str  # no reducer: new value overwrites
    notes: list[str]  # no reducer: new list overwrites


class SmartState(TypedDict):
    customer_message: str
    order_status: str
    reply: str
    urgency: Annotated[str, highest_urgency]  # keep the most urgent value
    notes: Annotated[list[str], operator.add]  # append, never overwrite


# ---- Nodes: read the state, return ONLY what you want to change -------------
# The same three functions are used with both states.
def classify(state: dict) -> dict:
    return {"urgency": "medium", "notes": ["classify: customer asks about an order"]}


def look_up_order(state: dict) -> dict:
    match = re.search(r"#(\d+)", state["customer_message"])
    order = ORDERS.get(match.group(1)) if match else None
    if order is None:
        return {"order_status": "unknown", "notes": ["look_up_order: no order found"]}
    delayed = "delayed" in order["detail"].lower()
    return {
        "order_status": f"{order['status']}. {order['detail']}",
        "urgency": "high" if delayed else "low",
        "notes": [
            "look_up_order: found the order" + (" (delayed!)" if delayed else "")
        ],
    }


def draft_reply(state: dict) -> dict:
    # This node is cheerful and sets urgency to "low" without checking.
    # With a plain state that erases the "high" found earlier. Watch step 2 and 3.
    return {
        "reply": f"Your order status: {state['order_status']}",
        "urgency": "low",
        "notes": ["draft_reply: wrote the reply"],
    }


def build(state_type):
    builder = StateGraph(state_type)
    builder.add_node("classify", classify)
    builder.add_node("look_up_order", look_up_order)
    builder.add_node("draft_reply", draft_reply)
    builder.add_edge(START, "classify")
    builder.add_edge("classify", "look_up_order")
    builder.add_edge("look_up_order", "draft_reply")
    builder.add_edge("draft_reply", END)
    return builder.compile()


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main() -> None:
    start = {"customer_message": CUSTOMER_MESSAGE}

    # 1. The graph and its starting state ---------------------------------------
    section("1. The graph")
    plain_graph = build(PlainState)
    print(plain_graph.get_graph().draw_mermaid())
    print("(Paste that into mermaid.live to see it as a picture.)")

    # 2. No reducers: every update overwrites -----------------------------------
    section("2. Plain state (no reducers)")
    plain = plain_graph.invoke({**start, "notes": []})
    print("urgency:", plain["urgency"], "   <- 'high' was found, then overwritten")
    print("notes  :", plain["notes"], "   <- only the last note survived")

    # 3. With reducers: updates are merged --------------------------------------
    section("3. Smart state (reducers)")
    smart = build(SmartState).invoke({**start, "notes": []})
    print("urgency:", smart["urgency"], "   <- the highest value won")
    print("notes  :")
    for note in smart["notes"]:
        print("  -", note)

    # 4. The reducer every chat agent uses --------------------------------------
    section("4. add_messages: the chat reducer")

    class ChatState(TypedDict):
        messages: Annotated[list, add_messages]

    def greet(state: ChatState) -> dict:
        return {"messages": [AIMessage("Hi! How can ShopDesk help?")]}

    chat = StateGraph(ChatState)
    chat.add_node("greet", greet)
    chat.add_edge(START, "greet")
    chat.add_edge("greet", END)
    result = chat.compile().invoke({"messages": [{"role": "user", "content": "Hello"}]})
    for m in result["messages"]:
        print(f"  {type(m).__name__}: {m.content}")
    print("The node returned ONE message. add_messages appended it to the list.")
    print("That is why Day 6's agent result had a growing list of messages.")

    print("\nDay 8 adds routing: the graph decides which node runs next.")


if __name__ == "__main__":
    main()
