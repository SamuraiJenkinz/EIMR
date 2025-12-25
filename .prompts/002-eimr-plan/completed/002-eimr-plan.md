<objective>
Create an implementation roadmap for the Excel Intake Modernization Recommender (EIMR) MVP.

Purpose: Define phased implementation approach for all 5 architecture layers with clear deliverables and dependencies.

Input: Research findings from eimr-research.md
Output: eimr-plan.md with actionable phases sized for single-prompt execution
</objective>

<context>
Product specification: @excelintake.md
Research findings: @.prompts/001-eimr-research/eimr-research.md

Sample files for validation:
- @"Issue Tracker.xlsx"
- @"APAC_Messaging_DC_Exit_Project (3).xlsx"
- @"Project Plan, RAID and Comms Plan.xlsx"

**MVP Architecture Layers (from spec):**
1. Excel ingestion & profiling
2. Schema inference & entropy scoring
3. LLM reasoning layer (classification + recommendation)
4. Artifact generation engine
5. Optional Streamlit UI for review and download
</context>

<planning_requirements>
**Phasing Constraints:**
- Each phase must be independently testable
- Phases should build incrementally (no big-bang integration)
- Include validation/testing at each phase boundary
- Consider the sample Excel files as test cases

**Technical Constraints:**
- Use technology choices from research findings
- LLM layer must be provider-agnostic (swappable)
- Pipeline-first approach (UI is optional layer)
- Structure at ingestion, not cleanup

**Deliverables per Phase:**
- Working code that can be tested
- Clear inputs and outputs
- Test cases using sample files
</planning_requirements>

<output_structure>
Save to: `.prompts/002-eimr-plan/eimr-plan.md`

Structure the plan using this XML format:

```xml
<plan>
  <summary>
    {One paragraph overview: recommended approach, key architectural decisions,
    total phases, and critical path}
  </summary>

  <architecture>
    <component name="{component}">
      <responsibility>{What it does}</responsibility>
      <inputs>{What it receives}</inputs>
      <outputs>{What it produces}</outputs>
      <dependencies>{Other components it relies on}</dependencies>
    </component>
  </architecture>

  <phases>
    <phase number="1" name="{phase-name}">
      <objective>{What this phase accomplishes}</objective>
      <tasks>
        <task priority="high">{Specific actionable task}</task>
        <task priority="medium">{Another task}</task>
      </tasks>
      <deliverables>
        <deliverable type="code">{File/module produced}</deliverable>
        <deliverable type="test">{Test coverage}</deliverable>
      </deliverables>
      <validation>
        <criterion>{How to verify phase is complete}</criterion>
      </validation>
      <dependencies>{What must exist before this phase}</dependencies>
      <test_cases>
        <test_case file="Issue Tracker.xlsx">{Expected behavior}</test_case>
      </test_cases>
    </phase>
    <!-- Additional phases -->
  </phases>

  <file_structure>
    {Proposed directory/file organization}
  </file_structure>

  <metadata>
    <confidence level="{high|medium|low}">
      {Why this confidence level}
    </confidence>
    <dependencies>
      {External dependencies: packages, APIs, services}
    </dependencies>
    <open_questions>
      {Uncertainties that may affect execution}
    </open_questions>
    <assumptions>
      {What was assumed in creating this plan}
    </assumptions>
  </metadata>
</plan>
```
</output_structure>

<phase_sizing_guidance>
Each phase should be sized for execution by a single implementation prompt:
- 1-3 Python modules
- Clear interface boundaries
- Testable in isolation
- Builds on previous phase outputs

**Recommended Phase Structure:**
- Phase 1: Project setup + Excel ingestion core
- Phase 2: Schema inference + entropy scoring
- Phase 3: LLM abstraction layer + classification
- Phase 4: Recommendation engine + artifact generation
- Phase 5: Integration + Streamlit UI (optional)
</phase_sizing_guidance>

<summary_requirements>
Create `.prompts/002-eimr-plan/SUMMARY.md` with:

**One-liner**: Summary of implementation approach (e.g., "5-phase pipeline-first build with modular LLM layer")

**Key Findings**:
- Phase breakdown with objectives
- Critical path and dependencies
- Key architectural decisions

**Decisions Needed**: Any choices requiring user input before implementation

**Blockers**: Prerequisites or external dependencies

**Next Step**: Execute Phase 1 implementation
</summary_requirements>

<success_criteria>
- All 5 architecture layers addressed
- Phases are sequential and logical
- Each phase independently testable with sample files
- Tasks are specific and actionable
- File structure is clean and modular
- Ready for implementation prompts to consume
</success_criteria>
