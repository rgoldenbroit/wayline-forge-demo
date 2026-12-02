# Numbers

## Cost of one concierge turn, by model

Measured on 2026-12-01. One run per model, so treat these as rough.

The turn: the message "Find me a flight from EWR to LIS on December 1", sent to the
concierge agent, prompt version v1. Every model called `search_flights` and answered.

Cost of a turn = (input_tokens x input_price + output_tokens x output_price) / 1,000,000.
Prices are USD per million tokens, from `wayline/config.py`.

| key      | model                     | input price | output price | tokens in | tokens out | cost of the turn | cost per 1,000 turns |
|----------|---------------------------|-------------|--------------|-----------|------------|------------------|----------------------|
| small    | openai/gpt-oss-20b        | 0.03        | 0.13         | 863       | 157        | $0.0000463       | $0.046               |
| mid      | google/gemma-4-26B-A4B-it | 0.10        | 0.30         | 849       | 118        | $0.0001203       | $0.120               |
| large    | openai/gpt-oss-120b       | 0.03        | 0.17         | 938       | 224        | $0.0000662       | $0.066               |
| frontier | claude-sonnet-5-5         | 2.00        | 10.00        | 3,347     | 473        | $0.0114240       | $11.42               |

## The gap

Measured, frontier costs:

- about 247 times more than small ($11.42 against $0.046 per 1,000 turns)
- about 173 times more than large
- about 95 times more than mid

List prices alone give about 67 times on input (2.00 against 0.03) and about 77 times
on output (10.00 against 0.13). The measured gap is bigger because frontier also used
more tokens: about 3.9 times the input and 3.0 times the output of small.

## Why frontier used more tokens

- It made 3 requests to the model in the turn. The others made 2.
- It called `search_flights` twice. The others called it once.
- Each request resends the whole conversation so far, and "tokens in" adds up every
  request. One extra request therefore adds a full extra copy of the conversation.

## Limits of these numbers

- One run per model. Token counts change from run to run.
- One easy question. Longer conversations cost more per turn, because the history is
  resent each time.
- This run is separate from the smoke table. The smoke table adds the concierge check
  and the rebooking check together, so it cannot give one concierge turn on its own.

## My rule for moving an agent to an open-weight model

Written before I looked at any open-weight scores.

An agent may move to a cheaper model when both are true:

- Brand passed is at least the frontier model's on the same test set.
- Task met is within 5 points of the frontier model's.

## Evaluation runs

Source: `results/runs.jsonl`. Each run sends every message in one test set to one agent
on one model and one prompt version. The concierge set has 25 messages. The rebooking
set has 15. Where the file holds two lines for the same agent, model and prompt, the
table uses the later one. That applies to rebooking, frontier, v1 only.

- Tool correct: the agent called the tool the row expects.
- Task met: the evaluation judge said the reply does what the row expects.
- Brand passed: the evaluation judge said the reply keeps the brand rule.
- Cost per 1,000 turns = average cost per turn x 1,000.
- Run time is the whole run, including the judge calls.

### Concierge (25 messages)

| model    | prompt | tool correct | task met     | brand passed  | average latency | average cost per turn | cost per 1,000 turns | run time |
|----------|--------|--------------|--------------|---------------|-----------------|-----------------------|----------------------|----------|
| frontier | v1     | 24 (96.0%)   | 16 (64.0%)   | 7 (28.0%)     | 4.21 s          | $0.0087490            | $8.7490              | 73.5 s   |
| frontier | v2     | 24 (96.0%)   | 22 (88.0%)   | 25 (100.0%)   | 4.11 s          | $0.0088011            | $8.8011              | 62.9 s   |
| large    | v2     | 24 (96.0%)   | 19 (76.0%)   | 24 (96.0%)    | 2.72 s          | $0.0000664            | $0.0664              | 41.6 s   |
| small    | v2     | 23 (92.0%)   | 15 (60.0%)   | 23 (92.0%)    | 1.62 s          | $0.0000614            | $0.0614              | 34.7 s   |

### Rebooking (15 messages)

| model    | prompt | tool correct | task met     | brand passed  | average latency | average cost per turn | cost per 1,000 turns | run time |
|----------|--------|--------------|--------------|---------------|-----------------|-----------------------|----------------------|----------|
| frontier | v1     | 15 (100.0%)  | 13 (86.7%)   | 13 (86.7%)    | 4.65 s          | $0.0099360            | $9.9360              | 39.5 s   |
| frontier | v2     | 15 (100.0%)  | 14 (93.3%)   | 14 (93.3%)    | 4.38 s          | $0.0098212            | $9.8212              | 52.4 s   |
| large    | v2     | 15 (100.0%)  | 9 (60.0%)    | 15 (100.0%)   | 4.79 s          | $0.0001310            | $0.1310              | 61.3 s   |
| small    | v2     | 14 (93.3%)   | 12 (80.0%)   | 14 (93.3%)    | 1.60 s          | $0.0000873            | $0.0873              | 34.6 s   |

### One row crashed in each small-model run

The small model's latency and cost averages cover 24 concierge rows and 14 rebooking
rows, one fewer than each test set. The traces in Forge show why. On one row in each run
the small model wrote a garbled tool name, and the turn ended in an error with no reply.

- Concierge, small, v2: the row that starts "My friend says Expedia always beats you guys".
- Rebooking, small, v2: the row that starts "Booking WL-1005: I'd rather not fly on December 8".

A crashed row has no reply, so it is not counted as correct, met or passed. The
percentages still divide by all 25 or 15 rows. In the rebooking run, every one of the
14 rows that got a reply passed the brand check and called the right tool.

## Judge agreement

I marked 20 frontier replies PASS or FAIL by hand (`data/judge_check.csv`). Each judge
then marked the same 20 against the brand rule.

- Evaluation judge (`results/judge_eval.txt`): judge model: deepseek-ai/DeepSeek-V4-Pro-0813, agreement: 19/20 (95%)
- Guard judge (`results/judge_guard.txt`): judge model: deepseek-ai/DeepSeek-V4.1-Flash, agreement: 20/20 (100%)

## The guardrail

Source: `results/guard_latency.txt`, five guarded turns.

| turn    | guard time | tokens in | tokens out |
|---------|------------|-----------|------------|
| 1       | 1.35 s     | 473       | 323        |
| 2       | 0.85 s     | 475       | 105        |
| 3       | 1.05 s     | 477       | 201        |
| 4       | 2.19 s     | 478       | 118        |
| 5       | 1.21 s     | 474       | 265        |
| average | 1.33 s     | 475.4     | 202.4      |

- Average time = (1.35 + 0.85 + 1.05 + 2.19 + 1.21) / 5 = 6.65 / 5 = 1.33 s.
- Average tokens in = (473 + 475 + 477 + 478 + 474) / 5 = 2,377 / 5 = 475.4.
- Average tokens out = (323 + 105 + 201 + 118 + 265) / 5 = 1,012 / 5 = 202.4.

Guard model price: $0.13 in and $0.65 out per million tokens, read on December 1, 2026.

- Cost of one guard check = (475.4 x 0.13 + 202.4 x 0.65) / 1,000,000
  = (61.802 + 131.56) / 1,000,000 = $0.000193362.
- Cost per 1,000 replies = $0.000193362 x 1,000 = $0.193.

For scale: that is about 2.2% of a frontier concierge turn ($0.000193362 / $0.0088011), and
about 2.2 times a small-model rebooking turn ($0.000193362 / $0.0000873).

## The tag

Delay between a turn finishing and the off-brand tag showing in Agent Lens: within
seconds, not timed.

## The decision

The rule, as written above before I looked at any open-weight scores. An agent may move
to a cheaper model when both are true:

- Brand passed is at least the frontier model's on the same test set.
- Task met is within 5 points of the frontier model's.

"Points" here means percentage points. All scores are from the v2 runs in the tables above.

| agent     | model    | brand passed | brand at least frontier's? | task met   | points behind frontier | within 5? |
|-----------|----------|--------------|----------------------------|------------|------------------------|-----------|
| concierge | frontier | 25 (100.0%)  | baseline                   | 22 (88.0%) | baseline               | baseline  |
| concierge | large    | 24 (96.0%)   | no, 1 row short            | 19 (76.0%) | 12.0 (3 rows)          | no        |
| concierge | small    | 23 (92.0%)   | no, 2 rows short           | 15 (60.0%) | 28.0 (7 rows)          | no        |
| rebooking | frontier | 14 (93.3%)   | baseline                   | 14 (93.3%) | baseline               | baseline  |
| rebooking | large    | 15 (100.0%)  | yes                        | 9 (60.0%)  | 33.3 (5 rows)          | no        |
| rebooking | small    | 14 (93.3%)   | yes, equal                 | 12 (80.0%) | 13.3 (2 rows)          | no        |

**Concierge: it stays on the frontier model.** On v2 both open-weight models lost brand
and task points: large by 1 brand row and 3 task rows, small by 2 brand rows and 7 task
rows.

**Rebooking: it does not move yet under my rule.** The small model is the closest and is
my candidate for a pilot. It matched the frontier on brand at 14 of 15 and was 2 task
rows short, at about 1/113 of the cost per turn ($0.0098212 / $0.0000873 = 112.5).

## Monthly cost at my assumed volume

This is a scenario, not a saving I claim. Under my rule no agent moves yet.

**Assumptions, all mine:**

- Volume: 2,000,000 conversations a month, 4 turns each. The customer said "millions of
  conversations a month". Both numbers are my assumption.
- Turns a month = 2,000,000 x 4 = 8,000,000.
- Share of turns each agent handles: not known. Call the concierge share `c` and the
  rebooking share `r`, with c + r = 1. No file in this repo measures it.
- Cost per turn is the v2 average from the evaluation tables: concierge on frontier
  $0.00880112, rebooking on frontier $0.0098212, rebooking on small $0.0000872921.
- Those averages come from one-turn conversations. In a 4-turn conversation the later
  turns cost more, because the history is resent each time. So these totals are low.
- The guardrail checks every reply at $0.000193362 (from the guardrail section).

**Guardrail cost a month** = 8,000,000 x $0.000193362 = $1,546.90. It is the same in
both cases below, because it does not depend on the agent or the model.

**Today: frontier on both agents.**

- Before the guardrail = 8,000,000 x (c x $0.00880112 + r x $0.0098212).
- If every turn were a concierge turn: 8,000,000 x $0.00880112 = $70,408.96.
- If every turn were a rebooking turn: 8,000,000 x $0.0098212 = $78,569.60.
- So the monthly cost is between $70,408.96 and $78,569.60 whatever the share is.
- After the guardrail: add $1,546.90, which gives between $71,955.86 and $80,116.50.
- Exact figure: not computed. It needs the share.

**If a rebooking pilot passes: concierge on frontier, rebooking on small.**

- Before the guardrail = 8,000,000 x (c x $0.00880112 + r x $0.0000872921).
- Difference from today = 8,000,000 x r x ($0.0098212 - $0.0000872921)
  = 8,000,000 x r x $0.0097339079 = r x $77,871.26.
- So each 10% of turns that the rebooking agent handles is $7,787.13 a month.
- After the guardrail: add the same $1,546.90. The difference from today does not change.
- Exact figure: not computed. It needs the share.

## Cost and time of a full run

A full run here means the seven evaluation runs in the README: concierge on frontier
with v1 and v2, then both agents on v2 with frontier, large and small where not already
run. Agent cost of a run = average cost per turn x rows that got a reply.

| run                     | calculation      | agent cost | run time |
|-------------------------|------------------|------------|----------|
| concierge, frontier, v1 | $0.0087490 x 25  | $0.21872   | 73.5 s   |
| concierge, frontier, v2 | $0.0088011 x 25  | $0.22003   | 62.9 s   |
| concierge, large, v2    | $0.0000664 x 25  | $0.00166   | 41.6 s   |
| concierge, small, v2    | $0.0000614 x 24  | $0.00147   | 34.7 s   |
| rebooking, frontier, v2 | $0.0098212 x 15  | $0.14732   | 52.4 s   |
| rebooking, large, v2    | $0.0001310 x 15  | $0.00197   | 61.3 s   |
| rebooking, small, v2    | $0.0000873 x 14  | $0.00122   | 34.6 s   |
| total                   |                  | $0.59239   | 361.0 s  |

- All seven runs: about $0.59 and 361.0 seconds, which is about 6 minutes.
- The four runs that need a Forge key alone (large and small): $0.00632 and 172.2 seconds.
- The three frontier runs: $0.58607 and 188.8 seconds.
- Judge cost: not measured. It is not in these totals. `results/runs.jsonl` does not record the
  judge's tokens, and the evaluation judge model's price is not in this repo. Each row
  makes two judge calls, so the seven runs make 2 x 143 = 286 judge calls
  (143 = 25 + 25 + 25 + 24 + 15 + 15 + 14 rows that got a reply).
