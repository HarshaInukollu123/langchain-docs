# Day 6: `create_agent` and middleware

> On Day 3 you wrote the tool loop by hand. Today one function builds it for you, and middleware lets you add rules around it without touching the loop.

## The scenario

ShopDesk's loop works, but every new rule (log the tool calls, hide customer emails, stop runaway calls) would mean editing the loop. `create_agent` gives you the loop ready-made, and middleware is where those rules go.

## Three terms, plainly

- **Agent**: a model that runs in a loop: it decides, uses a tool, reads the result, and repeats until it can answer. `create_agent` builds this loop from a model, a list of tools and instructions.
- **Middleware**: a small piece of code that runs at set points around the model and the tools. It can log, change, block or retry what passes through, and the loop itself stays untouched.
- **Hook**: one of those set points. Examples: before the agent starts, before each model call, around each model call, around each tool call (`wrap_tool_call`), after each model response, after the agent finishes.

## The idea

```python
agent = create_agent(
    model=model,
    tools=[get_order_status],
    system_prompt=TOOLS_SYSTEM_PROMPT,
    middleware=[log_tool_calls, PIIMiddleware("email", strategy="redact")],
)
result = agent.invoke({"messages": [{"role": "user", "content": "Where is order #1042?"}]})
result["messages"]   # the same message list you built by hand on Day 3
```

A custom middleware is just a function around the tool call:

```python
@wrap_tool_call
def log_tool_calls(request, handler):
    print("calling", request.tool_call["name"])
    return handler(request)      # handler runs the real tool
```

## What the lesson does

| Step | What happens | What to notice |
|---|---|---|
| 1 | `create_agent(...)`, then `invoke` with the order question | One call replaces the whole Day 3 loop |
| 2 | Print the message chain | `HumanMessage -> AIMessage(tool call) -> ToolMessage -> AIMessage`, exactly Day 3 |
| 3 | Send "Thanks, that's all I needed!" | The chain is only `HumanMessage -> AIMessage`: the agent decided no tool was needed |
| 4 | Add `@wrap_tool_call` middleware | Prints the tool name, arguments and timing for every tool call |
| 5 | Add `PIIMiddleware("email", strategy="redact")` | The email in the customer's message becomes `[REDACTED_EMAIL]` before the model sees it |

## Run it

```bash
uv run python lessons/day-06-create-agent/lesson.py
```

If you turned tracing on in Day 5, each `invoke` shows up in LangSmith as a trace you can open.

## What you should see

This is the shape of the output. Your wording will differ, so replace the answers with your real run.

```text
=== 2. What happened inside (compare with Day 3) ===
HumanMessage -> AIMessage(tool call: get_order_status) -> ToolMessage -> AIMessage

=== 3. A message that needs no tool ===
HumanMessage -> AIMessage

=== 4. Custom middleware: log every tool call ===
  [middleware] calling get_order_status with {'order_id': '1042'}
  [middleware] get_order_status finished in 1 ms

=== 5. Built-in middleware: redact emails before the model sees them ===
What the customer typed: Where is order #1042? You can email me at sam.rivera@example.com ...
What the agent kept    : Where is order #1042? You can email me at [REDACTED_EMAIL] ...
```

I ran steps 2 to 5 against a scripted fake model, so the chains, the middleware prints and the redaction are real behaviour of the library. Only the model's wording is unverified.

## Gotchas

1. **No magic.** The agent is the Day 3 loop. The tool docstring is still a prompt, and every tool call still gets a matching `ToolMessage`.
2. **Always call `handler(request)`** in `wrap_tool_call`, unless you mean to block the tool. If you skip it, you must return a `ToolMessage` yourself, or the model's request is left unanswered.
3. **Order matters.** Middleware runs in the order of your list. The first wrap-style middleware is the outermost layer.
4. **PII middleware only covers what you switch on.** By default it checks the input. Tool results and model output need `apply_to_tool_results=True` or `apply_to_output=True`. Its built-in detectors catch common patterns such as emails, so treat it as one layer, not a full privacy guarantee. Day 25 covers guardrails properly.
5. **Redaction is permanent for that run.** The agent really never sees the email, so it can't use it later either. That's the point, but plan for it.
6. **More built-in middleware exists** (summarization, human approval, retries, call limits). We use them when their day arrives: summarization on Day 15, approvals on Day 19.

## Try it yourself

- Change the redaction `strategy` to `"mask"` or `"hash"` and compare what the agent keeps.
- Add `ToolCallLimitMiddleware(run_limit=1)` to the agent and ask about two orders in one message. What happens to the second call?
- Make `log_tool_calls` return `ToolMessage(content="Orders are paused", tool_call_id=request.tool_call["id"])` instead of calling `handler`. The tool never runs. What does the model say?

## Where this goes next

`create_agent` returns a LangGraph graph under the hood. Day 7 starts LangGraph by looking at the state that an agent like this carries around.

[← Day 5: First LangSmith trace](../day-05-langsmith-trace/document.md) · Next: Day 7, State and reducers

## LinkedIn post (copy and paste)

```text
Day 6/30: create_agent and middleware. Stop hand-writing the agent loop.

On Day 3 I wrote the tool loop by hand: ask, run the tool, send the result back, ask again. Today one function does it.

Three terms, plainly:

→ Agent: a model that runs in a loop. It decides, uses a tool, reads the result and repeats until it can answer. create_agent builds that loop from a model, tools and instructions.

→ Middleware: small pieces of code that run at set points around the model and the tools. They can log, change, block or retry what passes through, and the loop itself stays untouched.

→ Hook: one of those set points, like before each model call or around each tool call.

agent = create_agent(model=model, tools=[get_order_status],
    middleware=[log_tool_calls, PIIMiddleware("email", strategy="redact")])

The message chain it returns is exactly the Day 3 loop: Human, AI with a tool call, Tool, AI.

Then two rules, with no change to the loop:
- A custom wrap_tool_call logs every tool call and its timing.
- Built-in PIIMiddleware turns "sam.rivera@example.com" into [REDACTED_EMAIL] before the model ever sees it.

Things I'd have wanted to know earlier:
1. In wrap_tool_call, call handler(request) or return your own ToolMessage. Never leave a tool call unanswered.
2. Middleware runs in list order. The first one is the outermost layer.
3. PII redaction covers the input by default. Tool results and output need to be switched on.

Day 7: LangGraph starts. What state does this agent carry around?

Repo (bring your own API key): <link>

#LangChain #LangGraph #LangSmith #AIEngineering #Python
```
