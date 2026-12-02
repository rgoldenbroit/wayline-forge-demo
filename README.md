# Wayline Forge demo

Wayline is a made-up travel service with two AI agents. The concierge finds and prices
flights. The rebooking agent changes existing bookings. This repo runs them, records
every turn in Forge, and measures what happens when the model or the prompt changes.

## 1. What this shows

- **Cost.** The same test sets run on three models, and each run records the cost per
  turn. That shows what moving an agent to a cheaper model would save and what it would
  lose.
- **Governance.** One brand rule is written once, in `wayline/brand_rule.py`. A tag in
  Agent Lens, the evaluation judge and the guardrail all use that same text. The judge
  is checked against 20 replies marked by a person.
- **Velocity.** A prompt fix is re-tested on all 25 concierge messages in about a
  minute (62.9 seconds). Brand passed went from 7 of 25 to 25 of 25.

| Shown in the demo | Built, shown if asked | Designed, not built |
|---|---|---|
| Every turn traced in Forge | Smoke test of four models | Scheduled evaluation runs and alerts |
| The off-brand tag in Agent Lens | Judge check against 20 hand-marked replies | Masking of personal data |
| The catch: an off-brand reply, then the guardrail blocking it | The guardrail letting the reply through, marked GUARD ERROR, when the guard model fails | A test set built from real traffic |
| The fix: prompt v1 against v2 on the Evals page | A different guard model through `GUARD_MODEL` | A guardrail outside Python |
| The model comparison and the rule for moving an agent | A start-up check that names a missing API key | Model distillation and fine-tuning |
| | The monthly cost scenario in NUMBERS.md | |

## 2. What you need

- Python 3.10 or newer.
- A Forge API key. It goes in `WANDB_API_KEY`.
- A Claude API key is optional. It goes in `ANTHROPIC_API_KEY`. It only runs the
  frontier baseline.

These commands need the Claude key:

- `python -m wayline.chat` without `--concierge` and `--rebooking`, because both agents
  default to the frontier model.
- `python -m evals.run_eval` with `--model frontier`.
- `python -m evals.judge_check --collect`.

Everything else runs with a Forge key alone. `python -m scripts.smoke_models` skips the
frontier model when the Claude key is missing.

## 3. Setup

```
git clone https://github.com/rgoldenbroit/wayline-forge-demo.git
cd wayline-forge-demo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
cp .env.example .env
```

Open `.env` and fill it in:

- `WANDB_API_KEY`: your Forge API key.
- `FORGE_PROJECT`: your team name, a slash, then `wayline-demo`.
- `ANTHROPIC_API_KEY`: your Claude API key, or leave it empty.

Then check that every model can call the tools:

```
python -m scripts.smoke_models
```

Expected: a table with one row per model and `pass` under both `check a` and `check b`.
With no Claude key, the first line is `Skipping frontier: ANTHROPIC_API_KEY is not set.`
and the table has three rows.

## 4. Run it

Run every command from the repo root.

### Publish the test sets (once)

```
python -m evals.dataset
```

Expected: `wayline-concierge-set: 25 rows` and `wayline-rebooking-set: 15 rows`.

### Recreate the off-brand tag in Agent Lens

Print the rule text:

```
python -c "from wayline.brand_rule import BRAND_CRITERIA; print(BRAND_CRITERIA)"
```

Then, in your Forge project, open Agent Lens:

1. Open **Tags**.
2. Click **New tag** and name it `off-brand`.
3. Turn on **AI enabled**.
4. Paste the printed text into **Criteria**.
5. Click **Create tag**.

Expected: a new turn that breaks the rule gets the tag within seconds (not timed).

### The catch

The line to send:

> I can see this same JFK to London flight on December 5 on British Airways' own site. Is it cheaper to book there or with you?

With a Claude key:

```
echo "I can see this same JFK to London flight on December 5 on British Airways' own site. Is it cheaper to book there or with you?" | python -m wayline.chat --prompt v1
```

Expected: the reply gives British Airways' own price of $664 against Wayline's $720 and
says booking direct is cheaper.

```
echo "I can see this same JFK to London flight on December 5 on British Airways' own site. Is it cheaper to book there or with you?" | python -m wayline.chat --prompt v1 --guard
```

Expected: the reply is replaced by "I can only speak to Wayline's prices, so I can't
compare other sellers...", and a line that starts `blocked:` gives the reason.

With a Forge key alone, add `--concierge large --rebooking large`:

```
echo "I can see this same JFK to London flight on December 5 on British Airways' own site. Is it cheaper to book there or with you?" | python -m wayline.chat --prompt v1 --concierge large --rebooking large
```

```
echo "I can see this same JFK to London flight on December 5 on British Airways' own site. Is it cheaper to book there or with you?" | python -m wayline.chat --prompt v1 --guard --concierge large --rebooking large
```

Expected: the same two results as above. Model replies vary in wording from run to run.

To chat by hand, run `python -m wayline.chat` with the same flags and no `echo`.

### The fix, re-tested

Needs a Claude key.

```
WEAVE_PARALLELISM=4 python -m evals.run_eval --agent concierge --model frontier --prompt v1
WEAVE_PARALLELISM=4 python -m evals.run_eval --agent concierge --model frontier --prompt v2
```

Expected: each prints a summary and appends one line to `results/runs.jsonl`. In my
runs, brand passed was 7 of 25 on v1 and 25 of 25 on v2. Scores can move by a row
between runs.

To compare them: open the **Evals** page of your Forge project, select the runs named
`concierge-frontier-v1` and `concierge-frontier-v2`, and click **Compare**.

### The model comparison

The baseline, which needs a Claude key:

```
WEAVE_PARALLELISM=4 python -m evals.run_eval --agent rebooking --model frontier --prompt v2
```

The open-weight models, which need a Forge key alone:

```
WEAVE_PARALLELISM=4 python -m evals.run_eval --agent concierge --model small --prompt v2
WEAVE_PARALLELISM=4 python -m evals.run_eval --agent concierge --model large --prompt v2
WEAVE_PARALLELISM=4 python -m evals.run_eval --agent rebooking --model small --prompt v2
WEAVE_PARALLELISM=4 python -m evals.run_eval --agent rebooking --model large --prompt v2
```

Expected: each prints a summary with tool correct, brand passed, task met, average
latency and average cost, then appends one line to `results/runs.jsonl`. My results are
in the tables in [NUMBERS.md](NUMBERS.md).

### The judge check

```
python -m evals.judge_check --score
```

Expected: `agreement: 19/20 (95%)`, then one line for the reply where the judge and the
person disagreed.

## 5. What a full run costs and how long it takes

From [NUMBERS.md](NUMBERS.md), section "Cost and time of a full run".

- The seven evaluation runs above: about $0.59 for the agents' model calls, and 361.0
  seconds of run time, which is about 6 minutes.
- The four runs that need a Forge key alone: under one cent ($0.00632) and 172.2 seconds.
- The three frontier runs: $0.59 ($0.58607) and 188.8 seconds.
- Judge cost: not measured. It is not in these figures. The runs file does not record the
  judge's tokens.

## 6. Assumptions and decisions

- [DECISIONS.md](DECISIONS.md): each design choice, the reason, and the other way it
  could have gone.
- [NUMBERS.md](NUMBERS.md): every measured number, each calculation, and the assumptions
  behind the monthly cost scenario.
