# Backyard-Studio

See `docs/PRD.md`. Rates and durations in `config/` are invented placeholders.

## Development

```sh
uv venv && uv pip install -e ".[dev]"
.venv/bin/pytest && .venv/bin/ruff check . && .venv/bin/ruff format --check .
```
