# Action format and provider adapter

`experiments/` holds the shared pieces the LLM-agent harness in `agent_study/`
builds on:

- `runner.py`: the strict JSON action schema and parser (limit, market, cancel,
  hold), plan validation, and a closed-loop runner that keeps mock and live
  records separate and marks failed decisions as incomplete rather than benign.
- `anthropic_adapter.py`: a command-line adapter that reads one request as JSON on
  stdin and writes one response object. It uses `ANTHROPIC_API_KEY` from the
  environment and never logs HTTP headers.
- `offline_smoke.json`: a 32-episode mock plan used by the tests.
- `full_study.template.json`: an intentionally incomplete plan that plan
  validation must reject (used by the tests).

Offline check (mock calls only; says nothing about LLM behavior):

```sh
python3 -m experiments.runner run experiments/offline_smoke.json results/local-smoke --max-calls 384
python3 -m experiments.runner verify results/local-smoke
```

The provider command receives one JSON request on stdin and returns one object:

```json
{"model":"exact-model-id","output_text":"{\"actions\":[{\"type\":\"hold\"}]}","usage":{}}
```

The paper's LLM study uses `agent_study/`; see
[docs/llm-agent-study.md](../docs/llm-agent-study.md).
