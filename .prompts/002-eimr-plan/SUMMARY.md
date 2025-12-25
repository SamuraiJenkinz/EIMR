# EIMR Plan Summary

**5-phase pipeline-first build with modular LLM layer and incremental testability**

## Phase Overview

- **Phase 1: Excel Ingestion & Profiling Foundation**
  - Build ExcelProfiler with pandas+openpyxl hybrid for data loading and structural inspection
  - Detect merged cells, formatting, multi-sheet relationships
  - Deliverables: ProfiledWorkbook data model, tested on all 3 sample files

- **Phase 2: Schema Inference & Quality Scoring**
  - Implement GenSON JSON Schema generation and DataProfiler semantic classification
  - Calculate quality metrics (completeness, uniqueness, validity, entropy)
  - Deliverables: InferredSchema with quality scores, multi-sheet relationship detection

- **Phase 3: LLM Reasoning Layer & Classification**
  - Create LiteLLM abstraction for provider-agnostic structured outputs (Claude/OpenAI)
  - Build field classification workflow (semantic type, PII, normalization suggestions)
  - Deliverables: FieldClassification Pydantic models, provider fallback logic, batching

- **Phase 4: Recommendation Engine & Artifact Generation**
  - Implement decision rubric (SharePoint List vs SQL vs SQL+ChromaDB)
  - Generate migration artifacts: DDL, SharePoint specs, CSV/Parquet exports, quality reports
  - Deliverables: SystemRecommendation engine, ArtifactGenerator with DuckDB validation

- **Phase 5: Vector Indexing & Streamlit UI Integration**
  - Add ChromaDB schema similarity search for reusing previous analyses
  - Build Streamlit UI for file upload, analysis execution, artifact download
  - Deliverables: End-to-end pipeline orchestrator, web interface, integration tests

## Key Architectural Decisions

**Technology Stack**:
- **Excel Parsing**: Pandas (performance) + OpenPyXL (structural features) hybrid
- **Schema Inference**: GenSON (multi-schema merging) + DataProfiler (PII/semantic classification)
- **LLM Layer**: LiteLLM (provider abstraction) + Pydantic (structured outputs)
- **Database**: DuckDB (in-memory prototyping) + ChromaDB (vector similarity)
- **UI**: Streamlit (rapid prototyping, optional layer)

**Design Principles**:
- Pipeline-first: Core functionality works headless before UI
- Modular components: Each phase independently testable with clear interfaces
- Provider-agnostic: LLM layer supports Claude, OpenAI, future providers via LiteLLM
- Evidence-based: Quality scores and LLM confidence guide recommendations
- Incremental delivery: Each phase produces working code validated against sample files

**Critical Path Dependencies**:
```
Phase 1 (Profiling)
  ↓
Phase 2 (Inference)
  ↓
Phase 3 (LLM Classification)
  ↓
Phase 4 (Recommendation + Artifacts)
  ↓
Phase 5 (Vector Search + UI)
```

## Decisions Needed

1. **Excel Formula Handling** (Phase 1):
   - Should formulas be evaluated to values, preserved as validation rules, or flagged for manual review?
   - **Recommendation**: Flag for manual review in MVP, evaluate in future version
   - **Impact**: Affects Phase 1 ExcelProfiler and Phase 4 artifact generation

2. **LLM Batching Strategy** (Phase 3):
   - How to batch column classification for large workbooks (100+ columns)?
   - **Options**: (a) Entire workbook in one call, (b) Per-sheet batching, (c) Groups of 10-20 columns
   - **Recommendation**: Start with per-sheet batching, adjust based on API limits and accuracy
   - **Impact**: Phase 3 LLM layer performance and cost

3. **Vector Database Persistence** (Phase 5):
   - Should ChromaDB schema index be committed to repo or regenerated per deployment?
   - **Recommendation**: Regenerate per deployment with optional seeding from examples
   - **Impact**: Phase 5 deployment and versioning strategy

4. **Legacy Excel Support** (Phase 1):
   - Should EIMR support .xls files (Excel 97-2003)?
   - **Recommendation**: Out of scope for MVP unless user explicitly requires it
   - **Impact**: Additional dependency (xlrd deprecated) or LibreOffice conversion pipeline

5. **LLM Provider Configuration** (Phase 3):
   - Default to Claude Sonnet 4.5, OpenAI GPT-4o, or both with user selection?
   - **Recommendation**: Default to Claude Sonnet 4.5 with automatic OpenAI fallback
   - **Impact**: API key requirements and cost optimization

## Blockers

**None currently identified** - All dependencies are open-source libraries with stable releases.

**Soft Prerequisites**:
- API keys for Claude Sonnet 4.5 (Anthropic) and/or OpenAI GPT-4o
  - Can proceed with mock LLM responses for testing until keys are available
  - LiteLLM supports both providers; only one is strictly necessary for MVP

- Python 3.9+ environment (required by DuckDB and ChromaDB)
  - Verify with: `python --version`

- Sample Excel files in project directory for testing
  - Already present: "Issue Tracker.xlsx", "APAC_Messaging_DC_Exit_Project (3).xlsx", "Project Plan, RAID and Comms Plan.xlsx"

## Risk Assessment

**Low Risk**:
- Technology stack is well-documented and production-proven
- Sample files provide concrete test cases for validation
- Modular architecture enables isolated development and testing
- Phase independence allows for course correction without rework

**Medium Risk**:
- LLM classification accuracy depends on prompt engineering (will require iteration)
- Streamlit Excel file handling has known corruption issues (may need workarounds)
- Multi-sheet foreign key inference is heuristic-based (not deterministic)

**Mitigation Strategies**:
- Extensive LLM prompt testing in Phase 3 with sample files
- Evaluate Gradio as Streamlit alternative if file corruption becomes blocking
- Provide manual override for relationship detection in Phase 2

## Success Metrics

**Phase Completion Criteria**:
- Each phase passes all validation criteria with ≥80% test coverage
- Sample files successfully processed through completed phases
- Integration tests validate end-to-end pipeline after Phase 5

**MVP Success Metrics** (from product spec):
- Reduction in Excel ingestion cleanup time
- Schema reuse across projects (via ChromaDB similarity search)
- Improved RAG retrieval precision (for SQL+ChromaDB recommendations)
- Adoption of recommended target systems by users

## Next Step

**Execute Phase 1: Excel Ingestion & Profiling Foundation**

Create implementation prompt:
```
Implement Phase 1 of the EIMR plan: Excel Ingestion & Profiling Foundation

Deliverables:
1. src/eimr/profiler/excel_profiler.py - ExcelProfiler class with pandas+openpyxl hybrid
2. src/eimr/models/profiled_workbook.py - ProfiledWorkbook data model (Pydantic)
3. tests/test_excel_profiler.py - Test coverage for all 3 sample files
4. README.md - Installation and usage instructions

Requirements:
- Load Excel files with pandas for data analysis
- Use openpyxl for merged cell detection and formatting inspection
- Handle multi-sheet workbooks with relationship detection
- Validate against sample files: Issue Tracker.xlsx, APAC_Messaging_DC_Exit_Project (3).xlsx, Project Plan, RAID and Comms Plan.xlsx

See C:\ParseExcel\.prompts\002-eimr-plan\eimr-plan.md for detailed specifications.
```
