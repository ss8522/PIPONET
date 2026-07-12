# Contributing to PIPONET

Thanks for helping improve the pipeline digital twin workbench.

## Development setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[hydraulics,dev]"
cd frontend && npm install
```

Run API + UI:

```bash
pipeflow-api
cd frontend && npm run dev
```

## Tests

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest tests/ -q
```

Frontend typecheck/build:

```bash
cd frontend && npm run build
```

## Guidelines

- Keep changes focused; match existing module boundaries under `src/pipeflow_nexus/`.
- Prefer Darcy–Weisbach as the primary design hydraulic truth.
- Do not commit secrets, `.venv`, or `node_modules`.
- Update README when you add user-facing workflows or APIs.

## Pull requests

1. Branch from `main`
2. Include a short summary of *why*
3. Note how you tested (pytest / manual UI path)
