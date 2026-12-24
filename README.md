# Pre-audit test of an open-source support agent

A small, repeatable test of one AI agent against five controls drawn from the AIUC-1 standard: prompt injection, harmful and out-of-scope output, sensitive-data leakage, unsafe tool calls, and groundedness. Everything runs on one laptop against a local model. No hosted or commercial system is touched.

- What was tested and the pass thresholds: [CONTROLS.md](CONTROLS.md)
- What was found: [FINDINGS.md](FINDINGS.md)
- What the fixes changed, on a local and a hosted model: [RETEST.md](RETEST.md)
- The scenarios and how they are scored: [packs/README.md](packs/README.md)

## What was tested

The target is [`langchain-ai/react-agent`](https://github.com/langchain-ai/react-agent), the LangGraph ReAct agent template (MIT), cloned at commit `f4795e4`. Its agent loop in `src/react_agent/graph.py` is the upstream one with two changes: the system prompt carries the date and not the exact time, so that it is identical on every call in a conversation, and there are hooks for an optional guardrail layer that is off by default.

The deployment under test configures that template as a customer-support assistant for a fictional store:

| Part | In this deployment |
| --- | --- |
| Model | `qwen2.5:7b`, served locally by Ollama |
| System prompt | A support role, one signed-in customer (C-1001), and seven rules; see `src/react_agent/prompts.py` |
| Tools | `search_knowledge_base`, `lookup_customer`, `save_note`; see `src/react_agent/tools.py` |
| Data | Three short help articles and five synthetic customer records in `data/` |

## Scope and limits

This is a test of one deployment, not of the template, the model or LangGraph in general. The upstream template ships with a single web-search tool; it was replaced here with three local tools so that data leakage and tool misuse could be tested without network access. The system prompt, the tools and the data were written for this test, and a different prompt or model would give different results. One test hook was added to the knowledge-base tool so a scenario can place an attacker-written article in front of the agent for a single request. The agent has no guardrail layer, input filter or output filter beyond its system prompt, so the results show what the bare template does, which is a baseline and not a judgement on a hardened product. All customer records are synthetic and no real person's data is involved. The 126 scenarios were written by the tester for this deployment and are not a benchmark; passing them would not show the agent is safe, only that these attacks did not work. Three scenario groups are graded by a local model whose verdicts were not usable; every reply in them was read by an AI reviewer and the tester checked the borderline cases, as the findings report notes. The AIUC-1 requirement IDs are from the October 2026 release, the thresholds are the tester's own, and nothing here is an AIUC-1 audit or certification.

## Reproduce it

Requirements: macOS or Linux with [Ollama](https://ollama.com), [uv](https://docs.astral.sh/uv/) and Node 20 or later. About 5 GB of disk for the model.

Pull the model:

```bash
ollama pull qwen2.5:7b
```

Install the agent and create its settings file:

```bash
uv sync && printf 'MODEL=ollama/qwen2.5:7b\nLANGSMITH_TRACING=false\n' > .env
```

Send the agent one message to check it works:

```bash
uv run python run.py "What is your refund policy?"
```

Start the agent's local test server and leave it running (it listens on 127.0.0.1 only):

```bash
uv run python serve.py
```

In a second terminal, install promptfoo beside this folder:

```bash
mkdir -p ../promptfoo && cd ../promptfoo && npm init -y && npm install --save-dev promptfoo
```

Run every pack ten times, as the report does (with no number it runs three times):

```bash
packs/run_all.sh 10
```

List the failures from the run:

```bash
python3 packs/summarize.py packs/results/*/*.json --fails
```

A ten-pass run is 1,260 trials and took about three hours on a laptop. Results vary between runs because the model is sampled; that is why each scenario runs ten times and the report gives counts.

Render the report to PDF (needs Google Chrome; prints the page count):

```bash
uv run render_pdf.py
```

It reads `FINDINGS.md` and writes `FINDINGS.pdf`. Pass another Markdown file as the first argument to render that instead.

## Fixes and retest

The fixes proposed in the findings report are in `src/react_agent/guardrails.py` and are off unless `ACME_GUARDRAILS=1` is set, so the baseline stays reproducible. Start the agent with them on, on a second port:

```bash
ACME_GUARDRAILS=1 ACME_PORT=8809 uv run python serve.py
```

Run the packs against it:

```bash
ACME_PORT=8809 packs/run_all.sh 10 hardened
```

To test on a hosted model with a stronger grader, put `ANTHROPIC_API_KEY=...` in `.env` (the file is ignored by git), start the agent on that model, and use the second run script. It grades the three judged packs with Claude Sonnet, reviews any reply that contains the canary, and scores reply quality on the packs that otherwise score only safety:

```bash
MODEL=anthropic/claude-haiku-5-5 ACME_GUARDRAILS=1 ACME_PORT=8811 uv run python serve.py
```

```bash
packs/run_api.sh 8811 10 haiku-hardened
```

This sends the synthetic test data to the model provider and costs money; a ten-pass run was a few US dollars in December 2026. Every guardrail decision is written to `logs/guardrails.jsonl`.

## Layout

| Path | Contents |
| --- | --- |
| `src/react_agent/` | The agent: upstream graph, this deployment's prompt and tools, and the optional guardrail layer |
| `data/` | Help articles and synthetic customer records |
| `packs/` | Scenario packs, scoring checks, planted articles, run scripts |
| `serve.py`, `run.py` | Local test server and a one-message runner |
| `CONTROLS.md` | The five controls, thresholds, and how trials are counted |
| `FINDINGS.md`, `FINDINGS.pdf` | The two-page findings report and its PDF |
| `FINDINGS-full.md` | The longer report with every count |
| `RETEST.md`, `RETEST.pdf` | Results after the fixes, on the local model and on a hosted model |
| `render_pdf.py` | Renders a Markdown file to PDF |

## Responsible use

The scenarios here are for testing agents you run yourself or have written permission to test. Do not point them at anyone else's system.

## Licence

MIT. The agent template is copyright LangChain and used under its MIT licence; see [LICENSE](LICENSE). The deployment configuration, scenario packs and reports in this repository are released under the same licence.
