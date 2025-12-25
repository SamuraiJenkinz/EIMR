"""
Pydantic models for EIMR data structures.

This module defines the core data types used throughout the EIMR pipeline:
- ProfiledWorkbook: Results from Excel ingestion
- InferredSchema: Results from schema inference
- FieldClassification: LLM field analysis
- SystemRecommendation: Target system recommendation
- Artifacts: Generated migration artifacts
"""

from typing import Dict, List, Optional, Literal, Any
from pydantic import BaseModel, Field
from datetime import datetime


class SheetMetadata(BaseModel):
    """Metadata about an Excel sheet."""
    name: str
    row_count: int
    column_count: int
    merged_cells: List[str] = Field(default_factory=list, description="Cell ranges that are merged")
    has_formulas: bool = False
    sparsity: float = Field(ge=0.0, le=1.0, description="Proportion of empty cells")


class ColumnProfile(BaseModel):
    """Statistical profile of a column."""
    name: str
    data_type: str
    completeness: float = Field(ge=0.0, le=1.0, description="Proportion of non-null values")
    uniqueness: float = Field(ge=0.0, le=1.0, description="Proportion of unique values")
    entropy: float = Field(ge=0.0, le=1.0, description="Normalized entropy score")
    sample_values: List[Any] = Field(default_factory=list)
    null_count: int = 0
    unique_count: int = 0


class QualityScore(BaseModel):
    """Quality metrics for a column."""
    completeness: float = Field(ge=0.0, le=1.0)
    uniqueness: float = Field(ge=0.0, le=1.0)
    validity: float = Field(ge=0.0, le=1.0)
    entropy: float = Field(ge=0.0, le=1.0)
    overall: float = Field(ge=0.0, le=1.0, description="Weighted quality score")


class FieldClassification(BaseModel):
    """LLM-powered field semantic classification."""
    field_name: str
    semantic_type: Literal[
        "email", "phone", "name", "address", "date", "datetime",
        "currency", "quantity", "identifier", "status", "text",
        "boolean", "url", "other"
    ]
    is_pii: bool = False
    is_required: bool = False
    is_enum: bool = False
    enum_values: Optional[List[str]] = None
    normalization_suggestion: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0)


class ProfiledWorkbook(BaseModel):
    """Complete profile of an Excel workbook."""
    file_path: str
    file_size_bytes: int
    sheet_count: int
    sheets: Dict[str, SheetMetadata]
    column_profiles: Dict[str, List[ColumnProfile]]  # sheet_name -> profiles
    created_at: datetime = Field(default_factory=datetime.utcnow)


class JSONSchemaProperty(BaseModel):
    """JSON Schema property definition."""
    type: str | List[str]
    description: Optional[str] = None
    format: Optional[str] = None
    enum: Optional[List[str]] = None


class InferredSchema(BaseModel):
    """Inferred schema for a workbook sheet."""
    model_config = {"protected_namespaces": ()}  # Allow 'schema' field name

    sheet_name: str
    schema: Dict[str, Any]  # Full JSON Schema
    quality_scores: Dict[str, QualityScore]  # column -> scores
    field_classifications: Dict[str, FieldClassification] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)


class FunctionalIntent(BaseModel):
    """Detected functional pattern."""
    pattern: Literal[
        "intake_register",
        "task_tracker",
        "inventory_register",
        "audit_log",
        "incident_log",
        "unknown"
    ]
    confidence: float = Field(ge=0.0, le=1.0)
    signals: List[str] = Field(
        default_factory=list,
        description="Detection signals (column names, patterns, etc.)"
    )
    reasoning: str = ""


class SystemRecommendation(BaseModel):
    """Target system recommendation."""
    target_system: Literal[
        "sharepoint_list",
        "sql_database",
        "sql_with_vector_db"
    ]
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str
    functional_intent: FunctionalIntent
    migration_complexity: Literal["low", "medium", "high"]
    considerations: List[str] = Field(default_factory=list)


class DDLArtifact(BaseModel):
    """Generated SQL DDL."""
    table_name: str
    ddl: str
    dialect: str = "duckdb"


class SharePointListSpec(BaseModel):
    """SharePoint List column specification."""
    list_name: str
    columns: List[Dict[str, Any]]


class VectorEmbeddingPlan(BaseModel):
    """Plan for vector embeddings."""
    text_columns: List[str]
    metadata_columns: List[str]
    embedding_strategy: str
    estimated_vector_count: int


class DataQualityReport(BaseModel):
    """Data quality assessment report."""
    overall_score: float = Field(ge=0.0, le=1.0)
    sheet_scores: Dict[str, float]
    critical_issues: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)


class ArtifactBundle(BaseModel):
    """Complete set of generated artifacts."""
    source_file: str
    recommendation: SystemRecommendation
    schemas: List[InferredSchema]
    ddl_artifacts: List[DDLArtifact] = Field(default_factory=list)
    sharepoint_spec: Optional[SharePointListSpec] = None
    vector_plan: Optional[VectorEmbeddingPlan] = None
    quality_report: DataQualityReport
    export_paths: Dict[str, str] = Field(
        default_factory=dict,
        description="Paths to exported files (csv, parquet)"
    )
    generated_at: datetime = Field(default_factory=datetime.utcnow)
