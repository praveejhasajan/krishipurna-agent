# Autonomy: cron mapping (fast path) + daemon (GPU path)

This repo ships TWO ways to run autonomously. Be clear about which fits your box.

## 1. Fast path — your existing CRM scripts (recommended on CPU / low-RAM)

The business work is already encoded as fast Python scripts under `/root/crm/`
that run in **milliseconds–seconds** (not the slow LLM loop). Wire these into
Hermes' own scheduler (or system cron) for reliable 24/7 autonomy:

| Workflow     | Script                        | Typical schedule | Notes |
|--------------|-------------------------------|-----------------|-------|
| CRM merge    | `/root/crm/merge_crm.py`     | every 2–5 min   | Union + dedupe both lead sources (~0.1s) |
| Lead monitor | `/root/crm/lead_monitor.py`  | every 30 min    | Check mailboxes for replies |
| Follow-ups   | `/root/crm/process_followups.py` | daily 10:00  | Send due follow-up emails |
| Lead gen     | `/root/crm/lead_hunter.py`   | daily 09:00     | Find + score new B2B leads |
| Website SEO  | (use `agent.py skill website-seo` on a GPU box) | weekly | LLM-heavy |

These are the jobs already running on the user's Hermes cron (see session notes).
They do NOT need the LLM daemon and complete in seconds.

## 2. LLM daemon path — `agent.py daemon` (needs GPU / >=16GB RAM)

The 5 Hermes **skills** under `skills/` are the LLM-agentic version of the
same workflows. They run through the local model via `agent.py daemon`:

```bash
./run_daemon.sh start    # supervised, auto-restart, logs to agent_daemon.log
./run_daemon.sh status
./run_daemon.sh stop
```

**Proven on this box (7.8GB RAM, CPU-only):**
- `daily-monitor` skill completed in ~3 min (local Ollama, `llama3.2:latest`).
- The daemon then auto-advanced to `crm-merge`. Genuine autonomy, no tokens.
- BUT each skill takes 3–15 min on CPU; the 3B model is the bottleneck.

**For production speed:** run on a box with a **GPU** or **>=16GB RAM**, keep
Hermes' 64K context floor intact (revert `model_metadata.py` patch), and use
`qwen3:8b-128k` with `OLLAMA_CONTEXT_LENGTH=65536 ollama serve`. Skills
then finish in seconds–minutes and are far more reliable at long tool chains.

## Schedule (DEFAULT_SCHEDULE in agent.py)

| Skill          | Cron expr     | Meaning |
|----------------|---------------|---------|
| daily-monitor  | `0 18 * * *`  | 18:00 UTC daily |
| crm-merge      | `*/15 * * * *` | every 15 min |
| lead-gen        | `0 9 * * *`   | 09:00 UTC daily |
| follow-ups      | `0 10 * * *`  | 10:00 UTC daily |

Edit `DEFAULT_SCHEDULE` in `agent.py` to retime. The daemon loops every 60s
and fires a skill when its interval elapses.
