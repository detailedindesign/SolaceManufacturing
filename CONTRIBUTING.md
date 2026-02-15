# Contributing to SolaceManufacturing

Thank you for your interest in contributing! SolaceManufacturing is an open-source project that helps small and medium manufacturers manage quality.

## Getting Started

```bash
# Clone the repository
git clone https://github.com/solacesentry/solace-manufacturing.git
cd solace-manufacturing

# Install in development mode with all extras
pip install -e ".[dev,all]"

# Run tests
pytest

# Run linting
ruff check src/ tests/
mypy src/
```

## Good First Contributions

These areas are easy to contribute to without deep Python knowledge:

### Manufacturing Glossary Translations
Edit JSON files in `data/glossaries/` to add or correct manufacturing term translations. Each file maps English terms to another language. If your language isn't covered yet, create a new file following the existing pattern.

### Compliance Standard Clauses
Add or refine clause data in `data/standards/`. These are structured JSON files containing ISO/AS/IATF clause numbers, titles, and requirements.

### Example Workflows
Add example scripts in `examples/` showing how to use SolaceManufacturing for specific manufacturing scenarios (e.g., a PCB inspection workflow, a food safety HACCP checklist).

## Development Guidelines

### Code Style
- We use `ruff` for linting and formatting
- Type hints are required (`mypy --strict`)
- Target Python 3.10+

### Testing
- Write tests for all new functionality
- Use `pytest` with fixtures from `tests/conftest.py`
- Mock external services (SolaceSentry API) using `respx`

### Pull Request Process
1. Create a feature branch from `main`
2. Write tests for your changes
3. Ensure `pytest`, `ruff check`, and `mypy` pass
4. Submit a PR with a clear description of what and why

### Commit Messages
Use conventional commits:
- `feat: add Korean manufacturing glossary`
- `fix: correct AQL sampling plan for lot size 500`
- `docs: add CNC shop tutorial`

## Architecture Overview

```
src/solace_manufacturing/
├── cli/          # Typer CLI commands
├── sdk/          # SolaceSentry API client (standalone, extractable)
├── core/         # Shared config, database, models, schemas
├── inspection/   # Inspection management + AQL sampling
├── spc/          # Statistical Process Control charts + rules
├── supplier/     # Supplier scorecards + SCAR/CAPA workflows
├── compliance/   # ISO/AS/IATF audit checklists + gap analysis
├── translation/  # Multi-language supply chain document translation
├── traceability/ # Lot/batch genealogy + recall tracing
└── dashboard/    # Optional FastAPI + HTMX web UI
```

Each module follows the same pattern:
- `service.py` — Main service class with business logic
- `schemas.py` — Pydantic models for that domain
- `sentry_bridge.py` — Maps domain data to SolaceSentry observations

## Questions?

Open an issue or email support@solacesentry.com.
