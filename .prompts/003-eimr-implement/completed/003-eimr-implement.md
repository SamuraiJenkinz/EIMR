<objective>
Implement the Excel Intake Modernization Recommender (EIMR) MVP following the implementation plan.

Purpose: Build a working pipeline that analyzes Excel files and recommends modern structured replacements with generated artifacts.

Output: Complete Python application with all 5 architecture layers functional.
</objective>

<context>
Product specification: @excelintake.md
Research findings: @.prompts/001-eimr-research/eimr-research.md
Implementation plan: @.prompts/002-eimr-plan/eimr-plan.md

Sample files for testing:
- @"Issue Tracker.xlsx" - Test case: Issue/Incident Log detection
- @"APAC_Messaging_DC_Exit_Project (3).xlsx" - Test case: Project Tracker detection
- @"Project Plan, RAID and Comms Plan.xlsx" - Test case: Multi-tab relational structure

**Key Design Principles (from spec):**
- Pipeline-first, UI-second
- Structure at ingestion, not cleanup
- SQL as truth, vectors as augmentation
- Human-in-the-loop for final approval
</context>

<requirements>
**Functional Requirements:**

1. **Excel Ingestion & Profiling**
   - Parse .xlsx files with merged cell handling
   - Profile each sheet: row count, column types, sparsity
   - Detect multi-valued cells and inconsistent schemas
   - Handle multi-tab workbooks

2. **Schema Inference & Entropy Scoring**
   - Infer column semantics (Status, Owner, Due Date, Evidence, etc.)
   - Calculate entropy/quality scores per column
   - Detect lifecycle states and enumerated values
   - Generate JSON Schema for each sheet

3. **LLM Reasoning Layer**
   - Classify functional intent (Intake Register, Task Tracker, Inventory, Audit Log, Incident Log)
   - Abstract LLM provider (support Claude and OpenAI via config)
   - Use structured output for reliable parsing
   - Provide classification confidence scores

4. **Recommendation Engine**
   - Apply recommendation rubric from spec
   - Generate target system recommendation with rationale
   - Consider: single-table vs multi-tab, workflow needs, data volume, narrative content

5. **Artifact Generation**
   - JSON Schema (canonical data model)
   - SQL DDL (DuckDB-compatible)
   - SharePoint List column specification (when applicable)
   - Clean CSV/Parquet export
   - Vector embedding plan
   - Data quality report

**Non-Functional Requirements:**
- Modular architecture (each layer independently testable)
- Clear error handling and logging
- Configuration via environment variables or config file
- CLI interface for pipeline execution
</requirements>

<implementation>
**Follow patterns from research findings** for:
- Excel parsing (use recommended library)
- LLM abstraction (use recommended pattern)
- Schema generation (use recommended approach)

**Architecture Pattern:**
```
excel_file.xlsx
    │
    ▼
┌─────────────────┐
│  Excel Ingester │ → Profile data, handle merged cells
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Schema Inferrer │ → JSON Schema, entropy scores, column semantics
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  LLM Classifier │ → Functional intent, recommendation
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│Artifact Generator│ → DDL, SharePoint spec, exports, quality report
└─────────────────┘
```

**What to Avoid and WHY:**
- Don't hardcode LLM provider (breaks swappability requirement)
- Don't skip merged cell handling (real Excel files have them)
- Don't generate UI before pipeline works (pipeline-first principle)
- Don't assume clean data (entropy scoring exists for a reason)
- Don't skip the quality report (key deliverable for governance)
</implementation>

<output>
Create the following file structure:

```
eimr/
├── __init__.py
├── main.py                    # CLI entry point
├── config.py                  # Configuration management
├── ingestion/
│   ├── __init__.py
│   ├── excel_parser.py        # Excel file parsing
│   └── profiler.py            # Data profiling
├── inference/
│   ├── __init__.py
│   ├── schema_inferrer.py     # JSON Schema generation
│   ├── column_classifier.py   # Column semantics detection
│   └── entropy.py             # Entropy/quality scoring
├── reasoning/
│   ├── __init__.py
│   ├── llm_client.py          # Abstract LLM interface
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── claude.py          # Claude implementation
│   │   └── openai.py          # OpenAI implementation
│   ├── classifier.py          # Functional intent classification
│   └── recommender.py         # Target system recommendation
├── generation/
│   ├── __init__.py
│   ├── ddl_generator.py       # SQL DDL generation
│   ├── sharepoint_spec.py     # SharePoint List spec
│   ├── export.py              # CSV/Parquet export
│   └── quality_report.py      # Data quality report
├── models/
│   ├── __init__.py
│   └── types.py               # Pydantic models for all data structures
└── tests/
    ├── __init__.py
    ├── test_ingestion.py
    ├── test_inference.py
    ├── test_reasoning.py
    └── test_generation.py

requirements.txt               # Python dependencies
.env.example                   # Environment variable template
README.md                      # Usage documentation
```

Also create in project root:
- `requirements.txt` with all dependencies
- `.env.example` with required environment variables
- `README.md` with usage instructions
</output>

<verification>
Before declaring complete, verify:

1. **Ingestion Layer:**
   - [ ] Successfully parses all 3 sample Excel files
   - [ ] Handles merged cells without errors
   - [ ] Profiles each sheet with accurate statistics

2. **Inference Layer:**
   - [ ] Generates valid JSON Schema for each sheet
   - [ ] Classifies column semantics (finds Status, Owner columns)
   - [ ] Calculates meaningful entropy scores

3. **Reasoning Layer:**
   - [ ] LLM abstraction works with at least one provider
   - [ ] Classifies sample files into correct categories
   - [ ] Returns structured recommendations

4. **Generation Layer:**
   - [ ] Produces valid DuckDB DDL
   - [ ] Generates SharePoint List spec when appropriate
   - [ ] Exports clean CSV/Parquet

5. **Integration:**
   - [ ] CLI runs end-to-end: `python -m eimr analyze "Issue Tracker.xlsx"`
   - [ ] Produces complete output package for each input file
</verification>

<summary_requirements>
Create `.prompts/003-eimr-implement/SUMMARY.md` with:

**One-liner**: Summary of what was built (e.g., "EIMR MVP with 5-layer pipeline, dual LLM support, full artifact generation")

**Files Created**: List all files with brief descriptions

**Key Findings**:
- What works well
- Any implementation decisions made
- Test results on sample files

**Decisions Needed**: Any runtime configuration choices

**Blockers**: Missing API keys or dependencies

**Next Step**: Configure LLM provider and run on sample files
</summary_requirements>

<success_criteria>
- All 5 architecture layers implemented and functional
- Sample Excel files process without errors
- LLM layer supports at least Claude and OpenAI
- All artifact types generated correctly
- CLI provides usable interface
- Code is modular and testable
- README documents usage
</success_criteria>
