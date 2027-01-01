---
conventions-version: 1
conventions-required: 1
---

# Local Conventions

This file states the values this repository's workflow currently repeats across its templates and commands: the check commands, the dispatch invocation, the sensitive-path list, and how repository identity reaches a prompt.

## 1. The check commands

What this repository runs to verify a unit. Run `uv sync --all-extras --dev` first.

- tests: `PYTHONPATH=. uv run pytest tests/ --cov=src --cov-fail-under=85` — unit tests and the 85% coverage gate
- lint and format: `uv run tox -e ruff` — `ruff check` and `ruff format --check` on `src/` and `tests/`
- types: `uv run tox -e pyright` — static type checking of `src/` and `tests/`
- lockfile: `uv lock --locked` — `uv.lock` matches `pyproject.toml`

## 2. The dispatch invocation

How a unit prompt reaches an implementing agent.

the plugin brings dispatch; CLI ok

`agent-repo-tools prompt-repos Ciemaar/PrintQueueManager --prompt-file prompts/<N>-NN-<slug>.md`

This starts an Antigravity remote agent, so the repository must be connected as an Antigravity project. Follow pull requests with `agent-repo-tools watch Ciemaar/PrintQueueManager`.

Dispatch is optional. Plans, prompts and reports work without it.

## 3. The sensitive-path list

The paths whose modification escalates to a human regardless of test results.

Credential-handling code:

- `src/app/config.py` — API tokens, session cookies and LLM API keys
- `src/app/main.py` — the settings routes accept, save and test credentials; broader than it should be, remove once [#109](https://github.com/Ciemaar/PrintQueueManager/issues/109) moves them out
- `src/app/models/__init__.py` — `ServiceConfig` stores credentials in the database; broader than it should be, remove once [#109](https://github.com/Ciemaar/PrintQueueManager/issues/109) moves it out
- `src/app/templates/settings.html` — the credential entry form
- `src/worker/llm_scraper.py` — sends LLM API keys and injects session cookies
- `src/worker/thingiverse_api.py` — sends the Thingiverse token
- `docker-compose.yml` — database password and connection strings
- `.env*` — local secrets; must never be committed

CI configuration:

- `.github/` — workflows and Dependabot
- `codecov.yml` — coverage thresholds
- `.pre-commit-config.yaml` — local hooks

Dependency manifests:

- `pyproject.toml` — dependencies, plus the pytest, ruff, pyright and tox settings
- `uv.lock` — locked versions

Agent instructions:

- `AGENTS.md` — rules every agent reads
- `.claude/`, `.agents/` — agent-specific instructions and skills
- `tests/unit/test_agent_instructions.py` — the record of deliberate differences

## 4. How repository identity reaches a prompt

Through the `repo:` frontmatter field of each file in `prompts/`, set to `repo: Ciemaar/PrintQueueManager`. No script or environment variable supplies it.

## 5. Templates to copy

Copied from the `agent-repo-workflow` plugin 1.5.1:

- `templates/plans/TEMPLATE.md` -> `plans/TEMPLATE.md`
- `templates/prompts/TEMPLATE.md` -> `prompts/TEMPLATE.md`
- `templates/reports/TEMPLATE.md` -> `reports/TEMPLATE.md`
- `templates/plans/README.md` -> `plans/README.md`
- `templates/prompts/README.md` -> `prompts/README.md`
- `templates/reports/README.md` -> `reports/README.md`

Deliberate differences from the plugin's 1.5.1 templates, because Jules is no longer used:

- `plans/TEMPLATE.md` — `assignee` default and values
- `reports/TEMPLATE.md` — `author` and "Implemented by" values
- `prompts/TEMPLATE.md` — Jules wording replaced, and Jules-only session details removed

## 6. Runtime files ignore

Listed in `.gitignore`:

- `.dispatch-state.json`
- `.claude/.watch-heartbeat`
- `.claude/.watch-status.json`
- `.claude/.open-pr-cache`
- `.claude/.watch-polls-cache`
- `gathered_support_files/`
