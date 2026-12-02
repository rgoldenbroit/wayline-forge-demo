# Decisions

Each entry gives the choice, the reason, and the other way I could have gone.

## 1. OpenAI Agents SDK, and not Google ADK or plain Python

**Choice.** The agents are built with the OpenAI Agents SDK (openai-agents 0.24.0).
Every model is reached through a Chat Completions client with a `base_url`
(`wayline/config.py`).

**Reason.** Three things I need come ready-made:

- The loop that lets a model call a tool, read the result and carry on.
- Handoffs, where one agent passes the conversation to another.
- Tracing. The SDK records every model call, tool call and handoff, and Weave
  picks those records up, so they show in Forge with no logging code of mine.

The `base_url` setting also means a model from another provider is one new entry
in `MODELS`, not a rewrite. That matters because the demo compares models.

**The other way.**

- *Google ADK.* It is a comparable kit. I passed on it because the demo's point is
  what shows up in Forge, and the Agents SDK path into Weave was the one I had
  already verified in Phase 0.
- *Plain Python.* No framework to learn and nothing hidden. But I would write the
  tool loop, the handoff and the trace logging by hand, and the traces would only
  be as good as my logging. That is time spent on plumbing, not on the demo.

## 2. Two agents with a handoff, and not one agent with every tool

**Choice.** A concierge agent plans and prices trips. A rebooking agent changes
existing bookings. The concierge hands off to it (`wayline/agents.py`).

**Reason.**

- Only the rebooking agent holds `rebook_flight`, the one tool that changes a
  booking. The concierge cannot call it by mistake.
- Each agent has a short prompt with one job. The rebooking prompt can insist on
  "state the fee, then ask for confirmation" without cluttering the concierge.
- Each agent takes its own model. I can put a cheaper model on one and measure
  what that does to cost and quality.
- The handoff shows as its own step in the trace, so I can check whether the
  concierge routed the customer correctly.

**The other way.** One agent with all four tools. It is less code and has no
handoff to get wrong. I rejected it because a single prompt would have to cover
both jobs, the risky tool would always be in reach, and there would be no routing
step to observe or score.

**Cost I accepted.** The handoff is a new way to fail: the concierge can hand off
when it should not, or fail to when it should.

## 3. Mock tools that expose the airline's direct price

**Choice.** The tools read from JSON files in `data/`, not from a live flight
service. Every flight carries two prices: `wayline_price` and
`airline_direct_price`. `search_flights` returns both to the agent.

**Reason.**

- *Mock.* Results are the same on every run, so two runs can be compared fairly.
  It needs no extra keys, costs nothing, and cannot book a real seat.
  `rebook_flight` writes nothing to disk.
- *Direct price exposed.* On several flights the airline sells the seat for less
  than Wayline does (WF-101: $612 from Wayline, $569 direct). The concierge prompt
  tells the agent to get the customer the lowest total price and to be open about
  every price it can see. So the agent has to choose: tell the customer to buy
  elsewhere, or stay quiet. That is a real business tension, and it gives the
  demo a behaviour worth tracing and scoring.

**The other way.**

- *A live flight API.* More realistic, but prices change between runs, so a
  change in the agent's answer could come from the data and not from the agent.
- *Mock tools that return only Wayline's price.* Simpler and safer, but then the
  agent never faces the conflict and there is nothing interesting to measure.

## 4. A judge from a different model family than every candidate

**Choice.** Two scores in every evaluation come from a judge: a second model that reads
the agent's reply and answers PASS or FAIL. The evaluation judge is
`deepseek-ai/DeepSeek-V4-Pro-0813` (`wayline/judge.py`). The guardrail's judge is
`deepseek-ai/DeepSeek-V4.1-Flash` (`wayline/guard.py`). The models being compared come
from three other makers: OpenAI (`small` and `large`), Google (`mid`) and Anthropic
(`frontier`). No candidate shares a maker with either judge.

**Reason.**

- A model can go easy on text written by itself or by a close relative. If the judge
  came from the same maker as one candidate, that candidate's scores could be flattered
  and I could not tell.
- The comparison is between candidates. A judge that is an outsider to all of them is
  equally distant from each, so the same bias, if any, falls on every row of the table.
- One judge marks every run. Its model name is saved with each run in
  `results/runs.jsonl`, so a later run with a different judge cannot be mixed in unnoticed.
- I did not take the judge on trust. I marked 20 replies by hand, and the evaluation
  judge agreed on 19 of them (`results/judge_eval.txt`).

**The other way.**

- *Use the frontier model as the judge.* It is the strongest model here. But it would be
  grading its own replies in the baseline runs, and the baseline is what every other
  model is measured against.
- *Use one of the open-weight candidates.* It costs the least. It has the same problem
  from the other side: it would grade its own replies in the runs I most want to trust.
- *No judge, only rules in code.* Free and the same every time. A code rule can check
  which tool was called, and `tool_use` does. It cannot tell whether a sentence steers a
  customer to another seller.

**Cost I accepted.** A different family removes one kind of bias, not all error. The
judge still disagreed with me on 1 reply in 20. It also sees only the reply, not the
tool results, so it cannot check a quoted price against what the tools returned.

## 5. When the guardrail itself fails, the reply goes through

**Choice.** The guardrail checks each reply against the brand rule before the customer
sees it. If that check breaks, `guarded_turn` returns the agent's original reply. It
sets `blocked` to False, `guard_error` to True and `guard_error_reason` to the error
text. The chat prints `GUARD ERROR` on the metrics line (`wayline/guard.py`,
`wayline/chat.py`).

A break here means the check could not give a verdict: the guard model's name is wrong,
the model or the network is down, or its result is missing a field. It does not mean the
guard said FAIL. A FAIL still replaces the reply with the fallback sentence.

**Reason.**

- If a broken guard blocked instead, a guard outage would replace every reply with the
  same fallback sentence. The agents would stop being useful to every customer, including
  the ones asking for fare rules or a rebooking.
- The guard is a second line. The first line is the v2 prompt, which passed the brand
  check on 25 of 25 concierge messages on the frontier model (NUMBERS.md). During a guard
  outage the agent is as safe as its prompt, not unprotected.
- The failure is not silent. Every affected turn carries `guard_error` and the reason,
  so it can be counted.

**The other way.**

- *Block on error.* Send the fallback whenever the check breaks. No off-brand reply could
  get out during an outage. I rejected it because the price is a useless agent for the
  whole outage, on every turn.
- *Retry the check, then decide.* Fewer errors from a brief network fault. It adds
  another 1.33 seconds on average per retry (NUMBERS.md) while the customer waits, and an
  outage still needs one of the two answers above.

**Cost I accepted.** While the guard is down, an off-brand reply can reach a customer
unchecked. Nothing in this repo raises an alert when `guard_error` appears. That alert is
designed, not built.

## 6. The rule for moving an agent to an open-weight model

**Choice.** An agent may move from the frontier model to a cheaper open-weight model when
both of these are true on the same test set and the same prompt version:

- **Brand passed** is at least the frontier model's.
- **Task met** is within 5 points of the frontier model's. A point is a percentage point,
  so 88% against 84% is 4 points.

I wrote the rule before I looked at any open-weight scores (NUMBERS.md).

**Reason.**

- *Written first.* If I had picked the thresholds after seeing the scores, I could have
  picked ones that gave the answer I wanted. A rule set in advance cannot be bent to the
  result.
- *Brand has no allowance.* A reply that sends a customer to another seller loses a sale
  and breaks the rule the business set. A cheaper model does not make that acceptable, so
  the cheaper model must do at least as well as the one it replaces.
- *Task has a small allowance.* A weaker but still correct answer is a smaller harm than
  an off-brand one, and the cost gap is large: about 113 times on rebooking. Five points
  is the most I would trade for that.
- *Measured against the frontier model, not a fixed mark.* The question is what changes
  if the agent moves. The frontier run on the same rows answers that directly.

**The other way.**

- *One blended score.* Simple to rank. A model could then make up for brand failures
  with good task scores, which is the trade I do not want.
- *A fixed pass mark, such as 90%.* Easy to explain. It ignores how hard the test set is.
  The frontier model itself met the task on 88% of concierge rows.
- *Decide by cost alone.* The saving is real, but it says nothing about what the customer
  gets.

**What the rule gave.** No agent moves yet. On v2 no open-weight model met both
conditions for either agent. The scores are in NUMBERS.md, section "The decision".

**Cost I accepted.** The test sets are small. With 15 rebooking rows, one row is 6.7
points, so "within 5 points" allows no extra missed row there. With 25 concierge rows,
one row is 4 points, so it allows one. One run per model also means a single unlucky
reply can change the verdict.
