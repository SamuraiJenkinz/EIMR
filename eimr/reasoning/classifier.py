"""
Functional intent classification using LLM.

Classifies Excel intake forms into categories.
"""

import logging
from typing import List, Dict

from .llm_client import LLMClient
from ..models.types import FunctionalIntent, FieldClassification

logger = logging.getLogger(__name__)


class IntentClassifier:
    """Classify functional intent of Excel intake forms."""

    def __init__(self, llm_client: LLMClient):
        """Initialize with LLM client."""
        self.llm = llm_client

    def classify_intent(
        self,
        sheet_name: str,
        column_names: List[str],
        semantic_types: Dict[str, str],
        sample_data: List[Dict]
    ) -> FunctionalIntent:
        """
        Classify the functional intent of an intake form.

        Args:
            sheet_name: Name of the sheet
            column_names: List of column names
            semantic_types: Dict mapping column to semantic type
            sample_data: Sample records

        Returns:
            FunctionalIntent classification
        """
        logger.info(f"Classifying functional intent for: {sheet_name}")

        system_prompt = """You are an expert at analyzing Excel intake forms and classifying their functional purpose.

Classify the form into one of these categories:
- intake_register: Form for capturing incoming requests, applications, or submissions
- task_tracker: Form for tracking work items, tasks, or activities
- inventory_register: Form for tracking assets, items, or resources
- audit_log: Form for recording compliance, audits, or quality checks
- incident_log: Form for recording issues, problems, or incidents

Analyze the column names, data types, and sample data to determine the primary function."""

        user_prompt = f"""Analyze this Excel sheet and classify its functional intent:

Sheet name: {sheet_name}

Columns and semantic types:
{self._format_columns(column_names, semantic_types)}

Sample data (first 3 records):
{self._format_sample_data(sample_data[:3])}

Provide your classification with:
1. The pattern category
2. Confidence score (0.0 to 1.0)
3. Key signals that led to this classification
4. Brief reasoning

Return as JSON with fields: pattern, confidence, signals (array), reasoning"""

        try:
            response = self.llm.chat(system_prompt, user_prompt)

            # Parse response
            intent = self._parse_intent_response(response)
            return intent

        except Exception as e:
            logger.error(f"Intent classification failed: {e}")
            # Return unknown with low confidence
            return FunctionalIntent(
                pattern="unknown",
                confidence=0.0,
                signals=[],
                reasoning=f"Classification failed: {str(e)}"
            )

    def classify_field(
        self,
        field_name: str,
        data_type: str,
        sample_values: List,
        semantic_type: str
    ) -> FieldClassification:
        """
        Classify a single field with LLM.

        Args:
            field_name: Column name
            data_type: Data type
            sample_values: Sample values
            semantic_type: Pre-classified semantic type

        Returns:
            FieldClassification
        """
        system_prompt = """You are an expert at analyzing data fields and classifying their semantic meaning.

Classify the field into one of these semantic types:
- email, phone, name, address, date, datetime
- currency, quantity, identifier, status, text
- boolean, url, other

Also determine:
- Is it PII (personally identifiable information)?
- Should it be required?
- Is it an enum/categorical field?
- What normalization would improve quality?"""

        user_prompt = f"""Analyze this field:

Field name: {field_name}
Data type: {data_type}
Suggested semantic type: {semantic_type}
Sample values: {sample_values[:5]}

Return as JSON with fields:
- field_name
- semantic_type
- is_pii (boolean)
- is_required (boolean)
- is_enum (boolean)
- enum_values (array or null)
- normalization_suggestion (string or null)
- confidence (0.0 to 1.0)"""

        try:
            response = self.llm.chat(system_prompt, user_prompt)
            classification = self._parse_field_response(response, field_name)
            return classification

        except Exception as e:
            logger.error(f"Field classification failed for {field_name}: {e}")
            # Return basic classification
            return FieldClassification(
                field_name=field_name,
                semantic_type="other",
                is_pii=False,
                is_required=False,
                confidence=0.0
            )

    def _format_columns(self, columns: List[str], types: Dict[str, str]) -> str:
        """Format columns for prompt."""
        lines = []
        for col in columns:
            semantic = types.get(col, 'unknown')
            lines.append(f"- {col}: {semantic}")
        return '\n'.join(lines)

    def _format_sample_data(self, sample: List[Dict]) -> str:
        """Format sample data for prompt."""
        if not sample:
            return "No sample data"

        lines = []
        for i, record in enumerate(sample, 1):
            lines.append(f"Record {i}:")
            for key, value in record.items():
                lines.append(f"  {key}: {value}")
        return '\n'.join(lines)

    def _parse_intent_response(self, response: str) -> FunctionalIntent:
        """Parse LLM response into FunctionalIntent."""
        import json

        try:
            # Try to parse as JSON
            if isinstance(response, str):
                # Extract JSON if in code block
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

            return FunctionalIntent(
                pattern=data.get('pattern', 'unknown'),
                confidence=float(data.get('confidence', 0.5)),
                signals=data.get('signals', []),
                reasoning=data.get('reasoning', '')
            )

        except Exception as e:
            logger.error(f"Failed to parse intent response: {e}")
            return FunctionalIntent(
                pattern="unknown",
                confidence=0.0,
                signals=[],
                reasoning="Failed to parse LLM response"
            )

    def _parse_field_response(self, response: str, field_name: str) -> FieldClassification:
        """Parse LLM response into FieldClassification."""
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

            return FieldClassification(
                field_name=data.get('field_name', field_name),
                semantic_type=data.get('semantic_type', 'other'),
                is_pii=data.get('is_pii', False),
                is_required=data.get('is_required', False),
                is_enum=data.get('is_enum', False),
                enum_values=data.get('enum_values'),
                normalization_suggestion=data.get('normalization_suggestion'),
                confidence=float(data.get('confidence', 0.5))
            )

        except Exception as e:
            logger.error(f"Failed to parse field response: {e}")
            return FieldClassification(
                field_name=field_name,
                semantic_type="other",
                is_pii=False,
                is_required=False,
                confidence=0.0
            )
