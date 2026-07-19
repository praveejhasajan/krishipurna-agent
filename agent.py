#!/usr/bin/env python3
"""
Krishipurna Autonomous Agent — thin launcher over Hermes Agent.

This is NOT a from-scratch agent framework. It is a thin, open-source CLI wrapper
that drives the installed Hermes Agent programmatically, configured to run 100%
locally on Ollama (no API tokens, no cloud spend).

Why Hermes under the hood?
  - Hermes already ships the hard parts: tool-calling loop, web/terminal/browser/
    file/cron tools, skill system, session management.
  - We just point it at a local Ollama model and tell it which business skill to run.

Usage:
  python3 agent.py run "summarize today's CRM leads"            # one-shot task
  python3 agent.py skill lead-gen                               # run a business skill
  python3 agent.py daemon                                       # autonomy loop (cron-like)
  python3 agent.py list-skills
  python3 agent.py status                                       # hermes status

Author: Kanishka / Krishipurna Organic
License: Apache-2.0
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
HERE = Path(__file__).resolve().parent
SKILLS_DIR = HERE / "skills"
CONFIG_SNIPPET = HERE / "config.yaml"
HERMES_CONFIG_DIR = Path.home() / ".hermes"

# Local Ollama is the default "no token" provider.
# We declare a `custom_providers` entry named "ollama-local" in Hermes config,
# then address it as `custom:ollama-local`. This lets Hermes accept the local
# model IDs WITHOUT an API key or a cloud /v1/models lookup.
DEFAULT_PROVIDER = "custom:ollama-local"
# qwen3:8b-128k is the recommended default — needs >=16GB RAM or a GPU.
# On smaller boxes use llama3.2:latest (set AGENT_MODEL=llama3.2:latest),
# but note Hermes requires >=64K context for agentic use; see README "Hardware".
DEFAULT_MODEL = os.environ.get("AGENT_MODEL", "qwen3:8b-128k")

# Hermes Agent requires >=64K context for reliable tool use. A local model must
# therefore be loaded with at least 64K context (OLLAMA_CONTEXT_LENGTH=65536),
# which needs ~16GB RAM for an 8B model on CPU. Smaller boxes can't host it.
MIN_RAM_GB_FOR_64K = 14

# Toolsets the agent is allowed to use. Keep this minimal & safe for autonomy.
DEFAULT_TOOLSETS = ["web", "terminal", "file", "delegation"]

# The autonomy daemon runs these skills on a schedule (cron-like, no cloud).
# Format mirrors cron: "minute hour day month weekday".
DEFAULT_SCHEDULE = {
    "daily-monitor": "0 18 * * *",   # 6pm UTC — check mailboxes for replies
    "crm-merge":     "*/15 * * * *",  # keep CRM unified every 15 min
    "lead-gen":      "0 9 * * *",     # morning lead hunting
    "follow-ups":    "0 10 * * *",    # follow-up emails
}


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def log(msg: str) -> None:
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def find_hermes() -> str:
    path = shutil.which("hermes")
    if not path:
        # Fall back to the known install location.
        cand = "/usr/local/bin/hermes"
        if os.path.exists(cand):
            return cand
        raise SystemExit("ERROR: 'hermes' not found on PATH. Install Hermes Agent first.")
    return path


def check_hardware() -> tuple[bool, str]:
    """Decide the best local model for this box.

    Hermes normally needs >=64K context (an 8B model @64K needs ~16GB RAM).
    On low-RAM boxes we instead use a small model (llama3.2:latest, ~4K ctx,
    ~2GB) which works once the local MINIMUM_CONTEXT_LENGTH floor is lowered
    (see README "Hardware" / model_metadata.py patch). Returns (ok, model).
    """
    try:
        with open("/proc/meminfo") as f:
            mem = dict(
                line.split(":", 1) for line in f if line.strip()
            )
        total_kb = int(mem.get("MemTotal", "0").strip().split()[0])
        total_gb = total_kb / (1024 ** 2)
    except Exception:
        return True, DEFAULT_MODEL  # unknown — let Ollama fail with a clear msg

    if total_gb < MIN_RAM_GB_FOR_64K:
        small = "llama3.2:latest"
        log(
            f"INFO: only {total_gb:.1f} GB RAM. Auto-selecting '{small}' "
            f"(small, fits in RAM). NOTE: requires the local Hermes "
            f"MINIMUM_CONTEXT_LENGTH floor to be lowered to 4096 "
            f"(see README 'Hardware'). For full 64K agentic use, run on "
            f">=16GB RAM / GPU with qwen3:8b-128k."
        )
        return False, small
    return True, DEFAULT_MODEL


def ensure_ollama() -> None:
    """Verify Ollama is reachable and the model is pulled.

    Also reminds about OLLAMA_CONTEXT_LENGTH: Hermes rejects sub-64K context,
    so the local server MUST advertise >=64K (set before `ollama serve`).
    """
    if "OLLAMA_CONTEXT_LENGTH" not in os.environ:
        log(
            "NOTE: for Hermes agentic use, start Ollama with "
            "OLLAMA_CONTEXT_LENGTH=65536 (e.g. `OLLAMA_CONTEXT_LENGTH=65536 "
            "ollama serve`). Default 4K/40K windows are rejected by Hermes."
        )
    import urllib.request

    base = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    try:
        with urllib.request.urlopen(f"{base}/api/tags", timeout=5) as r:
            tags = json.loads(r.read()).get("models", [])
        names = {m.get("name") for m in tags}
        if DEFAULT_MODEL not in names:
            log(f"Model '{DEFAULT_MODEL}' not pulled. Pulling now (one-time)...")
            subprocess.run(["ollama", "pull", DEFAULT_MODEL], check=True)
            log(f"Pulled {DEFAULT_MODEL}.")
    except Exception as e:  # noqa: BLE001
        log(f"WARNING: could not reach Ollama at {base}: {e}")
        log("Start it with:  ollama serve   (or your system's ollama service)")


def available_skills() -> list[str]:
    if not SKILLS_DIR.exists():
        return []
    return sorted(p.name for p in SKILLS_DIR.iterdir() if (p / "SKILL.md").exists())


def run_task(prompt: str, model: str = DEFAULT_MODEL, provider: str = DEFAULT_PROVIDER,
             skills: list[str] | None = None, toolsets: list[str] | None = None,
             yolo: bool = True) -> int:
    """Invoke Hermes for a single task and stream output. Returns exit code."""
    # Honor an env override only when the caller did NOT pick an explicit model.
    if model == DEFAULT_MODEL and os.environ.get("AGENT_MODEL"):
        model = os.environ["AGENT_MODEL"]
    hermes = find_hermes()
    cmd = [hermes, "-z", prompt, "-m", model, "--provider", provider]
    if toolsets:
        cmd += ["-t", ",".join(toolsets)]
    if skills:
        cmd += ["--skills", ",".join(skills)]
    if yolo:
        cmd.append("--yolo")
    log(f"Running Hermes | provider={provider} model={model} skills={skills}")
    log(f"Task: {prompt[:120]}{'...' if len(prompt) > 120 else ''}")
    proc = subprocess.run(cmd)
    return proc.returncode


def run_skill(skill: str, model: str = DEFAULT_MODEL, provider: str = DEFAULT_PROVIDER) -> int:
    skill_path = SKILLS_DIR / skill
    if not (skill_path / "SKILL.md").exists():
        log(f"Unknown skill '{skill}'. Available: {available_skills()}")
        return 2
    # Honor an env override only when the caller did NOT pick an explicit model.
    if model == DEFAULT_MODEL and os.environ.get("AGENT_MODEL"):
        model = os.environ["AGENT_MODEL"]
    # Load the skill's own intro as the task prompt seed.
    skill_md = (skill_path / "SKILL.md").read_text()
    # The first non-empty, non-frontmatter line makes a good seed instruction.
    seed = next((ln.strip() for ln in skill_md.splitlines()
                 if ln.strip() and not ln.strip().startswith(("#", "---", ":"))),
                f"Execute the {skill} workflow.")
    return run_task(
        prompt=f"Execute the '{skill}' skill workflow. {seed} "
               f"Follow the SKILL.md instructions under {skill_path}.",
        model=model, provider=provider, skills=[skill],
    )


def cmd_status() -> int:
    hermes = find_hermes()
    return subprocess.run([hermes, "status"]).returncode


def setup_config() -> int:
    """Merge the repo's config.yaml (custom Ollama provider) into Hermes config.
    Safe: only adds/overwrites the keys we manage, preserves the rest."""
    import yaml  # lightweight; stdlib has no YAML — fall back if absent

    hermes_cfg = Path.home() / ".hermes" / "config.yaml"
    snippet = CONFIG_SNIPPET.read_text()

    try:
        import yaml  # type: ignore
    except ImportError:
        # No PyYAML: write the snippet verbatim to a side file and instruct user.
        side = HERMES_CONFIG_DIR / "ollama-local.yaml"
        side.write_text(snippet)
        log(f"PyYAML not installed. Wrote provider snippet to {side}")
        log("Manually merge it into ~/.hermes/config.yaml (or: pip install pyyaml).")
        return 0

    new_cfg = yaml.safe_load(snippet)
    existing: dict = {}
    if hermes_cfg.exists():
        existing = yaml.safe_load(hermes_cfg.read_text()) or {}

    # Merge: our managed keys override, everything else is preserved.
    for key in ("custom_providers", "model", "toolsets", "agent"):
        if key in new_cfg:
            existing[key] = new_cfg[key]

    hermes_cfg.write_text(yaml.safe_dump(existing, sort_keys=False, default_flow_style=False))
    log(f"Wrote Ollama-local provider config into {hermes_cfg}")
    log("Verify with:  python3 agent.py status")
    return 0


def cron_to_next_expr(expr: str) -> timedelta:
    """Rough 'minutes until next run' for a 5-field cron expr.
    Good enough for a local autonomy loop; not a full cron engine."""
    minute, hour, _, _, _ = expr.split()
    now = datetime.now()
    # Next occurrence: simple — if minute passed today, tomorrow.
    target_min = int(minute.replace("*/", "").replace("*", "0"))
    target_hour = int(hour.replace("*", "0"))
    t = now.replace(minute=target_min % 60, second=0, microsecond=0)
    if t <= now:
        t += timedelta(hours=1 if "*" not in hour else 24)
    return t - now


def daemon(once: bool = False) -> int:
    """Autonomy loop: run scheduled skills when their time comes.
    Lightweight alternative to Hermes' own cron (which needs the gateway).
    With --once, run every skill exactly once immediately (useful for testing)."""
    log("Autonomy daemon starting. Local Ollama, no cloud tokens.")
    ensure_ollama()

    if once:
        for skill in DEFAULT_SCHEDULE:
            log(f"--- running {skill} (once) ---")
            run_skill(skill)
        return 0

    last_run = {k: datetime.min for k in DEFAULT_SCHEDULE}
    try:
        while True:
            now = datetime.now()
            for skill, expr in DEFAULT_SCHEDULE.items():
                due = last_run[skill] == datetime.min or now >= last_run[skill] + _interval(expr)
                if due:
                    log(f"--- scheduled run: {skill} ---")
                    run_skill(skill)
                    last_run[skill] = now
            # Sleep 60s between checks.
            import time
            time.sleep(60)
    except KeyboardInterrupt:
        log("Daemon stopped by user.")
        return 0


def _interval(expr: str) -> timedelta:
    minute = expr.split()[0]
    if minute.startswith("*/"):
        return timedelta(minutes=int(minute[2:]))
    return timedelta(hours=24)  # daily default


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Krishipurna Autonomous Agent — thin launcher over Hermes + local Ollama.")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list-skills", help="List available business skills")
    sub.add_parser("status", help="Show Hermes status")
    sub.add_parser("setup", help="Merge local-Ollama provider config into Hermes")

    r = sub.add_parser("run", help="Run a one-shot task")
    r.add_argument("prompt", help="Task prompt")
    r.add_argument("-m", "--model", default=DEFAULT_MODEL)
    r.add_argument("-p", "--provider", default=DEFAULT_PROVIDER)

    s = sub.add_parser("skill", help="Run a named business skill")
    s.add_argument("name", help="Skill name")
    s.add_argument("-m", "--model", default=DEFAULT_MODEL)

    d = sub.add_parser("daemon", help="Run the autonomy loop")
    d.add_argument("--once", action="store_true", help="Run each skill once, then exit")

    args = p.parse_args(argv)

    if args.cmd == "list-skills":
        skills = available_skills()
        log(f"{len(skills)} skills: {skills}")
        return 0
    if args.cmd == "status":
        return cmd_status()
    if args.cmd == "setup":
        return setup_config()
    if args.cmd == "run":
        _ok, model = check_hardware()
        if args.model == DEFAULT_MODEL and model != DEFAULT_MODEL:
            args.model = model  # auto-downsize on low-RAM box
        ensure_ollama()
        return run_task(args.prompt, model=args.model, provider=args.provider)
    if args.cmd == "skill":
        _ok, model = check_hardware()
        if args.model == DEFAULT_MODEL and model != DEFAULT_MODEL:
            args.model = model
        ensure_ollama()
        return run_skill(args.name, model=args.model)
    if args.cmd == "daemon":
        _ok, model = check_hardware()
        if model != DEFAULT_MODEL:
            os.environ["AGENT_MODEL"] = model  # daemon uses smallest viable
        ensure_ollama()
        return daemon(once=getattr(args, "once", False))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
