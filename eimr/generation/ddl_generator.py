"""
SQL DDL generation for DuckDB.

Generates CREATE TABLE statements from inferred schemas.
"""

import re
import logging
from typing import List, Dict, Any, Optional

from ..models.types import InferredSchema, FieldClassification, DDLArtifact

logger = logging.getLogger(__name__)


class DDLGenerator:
    """Generate SQL DDL from inferred schemas."""

    # Type mapping from JSON Schema to SQL
    TYPE_MAPPING = {
        'string': 'VARCHAR',
        'integer': 'INTEGER',
        'number': 'DOUBLE',
        'boolean': 'BOOLEAN',
        'datetime': 'TIMESTAMP',
        'date': 'DATE',
    }

    def __init__(self):
        """Initialize DDL generator."""
        pass

    def generate_ddl(
        self,
        schema: InferredSchema,
        table_name: Optional[str] = None
    ) -> DDLArtifact:
        """
        Generate DDL for a schema.

        Args:
            schema: Inferred schema
            table_name: Optional table name (defaults to sanitized sheet name)

        Returns:
            DDLArtifact with CREATE TABLE statement
        """
        logger.info(f"Generating DDL for schema: {schema.sheet_name}")

        # Sanitize table name
        if not table_name:
            table_name = self._sanitize_name(schema.sheet_name)

        # Extract properties from JSON Schema
        properties = schema.schema.get('properties', {})
        required = schema.schema.get('required', [])

        # Build column definitions
        columns = []
        for field_name, field_spec in properties.items():
            col_def = self._create_column_definition(
                field_name,
                field_spec,
                required,
                schema.field_classifications.get(field_name)
            )
            columns.append(col_def)

        # Build DDL
        ddl = self._build_create_table(table_name, columns)

        return DDLArtifact(
            table_name=table_name,
            ddl=ddl,
            dialect='duckdb'
        )

    def _sanitize_name(self, name: str) -> str:
        """Sanitize name for SQL identifier."""
        # Remove special characters, replace spaces with underscores
        sanitized = re.sub(r'[^\w\s]', '', name)
        sanitized = re.sub(r'\s+', '_', sanitized)
        sanitized = sanitized.lower().strip('_')

        # Ensure doesn't start with number
        if sanitized and sanitized[0].isdigit():
            sanitized = 'tbl_' + sanitized

        return sanitized or 'unnamed_table'

    def _create_column_definition(
        self,
        field_name: str,
        field_spec: Dict[str, Any],
        required: List[str],
        classification: Optional[FieldClassification]
    ) -> str:
        """Create SQL column definition."""
        # Sanitize column name
        col_name = self._sanitize_name(field_name)

        # Determine SQL type
        sql_type = self._get_sql_type(field_spec, classification)

        # Build definition
        parts = [col_name, sql_type]

        # Add NOT NULL if required
        if field_name in required:
            parts.append('NOT NULL')

        # Add comment if classification has normalization suggestion
        if classification and classification.normalization_suggestion:
            # DuckDB doesn't support inline comments, skip for now
            pass

        return ' '.join(parts)

    def _get_sql_type(
        self,
        field_spec: Dict[str, Any],
        classification: Optional[FieldClassification]
    ) -> str:
        """Determine SQL type from field spec and classification."""
        # Use classification if available
        if classification:
            semantic_type = classification.semantic_type

            if semantic_type == 'email':
                return 'VARCHAR(255)'
            elif semantic_type == 'phone':
                return 'VARCHAR(20)'
            elif semantic_type == 'name':
                return 'VARCHAR(255)'
            elif semantic_type == 'address':
                return 'VARCHAR(500)'
            elif semantic_type in ['date', 'datetime']:
                return 'TIMESTAMP'
            elif semantic_type == 'currency':
                return 'DECIMAL(10, 2)'
            elif semantic_type == 'quantity':
                return 'INTEGER'
            elif semantic_type == 'identifier':
                return 'VARCHAR(100)'
            elif semantic_type == 'status':
                # Could use ENUM if DuckDB supports it
                return 'VARCHAR(50)'
            elif semantic_type == 'text':
                return 'TEXT'
            elif semantic_type == 'boolean':
                return 'BOOLEAN'
            elif semantic_type == 'url':
                return 'VARCHAR(500)'

        # Fall back to JSON Schema type
        json_type = field_spec.get('type')

        if isinstance(json_type, list):
            # Multiple types, pick first non-null
            json_type = next((t for t in json_type if t != 'null'), 'string')

        return self.TYPE_MAPPING.get(json_type, 'VARCHAR')

    def _build_create_table(self, table_name: str, columns: List[str]) -> str:
        """Build CREATE TABLE statement."""
        col_defs = ',\n  '.join(columns)

        ddl = f"""CREATE TABLE {table_name} (
  {col_defs}
);"""

        return ddl

    def generate_all_ddl(self, schemas: List[InferredSchema]) -> List[DDLArtifact]:
        """Generate DDL for all schemas."""
        artifacts = []

        for schema in schemas:
            artifact = self.generate_ddl(schema)
            artifacts.append(artifact)

        return artifacts
