# EIMR Research Summary

**Pandas + OpenPyXL for parsing, GenSON + DataProfiler for schema inference, DuckDB for analytics, ChromaDB for similarity search, LiteLLM for provider-agnostic LLM integration**

## Key Findings

### Excel Parsing Recommendation
**Hybrid approach: Pandas (primary) + OpenPyXL (structural inspection)**
- Pandas provides 2-10x faster data loading and analysis (built on NumPy's optimized C/Fortran)
- OpenPyXL essential for detecting merged cells, formatting, and Excel-specific metadata
- Combined pattern: pandas for data → openpyxl for structure → unified analysis
- Merged cells indicate headers/sections; critical for intake form structure inference

### Schema Inference Approach
**GenSON for JSON Schema generation + DataProfiler for semantic classification**
- GenSON's unique schema merging capability supports multi-form pattern detection
- DataProfiler provides enterprise-grade semantic classification (PII, data types, categorical flags)
- Supplementary: ydata-profiling for EDA reports, smart-schema for Pydantic integration
- Type inference pipeline: ydata-profiling → DataProfiler → LLM validation (ambiguous cases)

### LLM Abstraction Pattern
**LiteLLM with Pydantic structured outputs**
- Unified API across 100+ providers with native structured output support
- Claude Sonnet 4.5/Opus 4.1: automatic structured-outputs-2025-11-13 beta header injection
- Pydantic model → response_format parameter = type-safe LLM responses
- Provider abstraction enables cost optimization (GPT-4o-mini vs Claude) without code changes
- Fallback: Claude prefill technique for legacy models or API degradation

### Database Integration
**DuckDB for in-memory analytics + Parquet for archival + ChromaDB for vector embeddings**
- DuckDB: zero-copy pandas integration, automatic DDL generation, sub-second SQL queries
- Parquet: columnar storage with schema preservation, enables historical intake form analysis
- ChromaDB: embedded vector DB with 4x performance boost (2025 Rust rewrite)
- Workflow: Excel → pandas → DuckDB validation → Parquet archive → ChromaDB similarity index

### Data Quality Scoring
**Custom framework: pandas checks + entropy metrics + Daqual 0-1 scoring pattern**
- Completeness: 1 - (null_count / total_count)
- Uniqueness: unique_count / total_count
- Validity: regex/type validation scores
- Entropy: normalized distribution diversity
- Weighted aggregate: 0.4×completeness + 0.2×uniqueness + 0.3×validity + 0.1×entropy

### Optional UI
**Streamlit for rapid prototyping, evaluate Gradio/Dash for production**
- Streamlit: fastest MVP path, pure Python, 3-line file upload
- Known issues: Excel format corruption on modify/download, merged cell handling
- Alternative: Gradio for better file handling or Plotly Dash for production control
- Recommendation: start Streamlit MVP, migrate if format preservation becomes critical

## Decisions Needed

1. **Excel format support**: Only .xlsx (Office 2007+) or include legacy .xls? (.xls requires deprecated xlrd or conversion)

2. **LLM provider preference**: Claude for complex reasoning vs OpenAI for cost-effective batch classification? (LiteLLM enables easy switching)

3. **UI deployment priority**: Streamlit MVP now vs wait for production-ready framework? (Impacts timeline)

4. **Formula handling strategy**: Evaluate Excel formulas as data validation rules or treat as opaque data? (Affects recommendation quality)

5. **ChromaDB versioning**: Commit embeddings database to repo or regenerate per deployment? (Impacts portability vs consistency)

## Blockers

None. All recommended libraries are:
- Actively maintained with recent releases (2024-2025)
- Production-proven (DataProfiler from Capital One, DuckDB widely adopted)
- Python 3.9+ compatible (meets modern deployment requirements)
- Well-documented with active communities

## Next Steps

**Create eimr-plan.md** with implementation roadmap:
1. Core parsing layer (pandas + openpyxl hybrid)
2. Schema inference pipeline (GenSON + DataProfiler)
3. Quality scoring framework (custom metrics)
4. LLM integration (LiteLLM + Pydantic)
5. Database prototyping (DuckDB + Parquet)
6. Vector similarity search (ChromaDB)
7. Optional Streamlit UI (MVP)
8. Testing and validation

## Research Artifacts

- **Full research**: `C:\ParseExcel\.prompts\001-eimr-research\eimr-research.md`
- **Code examples**: Excel profiling, schema inference, LLM integration, DuckDB validation, ChromaDB similarity, Streamlit UI
- **Confidence**: HIGH (based on official docs, recent releases, production-proven libraries)
- **Dependencies**: pandas, openpyxl, genson, DataProfiler, duckdb, chromadb, litellm, pydantic (Python ≥3.9)

## Key Insights

1. **No single library solves everything**: EIMR requires orchestrated combination of specialized tools
2. **Pandas is central hub**: All data flows through pandas DataFrames for consistency
3. **LLM handles ambiguity**: Automated tools (GenSON, DataProfiler) handle 90% of cases, LLM resolves edge cases
4. **Zero-copy integration critical**: DuckDB's pandas integration eliminates data transformation overhead
5. **Hybrid approach wins**: Pandas for speed, OpenPyXL for completeness, custom code for domain logic
