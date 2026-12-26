# Agent Guidelines

## Python Style, Linting & Typing
- All Python code in `src/` and `tests/` MUST strictly follow **PEP 8**.
- Use 4 spaces per indentation level, no tabs, and keep lines within 100 characters max.
- Order imports per PEP 8: standard library, third-party, then local/package imports, separated by blank lines.
- Use `snake_case` for functions, methods, variables, and modules; `PascalCase` for classes; `UPPER_SNAKE_CASE` for constants.
- **Ruff** (`uv run ruff check src tests`) and **mypy** (`uv run mypy src tests`) MUST pass before finishing changes.
- Verify PEP 8 style compliance when available (e.g., `uv run ruff check src tests` or `pycodestyle --max-line-length=100 src tests`).

## Project & Tooling
- This is a `uv` project using `pyproject.toml` and a `src/` + `tests/` layout.
- Manage dependencies and run commands with `uv` (e.g., `uv sync`, `uv run ...`).
- Register CLI tools under `[project.scripts]` in `pyproject.toml`.
- Unit tests use Python's built-in `unittest` framework (`uv run python -m unittest discover -s tests -v`).
