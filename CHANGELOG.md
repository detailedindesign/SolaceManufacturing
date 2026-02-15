# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2024-02-13

### Added

- **Core Framework**
  - Configuration system with TOML config files and environment variable support
  - SQLite database with SQLAlchemy ORM models for all domain entities
  - Typer CLI with Rich terminal formatting

- **Inspection Module**
  - Incoming, in-process, and final inspection management
  - ANSI/ASQ Z1.4 AQL sampling plan calculator (all inspection levels)
  - Configurable inspection checklists
  - Automatic accept/reject verdicts based on measurements

- **SPC Module**
  - Control charts: X-bar R, X-bar S, I-MR, p, np, c, u
  - Western Electric rules (4 rules) and Nelson rules (8 rules)
  - Process capability indices: Cp, Cpk, Pp, Ppk
  - Terminal chart rendering with Unicode graphics

- **Supplier Management**
  - Supplier registration and status tracking
  - Weighted scorecard system (Quality/Delivery/Cost/Responsiveness)
  - SCAR 8D problem-solving workflow
  - CAPA tracking

- **Traceability**
  - Lot/batch genealogy (DAG-based)
  - Forward and backward trace for recall support
  - Lot transformation recording

- **Translation**
  - Multi-language supply chain document translation
  - Manufacturing terminology glossary system (EN-ZH, EN-ES, EN-DE, EN-JA)
  - HuggingFace M2M100 engine (offline, free)
  - SolaceSentry inference engine (premium)
  - Document templates: Purchase Order, Quality Report, NCR, SCAR Letter

- **Compliance**
  - ISO 9001:2015 clause database
  - AS9100 Rev D aerospace additions
  - IATF 16949:2016 automotive additions
  - Internal audit runner with finding tracking
  - Gap analysis reporting

- **SolaceSentry SDK**
  - Full Python client for SolaceSentry REST API
  - Projects, Observations, Expectations, Inference, Records, Interpret endpoints
  - API key authentication with env var and config file support
  - Retry with exponential backoff and rate limit awareness

- **Data Files**
  - ANSI/ASQ Z1.4 sampling tables (JSON)
  - Manufacturing glossaries for 4 language pairs
  - ISO/AS/IATF compliance clause databases
