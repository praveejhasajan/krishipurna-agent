# Krishipurna Autonomous Agent — convenience targets

.PHONY: install deps ollama-setup check skills daemon test

install: deps ollama-setup
	@echo "Agent ready. Try:  python3 agent.py list-skills"

deps:
	pip install hermes-agent || true
	@echo "Hermes install attempted (may already be present)."

ollama-setup:
	@command -v ollama >/dev/null 2>&1 || { echo "Install Ollama: https://ollama.com"; exit 1; }
	@pgrep -x ollama >/dev/null 2>&1 || (ollama serve & sleep 3)
	ollama pull qwen3:8b || true

check:
	python3 agent.py status

skills:
	python3 agent.py list-skills

# Run every business skill once (smoke test, no schedule).
daemon:
	python3 agent.py daemon --once

# Continuous autonomy loop (runs scheduled skills forever).
autonomy:
	python3 agent.py daemon

test: daemon
