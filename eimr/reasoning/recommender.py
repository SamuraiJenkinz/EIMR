"""
Target system recommendation engine.

Recommends SharePoint List, SQL/DuckDB, or SQL+ChromaDB.
"""

import logging
from typing import List, Dict

from .llm_client import LLMClient
from ..models.types import (
    SystemRecommendation,
    FunctionalIntent,
    InferredSchema,
    ProfiledWorkbook
)

logger = logging.getLogger(__name__)


class SystemRecommender:
    """Recommend target modernization system."""

    def __init__(self, llm_client: LLMClient):
        """Initialize with LLM client."""
        self.llm = llm_client

    def recommend_system(
        self,
        workbook: ProfiledWorkbook,
        schemas: List[InferredSchema],
        intent: FunctionalIntent
    ) -> SystemRecommendation:
        """
        Recommend target system based on workbook analysis.

        Args:
            workbook: Profiled workbook
            schemas: Inferred schemas for all sheets
            intent: Classified functional intent

        Returns:
            SystemRecommendation
        """
        logger.info("Generating system recommendation")

        # Apply rule-based heuristics first
        heuristic_rec = self._apply_heuristics(workbook, schemas, intent)

        # Use LLM for reasoning and validation
        llm_rec = self._llm_recommendation(workbook, schemas, intent, heuristic_rec)

        return llm_rec

    def _apply_heuristics(
        self,
        workbook: ProfiledWorkbook,
        schemas: List[InferredSchema],
        intent: FunctionalIntent
    ) -> Dict:
        """Apply rule-based recommendation heuristics."""
        # Count sheets
        sheet_count = workbook.sheet_count

        # Check for long text fields
        has_long_text = self._has_long_text_fields(schemas)

        # Check for relational structure
        is_relational = sheet_count > 1

        # Check for workflow indicators
        has_workflow = self._has_workflow_indicators(schemas)

        # Decision logic from spec
        if sheet_count == 1 and has_workflow and not has_long_text:
            # SharePoint List candidate
            return {
                'target': 'sharepoint_list',
                'confidence': 0.8,
                'reasons': [
                    'Single-table structure',
                    'Workflow indicators present',
                    'No complex text analysis needed'
                ]
            }

        elif is_relational or not has_workflow:
            # SQL/DuckDB candidate
            return {
                'target': 'sql_database',
                'confidence': 0.8,
                'reasons': [
                    'Multi-sheet relational structure' if is_relational else 'Reporting focus',
                    'Normalization beneficial',
                    'Long-term system of record'
                ]
            }

        elif has_long_text:
            # SQL + ChromaDB candidate
            return {
                'target': 'sql_with_vector_db',
                'confidence': 0.8,
                'reasons': [
                    'Large narrative fields detected',
                    'Semantic search would add value',
                    'RAG use case potential'
                ]
            }

        else:
            # Default to SQL
            return {
                'target': 'sql_database',
                'confidence': 0.6,
                'reasons': ['General purpose recommendation']
            }

    def _has_long_text_fields(self, schemas: List[InferredSchema]) -> bool:
        """Check if any schema has long text fields."""
        for schema in schemas:
            for field_name, classification in schema.field_classifications.items():
                if classification.semantic_type == 'text':
                    return True
        return False

    def _has_workflow_indicators(self, schemas: List[InferredSchema]) -> bool:
        """Check for workflow indicators (status, owner, etc.)."""
        for schema in schemas:
            for field_name, classification in schema.field_classifications.items():
                if classification.semantic_type in ['status', 'owner']:
                    return True
        return False

    def _llm_recommendation(
        self,
        workbook: ProfiledWorkbook,
        schemas: List[InferredSchema],
        intent: FunctionalIntent,
        heuristic: Dict
    ) -> SystemRecommendation:
        """Get LLM-based recommendation with reasoning."""
        system_prompt = """You are an expert at recommending modern data systems to replace Excel-based intake forms.

You must recommend one of:
1. sharepoint_list - For single-table workflows with M365 integration needs
2. sql_database - For multi-table relational data with reporting/analytics focus
3. sql_with_vector_db - For data with large narrative fields needing semantic search

Consider:
- Number of sheets (single vs multi-table)
- Presence of workflow states (Status, Owner columns)
- Data volume and complexity
- Narrative/text content that would benefit from semantic search
- M365 environment and governance needs"""

        user_prompt = f"""Analyze this Excel workbook and recommend a target system:

File: {workbook.file_path}
Sheets: {workbook.sheet_count}
Functional Intent: {intent.pattern} (confidence: {intent.confidence})

Sheet details:
{self._format_sheet_details(workbook, schemas)}

Heuristic recommendation: {heuristic['target']}
Heuristic reasons: {', '.join(heuristic['reasons'])}

Provide:
1. target_system (sharepoint_list, sql_database, or sql_with_vector_db)
2. confidence (0.0 to 1.0)
3. rationale (detailed explanation)
4. migration_complexity (low, medium, high)
5. considerations (array of important factors)

Return as JSON."""

        try:
            response = self.llm.chat(system_prompt, user_prompt)
            recommendation = self._parse_recommendation(response, intent)
            return recommendation

        except Exception as e:
            logger.error(f"LLM recommendation failed: {e}")
            # Fallback to heuristic
            return SystemRecommendation(
                target_system=heuristic['target'],
                confidence=heuristic['confidence'],
                rationale='; '.join(heuristic['reasons']),
                functional_intent=intent,
                migration_complexity='medium',
                considerations=heuristic['reasons']
            )

    def _format_sheet_details(
        self,
        workbook: ProfiledWorkbook,
        schemas: List[InferredSchema]
    ) -> str:
        """Format sheet details for prompt."""
        lines = []

        for schema in schemas:
            sheet_meta = workbook.sheets.get(schema.sheet_name)
            if not sheet_meta:
                continue

            lines.append(f"\n{schema.sheet_name}:")
            lines.append(f"  Rows: {sheet_meta.row_count}")
            lines.append(f"  Columns: {sheet_meta.column_count}")
            lines.append(f"  Sparsity: {sheet_meta.sparsity:.1%}")

            # Key fields
            if schema.field_classifications:
                key_fields = []
                for fname, fclass in list(schema.field_classifications.items())[:5]:
                    key_fields.append(f"{fname} ({fclass.semantic_type})")
                lines.append(f"  Key fields: {', '.join(key_fields)}")

        return '\n'.join(lines)

    def _parse_recommendation(
        self,
        response: str,
        intent: FunctionalIntent
    ) -> SystemRecommendation:
        """Parse LLM response into SystemRecommendation."""
        import json

        try:
            if isinstance(response, str):
                # Extract JSON
                if '```json' in response:
                    start = response.find('```json') + 7
                    end = response.find('```', start)
                    response = response[start:end].strip()
                elif '{' in response:
                    start = response.find('{')
                    end = response.rfind('}') + 1
                    response = response[start:end]

                data = json.loads(response)
            else:
                data = response

            return SystemRecommendation(
                target_system=data.get('target_system', 'sql_database'),
                confidence=float(data.get('confidence', 0.7)),
                rationale=data.get('rationale', 'No rationale provided'),
                functional_intent=intent,
                migration_complexity=data.get('migration_complexity', 'medium'),
                considerations=data.get('considerations', [])
            )

        except Exception as e:
            logger.error(f"Failed to parse recommendation: {e}")
            return SystemRecommendation(
                target_system='sql_database',
                confidence=0.5,
                rationale='Failed to parse LLM response',
                functional_intent=intent,
                migration_complexity='medium',
                considerations=[]
            )
