"""
Configuration management for EIMR.

Handles environment variables and settings.
"""

import os
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger(__name__)


class EIMRConfig(BaseModel):
    """EIMR configuration settings."""

    # LLM settings
    llm_provider: str = Field(
        default="auto",
        description="LLM provider: 'claude', 'openai', or 'auto'"
    )
    llm_model: Optional[str] = Field(
        default=None,
        description="Specific model name (overrides provider default)"
    )
    anthropic_api_key: Optional[str] = Field(
        default=None,
        description="Anthropic API key"
    )
    openai_api_key: Optional[str] = Field(
        default=None,
        description="OpenAI API key"
    )

    # Output settings
    output_dir: Path = Field(
        default=Path("./eimr_output"),
        description="Output directory for artifacts"
    )
    export_csv: bool = Field(
        default=True,
        description="Export data to CSV"
    )
    export_parquet: bool = Field(
        default=True,
        description="Export data to Parquet"
    )

    # Quality settings
    min_quality_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Minimum acceptable quality score"
    )

    # Logging
    log_level: str = Field(
        default="INFO",
        description="Logging level"
    )

    @classmethod
    def from_env(cls) -> "EIMRConfig":
        """Load configuration from environment variables."""
        return cls(
            llm_provider=os.getenv("EIMR_LLM_PROVIDER", "auto"),
            llm_model=os.getenv("EIMR_LLM_MODEL"),
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            output_dir=Path(os.getenv("EIMR_OUTPUT_DIR", "./eimr_output")),
            export_csv=os.getenv("EIMR_EXPORT_CSV", "true").lower() == "true",
            export_parquet=os.getenv("EIMR_EXPORT_PARQUET", "true").lower() == "true",
            min_quality_score=float(os.getenv("EIMR_MIN_QUALITY_SCORE", "0.5")),
            log_level=os.getenv("EIMR_LOG_LEVEL", "INFO"),
        )

    def get_llm_model(self) -> str:
        """Get the LLM model to use."""
        if self.llm_model:
            return self.llm_model

        # Auto-detect based on provider and available keys
        if self.llm_provider == "claude" or (
            self.llm_provider == "auto" and self.anthropic_api_key
        ):
            return "claude-sonnet-4.5"

        elif self.llm_provider == "openai" or (
            self.llm_provider == "auto" and self.openai_api_key
        ):
            return "gpt-4o"

        raise ValueError(
            "No LLM provider configured. Set ANTHROPIC_API_KEY or OPENAI_API_KEY"
        )

    def setup_logging(self) -> None:
        """Configure logging."""
        logging.basicConfig(
            level=getattr(logging, self.log_level.upper()),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
