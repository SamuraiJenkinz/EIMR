
# Excel Intake Modernization Recommender (EIMR)
## MVP Product Specification

### Executive Summary
Enterprise teams frequently misuse Excel as an intake, tracking, and pseudo-database tool. While effective for human capture, these spreadsheets introduce high entropy and poor structure for downstream analytics, databases, and RAG pipelines.  
The Excel Intake Modernization Recommender (EIMR) is an AI-assisted application that analyzes Excel files used for intake or tracking and recommends a modern, structured replacement system optimized for SQL, DuckDB, and vector databases such as ChromaDB.

---

## Problem Statement
- Excel is used primarily for **data capture**, not computation
- Inconsistent schemas, free-text overload, merged cells, and implicit semantics
- High ingestion cost into SQL, DuckDB, or RAG pipelines
- Lack of governance, validation, lineage, and auditability

---

## Product Goal
Automatically:
1. Analyze Excel spreadsheets used as intake/tracking tools
2. Classify their functional intent
3. Recommend a structured target system
4. Generate schemas and migration artifacts
5. Produce pipeline-ready datasets for SQL/RAG ingestion

---

## In-Scope Targets
- SharePoint Lists (structured capture, M365 governance)
- SQL / DuckDB (system of record, analytics backbone)
- SQL / DuckDB + ChromaDB (semantic retrieval)

> Microsoft Forms is explicitly excluded as a system of record.

---

## Functional Classification Engine

### Detected Patterns
- Intake / Request Register
- Task or Work Tracker
- Inventory / CMDB-style Register
- Audit / Compliance Log
- Incident / Issue Log

### Detection Signals
- Column semantics (Status, Owner, Due Date, Evidence)
- Sparsity and row density
- Free-text vs enumerated fields
- Multi-valued cells and merged headers
- Presence of lifecycle states

---

## Recommendation Rubric

### Recommend SharePoint List when:
- Single-table structure
- Light workflow or approval
- Needs M365-native permissions
- Moderate data volume

### Recommend SQL / DuckDB when:
- Multi-tab relational structure
- Reporting and analytics heavy
- Normalization required
- Long-term system of record

### Recommend SQL / DuckDB + ChromaDB when:
- Large narrative fields
- Semantic similarity search needed
- AI/RAG use cases are primary

---

## Generated Artifacts

For each Excel file:
- Target system recommendation + rationale
- Canonical data model (JSON Schema)
- SQL DDL (DuckDB-compatible)
- SharePoint List column specification (if applicable)
- Data normalization recommendations
- Clean export (CSV / Parquet)
- Vector embedding plan (text vs metadata)
- Data quality report

---

## MVP Architecture

1. Excel ingestion & profiling
2. Schema inference & entropy scoring
3. LLM reasoning layer (classification + recommendation)
4. Artifact generation engine
5. Optional Streamlit UI for review and download

---

## Key Design Principles
- Pipeline-first, UI-second
- Structure at ingestion, not cleanup
- SQL as truth, vectors as augmentation
- Human-in-the-loop for final approval

---

## Success Metrics
- Reduction in ingestion cleanup time
- Schema reuse across projects
- Improved RAG retrieval precision
- Adoption of recommended target systems

---

## Strategic Value
EIMR converts spreadsheet chaos into governed, AI-ready data products — enabling scalable analytics, automation, and enterprise-grade RAG pipelines.

