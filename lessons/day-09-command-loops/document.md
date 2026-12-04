# Day 9: `Command` and loops

> Day 8's routing function only chooses the next node. `Command` lets a node update the state *and* choose in one return. Combined with an edge that goes backwards, that gives you a loop.

## The scenario

ShopDesk's rule is "reply in at most 3 sentences", but the first draft has 5. A **review** step checks the length. If the reply is too long, a **revise** step trims it and sends it back to review. This repeats until the reply passes. If it never passes, ShopDesk hands over to a human. **No model and no API key are needed today**: the nodes are plain Python.

## Three terms, plainly

- **Command**: a value a node can return instead of a plain state update. `Command(update={...}, goto="next_node")` changes the state *and* names the next node in one step.
- **Loop**: a graph path that goes back to an earlier node (here `revise -> review`). The graph repeats the cycle until something sends it out.
- **Recursion limit**: LangGraph's safety net. It stops a run that takes too many steps and raises `GraphRecursionError`, so a loop that never ends can't run forever.

## The idea

```python
def review(state) -> Command[Literal["revise", "send", "escalate"]]:
    n = count_sentences(state["draft"])
    if 1 <= n <= state["max_sentences"]:
        return Command(update={"path": ["review"]}, goto="send")
    if state["attempts"] >= state["max_attempts"]:
        return Command(update={"path": ["review"]}, goto="escalate")
    return Command(update={"path": ["review"]}, goto="revise")

builder.add_edge("revise", "review")     # the loop: back to review
```

No edge leaves `review`. Its `Command` decides where to go.

## What the lesson does

| Step | What happens | What to notice |
|---|---|---|
| 1 | Print the graph as Mermaid | The arrow from `revise` back to `review` is the loop. Dashed lines come from `Command` |
| 2 | Run with a limit of 3 sentences | 5 sentences, then 4, then 3: it revises twice, then sends |
| 3 | Run with a limit of 1 sentence | Impossible to meet, so after 2 revisions the cap sends it to `escalate` |
| 4 | Run with no cap and an impossible rule | LangGraph stops it with `GraphRecursionError` at `recursion_limit=10` |

## Run it

```bash
uv run python lessons/day-09-command-loops/lesson.py
```

## What you should see

A real run (no model involved, so yours will match):

```text
=== 2. Loop until the reply is short enough ===
  review: 5 sentence(s) (limit 3), attempts so far: 0
  review: 4 sentence(s) (limit 3), attempts so far: 1
  review: 3 sentence(s) (limit 3), attempts so far: 2
path  : write_draft -> review -> revise -> review -> revise -> review -> send
status: sent
final : Thanks so much for reaching out! Your Trail Runner running shoes shipped with SwiftShip but are delayed at the regional hub. We expect them within 2 business days.

=== 3. A cap on the loop: 1 sentence is not enough room ===
path  : write_draft -> review -> revise -> review -> revise -> review -> escalate
status: escalated

=== 4. recursion_limit: the safety net for a loop that never ends ===
Stopped by LangGraph at recursion_limit=10 (GraphRecursionError).
```

## Gotchas

1. **Every loop needs an exit.** Keep a counter in the state (`attempts`), update it in a node, and check it against a cap. Don't rely on the recursion limit as your exit.
2. **The default recursion limit is very high.** In the LangGraph version I tested it is about 10,000 steps. With a model call inside the loop, a runaway loop gets expensive fast. Set your own `recursion_limit` in the config.
3. **Annotate the return type.** `-> Command[Literal["revise", "send", "escalate"]]` tells LangGraph, and the diagram, where this node can go. I checked: with the annotation the dashed edges appear.
4. **`goto` must name a real node.** A typo fails at run time, like a bad routing function on Day 8.
5. **`Command` or conditional edge?** Use `Command` when the node that did the work already knows where to go next. Use a conditional edge when routing is a separate decision, or when several nodes share it.
6. **The reviewer here is plain code, and that's the point.** In a real system `review` could be a model call. The loop shape stays the same. Day 12 builds exactly that with a model-based evaluator.

## Try it yourself

- Change `max_sentences` to 2 and `max_attempts` to 3. What does the path look like?
- Make `revise` drop the *first* sentence instead of the last. Read the final reply: what got lost?
- Add a `status` of `"needs_review"` for replies that were revised more than once, and route them to a different node.

## Where this goes next

Day 10 builds the classic ReAct loop with a ready-made `ToolNode`: the model asks for a tool, the tool runs, the result goes back, and it repeats. That is the same loop shape as today's, with a model in the middle.

[← Day 8: Routing](../day-08-routing/document.md) · Next: Day 10, ReAct agent with `ToolNode`

## LinkedIn post (copy and paste)

```text
Day 9/30: LangGraph Command and loops. A graph that can go back.

ShopDesk's rule: reply in at most 3 sentences. The first draft had 5. So a review step checks the length, a revise step trims it, and the result goes back to review. Repeat until it passes. That's a loop.

Three terms, plainly:

→ Command: a value a node can return instead of a plain update. Command(update={...}, goto="next") changes the state and names the next node in one step.

→ Loop: a path that goes back to an earlier node. The graph repeats the cycle until something sends it out.

→ Recursion limit: LangGraph's safety net. It stops a run that takes too many steps and raises GraphRecursionError.

def review(state) -> Command[Literal["revise", "send", "escalate"]]:
    ...
    return Command(update={...}, goto="revise")

builder.add_edge("revise", "review")

Run it three ways:
- Limit of 3 sentences: 5, then 4, then 3. Sent.
- Limit of 1 sentence (impossible): after 2 tries, escalate to a human.
- No cap and an impossible rule: LangGraph stops it with GraphRecursionError.

Things I'd have wanted to know earlier:
1. Every loop needs its own exit: a counter in the state and a cap.
2. I checked the default recursion limit. In the version I tested it's about 10,000 steps. With a model in the loop, that gets expensive. Set your own.
3. Annotate Command's return type with Literal, or the diagram can't show where it goes.

No model or API key needed for today's lesson.

Day 10: the ReAct loop with ToolNode. Same loop shape, with a model in the middle.

Repo (bring your own API key): <link>

#LangChain #LangGraph #LangSmith #AIEngineering #Python
```
