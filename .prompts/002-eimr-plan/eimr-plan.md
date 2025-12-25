# EIMR Implementation Plan

<plan>
  <summary>
    The EIMR implementation follows a 5-phase pipeline-first architecture, progressing from foundational Excel parsing through LLM-powered classification to artifact generation. Each phase builds incrementally with clear validation gates using the provided sample files. The approach leverages a hybrid pandas+openpyxl stack for Excel profiling, GenSON+DataProfiler for schema inference, LiteLLM for provider-agnostic LLM integration, and DuckDB+ChromaDB for database prototyping and semantic search. The architecture emphasizes modular components with well-defined interfaces, enabling independent testing and future extensibility. Critical path: Phase 1 (Excel ingestion) → Phase 2 (schema inference) → Phase 3 (LLM classification) → Phase 4 (recommendation engine) → Phase 5 (UI/integration).
  </summary>

  <architecture>
    <component name="ExcelProfiler">
      <responsibility>Loads Excel files, detects structural features (merged cells, formatting), extracts data as pandas DataFrames, identifies multi-sheet relationships</responsibility>
      <inputs>Excel file path (.xlsx format)</inputs>
      <outputs>ProfiledWorkbook object containing: sheet DataFrames, merged cell metadata, formatting signals, structural analysis</outputs>
      <dependencies>pandas, openpyxl</dependencies>
    </component>

    <component name="SchemaInferenceEngine">
      <responsibility>Infers JSON schemas from DataFrame data, calculates quality scores (completeness, uniqueness, validity, entropy), classifies column semantics, detects patterns across multiple sheets</responsibility>
      <inputs>ProfiledWorkbook from ExcelProfiler</inputs>
      <outputs>InferredSchema object containing: JSON Schema, quality scores per column, semantic type hints, multi-sheet relationship graph</outputs>
      <dependencies>genson, DataProfiler, scipy (for entropy calculations)</dependencies>
    </component>

    <component name="LLMReasoningLayer">
      <responsibility>Provides abstraction over multiple LLM providers, executes structured classification tasks, generates recommendations with confidence scores, handles fallback and error recovery</responsibility>
      <inputs>InferredSchema + field samples + analysis context</inputs>
      <outputs>FieldClassification objects (semantic type, PII flag, normalization suggestions), SystemRecommendation (target system, rationale, confidence)</outputs>
      <dependencies>litellm, pydantic</dependencies>
    </component>

    <component name="RecommendationEngine">
      <responsibility>Aggregates schema + quality + LLM outputs to recommend target system (SharePoint List, SQL/DuckDB, SQL+ChromaDB), applies decision rubric from product spec, generates normalization strategies</responsibility>
      <inputs>InferredSchema + FieldClassifications + quality scores</inputs>
      <outputs>SystemRecommendation (target system, rationale, migration complexity score)</outputs>
      <dependencies>SchemaInferenceEngine, LLMReasoningLayer</dependencies>
    </component>

    <component name="ArtifactGenerator">
      <responsibility>Generates migration artifacts: DDL for DuckDB/SQL, SharePoint column specs, clean exports (CSV/Parquet), vector embedding plans, data quality reports</responsibility>
      <inputs>SystemRecommendation + InferredSchema + ProfiledWorkbook</inputs>
      <outputs>Artifact bundle: DDL files, JSON schema, CSV/Parquet exports, migration documentation, quality report</outputs>
      <dependencies>duckdb, pyarrow (for Parquet)</dependencies>
    </component>

    <component name="VectorIndexer">
      <responsibility>Stores analyzed schemas in ChromaDB for similarity search, enables finding previously analyzed similar intake forms, supports recommendation reuse</responsibility>
      <inputs>InferredSchema + SystemRecommendation</inputs>
      <outputs>Schema embeddings in ChromaDB, similarity search results for new analyses</outputs>
      <dependencies>chromadb, sentence-transformers</dependencies>
    </component>

    <component name="StreamlitUI">
      <responsibility>Provides web interface for file upload, displays analysis results, enables artifact download, shows data quality visualizations</responsibility>
      <inputs>User-uploaded Excel files</inputs>
      <outputs>Interactive UI with analysis reports and downloadable artifacts</outputs>
      <dependencies>streamlit, all pipeline components</dependencies>
    </component>
  </architecture>

  <phases>
    <phase number="1" name="Excel Ingestion & Profiling Foundation">
      <objective>
        Establish the foundational Excel parsing layer that loads workbooks, detects structural features, and produces normalized DataFrames with metadata. This phase creates the ExcelProfiler component and validates it against all three sample files.
      </objective>
      <tasks>
        <task priority="high">Create project structure with src/eimr/ module hierarchy</task>
        <task priority="high">Implement ExcelProfiler class with pandas+openpyxl hybrid loading</task>
        <task priority="high">Build merged cell detection and metadata extraction</task>
        <task priority="high">Implement multi-sheet workbook navigation and relationship detection</task>
        <task priority="medium">Add formatting inspection (cell colors, data types, number formats)</task>
        <task priority="medium">Create ProfiledWorkbook data model (Pydantic)</task>
        <task priority="low">Add logging and diagnostic output for profiling operations</task>
      </tasks>
      <deliverables>
        <deliverable type="code">src/eimr/profiler/excel_profiler.py</deliverable>
        <deliverable type="code">src/eimr/models/profiled_workbook.py</deliverable>
        <deliverable type="test">tests/test_excel_profiler.py with sample file coverage</deliverable>
        <deliverable type="documentation">README.md with installation and usage instructions</deliverable>
      </deliverables>
      <validation>
        <criterion>Successfully loads all 3 sample Excel files without errors</criterion>
        <criterion>Detects merged cells in "Project Plan, RAID and Comms Plan.xlsx" (likely has section headers)</criterion>
        <criterion>Identifies multiple sheets in multi-tab workbooks</criterion>
        <criterion>Produces ProfiledWorkbook objects with complete metadata</criterion>
        <criterion>Test coverage ≥80% for ExcelProfiler class</criterion>
      </validation>
      <dependencies>None (foundational phase)</dependencies>
      <test_cases>
        <test_case file="Issue Tracker.xlsx">Load simple issue tracker, detect columns like Status, Owner, Due Date, Evidence fields. Expect single-sheet structure with lifecycle state indicators.</test_case>
        <test_case file="APAC_Messaging_DC_Exit_Project (3).xlsx">Load project tracker, identify task/work tracking patterns, detect date columns and assignment fields. May have multiple sheets for different project views.</test_case>
        <test_case file="Project Plan, RAID and Comms Plan.xlsx">Load complex multi-sheet workbook, detect RAID log structure (Risks, Assumptions, Issues, Dependencies), identify merged header cells, handle multiple related sheets.</test_case>
      </test_cases>
    </phase>

    <phase number="2" name="Schema Inference & Quality Scoring">
      <objective>
        Build the SchemaInferenceEngine to generate JSON schemas from profiled workbooks, calculate comprehensive quality scores, and perform semantic column classification. This phase establishes the analytical foundation for LLM reasoning.
      </objective>
      <tasks>
        <task priority="high">Implement GenSON-based JSON Schema generation from DataFrames</task>
        <task priority="high">Build quality scoring framework (completeness, uniqueness, validity, entropy)</task>
        <task priority="high">Integrate DataProfiler for semantic column classification (PII, data types)</task>
        <task priority="medium">Implement multi-sheet schema merging to identify common patterns</task>
        <task priority="medium">Create InferredSchema data model with quality scores and semantic hints</task>
        <task priority="medium">Add relationship detection for multi-sheet workbooks (foreign key inference)</task>
        <task priority="low">Generate automated data quality warnings (high null rates, low entropy, type inconsistencies)</task>
      </tasks>
      <deliverables>
        <deliverable type="code">src/eimr/inference/schema_engine.py</deliverable>
        <deliverable type="code">src/eimr/inference/quality_scorer.py</deliverable>
        <deliverable type="code">src/eimr/models/inferred_schema.py</deliverable>
        <deliverable type="test">tests/test_schema_inference.py with quality score validation</deliverable>
      </deliverables>
      <validation>
        <criterion>Generates valid JSON Schema (Draft 6+) for all sample files</criterion>
        <criterion>Quality scores range 0-1 with correct calculation for completeness/uniqueness/validity/entropy</criterion>
        <criterion>DataProfiler correctly identifies PII fields (emails, phone numbers if present)</criterion>
        <criterion>Multi-sheet relationship detection identifies foreign keys in related sheets</criterion>
        <criterion>Quality warnings trigger for columns with &gt;50% null values or near-zero entropy</criterion>
      </validation>
      <dependencies>Phase 1 (ExcelProfiler and ProfiledWorkbook)</dependencies>
      <test_cases>
        <test_case file="Issue Tracker.xlsx">Generate schema for issue tracker fields, detect Status column as categorical (low entropy, high validity), identify Due Date as datetime type, flag Owner as potentially PII.</test_case>
        <test_case file="APAC_Messaging_DC_Exit_Project (3).xlsx">Infer project schema with task identifiers, dates, assignments. Calculate quality scores showing high completeness for required fields, low completeness for optional notes.</test_case>
        <test_case file="Project Plan, RAID and Comms Plan.xlsx">Generate merged schema across RAID sheets, identify common ID fields as foreign keys, detect relationship between Risk entries and Project Plan tasks.</test_case>
      </test_cases>
    </phase>

    <phase number="3" name="LLM Reasoning Layer & Classification">
      <objective>
        Implement the LLMReasoningLayer abstraction using LiteLLM for provider-agnostic structured outputs. Enable field-level semantic classification, PII detection validation, and normalization suggestions using Claude/OpenAI models with Pydantic schemas.
      </objective>
      <tasks>
        <task priority="high">Create LLMReasoningLayer class with LiteLLM integration</task>
        <task priority="high">Define Pydantic models for structured outputs (FieldClassification, SystemRecommendation)</task>
        <task priority="high">Implement field classification workflow (semantic type, PII, required/optional, normalization hints)</task>
        <task priority="medium">Add provider fallback logic (Claude → OpenAI → error handling)</task>
        <task priority="medium">Implement batching for efficient multi-column classification</task>
        <task priority="medium">Create confidence scoring for LLM outputs</task>
        <task priority="low">Add caching layer for repeated field patterns (e.g., "email" columns)</task>
        <task priority="low">Implement Claude prefill technique for JSON formatting fallback</task>
      </tasks>
      <deliverables>
        <deliverable type="code">src/eimr/llm/reasoning_layer.py</deliverable>
        <deliverable type="code">src/eimr/llm/structured_outputs.py (Pydantic models)</deliverable>
        <deliverable type="code">src/eimr/llm/provider_config.py (LLM configuration)</deliverable>
        <deliverable type="test">tests/test_llm_reasoning.py with mock LLM responses</deliverable>
        <deliverable type="documentation">docs/llm_configuration.md (API key setup, provider selection)</deliverable>
      </deliverables>
      <validation>
        <criterion>Successfully classifies fields using Claude Sonnet 4.5 with structured outputs</criterion>
        <criterion>Pydantic validation ensures all LLM responses match expected schema</criterion>
        <criterion>Provider fallback works (test by disabling Claude, verify OpenAI fallback)</criterion>
        <criterion>Batching reduces API calls by ≥50% for multi-column workbooks</criterion>
        <criterion>Confidence scores &gt;0.8 for unambiguous field types (email, phone, date)</criterion>
      </validation>
      <dependencies>Phase 2 (InferredSchema with quality scores and semantic hints)</dependencies>
      <test_cases>
        <test_case file="Issue Tracker.xlsx">Classify "Reported By" as name (PII=true), "Status" as categorical enum, "Evidence" as long-form text. Suggest email validation for contact fields, enum constraints for Status.</test_case>
        <test_case file="APAC_Messaging_DC_Exit_Project (3).xlsx">Classify project-specific fields like "Deliverable Owner" (name/PII), "Target Date" (date), "Status" (enum). Recommend normalization for date formats and owner name consistency.</test_case>
        <test_case file="Project Plan, RAID and Comms Plan.xlsx">Classify RAID log fields: Risk Description (text), Impact (categorical), Mitigation Owner (name/PII). Suggest risk scoring normalization (High/Medium/Low → numeric scale).</test_case>
      </test_cases>
    </phase>

    <phase number="4" name="Recommendation Engine & Artifact Generation">
      <objective>
        Build the RecommendationEngine to analyze schema + quality + LLM outputs and recommend target modernization systems (SharePoint List, SQL/DuckDB, SQL+ChromaDB). Implement ArtifactGenerator to produce migration artifacts including DDL, clean exports, and documentation.
      </objective>
      <tasks>
        <task priority="high">Implement RecommendationEngine decision logic using product spec rubric</task>
        <task priority="high">Build system recommendation classifier (SharePoint List, SQL, SQL+ChromaDB)</task>
        <task priority="high">Create ArtifactGenerator for DDL generation (DuckDB-compatible SQL)</task>
        <task priority="high">Implement clean data export (CSV and Parquet formats)</task>
        <task priority="medium">Generate SharePoint List column specifications (JSON format)</task>
        <task priority="medium">Create vector embedding plan for SQL+ChromaDB recommendations</task>
        <task priority="medium">Build data quality report generator (HTML/Markdown)</task>
        <task priority="medium">Add normalization recommendations (e.g., split multi-valued cells, standardize dates)</task>
        <task priority="low">Implement DuckDB validation (load data, run integrity checks)</task>
      </tasks>
      <deliverables>
        <deliverable type="code">src/eimr/recommendation/engine.py</deliverable>
        <deliverable type="code">src/eimr/artifacts/generator.py</deliverable>
        <deliverable type="code">src/eimr/artifacts/ddl_builder.py</deliverable>
        <deliverable type="code">src/eimr/artifacts/export_handler.py</deliverable>
        <deliverable type="test">tests/test_recommendation_engine.py</deliverable>
        <deliverable type="test">tests/test_artifact_generation.py with DDL validation</deliverable>
      </deliverables>
      <validation>
        <criterion>Recommendation rubric correctly classifies Issue Tracker as SharePoint List candidate (single-table, workflow, M365 native)</criterion>
        <criterion>Multi-sheet workbooks recommend SQL/DuckDB (relational structure, normalization required)</criterion>
        <criterion>Workbooks with large narrative fields recommend SQL+ChromaDB (semantic search use case)</criterion>
        <criterion>Generated DDL is valid DuckDB SQL (test by creating table and loading data)</criterion>
        <criterion>Parquet exports preserve schema and data types</criterion>
        <criterion>Quality reports highlight fields requiring manual review</criterion>
      </validation>
      <dependencies>Phase 3 (LLM field classifications and confidence scores)</dependencies>
      <test_cases>
        <test_case file="Issue Tracker.xlsx">Recommend SharePoint List (single-table, Status workflow, M365 permissions). Generate SharePoint column spec with choice fields for Status, person fields for Owner. Export clean CSV with normalized data.</test_case>
        <test_case file="APAC_Messaging_DC_Exit_Project (3).xlsx">Recommend SQL/DuckDB (project tracking, reporting needs, potential multi-table normalization). Generate DDL with proper constraints, foreign keys if multi-sheet. Export Parquet for analytics.</test_case>
        <test_case file="Project Plan, RAID and Comms Plan.xlsx">Recommend SQL+ChromaDB (large narrative fields in Risk/Issue descriptions, semantic search for similar risks). Generate DDL for normalized RAID tables, vector embedding plan for description fields, quality report flagging incomplete mitigation fields.</test_case>
      </test_cases>
    </phase>

    <phase number="5" name="Vector Indexing & Streamlit UI Integration">
      <objective>
        Implement VectorIndexer for schema similarity search using ChromaDB, enabling reuse of previous analyses. Build optional Streamlit UI for file upload, analysis execution, and artifact download. Integrate all pipeline components into cohesive user experience.
      </objective>
      <tasks>
        <task priority="high">Implement VectorIndexer with ChromaDB for schema embeddings</task>
        <task priority="high">Build schema similarity search (find similar historical intake forms)</task>
        <task priority="high">Create Streamlit app structure with file upload widget</task>
        <task priority="high">Integrate full pipeline: upload → profile → infer → classify → recommend → generate artifacts</task>
        <task priority="medium">Build UI for displaying analysis results (schema, quality scores, recommendations)</task>
        <task priority="medium">Add artifact download buttons (DDL, CSV, Parquet, quality report)</task>
        <task priority="medium">Implement schema similarity display ("87% similar to Form X")</task>
        <task priority="medium">Add configuration UI for LLM provider selection and API keys</task>
        <task priority="low">Create optional ydata-profiling report integration for detailed EDA</task>
        <task priority="low">Add session state management for analyzing multiple files</task>
      </tasks>
      <deliverables>
        <deliverable type="code">src/eimr/vector/indexer.py</deliverable>
        <deliverable type="code">src/eimr/ui/streamlit_app.py</deliverable>
        <deliverable type="code">src/eimr/pipeline/orchestrator.py (end-to-end pipeline)</deliverable>
        <deliverable type="test">tests/test_vector_indexer.py</deliverable>
        <deliverable type="test">tests/test_integration.py (full pipeline test)</deliverable>
        <deliverable type="documentation">docs/user_guide.md (how to use EIMR UI and CLI)</deliverable>
      </deliverables>
      <validation>
        <criterion>ChromaDB stores analyzed schemas and retrieves similar ones with accuracy &gt;80%</criterion>
        <criterion>Streamlit UI successfully uploads all 3 sample files without corruption</criterion>
        <criterion>End-to-end pipeline completes for all sample files in &lt;60 seconds (excluding LLM API latency)</criterion>
        <criterion>Artifact downloads work correctly (DDL, CSV, Parquet, reports)</criterion>
        <criterion>Schema similarity search identifies related intake forms correctly</criterion>
        <criterion>UI displays quality scores and recommendations in user-friendly format</criterion>
      </validation>
      <dependencies>Phase 4 (complete pipeline components: Profiler, Inference, LLM, Recommendation, Artifacts)</dependencies>
      <test_cases>
        <test_case file="Issue Tracker.xlsx">Upload via UI, execute analysis, verify similarity to any previous issue/task tracker schemas, download SharePoint spec + CSV export, view quality report showing high completeness.</test_case>
        <test_case file="APAC_Messaging_DC_Exit_Project (3).xlsx">Upload project tracker, find similar project intake forms in ChromaDB, download DDL + Parquet export, verify recommendation explains why SQL/DuckDB was chosen.</test_case>
        <test_case file="Project Plan, RAID and Comms Plan.xlsx">Upload complex workbook, execute full pipeline, view multi-sheet analysis with relationship graph, download normalized DDL + vector embedding plan, verify quality report flags sparse columns.</test_case>
      </test_cases>
    </phase>
  </phases>

  <file_structure>
eimr/
├── src/
│   └── eimr/
│       ├── __init__.py
│       ├── profiler/
│       │   ├── __init__.py
│       │   └── excel_profiler.py          # Phase 1: Excel parsing + openpyxl integration
│       ├── inference/
│       │   ├── __init__.py
│       │   ├── schema_engine.py           # Phase 2: GenSON schema generation
│       │   └── quality_scorer.py          # Phase 2: Quality metrics calculation
│       ├── llm/
│       │   ├── __init__.py
│       │   ├── reasoning_layer.py         # Phase 3: LiteLLM abstraction
│       │   ├── structured_outputs.py      # Phase 3: Pydantic models
│       │   └── provider_config.py         # Phase 3: LLM provider settings
│       ├── recommendation/
│       │   ├── __init__.py
│       │   └── engine.py                  # Phase 4: Decision rubric logic
│       ├── artifacts/
│       │   ├── __init__.py
│       │   ├── generator.py               # Phase 4: Artifact orchestrator
│       │   ├── ddl_builder.py             # Phase 4: SQL DDL generation
│       │   └── export_handler.py          # Phase 4: CSV/Parquet export
│       ├── vector/
│       │   ├── __init__.py
│       │   └── indexer.py                 # Phase 5: ChromaDB integration
│       ├── pipeline/
│       │   ├── __init__.py
│       │   └── orchestrator.py            # Phase 5: End-to-end workflow
│       ├── ui/
│       │   ├── __init__.py
│       │   └── streamlit_app.py           # Phase 5: Streamlit interface
│       └── models/
│           ├── __init__.py
│           ├── profiled_workbook.py       # Phase 1: Data model
│           └── inferred_schema.py         # Phase 2: Data model
├── tests/
│   ├── __init__.py
│   ├── test_excel_profiler.py             # Phase 1 tests
│   ├── test_schema_inference.py           # Phase 2 tests
│   ├── test_llm_reasoning.py              # Phase 3 tests
│   ├── test_recommendation_engine.py      # Phase 4 tests
│   ├── test_artifact_generation.py        # Phase 4 tests
│   ├── test_vector_indexer.py             # Phase 5 tests
│   └── test_integration.py                # Phase 5 end-to-end tests
├── docs/
│   ├── llm_configuration.md               # Phase 3 deliverable
│   └── user_guide.md                      # Phase 5 deliverable
├── sample_files/                          # Test data
│   ├── Issue Tracker.xlsx
│   ├── APAC_Messaging_DC_Exit_Project (3).xlsx
│   └── Project Plan, RAID and Comms Plan.xlsx
├── requirements.txt                       # Python dependencies
├── pyproject.toml                         # Project configuration (Poetry/setuptools)
├── README.md                              # Phase 1 deliverable
└── .env.example                           # LLM API key template
  </file_structure>

  <metadata>
    <confidence level="high">
      <justification>
        This plan is based on well-researched technology choices from eimr-research.md, aligned with the product specification in excelintake.md, and structured around industry best practices for data pipeline development. High confidence factors:

        1. Technology Stack: All recommended libraries (pandas, openpyxl, GenSON, DataProfiler, LiteLLM, DuckDB, ChromaDB) are production-proven with active maintenance and strong documentation.

        2. Phase Dependencies: Each phase builds logically on previous outputs with clear interfaces. No circular dependencies or big-bang integrations.

        3. Testability: Sample files provide concrete test cases covering different intake form patterns (issue tracker, project tracker, multi-sheet RAID log). Each phase has measurable validation criteria.

        4. Incremental Delivery: Pipeline-first approach ensures core functionality works before adding UI layer. Each phase delivers working code that can be tested independently.

        5. Modularity: Clean separation between profiling, inference, LLM reasoning, recommendation, and artifact generation enables future extensibility (e.g., adding new target systems, swapping LLM providers).

        Medium confidence areas:
        - LLM classification accuracy depends on prompt engineering quality (will require iteration)
        - Streamlit Excel handling has known issues; may need workarounds or alternative UI framework
        - Multi-sheet relationship detection requires heuristics (foreign key inference is not deterministic)
        - Quality score weighting may need domain-specific tuning based on real-world intake forms
      </justification>
    </confidence>

    <dependencies>
      <external>
        Core dependencies (requirements.txt):
        - pandas>=2.0.0 (Excel data manipulation)
        - openpyxl>=3.1.0 (Excel structural inspection)
        - genson>=1.3.0 (JSON Schema generation)
        - DataProfiler>=0.13.0 (semantic classification)
        - litellm>=1.0.0 (LLM abstraction)
        - pydantic>=2.0.0 (structured outputs)
        - duckdb>=1.0.0 (database prototyping)
        - chromadb>=0.5.0 (vector search)
        - streamlit>=1.35.0 (UI framework)

        Optional dependencies:
        - ydata-profiling>=4.0.0 (automated EDA reports)
        - pyarrow>=15.0.0 (Parquet export)
        - scipy>=1.11.0 (entropy calculations)
        - sentence-transformers>=2.0.0 (ChromaDB embeddings)

        API Requirements:
        - Anthropic API key for Claude Sonnet 4.5 (primary LLM)
        - OpenAI API key for GPT-4o (fallback LLM)
        - Both configured via environment variables (ANTHROPIC_API_KEY, OPENAI_API_KEY)

        System Requirements:
        - Python 3.9+ (required by DuckDB and ChromaDB)
        - 4GB+ RAM for large Excel file processing
        - Internet connection for LLM API calls
      </external>
    </dependencies>

    <open_questions>
      <question priority="high">
        How should EIMR handle Excel formulas in intake forms? Options: (1) Evaluate formulas and store computed values only, (2) Preserve formulas as validation rules in target system, (3) Flag formula cells for manual review. Recommendation impacts Phase 1 (ExcelProfiler) and Phase 4 (ArtifactGenerator).
      </question>
      <question priority="medium">
        What's the optimal LLM batching strategy for large workbooks (100+ columns)? Options: (1) Batch entire workbook in single LLM call, (2) Batch by sheet, (3) Batch in groups of 10-20 columns. Trade-off between API cost/latency vs. context window limits and accuracy.
      </question>
      <question priority="medium">
        Should VectorIndexer database be committed to repository or regenerated per deployment? If committed, how to handle schema versioning and backward compatibility? If regenerated, how to seed with initial examples?
      </question>
      <question priority="low">
        Should EIMR support legacy .xls files (Excel 97-2003)? Would require xlrd library (deprecated) or LibreOffice conversion pipeline. Adds complexity but may be needed for legacy enterprise intake forms.
      </question>
      <question priority="low">
        How to handle Excel data validation rules (dropdowns, input masks)? Should these be preserved as constraints in generated DDL or SharePoint column definitions? Requires additional openpyxl inspection in Phase 1.
      </question>
    </open_questions>

    <assumptions>
      <assumption>
        Input files are in .xlsx format (Office 2007+). Legacy .xls support is out of scope unless explicitly requested.
      </assumption>
      <assumption>
        Users have access to Claude Sonnet 4.5 or OpenAI GPT-4o API. Local LLM fallback (via Ollama) is not implemented in MVP but architecture supports it via LiteLLM.
      </assumption>
      <assumption>
        Intake forms are primarily tabular data with some structural formatting (merged cells, sections). Complex Excel features like pivot tables, charts, macros, or external data connections are flagged for manual review but not automatically analyzed.
      </assumption>
      <assumption>
        Target modernization systems are SharePoint Lists (for M365 environments), SQL databases (PostgreSQL, MySQL, SQL Server via DuckDB-compatible DDL), or SQL+ChromaDB (for RAG use cases). NoSQL targets (MongoDB, DynamoDB) are out of scope.
      </assumption>
      <assumption>
        Multi-sheet workbooks represent relational data (e.g., customers + orders + line items). Non-relational multi-sheet structures (e.g., separate templates, instructions pages, metadata sheets) may require manual configuration or pre-filtering.
      </assumption>
      <assumption>
        EIMR operates on local filesystems. Cloud storage integration (S3, Azure Blob, GCS) is possible via pandas/DuckDB storage_options but not included in MVP.
      </assumption>
      <assumption>
        Sample files represent realistic intake form patterns. Additional edge cases (e.g., Excel forms with VBA macros, password-protected workbooks, corrupted files) may emerge during implementation and require additional error handling.
      </assumption>
      <assumption>
        Quality score weighting (40% completeness, 20% uniqueness, 30% validity, 10% entropy) is a reasonable baseline. Production deployments may require domain-specific tuning based on user feedback.
      </assumption>
    </assumptions>
  </metadata>
</plan>
