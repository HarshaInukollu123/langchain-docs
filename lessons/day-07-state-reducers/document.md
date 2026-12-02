# Day 7: State and reducers

> LangGraph starts here. Before graphs get smart, they need a shared place to keep what they know: the **state**.

## The scenario

A ShopDesk ticket goes through three steps: classify it, look up the order, draft a reply. Each step must read what the earlier ones found and add its own findings. That shared space is the state. **No model and no API key are needed today**: the nodes are plain Python, so you can watch state work with nothing else in the way.

## Three terms, plainly

- **State**: the shared data of one graph run, defined as a `TypedDict`. Every node can read all of it.
- **Node**: a function that takes the state and returns a *partial update*, only the keys it wants to change. LangGraph applies that update to the state.
- **Reducer**: the rule for merging a node's update into the existing value of a key. With no reducer, the new value overwrites the old one. With one, you choose: append to a list, keep the highest value, or anything else you can write as a function `(old, new) -> merged`.

An **edge** connects one node to the next. `START` and `END` mark where the graph begins and ends.

## The idea

```python
class SmartState(TypedDict):
    urgency: Annotated[str, highest_urgency]      # custom reducer
    notes: Annotated[list[str], operator.add]     # append instead of overwrite
    reply: str                                    # no reducer: overwrite

def look_up_order(state):
    return {"urgency": "high", "notes": ["found the order (delayed!)"]}   # partial update

builder = StateGraph(SmartState)
builder.add_node("look_up_order", look_up_order)
builder.add_edge(START, "look_up_order")
graph = builder.compile()
graph.invoke({"customer_message": "..."})
```

## What the lesson does

| Step | What happens | What to notice |
|---|---|---|
| 1 | Build a 3-node graph and print its Mermaid diagram | Paste it into mermaid.live to get a picture for your post |
| 2 | Run it with a **plain** state | `urgency` ends as `low` and only one note survives. `look_up_order` found a delay, then `draft_reply` overwrote it |
| 3 | Run the **same nodes** with reducers | `urgency` stays `high` and all three notes are kept. Only the state definition changed |
| 4 | A tiny chat graph with `add_messages` | The node returns one message and the reducer appends it. This is the same mechanism that built the message list on Day 6 |

## Run it

```bash
uv run python lessons/day-07-state-reducers/lesson.py
```

## What you should see

This is a real run (no model involved, so your output will match):

```text
=== 2. Plain state (no reducers) ===
urgency: low    <- 'high' was found, then overwritten
notes  : ['draft_reply: wrote the reply']    <- only the last note survived

=== 3. Smart state (reducers) ===
urgency: high    <- the highest value won
notes  :
  - classify: customer asks about an order
  - look_up_order: found the order (delayed!)
  - draft_reply: wrote the reply

=== 4. add_messages: the chat reducer ===
  HumanMessage: Hello
  AIMessage: Hi! How can ShopDesk help?
```

## Gotchas

1. **Return partial updates, not the whole state.** A node only returns the keys it changes. LangGraph merges the rest for you.
2. **Overwriting is silent.** Without a reducer, a later node replaces an earlier value and nothing warns you. That's exactly what happened to `urgency` in step 2.
3. **A reducer's first call sees an empty default.** I hit this while building today's lesson: my first version crashed with a `KeyError` because `old` was `""` on the first write. Always handle "nothing there yet".
4. **With `operator.add`, return a list.** `{"notes": ["found it"]}` works. Returning a bare string does not.
5. **`add_messages` merges by message id.** New messages are appended. A message with an id that already exists replaces the old one, which is how edits and tool results land in the right place.
6. **Nodes are plain functions.** You can test each one by calling it with a dictionary, with no model and no graph.

## Try it yourself

- Add a `"customer_tier"` key to `SmartState` with no reducer and set it in `classify`. Does it survive to the end?
- Write a reducer `keep_longest(old, new)` for the `reply` key. What does the final reply look like?
- Remove `Annotated[..., operator.add]` from `notes` in `SmartState` and run step 3 again. Which output changes?

## Where this goes next

Today every run followed the same fixed path. Day 8 adds routing: the graph looks at the state and decides which node runs next.

[← Day 6: `create_agent` and middleware](../day-06-create-agent/document.md) · Next: Day 8, Routing

## LinkedIn post (copy and paste)

```text
Day 7/30: LangGraph state and reducers. Where the graph keeps what it knows.

My support ticket goes through three steps: classify, look up the order, draft a reply. Each step needs what the earlier ones found. In LangGraph, that shared space is the state.

Three terms, plainly:

→ State: the shared data of one graph run, written as a TypedDict. Every node can read all of it.

→ Node: a function that reads the state and returns a partial update, only the keys it wants to change.

→ Reducer: the rule for merging an update into a key. No reducer means the new value overwrites the old one. With a reducer you choose: append to a list, keep the highest value, or any function (old, new) -> merged.

The lesson that stuck: I ran the same three nodes twice.

Plain state: the order lookup found a delay and set urgency to high. The reply node then wrote "low" without thinking. Final urgency: low. Notes: only the last one survived. No error.

Same nodes, with reducers: urgency stays high, all three notes are kept. Only the state definition changed.

urgency: Annotated[str, highest_urgency]
notes: Annotated[list[str], operator.add]

Things I'd have wanted to know earlier:
1. Overwriting is silent. Nothing warns you.
2. A reducer's first call gets an empty default as "old". My first version crashed on it.
3. add_messages is the same idea, and it's what builds an agent's message list.

No model or API key needed for today's lesson.

Day 8: routing. The graph decides what runs next.

Repo (bring your own API key): <link>

#LangChain #LangGraph #LangSmith #AIEngineering #Python
```
