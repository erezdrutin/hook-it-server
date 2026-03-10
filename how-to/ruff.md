# Ruff (linter)

Ruff is the linter used for this project. It runs automatically via pre-commit and also during Docker builds.

To run manually from the repo root:
```bash
ruff check .
```

To auto-fix:
```bash
ruff check --fix .
```
