# SolaceManufacturing

**Open-source supply chain and manufacturing QA toolkit powered by [SolaceSentry](https://solacesentry.com) AI.**

SolaceManufacturing gives small and medium manufacturers enterprise-grade quality management tools without enterprise-grade costs. It works fully offline with local storage, and becomes dramatically more powerful when connected to SolaceSentry's AI platform for violation detection, tribunal-verified decisions, and plain-language explanations.

## Features

- **Inspection Management** - Incoming, in-process, and final inspection with ANSI/ASQ Z1.4 AQL sampling plans
- **Statistical Process Control** - X-bar R, I-MR, p, c, and more chart types with Western Electric and Nelson rules
- **Supplier Management** - Weighted scorecards, SCAR/8D problem-solving workflow, CAPA tracking
- **Compliance** - ISO 9001:2015, AS9100 Rev D, and IATF 16949 audit checklists and gap analysis
- **Translation** - Multi-language supply chain documents with manufacturing terminology preservation
- **Traceability** - Lot/batch genealogy with forward and backward trace for recalls

## Quick Start

```bash
# Install
pip install solace-manufacturing

# Initialize (interactive wizard)
solace config init

# Record an inspection
solace inspect start incoming --part PN-1234 --lot LOT-2024-001
solace inspect measure --characteristic "OD" --nominal 25.0 --upper 25.1 --lower 24.9 --actual 25.05
solace inspect submit

# Generate SPC control chart
solace spc chart xbar-r --import measurements.csv

# Calculate sampling plan
solace inspect sampling-plan --lot-size 500 --aql 1.0
```

## Optional: Connect SolaceSentry AI

```bash
# Add your API key
solace config setup-sentry --api-key sk_prod_your_key_here

# Deploy manufacturing expectation templates
solace config deploy-expectations --template manufacturing-standard

# Now inspections automatically get AI-powered analysis
solace inspect submit  # -> Violations detected, tribunal verdict, plain-language explanation
```

SolaceSentry pricing starts at $2.50 per million tokens with no base fee. [Learn more](https://solacesentry.com/pricing).

## Installation Options

```bash
# Minimal (CLI + local QA workflows)
pip install solace-manufacturing

# With web dashboard
pip install solace-manufacturing[dashboard]

# With local AI translation (downloads ~1.6GB model on first use)
pip install solace-manufacturing[translation]

# Everything
pip install solace-manufacturing[all]
```

## Documentation

- [Getting Started](docs/getting-started.md)
- [Incoming Inspection Tutorial](docs/tutorials/incoming-inspection.md)
- [SPC Control Charts Tutorial](docs/tutorials/spc-control-charts.md)
- [Supplier Scorecard Tutorial](docs/tutorials/supplier-scorecard.md)
- [Translation Workflow Tutorial](docs/tutorials/translation-workflow.md)
- [Connecting SolaceSentry](docs/tutorials/connecting-solacesentry.md)

## Architecture

```
CLI (Typer + Rich)  |  Web Dashboard (FastAPI + HTMX)  |  Python API
--------------------------------------------------------------------
Inspection | SPC | Supplier | Compliance | Translation | Traceability
--------------------------------------------------------------------
SolaceSentry SDK  |  Translation Engine  |  SQLite (local)
```

Every module works offline. SolaceSentry integration is optional and enhances — never gates — core functionality.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines. Good first contributions:

- Manufacturing glossary translations (edit JSON files in `data/glossaries/`)
- Compliance standard clause data (structured JSON in `data/standards/`)
- Example workflows for specific manufacturing verticals
- SPC chart types and detection rules

## License

Apache 2.0 - See [LICENSE](LICENSE) for details.
