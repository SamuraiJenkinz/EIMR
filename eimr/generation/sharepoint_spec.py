"""
SharePoint List column specification generator.

Generates SharePoint column definitions from inferred schemas.
"""

import logging
from typing import List, Dict, Any, Optional

from ..models.types import InferredSchema, FieldClassification, SharePointListSpec

logger = logging.getLogger(__name__)


class SharePointSpecGenerator:
    """Generate SharePoint List specifications."""

    def __init__(self):
        """Initialize generator."""
        pass

    def generate_spec(
        self,
        schema: InferredSchema,
        list_name: Optional[str] = None
    ) -> SharePointListSpec:
        """
        Generate SharePoint List specification.

        Args:
            schema: Inferred schema
            list_name: Optional list name

        Returns:
            SharePointListSpec with column definitions
        """
        logger.info(f"Generating SharePoint spec for: {schema.sheet_name}")

        if not list_name:
            list_name = schema.sheet_name

        # Generate columns
        columns = []

        properties = schema.schema.get('properties', {})
        required = schema.schema.get('required', [])

        for field_name, field_spec in properties.items():
            classification = schema.field_classifications.get(field_name)

            col_def = self._create_column_spec(
                field_name,
                field_spec,
                classification,
                required
            )

            columns.append(col_def)

        return SharePointListSpec(
            list_name=list_name,
            columns=columns
        )

    def _create_column_spec(
        self,
        field_name: str,
        field_spec: Dict[str, Any],
        classification: Optional[FieldClassification],
        required: List[str]
    ) -> Dict[str, Any]:
        """Create SharePoint column specification."""
        # Determine column type
        sp_type = self._get_sharepoint_type(field_spec, classification)

        col_spec = {
            'name': field_name,
            'type': sp_type['type'],
            'required': field_name in required
        }

        # Add type-specific properties
        if 'choices' in sp_type:
            col_spec['choices'] = sp_type['choices']

        if 'format' in sp_type:
            col_spec['format'] = sp_type['format']

        if 'description' in field_spec:
            col_spec['description'] = field_spec['description']

        # Add normalization hint as description if available
        if classification and classification.normalization_suggestion:
            hint = classification.normalization_suggestion
            existing_desc = col_spec.get('description', '')
            col_spec['description'] = f"{existing_desc}\nNormalization: {hint}".strip()

        return col_spec

    def _get_sharepoint_type(
        self,
        field_spec: Dict[str, Any],
        classification: Optional[FieldClassification]
    ) -> Dict[str, Any]:
        """Determine SharePoint column type."""
        # Use classification if available
        if classification:
            semantic_type = classification.semantic_type

            if semantic_type == 'email':
                return {'type': 'Text', 'format': 'Email'}

            elif semantic_type == 'phone':
                return {'type': 'Text', 'format': 'Phone'}

            elif semantic_type == 'name':
                # Could use Person if it's a user
                return {'type': 'Text'}

            elif semantic_type in ['date', 'datetime']:
                return {'type': 'DateTime', 'format': 'DateTime'}

            elif semantic_type == 'currency':
                return {'type': 'Currency'}

            elif semantic_type == 'quantity':
                return {'type': 'Number'}

            elif semantic_type == 'boolean':
                return {'type': 'Boolean'}

            elif semantic_type == 'url':
                return {'type': 'URL'}

            elif semantic_type == 'status':
                # Use Choice field with enum values if available
                if classification.is_enum and classification.enum_values:
                    return {
                        'type': 'Choice',
                        'choices': classification.enum_values
                    }
                return {'type': 'Choice'}

            elif semantic_type == 'text':
                return {'type': 'Note'}  # Multi-line text

        # Fall back to JSON Schema type
        json_type = field_spec.get('type')

        if isinstance(json_type, list):
            json_type = next((t for t in json_type if t != 'null'), 'string')

        type_map = {
            'string': {'type': 'Text'},
            'integer': {'type': 'Number'},
            'number': {'type': 'Number'},
            'boolean': {'type': 'Boolean'},
        }

        return type_map.get(json_type, {'type': 'Text'})
