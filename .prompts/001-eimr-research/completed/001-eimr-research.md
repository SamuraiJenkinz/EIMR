<session_initialization>
Before beginning research, verify today's date:
!`date +%Y-%m-%d`

Use this date when searching for "current" or "latest" information.
</session_initialization>

<research_objective>
Research technology stack and architectural patterns for building the Excel Intake Modernization Recommender (EIMR).

Purpose: Inform technology selection and architectural decisions for an AI-assisted tool that analyzes Excel files used for intake/tracking and recommends modern structured replacements (SharePoint Lists, SQL/DuckDB, ChromaDB).

Scope: Python ecosystem libraries, Excel profiling techniques, schema inference approaches, LLM abstraction patterns, and vector database integration.

Output: eimr-research.md with structured findings for planning phase.
</research_objective>

<context>
Product specification: @excelintake.md

Sample Excel files to inform profiling requirements:
- @"Issue Tracker.xlsx" - Likely an incident/issue log pattern
- @"APAC_Messaging_DC_Exit_Project (3).xlsx" - Likely a project tracker pattern
- @"Project Plan, RAID and Comms Plan.xlsx" - Multi-tab relational structure

The tool must handle:
- Merged cells and inconsistent headers
- Free-text vs enumerated fields detection
- Multi-valued cells
- Sparsity and row density analysis
- Lifecycle state detection (Status columns)
</context>

<research_scope>
<include>
**Excel Profiling & Ingestion:**
- Python libraries for Excel parsing (openpyxl, xlrd, pandas)
- Handling merged cells, multi-sheet workbooks
- Data type inference and validation
- Entropy/quality scoring approaches

**Schema Inference:**
- Automatic schema detection from tabular data
- JSON Schema generation libraries
- Column semantics classification (NLP approaches)
- Relationship detection across sheets

**Target Systems:**
- DuckDB for analytics and SQL generation
- ChromaDB for vector embeddings
- SharePoint List API/specification format

**LLM Integration:**
- Abstraction patterns for swappable LLM providers (Claude, OpenAI, local models)
- Prompt engineering for classification tasks
- Structured output parsing (JSON mode, function calling)

**Optional UI:**
- Streamlit for review/download interface
- File upload handling
- Report generation
</include>

<exclude>
- Detailed implementation code (for implementation phase)
- Specific UI design decisions
- Deployment and DevOps considerations
- Cost analysis of LLM providers
</exclude>

<sources>
Official documentation (use WebFetch):
- https://pandas.pydata.org/docs/
- https://openpyxl.readthedocs.io/
- https://duckdb.org/docs/
- https://docs.trychroma.com/
- https://docs.anthropic.com/en/docs
- https://platform.openai.com/docs

Search queries (use WebSearch):
- "Excel schema inference Python 2025"
- "pandas merged cells handling"
- "DuckDB Python integration best practices"
- "ChromaDB document embedding patterns"
- "LLM abstraction layer Python pattern"
- "column semantics classification NLP"
</sources>
</research_scope>

<verification_checklist>
**Excel Profiling:**
- [ ] Verify openpyxl vs xlrd vs pandas capabilities for .xlsx
- [ ] Document merged cell handling approaches
- [ ] Confirm multi-sheet navigation patterns
- [ ] Check data type inference accuracy methods

**Schema Inference:**
- [ ] Evaluate JSON Schema generation libraries (jsonschema, genson, etc.)
- [ ] Research column classification approaches
- [ ] Document relationship detection methods

**Database Integration:**
- [ ] Verify DuckDB DDL generation from pandas DataFrames
- [ ] Confirm ChromaDB embedding workflow
- [ ] Check Parquet export capabilities

**LLM Abstraction:**
- [ ] Compare litellm vs custom abstraction patterns
- [ ] Verify structured output support across providers
- [ ] Document prompt template approaches for classification
</verification_checklist>

<output_structure>
Save to: `.prompts/001-eimr-research/eimr-research.md`

Write findings incrementally as you discover them.

Structure findings using this XML format:

```xml
<research>
  <summary>
    {2-3 paragraph executive summary of key findings and recommended stack}
  </summary>

  <findings>
    <finding category="excel-profiling">
      <title>{Finding title}</title>
      <detail>{Detailed explanation}</detail>
      <source>{URL or documentation reference}</source>
      <relevance>{Why this matters for EIMR}</relevance>
    </finding>
    <!-- Additional findings by category -->
  </findings>

  <recommendations>
    <recommendation priority="high">
      <component>{e.g., Excel Parser}</component>
      <choice>{Recommended library/approach}</choice>
      <rationale>{Why this choice}</rationale>
      <alternatives>{Other options considered}</alternatives>
    </recommendation>
  </recommendations>

  <code_examples>
    {Key code patterns for Excel profiling, schema inference, LLM abstraction}
  </code_examples>

  <metadata>
    <confidence level="{high|medium|low}">
      {Justification}
    </confidence>
    <dependencies>
      {Required packages and their versions}
    </dependencies>
    <open_questions>
      {What couldn't be determined - needs hands-on testing}
    </open_questions>
    <assumptions>
      {What was assumed about requirements}
    </assumptions>
    <quality_report>
      <sources_consulted>{URLs}</sources_consulted>
      <claims_verified>{Key findings with official sources}</claims_verified>
      <claims_assumed>{Inferences requiring validation}</claims_assumed>
    </quality_report>
  </metadata>
</research>
```
</output_structure>

<summary_requirements>
Create `.prompts/001-eimr-research/SUMMARY.md` with:

**One-liner**: Substantive summary of the recommended tech stack

**Key Findings**:
- Recommended Excel parsing approach
- Schema inference strategy
- LLM abstraction pattern
- Database integration approach

**Decisions Needed**: Any choices requiring user input

**Blockers**: External dependencies or unknowns

**Next Step**: Create eimr-plan.md
</summary_requirements>

<success_criteria>
- All verification checklist items addressed
- Clear technology recommendations with rationale
- Code examples for critical patterns (Excel parsing, LLM abstraction)
- Honest confidence levels per finding
- Ready for planning phase to consume
</success_criteria>
