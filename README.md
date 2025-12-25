# Excel Intake Modernization Recommender (EIMR)

AI-assisted tool for analyzing Excel intake forms and recommending modern structured replacements.

## Overview

EIMR analyzes Excel spreadsheets used for intake/tracking and:
1. Classifies their functional intent (Intake Register, Task Tracker, etc.)
2. Recommends a modern target system (SharePoint List, SQL Database, SQL+Vector DB)
3. Generates migration artifacts (DDL, schemas, clean exports, quality reports)

## Features

- **Excel Profiling**: Handles merged cells, multi-sheet workbooks, formulas
- **Schema Inference**: Generates JSON Schema with quality scoring
- **Column Classification**: Detects Status, Owner, Date, Evidence fields
- **LLM-Powered Analysis**: Uses Claude or OpenAI for intelligent classification
- **Artifact Generation**:
  - SQL DDL (DuckDB-compatible)
  - SharePoint List specifications
  - Clean CSV/Parquet exports
  - Data quality reports (Markdown & HTML)

## Installation

### Prerequisites
- Python 3.9 or higher
- API key for Claude (Anthropic) or OpenAI

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure API Keys

Copy `.env.example` to `.env` and add your API key:

```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY or OPENAI_API_KEY
```

Alternatively, set environment variables directly:

```bash
export ANTHROPIC_API_KEY=your_key_here
# or
export OPENAI_API_KEY=your_key_here
```

## Usage

### Basic Usage

Analyze an Excel file:

```bash
python -m eimr analyze "Issue Tracker.xlsx"
```

### Advanced Options

Specify output directory:

```bash
python -m eimr analyze "data.xlsx" --output ./results
```

Use specific LLM model:

```bash
python -m eimr analyze "data.xlsx" --model claude-sonnet-4.5
```

Enable debug logging:

```bash
python -m eimr analyze "data.xlsx" --log-level DEBUG
```

### Output Structure

EIMR creates an output directory with:

```
eimr_output/
└── <filename>/
    ├── analysis_summary.json          # Complete analysis results
    ├── quality_report.md              # Quality assessment (Markdown)
    ├── quality_report.html            # Quality assessment (HTML)
    ├── <table_name>.sql               # DDL for each sheet
    ├── sharepoint_list_spec.json      # SharePoint spec (if applicable)
    ├── csv/
    │   └── <sheet_name>.csv           # Clean CSV exports
    └── parquet/
        └── <sheet_name>.parquet       # Parquet exports
```

## Architecture

### Pipeline Layers

1. **Ingestion Layer** (`eimr/ingestion/`)
   - Excel parsing with pandas + openpyxl
   - Merged cell detection
   - Multi-sheet handling

2. **Inference Layer** (`eimr/inference/`)
   - JSON Schema generation (GenSON)
   - Column semantic classification
   - Quality scoring (completeness, uniqueness, validity, entropy)

3. **Reasoning Layer** (`eimr/reasoning/`)
   - LLM client abstraction (LiteLLM)
   - Functional intent classification
   - Target system recommendation

4. **Generation Layer** (`eimr/generation/`)
   - SQL DDL generation
   - SharePoint List specifications
   - Data exports (CSV, Parquet)
   - Quality reports

5. **Orchestration** (`eimr/main.py`)
   - End-to-end pipeline
   - CLI interface

## Recommendation Rubric

### SharePoint List
- Single-table structure
- Light workflow or approval
- M365-native permissions needed
- Moderate data volume

### SQL Database (DuckDB)
- Multi-tab relational structure
- Reporting and analytics heavy
- Normalization required
- Long-term system of record

### SQL + Vector DB (ChromaDB)
- Large narrative fields
- Semantic similarity search needed
- AI/RAG use cases primary

## Configuration

All settings can be configured via environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | - | Anthropic API key for Claude |
| `OPENAI_API_KEY` | - | OpenAI API key |
| `EIMR_LLM_PROVIDER` | `auto` | LLM provider: `auto`, `claude`, `openai` |
| `EIMR_LLM_MODEL` | - | Specific model (e.g., `claude-sonnet-4.5`) |
| `EIMR_OUTPUT_DIR` | `./eimr_output` | Output directory |
| `EIMR_EXPORT_CSV` | `true` | Export CSV files |
| `EIMR_EXPORT_PARQUET` | `true` | Export Parquet files |
| `EIMR_MIN_QUALITY_SCORE` | `0.5` | Minimum quality threshold |
| `EIMR_LOG_LEVEL` | `INFO` | Logging level |

## Examples

### Sample Files

Test with provided sample files:

```bash
# Issue/Incident tracker
python -m eimr analyze "Issue Tracker.xlsx"

# Project tracker
python -m eimr analyze "APAC_Messaging_DC_Exit_Project (3).xlsx"

# Multi-sheet RAID log
python -m eimr analyze "Project Plan, RAID and Comms Plan.xlsx"
```

### Expected Output

```
EIMR Analysis Summary
============================================================

File: Issue Tracker.xlsx
Sheets analyzed: 1

Functional Intent: incident_log
Confidence: 85.0%

Recommended System: sharepoint_list
Migration Complexity: low

Rationale: Single-table structure with Status workflow indicators.
M365 governance and permissions would benefit this intake form.

Overall Quality Score: 78.5%

Critical Issues (1):
  - PII detected in column 'Reported By' (Sheet1): name

Artifacts saved to: ./eimr_output/Issue_Tracker
============================================================
```

## Limitations

- Requires .xlsx format (Excel 2007+)
- LLM API required for advanced classification (falls back to rule-based)
- Complex Excel features (pivot tables, macros) not analyzed
- Multi-sheet relationships inferred heuristically

## Troubleshooting

### "No API keys found"
Set either `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` in environment or `.env` file.

### "Unsupported file format"
Ensure file is `.xlsx` (not `.xls` or other formats).

### LLM classification fails
Pipeline will continue with rule-based classification. Check API key and network connection.

## Development

### Project Structure

```
eimr/
├── __init__.py
├── main.py                 # CLI and pipeline orchestration
├── config.py               # Configuration management
├── ingestion/              # Excel parsing
├── inference/              # Schema inference & quality
├── reasoning/              # LLM integration
├── generation/             # Artifact generation
└── models/                 # Pydantic data models
```

### Running Tests

```bash
# Install dev dependencies
pip install pytest pytest-cov

# Run tests
pytest
```

## License

MIT License

## Credits

Built with:
- [pandas](https://pandas.pydata.org/) - Data manipulation
- [openpyxl](https://openpyxl.readthedocs.io/) - Excel parsing
- [GenSON](https://github.com/wolverdude/GenSON) - JSON Schema generation
- [LiteLLM](https://docs.litellm.ai/) - LLM abstraction
- [DuckDB](https://duckdb.org/) - Database prototyping
