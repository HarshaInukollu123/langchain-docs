# Day 8: Routing

> Day 7's graph followed one fixed path. Today the graph looks at the state and chooses which node runs next.

## The scenario

Tickets differ. An order question needs an order lookup. A stock question needs a stock check. Someone asking for a manager should go straight to a human. And an order that turns out to be delayed should reach a human even if the customer was polite. **No model and no API key are needed today**: the router is plain Python.

## Three terms, plainly

- **Edge**: a connection from one node to the next. A normal edge always leads to the same node.
- **Conditional edge**: an edge whose destination is chosen at run time. After a node finishes, LangGraph calls a function that looks at the state and picks where to go.
- **Routing function**: that function. It reads the state and returns the *name* of the next node. It doesn't change the state, it only chooses.

## The idea

```python
def route_after_lookup(state) -> Literal["escalate", "draft_reply"]:
    return "escalate" if state["order_delayed"] else "draft_reply"

builder.add_conditional_edges("look_up_order", route_after_lookup)
```

The `Literal[...]` return type lists the possible destinations. LangGraph uses it to draw the diagram correctly.

## What the lesson does

The graph has five nodes: `classify`, `look_up_order`, `check_stock`, `draft_reply` and `escalate`. There are two routing decisions:

1. After `classify`: order question, stock question, request for a person, or something else.
2. After `look_up_order`: if the order is delayed, escalate; otherwise draft a normal reply.

| Step | What happens | What to notice |
|---|---|---|
| 1 | Print the graph as Mermaid | Dashed lines are routing decisions. Paste it into mermaid.live for a picture |
| 2 | Run four different messages through the same graph | Each takes a different path, printed from a `path` list that every node appends to (the Day 7 reducer again) |

## Run it

```bash
uv run python lessons/day-08-routing/lesson.py
```

## What you should see

A real run (no model involved, so yours will match):

```text
Customer: Hi! I ordered a pair of running shoes last week (order #1042) ...
  path : classify -> look_up_order -> escalate
  reply: [sent to a human agent]

Customer: Hi, where is order #1043?
  path : classify -> look_up_order -> draft_reply
  reply: [auto-reply] Wool hiking socks (2-pack): Delivered. Left at the front door yesterday.

Customer: Hello, are the wool hiking socks back in stock? No rush at all.
  path : classify -> check_stock -> draft_reply
  reply: [auto-reply] Wool Hiking Socks: currently out of stock.

Customer: I want to speak to a manager about my last purchase.
  path : classify -> escalate
  reply: [sent to a human agent]
```

The first customer never asked for a person. The graph escalated because `look_up_order` *found* a delay. Routing on what a node discovered, not only on the customer's words, is where routing gets powerful.

## Gotchas

1. **A routing function returns a node name.** If it returns a name that doesn't exist, the run fails. I tested a router that returned `"zzz"` and got a `KeyError`. Typos in names are the usual cause.
2. **Keep the `Literal[...]` return type** (or pass a list of destinations as the third argument). Without it the diagram can't tell where the edges go.
3. **Routers choose, nodes change state.** Don't try to update state inside a routing function. Put the update in a node. Day 9 shows `Command`, which lets one node do both.
4. **Order of rules matters.** My `classify` checks for "manager" before "order", so a message with both goes to a human. The keyword rules here are a teaching shortcut and are brittle. In a real system the classifier is a model with structured output (Day 4), and the routing function stays exactly the same.
5. **A routing function can return a list of names.** Those nodes then run in parallel. That is Day 11.
6. **Branches can rejoin.** `check_stock` and the "delivered" path both end at `draft_reply`. A normal edge from several nodes to one node is fine.

## Try it yourself

- Add a `"refund"` category. Make `classify` return it when the message says "refund" and route it to `escalate`.
- Add a fifth message: "Do you sell running shoes?" Which path does it take, and is that the path you'd want?
- Replace `classify` with the Day 4 `with_structured_output(Ticket)` call and keep `route_after_classify` as it is (you'll map the ticket's `category` to the node names).

## Where this goes next

Day 9 introduces `Command`: one node updates the state and chooses what runs next in the same return. It also lets a graph loop back to an earlier step.

[← Day 7: State and reducers](../day-07-state-reducers/document.md) · Next: Day 9, `Command` and loops

## LinkedIn post (copy and paste)

```text
Day 8/30: LangGraph routing. The graph decides what runs next.

On Day 7 every support ticket followed the same fixed path. Real tickets don't. An order question needs a lookup. A stock question needs a stock check. A request for a manager should skip straight to a human.

Three terms, plainly:

→ Edge: a connection from one node to the next. A normal edge always leads to the same place.

→ Conditional edge: an edge whose destination is chosen at run time. After a node finishes, a function looks at the state and picks where to go.

→ Routing function: that function. It reads the state and returns the name of the next node. It only chooses. It doesn't change the state.

def route_after_lookup(state) -> Literal["escalate", "draft_reply"]:
    return "escalate" if state["order_delayed"] else "draft_reply"

builder.add_conditional_edges("look_up_order", route_after_lookup)

My favorite result: the first customer never asked for a person. The order lookup found a delay, so the graph escalated anyway. Routing on what a node discovered, not only on what the customer said.

Things I'd have wanted to know earlier:
1. Return a node name that doesn't exist and the run fails. Typos bite.
2. Keep the Literal return type. It's how the diagram knows where edges go.
3. Routers choose. Nodes change state. Keep them separate.

No model or API key needed for today's lesson.

Day 9: Command. One node updates state and picks the next step.

Repo (bring your own API key): <link>

#LangChain #LangGraph #LangSmith #AIEngineering #Python
```
