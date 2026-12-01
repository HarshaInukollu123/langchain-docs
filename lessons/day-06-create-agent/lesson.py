"""Day 06 - create_agent and middleware: the Day 3 loop, built for you.

ShopDesk scenario
-----------------
On Day 3 you wrote the tool loop by hand: ask, run the tool, send the result
back, ask again. Today ONE function, create_agent, does that loop for you.
Then we add MIDDLEWARE: small pieces that run around the model and the tools,
so we can log, redact or limit things without touching the loop.

What you will learn
-------------------
1. create_agent - model + tools + instructions in, a working agent out
2. The agent returns the same message list you built by hand on Day 3
3. The agent decides for itself when NOT to use a tool
4. Custom middleware (@wrap_tool_call) - code that wraps every tool call
5. Built-in middleware (PIIMiddleware) - redact emails before the model sees them

Run it (from the repo root, after setting up .env - see the README)
-------------------------------------------------------------------
    uv run python lessons/day-06-create-agent/lesson.py
"""

import time

from langchain.agents import create_agent
from langchain.agents.middleware import PIIMiddleware, wrap_tool_call
from langchain.tools import tool

from shared.config import get_model
from shared.shopdesk import (
    CUSTOMER_MESSAGE,
    EMAIL_MESSAGE,
    ORDERS,
    THANKS_MESSAGE,
    TOOLS_SYSTEM_PROMPT,
)


# The same order tool as Day 3, shortened. (Each lesson folder stands alone.)
@tool
def get_order_status(order_id: str) -> str:
    """Look up the status of a customer's order by its order number."""
    order = ORDERS.get(order_id.strip().lstrip("#"))
    if order is None:
        return f"No order found with ID {order_id}."
    return f"Order {order_id}: {order['item']} - {order['status']}. {order['detail']}"


# ---- Custom middleware: code that wraps EVERY tool call ----------------------
# handler(request) runs the real tool. You choose when (and whether) to call it,
# so you can log, time, retry, block or change the result.
@wrap_tool_call
def log_tool_calls(request, handler):
    call = request.tool_call
    print(f"  [middleware] calling {call['name']} with {call['args']}")
    start = time.perf_counter()
    result = handler(request)  # the tool really runs here
    ms = (time.perf_counter() - start) * 1000
    print(f"  [middleware] {call['name']} finished in {ms:.0f} ms")
    return result


def shape(messages) -> str:
    """Show a message list as a short chain, like the Day 3 diagram."""
    parts = []
    for m in messages:
        name = type(m).__name__
        calls = getattr(m, "tool_calls", None)
        if calls:
            name += f"(tool call: {calls[0]['name']})"
        parts.append(name)
    return " -> ".join(parts)


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main() -> None:
    model = get_model()

    # 1. One function builds the whole agent ------------------------------------
    section("1. create_agent: the loop you wrote on Day 3, done for you")
    agent = create_agent(
        model=model,
        tools=[get_order_status],
        system_prompt=TOOLS_SYSTEM_PROMPT,
    )
    result = agent.invoke({"messages": [{"role": "user", "content": CUSTOMER_MESSAGE}]})
    print("Answer:", result["messages"][-1].text)

    # 2. The result is a message list - the same one you built by hand ----------
    section("2. What happened inside (compare with Day 3)")
    print(shape(result["messages"]))

    # 3. The agent decides when a tool is NOT needed ----------------------------
    section("3. A message that needs no tool")
    result = agent.invoke({"messages": [{"role": "user", "content": THANKS_MESSAGE}]})
    print(shape(result["messages"]))
    print("Answer:", result["messages"][-1].text)

    # 4. Custom middleware ------------------------------------------------------
    section("4. Custom middleware: log every tool call")
    logged_agent = create_agent(
        model=model,
        tools=[get_order_status],
        system_prompt=TOOLS_SYSTEM_PROMPT,
        middleware=[log_tool_calls],
    )
    result = logged_agent.invoke(
        {"messages": [{"role": "user", "content": CUSTOMER_MESSAGE}]}
    )
    print("Answer:", result["messages"][-1].text)

    # 5. Built-in middleware ----------------------------------------------------
    section("5. Built-in middleware: redact emails before the model sees them")
    private_agent = create_agent(
        model=model,
        tools=[get_order_status],
        system_prompt=TOOLS_SYSTEM_PROMPT,
        middleware=[PIIMiddleware("email", strategy="redact", apply_to_input=True)],
    )
    result = private_agent.invoke(
        {"messages": [{"role": "user", "content": EMAIL_MESSAGE}]}
    )
    print("What the customer typed:", EMAIL_MESSAGE)
    print("What the agent kept    :", result["messages"][0].text)
    print("Answer:", result["messages"][-1].text)

    print("\nDay 7 starts LangGraph: the state that an agent like this carries around.")


if __name__ == "__main__":
    main()
