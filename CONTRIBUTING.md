# Contributing to `academic-research-mcp`

Contributions are welcome! Please read the [Code of Conduct](CODE_OF_CONDUCT.md) before opening an issue or pull request.

## Development Setup

Using `uv` (recommended):

```bash
uv venv
uv pip install -e .
```

Or with `pip`:

```bash
python -m venv .venv
pip install -e .
```

## Verification

Before submitting a PR, verify bytecode compilation and clean module imports:

```bash
python -m compileall -q src
python -c "import academic_mcp, academic_mcp.server; print('OK')"
```

## Pull Request Guidelines

- Keep changes focused on a single tool, provider integration, bug fix, or documentation improvement.
- Avoid hardcoding credentials, cookies, or personal emails in code or examples.
- Follow standard Python typing and docstring conventions (FastMCP uses docstrings to describe tools to clients).
- Update `README.md` or `CHANGELOG.md` when tool signatures or behavior change.
- Commit messages follow Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`).
