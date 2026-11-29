Markdown
# Backyard Studio (`backyard-studio`)

- Read `docs/PRD.md` (Draft v0.7) for product requirements, privacy rules, and acceptance criteria.
- All cost math, contingencies, phase allocations, and weekly cash flows run in deterministic Python using integer cents and largest-remainder rounding—never LLM math.
- Never hardcode personal data, addresses, or sample secrets; strip photo EXIF/GPS metadata and rasterize uploaded PDFs.
- Use pinned models from config/env: `gemini-3.8-flash` (analysis/spec/checklist), `gemini-3.1-flash-image` (image edit), and `gemini-3-pro-image` (fallback). Never use `gemini-2.5-flash` or `gemini-2.5-pro`.
- Run `pytest` and `ruff` after code changes.