# Krishipurna Autonomous Agent

An **open-source, token-free autonomous agent** for Krishipurna Organic's export
business (makhana / fox nuts B2B). It is a **thin launcher over
[Hermes Agent](https://github.com/NousResearch/hermes-agent)**, wired to run
**100% locally on [Ollama](https://ollama.com)** — no API keys, no cloud spend.

The agent encodes the business's real daily workflows as reusable **skills**:
lead generation, CRM merge, daily reply monitoring, follow-up email campaigns,
and website SEO maintenance. It can run one-shot tasks, individual skills, or a
self-scheduling **autonomy loop** (cron-like, but local — no gateway required).

---

## Why this design

Building an agent from scratch means reinventing the tool-calling loop, browser
automation, cron, and session management. Hermes already does all of that well.
This project is deliberately **thin**: a small, auditable Python CLI that drives
Hermes with a local model. That keeps the repo easy to understand, fork, and
improve — and it stays in sync with Hermes upstream.

**"Without tokens"** = the model runs on your own hardware via Ollama. The
provider is set to `ollama` (a local OpenAI-compatible endpoint at
`http://localhost:11434/v1`), which Hermes treats as trusted and never asks for
an API key.

---

## Architecture

```
┌─────────────────────────────────────────────┐
│  krishipurna-agent/agent.py   (this repo)     │  thin CLI launcher
│   - run <prompt>                             │  stdlib only
│   - skill <name>                             │
│   - daemon  (autonomy loop)                  │
└───────────────────┬─────────────────────────┘
                    │  invokes:  hermes -z "..." -m qwen3:8b-128k --provider custom:ollama-local
                    ▼
┌─────────────────────────────────────────────┐
│  Hermes Agent  (installed system package)     │  tool-calling loop,
│   tools: web, terminal, file, delegation      │  skills, sessions
└───────────────────┬─────────────────────────┘
                    │  model requests
                    ▼
┌─────────────────────────────────────────────┐
│  Ollama  (local)  — qwen3:8b-128k / llama3.2 / …   │  NO API KEY, NO COST
└─────────────────────────────────────────────┘
```

Business logic lives in `skills/*.md` (Hermes skill format). The daemon maps
each skill to a cron-style schedule and runs it autonomously.

---

## Prerequisites

1. **Hermes Agent**
   ```bash
   pip install hermes-agent
   ```
2. **Ollama** (local model server)
   ```bash
   curl -fsSL https://ollama.com/install.sh | sh
   # IMPORTANT: Hermes rejects models with <64K context. Tell Ollama to
   # advertise a 64K window BEFORE starting the server:
   OLLAMA_CONTEXT_LENGTH=65536 ollama serve
   # then pull a model (the default below is qwen3:8b-128k, a Modelfile
   # variant with PARAMETER num_ctx 131072 — see skills/ or config.yaml):
   ollama pull qwen3:8b-128k
   ```
   See the **Hardware** section — you need enough RAM/GPU to actually hold that
   context, or the llama-server process will be OOM-killed.
3. *(Optional)* Apply the included config so Hermes defaults to local Ollama:
   ```bash
   python3 agent.py setup     # merges config.yaml into ~/.hermes/config.yaml
   ```

---

## Hardware

Hermes Agent requires a model context window of **>= 64K tokens** for reliable
tool-calling. On CPU, holding that context costs RAM:

| Model (at 64K ctx) | Approx RAM needed |
|----------------------|-------------------|
| qwen3:8b-128k (8B) | ~16 GB |
| llama3.2:latest (3B) | ~5–6 GB (still borderline) |

- **>=16 GB RAM or a GPU:** use the default `qwen3:8b-128k` with
  `OLLAMA_CONTEXT_LENGTH=65536 ollama serve`. Runs fully token-free.
- **<16 GB RAM (CPU only):** Hermes will still reject sub-64K windows, and a
  64K window will likely be OOM-killed. You have two honest options:
  1. Run on a bigger machine / add swap / use a GPU (recommended), or
  2. Accept that agentic use isn't feasible on this box and use a cloud
     provider (defeats "without tokens").
  The `agent.py` launcher prints a clear warning when it detects <14 GB RAM.

The software chain (launcher → Hermes → Ollama → generation) is fully wired and
tested; the only deployment constraint is physical memory for the context window.

---

## Install

```bash
git clone https://github.com/<your-org>/krishipurna-agent.git
cd krishipurna-agent
make install        # installs hermes + pulls the model
```

---

## Usage

```bash
# List the bundled business skills
python3 agent.py list-skills

# One-shot task (local model, no token)
python3 agent.py run "Summarize today's new CRM leads in 3 bullets"

# Run a specific business skill
python3 agent.py skill crm-merge
python3 agent.py skill lead-gen
python3 agent.py skill daily-monitor

# Autonomy loop — runs scheduled skills forever (local cron replacement)
python3 agent.py daemon

# Smoke test — run every skill once, then exit
python3 agent.py daemon --once

# Hermes status (model, tools, gateway)
python3 agent.py status
```

Set a lighter model for cheap tasks:
```bash
export AGENT_MODEL=llama3.2
python3 agent.py run "what is 2+2"
```

---

## Skill schedule (autonomy daemon)

| Skill           | Schedule       | What it does |
|-----------------|----------------|--------------|
| `daily-monitor` | 18:00 daily    | Check mailboxes for genuine replies |
| `crm-merge`     | every 15 min   | Union & dedupe both lead sources |
| `lead-gen`      | 09:00 daily    | Find & score new B2B leads |
| `follow-ups`    | 10:00 daily    | Send due follow-up emails (Mailgun) |

Edit `DEFAULT_SCHEDULE` in `agent.py` to change timing.

---

## Skills reference

Each skill is a Hermes `SKILL.md` under `skills/`:

- **`lead-gen`** — B2B lead discovery & scoring for makhana export.
- **`crm-merge`** — union Krishipurna web leads + Makhanabazar Node leads.
- **`daily-monitor`** — read reply mailboxes, filter noise, report genuine leads.
- **`follow-ups`** — scheduled email cadence via Mailgun relay.
- **`website-seo`** — indexing/sitemap/meta checks for both sites.

---

## Privacy & cost

- **Zero cloud cost.** All inference is local via Ollama.
- **No API keys** required for the agent itself.
- Secrets that *are* needed (Mailgun, mailbox IMAP) live in the existing CRM
  scripts and your environment — never commit them. See `.gitignore`.

---

## License

Apache-2.0. See [LICENSE](./LICENSE).
