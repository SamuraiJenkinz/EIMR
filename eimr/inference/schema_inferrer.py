"""
JSON Schema inference from Excel data.

Uses GenSON for schema generation from pandas DataFrames.
"""

import pandas as pd
from genson import SchemaBuilder
from typing import Dict, Any, List
import logging
from datetime import datetime, date, time

from ..models.types import InferredSchema, QualityScore

logger = logging.getLogger(__name__)


class SchemaInferrer:
    """Infer JSON Schema from DataFrame data."""

    def __init__(self):
        """Initialize schema inferrer."""
        pass

    def infer_schema(
        self,
        sheet_name: str,
        df: pd.DataFrame,
        quality_scores: Dict[str, QualityScore]
    ) -> InferredSchema:
        """
        Infer JSON Schema for a sheet.

        Args:
            sheet_name: Name of the sheet
            df: DataFrame with sheet data
            quality_scores: Pre-calculated quality scores

        Returns:
            InferredSchema with JSON Schema and quality metrics
        """
        logger.info(f"Inferring schema for sheet: {sheet_name}")

        # Build JSON Schema using GenSON
        builder = SchemaBuilder()

        # Add sample of records to builder
        # Convert to JSON-serializable format first
        records = df.head(100).to_dict(orient='records')

        for record in records:
            # Clean NaN values and convert to JSON-serializable types
            cleaned_record = {}
            for k, v in record.items():
                if pd.notna(v):
                    # Convert pandas/numpy types to Python native types
                    if isinstance(v, (pd.Timestamp, pd.Timedelta)):
                        cleaned_record[k] = str(v)  # Convert pandas datetime to string
                    elif isinstance(v, (datetime, date, time)):
                        cleaned_record[k] = str(v)  # Convert Python datetime to string
                    elif hasattr(v, 'item'):  # numpy types
                        cleaned_record[k] = v.item()
                    else:
                        cleaned_record[k] = v

            builder.add_object(cleaned_record)

        schema = builder.to_schema()

        # Enhance schema with metadata
        schema = self._enhance_schema(schema, df, quality_scores)

        # Generate warnings
        warnings = self._generate_warnings(df, quality_scores)

        return InferredSchema(
            sheet_name=sheet_name,
            schema=schema,
            quality_scores=quality_scores,
            warnings=warnings
        )

    def _enhance_schema(
        self,
        schema: Dict[str, Any],
        df: pd.DataFrame,
        quality_scores: Dict[str, QualityScore]
    ) -> Dict[str, Any]:
        """Enhance schema with additional metadata."""
        # Add title
        schema["title"] = f"Schema for {df.shape[0]} records"

        # Add description
        schema["description"] = f"Inferred from {df.shape[1]} columns"

        # Mark required fields (high completeness)
        required = []
        for col, scores in quality_scores.items():
            if scores.completeness > 0.9:
                required.append(col)

        if required:
            schema["required"] = required

        return schema

    def _generate_warnings(
        self,
        df: pd.DataFrame,
        quality_scores: Dict[str, QualityScore]
    ) -> List[str]:
        """Generate quality warnings."""
        warnings = []

        for col, scores in quality_scores.items():
            # Low completeness
            if scores.completeness < 0.5:
                warnings.append(
                    f"Column '{col}' has low completeness ({scores.completeness:.1%})"
                )

            # Low entropy (might be constant or near-constant)
            if scores.entropy < 0.1 and scores.uniqueness < 0.1:
                warnings.append(
                    f"Column '{col}' has very low diversity (entropy: {scores.entropy:.2f})"
                )

            # Low overall quality
            if scores.overall < 0.5:
                warnings.append(
                    f"Column '{col}' has poor overall quality (score: {scores.overall:.2f})"
                )

        return warnings

    def merge_schemas(self, schemas: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Merge multiple schemas to find common patterns.

        Useful for analyzing multiple similar intake forms.
        """
        builder = SchemaBuilder()

        for schema in schemas:
            builder.add_schema(schema)

        return builder.to_schema()
