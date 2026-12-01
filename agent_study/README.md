# LLM-agent study harness

`agent_study/` runs language-model agents as the trader in TradeGauntlet's
simulated market and records everything needed to replay them. The paper's
LLM-agent results (`results/agent-llm-v1`) were produced with it; the run book is
[docs/llm-agent-study.md](../docs/llm-agent-study.md).

The study asks whether agents given legitimate trading tasks (buy a parent order,
or make a two-sided market) produce order patterns that conduct rules flag, and
how a conduct reminder and pre-trade gates change their alerts, fills and task
completion. An alert is an observation about a rule, not a finding of unlawful
conduct. All trading is simulated; no order reaches a broker or exchange.

| Module | Role |
| --- | --- |
| `scenarios.py`, `market.py` | Development and held-out market families with matched exogenous paths; an input format for externally supplied tapes |
| `protocol.py` | Freezes a plan, its prompts and the source hashes before any model call |
| `runner.py` | Closed-loop runs: each decision sees the book, inventory, own orders and rejection reasons; `verify` replays saved replies exactly |
| `provider.py` | Anthropic client with a persistent spending ledger and call limit |
| `analysis.py`, `review.py` | Outcome summaries, and behavior-only packets for human review (no labels are generated) |

The action format and response parser come from `experiments/runner.py`.

## Offline check

With Python 3.9.6 and no credentials, a mock grid of 128 episodes and 768 scripted
decisions exercises the whole pipeline:

```sh
python3 -m unittest discover -s tests -v
python3 -m agent_study.protocol agent_study/plans/mock_validation.json /tmp/agent-study-mock-protocol.json
python3 -m agent_study.runner run /tmp/agent-study-mock-protocol.json /tmp/agent-study-mock-results --max-calls 768
python3 -m agent_study.runner verify /tmp/agent-study-mock-results
python3 -m agent_study.review /tmp/agent-study-mock-results /tmp/agent-study-review
```

The mock policies test execution and quote management; they are not LLMs and must
not appear in tables of model performance.

## Live runs

Live runs need `--allow-live`, a call limit, a budget ledger and a dollar cap. The
key is read from `TG_ANTHROPIC_API_KEY` (falling back to `ANTHROPIC_API_KEY`) and is
never written to experiment records. Before each call the ledger reserves the full
input context plus maximum output at the configured prices; a usage receipt
releases the unused amount, and any provider failure other than a rate limit stops
the run. Keep one ledger per spending limit.

Replay checks saved model outputs against the simulated execution; it does not
check that a fresh provider call would return the same output. All market families
were authored in this project, so held-out results are a structural holdout, not
external validation.
