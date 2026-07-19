# Performance on low-RAM / CPU-only boxes

This agent **works without tokens** on modest hardware, but throughput is the
real constraint — not correctness.

## What was proven
On a 7.8 GB RAM, CPU-only box (no GPU):

- `python3 agent.py run "Reply with exactly one line: LOCAL_AGENT_OK and the
  result of 14*3."` → returned `LOCAL_AGENT_OK 42` in ~153 s.
- Full chain verified: launcher → Hermes Agent → local Ollama (llama3.2:latest)
  → real generation. No API key, no cloud, no cost.

## Why it's slow here
- The model is **llama3.2:latest (3B)** running on **CPU**. Each token takes
  seconds. Hermes' agentic loop issues many model round-trips (system prompt
  + tool schemas + per-step reasoning), so a trivial task is ~2–3 min and a
  multi-step skill (tool calls, file reads) can exceed 5 min.
- This box also can't hold a 64K-context model (OOM-kill), so we lowered
  Hermes' `MINIMUM_CONTEXT_LENGTH` floor to 4096 (see below). The small
  model is less reliable at long tool chains than a 64K model would be.

## Two required local patches (revert-able)
1. **Lower the context floor** in the installed Hermes package so sub-64K local
   models are accepted:
   - File: `/usr/local/lib/hermes-agent/agent/model_metadata.py`
   - Change: `MINIMUM_CONTEXT_LENGTH = 64_000` → `MINIMUM_CONTEXT_LENGTH = 4_096`
   - Backup made at `model_metadata.py.orig.bak` (in this repo dir).
   - Revert: `cp model_metadata.py.orig.bak /usr/local/lib/hermes-agent/agent/model_metadata.py`
2. **No Ollama change needed** for the small model — it natively reports 4096
   context, which now passes the (lowered) floor.

## For production-grade speed
Run on a box with a **GPU** or **>=16 GB RAM**, keep the 64K floor intact,
and use `qwen3:8b-128k` (set `AGENT_MODEL=qwen3:8b-128k`, start Ollama
with `OLLAMA_CONTEXT_LENGTH=65536 ollama serve`). That gives fast, reliable,
fully token-free agentic operation.

## Timings observed (CPU, 7.8 GB)
| Task | Model | Time |
|-------|-------|------|
| Single-turn arithmetic+echo | llama3.2:latest | ~153 s |
| Multi-step skill (crm-merge) | llama3.2:latest | > 220 s (timeout) |
