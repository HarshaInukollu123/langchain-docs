"""Day 08 - Routing: the graph decides which node runs next.

ShopDesk scenario
-----------------
On Day 7 every ticket followed the same path. Real tickets differ: an order
question needs an order lookup, a stock question needs a stock check, and
someone asking for a manager should go straight to a human. Today the graph
looks at the state and CHOOSES the next step.

No model and no API key are needed today. The router is plain Python.

What you will learn
-------------------
1. A routing function - reads the state, returns the NAME of the next node
2. add_conditional_edges - connect a node to the routing function
3. Routing on something a node just found (a delayed order goes to a human)
4. Several branches that join again at one node
5. Reading the path a run took

Run it (from the repo root)
---------------------------
    uv run python lessons/day-08-routing/lesson.py
"""

import operator
import re
from typing import Annotated, Literal

from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

from shared.shopdesk import ORDERS, ROUTING_MESSAGES, STOCK


class TicketState(TypedDict):
    customer_message: str
    category: str  # set by classify: "order" | "stock" | "human" | "other"
    order_delayed: bool  # set by look_up_order
    reply: str
    path: Annotated[list[str], operator.add]  # every node adds its name (Day 7!)


# ---- Nodes: each one does a small job and records that it ran ----------------
def classify(state: TicketState) -> dict:
    text = state["customer_message"].lower()
    if "manager" in text or "human" in text:
        category = "human"
    elif "stock" in text or "available" in text:
        category = "stock"
    elif "order" in text:
        category = "order"
    else:
        category = "other"
    return {"category": category, "path": ["classify"]}


def look_up_order(state: TicketState) -> dict:
    match = re.search(r"#(\d+)", state["customer_message"])
    order = ORDERS.get(match.group(1)) if match else None
    if order is None:
        return {
            "reply": "I could not find that order.",
            "order_delayed": False,
            "path": ["look_up_order"],
        }
    delayed = "delayed" in order["detail"].lower()
    return {
        "reply": f"{order['item']}: {order['status']}. {order['detail']}",
        "order_delayed": delayed,
        "path": ["look_up_order"],
    }


def check_stock(state: TicketState) -> dict:
    text = state["customer_message"].lower()
    for product, count in STOCK.items():
        if product in text:
            answer = f"{count} in stock." if count else "currently out of stock."
            return {"reply": f"{product.title()}: {answer}", "path": ["check_stock"]}
    return {"reply": "Which product do you mean?", "path": ["check_stock"]}


def draft_reply(state: TicketState) -> dict:
    reply = state.get("reply") or "Thanks for writing in! Could you tell me more?"
    return {"reply": f"[auto-reply] {reply}", "path": ["draft_reply"]}


def escalate(state: TicketState) -> dict:
    return {"reply": "[sent to a human agent]", "path": ["escalate"]}


# ---- Routing functions: read the state, return the NEXT NODE'S NAME ----------
# The Literal[...] return type tells LangGraph (and the diagram) the possible
# destinations. A routing function does not change the state. It only chooses.
def route_after_classify(
    state: TicketState,
) -> Literal["look_up_order", "check_stock", "escalate", "draft_reply"]:
    return {
        "order": "look_up_order",
        "stock": "check_stock",
        "human": "escalate",
        "other": "draft_reply",
    }[state["category"]]


def route_after_lookup(state: TicketState) -> Literal["escalate", "draft_reply"]:
    # Routing on something a node just FOUND, not just on the customer's words.
    return "escalate" if state["order_delayed"] else "draft_reply"


def build():
    builder = StateGraph(TicketState)
    for node in (classify, look_up_order, check_stock, draft_reply, escalate):
        builder.add_node(node)  # the node's name is its function name

    builder.add_edge(START, "classify")
    builder.add_conditional_edges("classify", route_after_classify)
    builder.add_conditional_edges("look_up_order", route_after_lookup)
    builder.add_edge("check_stock", "draft_reply")  # a normal edge: always the same
    builder.add_edge("draft_reply", END)
    builder.add_edge("escalate", END)
    return builder.compile()


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main() -> None:
    graph = build()

    section("1. The graph (dashed lines are routing decisions)")
    print(graph.get_graph().draw_mermaid())
    print("(Paste that into mermaid.live to see it as a picture.)")

    section("2. Four messages, four different paths")
    for message in ROUTING_MESSAGES:
        result = graph.invoke({"customer_message": message, "path": []})
        print(f"\nCustomer: {message}")
        print("  path :", " -> ".join(result["path"]))
        print("  reply:", result["reply"])

    print("\nDay 9 adds Command: one node updates the state AND chooses what's next.")


if __name__ == "__main__":
    main()
