"""
EIMR main pipeline and CLI.

Orchestrates the end-to-end analysis workflow.
"""

import argparse
import sys
import json
from pathlib import Path
import logging
from typing import Optional

from .config import EIMRConfig
from .models.types import ArtifactBundle
from .ingestion import ExcelParser
from .inference import SchemaInferrer, ColumnClassifier, QualityScorer
from .reasoning import LLMClient, IntentClassifier, SystemRecommender
from .generation import (
    DDLGenerator,
    SharePointSpecGenerator,
    DataExporter,
    QualityReportGenerator,
)

logger = logging.getLogger(__name__)


class EIMRPipeline:
    """EIMR analysis pipeline."""

    def __init__(self, config: Optional[EIMRConfig] = None):
        """
        Initialize pipeline.

        Args:
            config: EIMR configuration (defaults to environment-based config)
        """
        self.config = config or EIMRConfig.from_env()
        self.config.setup_logging()

        logger.info("Initializing EIMR pipeline")

        # Initialize components
        self.parser = ExcelParser
        self.schema_inferrer = SchemaInferrer()
        self.column_classifier = ColumnClassifier()
        self.quality_scorer = QualityScorer()

        # Initialize LLM components (may fail if no API key)
        self.llm_client = None
        self.intent_classifier = None
        self.system_recommender = None

        try:
            model = self.config.get_llm_model()
            self.llm_client = LLMClient(model=model)
            self.intent_classifier = IntentClassifier(self.llm_client)
            self.system_recommender = SystemRecommender(self.llm_client)
            logger.info(f"LLM components initialized with model: {model}")
        except Exception as e:
            logger.warning(f"LLM initialization failed: {e}")
            logger.warning("Pipeline will run without LLM-powered features")

        # Initialize generators
        self.ddl_generator = DDLGenerator()
        self.sharepoint_generator = SharePointSpecGenerator()
        self.data_exporter = DataExporter()
        self.quality_reporter = QualityReportGenerator()

    def analyze(self, excel_file: str | Path) -> ArtifactBundle:
        """
        Analyze Excel file and generate artifacts.

        Args:
            excel_file: Path to Excel file

        Returns:
            ArtifactBundle with all generated artifacts
        """
        excel_file = Path(excel_file)
        logger.info(f"Analyzing Excel file: {excel_file}")

        # Phase 1: Ingestion & Profiling
        logger.info("Phase 1: Excel ingestion and profiling")
        parser = self.parser(str(excel_file))
        workbook = parser.parse()
        dataframes = parser.get_dataframes()

        logger.info(f"Loaded {workbook.sheet_count} sheet(s)")

        # Phase 2: Schema Inference & Quality Scoring
        logger.info("Phase 2: Schema inference and quality scoring")
        schemas = []

        for sheet_name, df in dataframes.items():
            # Get profiles for this sheet
            profiles = workbook.column_profiles[sheet_name]

            # Calculate quality scores
            quality_scores = self.quality_scorer.calculate_quality_scores(profiles)

            # Classify columns
            semantic_types = self.column_classifier.classify_columns(profiles)

            # Infer schema
            schema = self.schema_inferrer.infer_schema(
                sheet_name,
                df,
                quality_scores
            )

            # Add semantic classifications (basic)
            # LLM will enhance these later if available
            for col_name in df.columns:
                if col_name not in schema.field_classifications:
                    from .models.types import FieldClassification
                    schema.field_classifications[col_name] = FieldClassification(
                        field_name=col_name,
                        semantic_type=semantic_types.get(col_name, "other"),
                        confidence=0.6  # Medium confidence for rule-based
                    )

            schemas.append(schema)

        # Phase 3: LLM Reasoning (if available)
        functional_intent = None
        if self.intent_classifier and schemas:
            logger.info("Phase 3: LLM-powered classification")

            # Use first (primary) sheet for intent classification
            primary_schema = schemas[0]
            primary_df = dataframes[list(dataframes.keys())[0]]

            # Classify intent
            functional_intent = self.intent_classifier.classify_intent(
                sheet_name=primary_schema.sheet_name,
                column_names=list(primary_df.columns),
                semantic_types={
                    col: cls.semantic_type
                    for col, cls in primary_schema.field_classifications.items()
                },
                sample_data=primary_df.head(3).to_dict(orient='records')
            )

            logger.info(
                f"Detected pattern: {functional_intent.pattern} "
                f"(confidence: {functional_intent.confidence:.2f})"
            )
        else:
            logger.info("Phase 3: Skipped (no LLM available)")
            from .models.types import FunctionalIntent
            functional_intent = FunctionalIntent(
                pattern="unknown",
                confidence=0.0,
                signals=[],
                reasoning="LLM not available"
            )

        # Phase 4: System Recommendation
        recommendation = None
        if self.system_recommender:
            logger.info("Phase 4: Generating system recommendation")
            recommendation = self.system_recommender.recommend_system(
                workbook,
                schemas,
                functional_intent
            )

            logger.info(
                f"Recommended system: {recommendation.target_system} "
                f"(confidence: {recommendation.confidence:.2f})"
            )
        else:
            logger.info("Phase 4: Using fallback recommendation")
            from .models.types import SystemRecommendation
            recommendation = SystemRecommendation(
                target_system="sql_database",
                confidence=0.5,
                rationale="Default recommendation (LLM not available)",
                functional_intent=functional_intent,
                migration_complexity="medium",
                considerations=[]
            )

        # Phase 5: Artifact Generation
        logger.info("Phase 5: Generating artifacts")

        # Create output directory
        output_dir = self.config.output_dir / excel_file.stem
        output_dir.mkdir(parents=True, exist_ok=True)

        # Generate DDL
        ddl_artifacts = self.ddl_generator.generate_all_ddl(schemas)
        for artifact in ddl_artifacts:
            ddl_path = output_dir / f"{artifact.table_name}.sql"
            ddl_path.write_text(artifact.ddl)
            logger.info(f"Generated DDL: {ddl_path}")

        # Generate SharePoint spec if recommended
        sharepoint_spec = None
        if recommendation.target_system == "sharepoint_list" and schemas:
            sharepoint_spec = self.sharepoint_generator.generate_spec(schemas[0])
            spec_path = output_dir / "sharepoint_list_spec.json"
            spec_path.write_text(
                json.dumps(
                    {'list_name': sharepoint_spec.list_name, 'columns': sharepoint_spec.columns},
                    indent=2
                )
            )
            logger.info(f"Generated SharePoint spec: {spec_path}")

        # Export data
        export_paths = {}
        if self.config.export_csv:
            csv_paths = self.data_exporter.export_to_csv(dataframes, output_dir / "csv")
            export_paths.update(csv_paths)

        if self.config.export_parquet:
            parquet_paths = self.data_exporter.export_to_parquet(
                dataframes,
                output_dir / "parquet"
            )
            export_paths.update({f"{k}_parquet": v for k, v in parquet_paths.items()})

        # Generate quality report
        quality_report = self.quality_reporter.generate_report(workbook, schemas)

        # Generate AI readiness analysis
        ai_analysis = self.quality_reporter.analyze_ai_readiness(workbook, schemas)
        logger.info(f"AI Readiness Score: {ai_analysis['ai_readiness_score']:.0%}")

        # Export quality report (with recommendation and AI analysis included)
        self.quality_reporter.export_report(
            quality_report,
            output_dir / "quality_report.md",
            format='markdown',
            recommendation=recommendation,
            ai_analysis=ai_analysis
        )
        self.quality_reporter.export_report(
            quality_report,
            output_dir / "quality_report.html",
            format='html',
            recommendation=recommendation,
            ai_analysis=ai_analysis
        )

        logger.info(f"Generated quality reports in: {output_dir}")

        # Create artifact bundle
        bundle = ArtifactBundle(
            source_file=str(excel_file),
            recommendation=recommendation,
            schemas=schemas,
            ddl_artifacts=ddl_artifacts,
            sharepoint_spec=sharepoint_spec,
            quality_report=quality_report,
            export_paths=export_paths
        )

        # Save bundle summary
        summary_path = output_dir / "analysis_summary.json"
        summary_path.write_text(bundle.model_dump_json(indent=2))
        logger.info(f"Saved analysis summary: {summary_path}")

        logger.info(f"Analysis complete! Artifacts saved to: {output_dir}")

        return bundle


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Excel Intake Modernization Recommender (EIMR)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze a single Excel file
  python -m eimr analyze "Issue Tracker.xlsx"

  # Specify output directory
  python -m eimr analyze "data.xlsx" --output ./results

  # Set LLM provider
  ANTHROPIC_API_KEY=sk-... python -m eimr analyze "data.xlsx"
        """
    )

    parser.add_argument(
        "command",
        choices=["analyze"],
        help="Command to execute"
    )

    parser.add_argument(
        "file",
        type=str,
        help="Path to Excel file"
    )

    parser.add_argument(
        "--output",
        type=str,
        help="Output directory (default: ./eimr_output)"
    )

    parser.add_argument(
        "--model",
        type=str,
        help="LLM model to use (e.g., 'claude-sonnet-4.5', 'gpt-4o')"
    )

    parser.add_argument(
        "--log-level",
        type=str,
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level"
    )

    args = parser.parse_args()

    # Create config
    config = EIMRConfig.from_env()

    if args.output:
        config.output_dir = Path(args.output)

    if args.model:
        config.llm_model = args.model

    config.log_level = args.log_level
    config.setup_logging()

    # Run pipeline
    try:
        pipeline = EIMRPipeline(config)

        if args.command == "analyze":
            bundle = pipeline.analyze(args.file)

            # Map internal names to user-friendly display names
            SYSTEM_DISPLAY_NAMES = {
                'sharepoint_list': 'SharePoint List',
                'sql_database': 'SQL / DuckDB',
                'sql_with_vector_db': 'SQL / DuckDB + ChromaDB'
            }

            target_display = SYSTEM_DISPLAY_NAMES.get(
                bundle.recommendation.target_system,
                bundle.recommendation.target_system
            )

            # Print summary
            print("\n" + "=" * 60)
            print("EIMR Analysis Summary")
            print("=" * 60)
            print(f"\nFile: {bundle.source_file}")
            print(f"Sheets analyzed: {len(bundle.schemas)}")
            print(f"\nFunctional Intent: {bundle.recommendation.functional_intent.pattern}")
            print(f"Confidence: {bundle.recommendation.functional_intent.confidence:.1%}")
            print(f"\nRecommended System: {target_display}")
            print(f"Migration Complexity: {bundle.recommendation.migration_complexity}")
            print(f"\nRationale: {bundle.recommendation.rationale}")
            print(f"\nOverall Quality Score: {bundle.quality_report.overall_score:.1%}")

            if bundle.quality_report.critical_issues:
                print(f"\nCritical Issues ({len(bundle.quality_report.critical_issues)}):")
                for issue in bundle.quality_report.critical_issues[:3]:
                    print(f"  - {issue}")
                if len(bundle.quality_report.critical_issues) > 3:
                    print(f"  ... and {len(bundle.quality_report.critical_issues) - 3} more")

            print(f"\nArtifacts saved to: {config.output_dir / Path(args.file).stem}")
            print("=" * 60 + "\n")

    except Exception as e:
        logger.error(f"Analysis failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
