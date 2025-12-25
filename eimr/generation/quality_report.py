"""
Data quality report generation.

Generates comprehensive quality assessment reports.
"""

import logging
from typing import List, Dict
from pathlib import Path

from ..models.types import (
    DataQualityReport,
    InferredSchema,
    QualityScore,
    ProfiledWorkbook,
    SystemRecommendation
)

# Display name mapping for target systems
SYSTEM_DISPLAY_NAMES = {
    'sharepoint_list': 'SharePoint List',
    'sql_database': 'SQL / DuckDB',
    'sql_with_vector_db': 'SQL / DuckDB + ChromaDB'
}

logger = logging.getLogger(__name__)


class QualityReportGenerator:
    """Generate data quality reports."""

    def __init__(self):
        """Initialize generator."""
        pass

    def generate_report(
        self,
        workbook: ProfiledWorkbook,
        schemas: List[InferredSchema]
    ) -> DataQualityReport:
        """
        Generate comprehensive quality report.

        Args:
            workbook: Profiled workbook
            schemas: Inferred schemas for all sheets

        Returns:
            DataQualityReport
        """
        logger.info("Generating data quality report")

        # Calculate sheet-level scores
        sheet_scores = {}
        for schema in schemas:
            score = self._calculate_sheet_score(schema)
            sheet_scores[schema.sheet_name] = score

        # Calculate overall score
        overall_score = sum(sheet_scores.values()) / len(sheet_scores) if sheet_scores else 0.0

        # Identify critical issues
        critical_issues = self._identify_critical_issues(workbook, schemas)

        # Generate warnings
        warnings = self._generate_warnings(schemas)

        # Generate recommendations
        recommendations = self._generate_recommendations(workbook, schemas, critical_issues)

        return DataQualityReport(
            overall_score=overall_score,
            sheet_scores=sheet_scores,
            critical_issues=critical_issues,
            warnings=warnings,
            recommendations=recommendations
        )

    def _calculate_sheet_score(self, schema: InferredSchema) -> float:
        """Calculate overall quality score for a sheet."""
        if not schema.quality_scores:
            return 0.0

        scores = [qs.overall for qs in schema.quality_scores.values()]
        return sum(scores) / len(scores)

    def _identify_critical_issues(
        self,
        workbook: ProfiledWorkbook,
        schemas: List[InferredSchema]
    ) -> List[str]:
        """Identify critical data quality issues."""
        issues = []

        for schema in schemas:
            sheet_meta = workbook.sheets.get(schema.sheet_name)

            # High sparsity
            if sheet_meta and sheet_meta.sparsity > 0.5:
                issues.append(
                    f"Sheet '{schema.sheet_name}' has high sparsity ({sheet_meta.sparsity:.1%} empty cells)"
                )

            # Low completeness fields
            for col_name, scores in schema.quality_scores.items():
                if scores.completeness < 0.3:
                    issues.append(
                        f"Column '{col_name}' in '{schema.sheet_name}' has very low completeness ({scores.completeness:.1%})"
                    )

            # PII fields without proper handling
            for col_name, classification in schema.field_classifications.items():
                if classification.is_pii and classification.confidence > 0.8:
                    issues.append(
                        f"PII detected in column '{col_name}' ({schema.sheet_name}): {classification.semantic_type}"
                    )

        return issues

    def _generate_warnings(self, schemas: List[InferredSchema]) -> List[str]:
        """Generate quality warnings."""
        warnings = []

        for schema in schemas:
            # Collect warnings from schema
            warnings.extend(
                f"{schema.sheet_name}: {w}" for w in schema.warnings
            )

            # Add additional warnings
            for col_name, scores in schema.quality_scores.items():
                # Low diversity
                if scores.entropy < 0.1:
                    warnings.append(
                        f"Column '{col_name}' in '{schema.sheet_name}' has very low diversity (possible constant field)"
                    )

                # Mixed quality signals
                if scores.completeness > 0.8 and scores.validity < 0.6:
                    warnings.append(
                        f"Column '{col_name}' in '{schema.sheet_name}' has data quality issues despite high completeness"
                    )

        return warnings

    def _generate_recommendations(
        self,
        workbook: ProfiledWorkbook,
        schemas: List[InferredSchema],
        critical_issues: List[str]
    ) -> List[str]:
        """Generate improvement recommendations."""
        recommendations = []

        # Recommendations for sparse data
        for schema in schemas:
            sheet_meta = workbook.sheets.get(schema.sheet_name)
            if sheet_meta and sheet_meta.sparsity > 0.4:
                recommendations.append(
                    f"Consider making optional fields explicitly nullable in '{schema.sheet_name}'"
                )

        # Recommendations for low quality fields
        for schema in schemas:
            low_quality_fields = [
                col for col, scores in schema.quality_scores.items()
                if scores.overall < 0.5
            ]

            if low_quality_fields:
                recommendations.append(
                    f"Review and improve data quality for fields in '{schema.sheet_name}': {', '.join(low_quality_fields[:5])}"
                )

        # PII handling recommendations
        has_pii = any(
            classification.is_pii
            for schema in schemas
            for classification in schema.field_classifications.values()
        )

        if has_pii:
            recommendations.append(
                "Implement encryption at rest and in transit for PII fields"
            )
            recommendations.append(
                "Add access controls and audit logging for PII data"
            )

        # Normalization recommendations
        for schema in schemas:
            for col_name, classification in schema.field_classifications.items():
                if classification.normalization_suggestion:
                    recommendations.append(
                        f"{schema.sheet_name}.{col_name}: {classification.normalization_suggestion}"
                    )

        return recommendations

    def analyze_ai_readiness(
        self,
        workbook: ProfiledWorkbook,
        schemas: List[InferredSchema]
    ) -> Dict[str, List[str]]:
        """
        Analyze why Excel data isn't conducive to AI ingestion.

        Returns:
            Dict with 'issues' and 'impacts' lists
        """
        issues = []
        impacts = []

        # Check for unstructured/free-form text fields
        text_heavy_columns = []
        for schema in schemas:
            for col_name, classification in schema.field_classifications.items():
                if classification.semantic_type in ('notes', 'description', 'comment', 'narrative', 'other'):
                    scores = schema.quality_scores.get(col_name)
                    if scores and scores.uniqueness > 0.7:
                        text_heavy_columns.append(f"{schema.sheet_name}.{col_name}")

        if text_heavy_columns:
            issues.append({
                'category': 'Unstructured Text Fields',
                'description': f"Found {len(text_heavy_columns)} columns containing free-form text that lacks consistent structure",
                'examples': text_heavy_columns[:3],
                'icon': '📝'
            })
            impacts.append("AI models struggle to extract consistent meaning from unstructured narrative text without NLP preprocessing")

        # Check for inconsistent data types (mixed content)
        mixed_type_columns = []
        for schema in schemas:
            for col_name, scores in schema.quality_scores.items():
                if scores.validity < 0.7 and scores.completeness > 0.5:
                    mixed_type_columns.append(f"{schema.sheet_name}.{col_name}")

        if mixed_type_columns:
            issues.append({
                'category': 'Inconsistent Data Types',
                'description': f"Found {len(mixed_type_columns)} columns with mixed or inconsistent data formats",
                'examples': mixed_type_columns[:3],
                'icon': '🔀'
            })
            impacts.append("Mixed data types prevent reliable feature extraction and require extensive data cleaning before AI processing")

        # Check for sparse/missing data
        sparse_sheets = []
        for schema in schemas:
            sheet_meta = workbook.sheets.get(schema.sheet_name)
            if sheet_meta and sheet_meta.sparsity > 0.3:
                sparse_sheets.append(f"{schema.sheet_name} ({sheet_meta.sparsity:.0%} empty)")

        if sparse_sheets:
            issues.append({
                'category': 'Sparse Data Distribution',
                'description': f"Found {len(sparse_sheets)} sheets with significant missing data",
                'examples': sparse_sheets[:3],
                'icon': '🕳️'
            })
            impacts.append("AI models require complete datasets; missing values introduce bias or require imputation that may distort patterns")

        # Check for lack of relationships (no foreign keys detected)
        if len(schemas) > 1:
            issues.append({
                'category': 'Implicit Relationships',
                'description': "Multiple sheets exist but relationships between them are not explicitly defined",
                'examples': [s.sheet_name for s in schemas[:4]],
                'icon': '🔗'
            })
            impacts.append("Without explicit foreign keys, AI cannot understand entity relationships for knowledge graph construction or relational learning")

        # Check for non-normalized structure (repeated data patterns)
        wide_tables = []
        for schema in schemas:
            sheet_meta = workbook.sheets.get(schema.sheet_name)
            if sheet_meta and sheet_meta.column_count > 15:
                wide_tables.append(f"{schema.sheet_name} ({sheet_meta.column_count} columns)")

        if wide_tables:
            issues.append({
                'category': 'Denormalized Structure',
                'description': f"Found {len(wide_tables)} wide tables that may contain repeated or denormalized data",
                'examples': wide_tables[:3],
                'icon': '📊'
            })
            impacts.append("Denormalized data creates redundancy that confuses AI pattern recognition and inflates training data artificially")

        # Check for ambiguous column names
        ambiguous_columns = []
        ambiguous_patterns = ['unnamed', 'column', 'field', 'data', 'value', 'col']
        for schema in schemas:
            for col_name in schema.quality_scores.keys():
                if any(pattern in col_name.lower() for pattern in ambiguous_patterns):
                    ambiguous_columns.append(f"{schema.sheet_name}.{col_name}")

        if ambiguous_columns:
            issues.append({
                'category': 'Ambiguous Column Names',
                'description': f"Found {len(ambiguous_columns)} columns with non-descriptive or auto-generated names",
                'examples': ambiguous_columns[:3],
                'icon': '❓'
            })
            impacts.append("AI cannot infer semantic meaning from generic column names, limiting automated feature engineering and schema understanding")

        # Check for embedded formatting issues (low entropy might indicate formatted headers)
        low_entropy_columns = []
        for schema in schemas:
            for col_name, scores in schema.quality_scores.items():
                if scores.entropy < 0.1 and scores.completeness > 0.5:
                    low_entropy_columns.append(f"{schema.sheet_name}.{col_name}")

        if low_entropy_columns:
            issues.append({
                'category': 'Low Information Density',
                'description': f"Found {len(low_entropy_columns)} columns with nearly constant values (possible formatting artifacts)",
                'examples': low_entropy_columns[:3],
                'icon': '📉'
            })
            impacts.append("Constant or near-constant fields provide no predictive value and may represent Excel formatting rather than meaningful data")

        # Check for lack of temporal consistency
        date_columns = []
        for schema in schemas:
            for col_name, classification in schema.field_classifications.items():
                if classification.semantic_type == 'date':
                    date_columns.append(col_name)

        if not date_columns and len(schemas) > 0:
            issues.append({
                'category': 'Missing Temporal Dimension',
                'description': "No clearly defined date/timestamp columns detected for time-series analysis",
                'examples': [],
                'icon': '📅'
            })
            impacts.append("Without temporal data, AI cannot perform trend analysis, forecasting, or understand data evolution over time")

        # General Excel limitations
        issues.append({
            'category': 'Excel Format Limitations',
            'description': "Excel files lack metadata, versioning, and audit trails required for AI governance",
            'examples': ['No schema enforcement', 'No data lineage', 'No access controls'],
            'icon': '⚠️'
        })
        impacts.append("AI systems require data provenance and governance metadata for explainability, compliance, and model reproducibility")

        return {
            'issues': issues,
            'impacts': impacts,
            'ai_readiness_score': max(0, 1.0 - (len(issues) * 0.12))  # Rough score
        }

    def export_report(
        self,
        report: DataQualityReport,
        output_path: str | Path,
        format: str = 'markdown',
        recommendation: SystemRecommendation = None,
        ai_analysis: Dict = None
    ) -> None:
        """
        Export report to file.

        Args:
            report: Quality report to export
            output_path: Output file path
            format: Export format ('markdown' or 'html')
            recommendation: Optional system recommendation to include
            ai_analysis: Optional AI readiness analysis to include
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if format == 'markdown':
            content = self._generate_markdown_report(report, recommendation, ai_analysis)
        elif format == 'html':
            content = self._generate_html_report(report, recommendation, ai_analysis)
        else:
            raise ValueError(f"Unsupported format: {format}")

        output_path.write_text(content, encoding='utf-8')
        logger.info(f"Exported quality report to: {output_path}")

    def _generate_markdown_report(self, report: DataQualityReport, recommendation: SystemRecommendation = None, ai_analysis: Dict = None) -> str:
        """Generate Markdown report."""
        lines = [
            "# Data Quality Report",
            "",
            f"**Overall Quality Score:** {report.overall_score:.1%}",
            "",
        ]

        # System Recommendation (if provided)
        if recommendation:
            target_display = SYSTEM_DISPLAY_NAMES.get(
                recommendation.target_system,
                recommendation.target_system
            )
            lines.append("## System Recommendation")
            lines.append("")
            lines.append(f"**Recommended Target:** {target_display}")
            lines.append(f"**Functional Pattern:** {recommendation.functional_intent.pattern}")
            lines.append(f"**Confidence:** {recommendation.confidence:.1%}")
            lines.append(f"**Migration Complexity:** {recommendation.migration_complexity.title()}")
            lines.append("")
            lines.append(f"**Rationale:** {recommendation.rationale}")
            lines.append("")
            if recommendation.considerations:
                lines.append("**Considerations:**")
                for consideration in recommendation.considerations:
                    lines.append(f"- {consideration}")
                lines.append("")

        # Sheet scores
        lines.append("## Sheet Quality Scores")
        lines.append("")
        for sheet, score in report.sheet_scores.items():
            lines.append(f"- **{sheet}:** {score:.1%}")
        lines.append("")

        # Critical issues
        if report.critical_issues:
            lines.append("## Critical Issues")
            lines.append("")
            for issue in report.critical_issues:
                lines.append(f"- ⚠️ {issue}")
            lines.append("")

        # Warnings
        if report.warnings:
            lines.append("## Warnings")
            lines.append("")
            for warning in report.warnings[:10]:  # Limit to 10
                lines.append(f"- {warning}")
            if len(report.warnings) > 10:
                lines.append(f"- ... and {len(report.warnings) - 10} more warnings")
            lines.append("")

        # Recommendations
        if report.recommendations:
            lines.append("## Recommendations")
            lines.append("")
            for i, rec in enumerate(report.recommendations, 1):
                lines.append(f"{i}. {rec}")
            lines.append("")

        # AI Readiness Analysis (if provided)
        if ai_analysis:
            lines.append("## AI Readiness Analysis")
            lines.append("")
            lines.append("### Why This Excel Data Isn't Conducive to AI Ingestion")
            lines.append("")

            ai_score = ai_analysis.get('ai_readiness_score', 0)
            lines.append(f"**AI Readiness Score:** {ai_score:.0%}")
            lines.append("")

            issues = ai_analysis.get('issues', [])
            if issues:
                lines.append("### Identified Issues")
                lines.append("")
                for issue in issues:
                    lines.append(f"#### {issue['icon']} {issue['category']}")
                    lines.append(f"{issue['description']}")
                    if issue.get('examples'):
                        lines.append(f"- Examples: {', '.join(issue['examples'][:3])}")
                    lines.append("")

            impacts = ai_analysis.get('impacts', [])
            if impacts:
                lines.append("### Impact on AI/ML Systems")
                lines.append("")
                for impact in impacts:
                    lines.append(f"- {impact}")
                lines.append("")

        return '\n'.join(lines)

    def _generate_html_report(self, report: DataQualityReport, recommendation: SystemRecommendation = None, ai_analysis: Dict = None) -> str:
        """Generate polished HTML report."""
        from datetime import datetime

        # Determine score color and status
        if report.overall_score >= 0.8:
            score_color = "#10b981"  # Green
            score_status = "Excellent"
            score_icon = "✓"
        elif report.overall_score >= 0.6:
            score_color = "#f59e0b"  # Amber
            score_status = "Needs Improvement"
            score_icon = "⚠"
        else:
            score_color = "#ef4444"  # Red
            score_status = "Critical"
            score_icon = "✗"

        # Build sheet score bars
        sheet_bars_html = ""
        for sheet, score in report.sheet_scores.items():
            bar_color = "#10b981" if score >= 0.8 else "#f59e0b" if score >= 0.6 else "#ef4444"
            sheet_bars_html += f"""
                <div class="sheet-score">
                    <div class="sheet-name">{sheet}</div>
                    <div class="score-bar-container">
                        <div class="score-bar" style="width: {score*100:.0f}%; background: {bar_color};"></div>
                    </div>
                    <div class="score-value">{score:.1%}</div>
                </div>"""

        # Build recommendation HTML
        recommendation_html = ""
        if recommendation:
            target_display = SYSTEM_DISPLAY_NAMES.get(
                recommendation.target_system,
                recommendation.target_system
            )

            # Determine recommendation color based on confidence
            if recommendation.confidence >= 0.8:
                rec_color = "#10b981"  # Green
            elif recommendation.confidence >= 0.6:
                rec_color = "#3b82f6"  # Blue
            else:
                rec_color = "#f59e0b"  # Amber

            # Complexity badge color
            complexity_colors = {
                "low": "#10b981",
                "medium": "#f59e0b",
                "high": "#ef4444"
            }
            complexity_color = complexity_colors.get(recommendation.migration_complexity, "#6b7280")

            # Build considerations list
            considerations_html = ""
            if recommendation.considerations:
                for consideration in recommendation.considerations:
                    considerations_html += f'<li>{consideration}</li>'

            recommendation_html = f"""
        <div class="card recommendation-card">
            <div class="card-header">
                <div class="card-icon recommendation" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);">🎯</div>
                <div class="card-title">System Recommendation</div>
                <div class="confidence-badge" style="background: {rec_color}20; color: {rec_color};">
                    {recommendation.confidence:.0%} Confidence
                </div>
            </div>

            <div class="recommendation-hero">
                <div class="target-system">
                    <div class="target-label">Recommended Target System</div>
                    <div class="target-name">{target_display}</div>
                </div>
                <div class="recommendation-meta">
                    <div class="meta-item">
                        <span class="meta-label">Functional Pattern</span>
                        <span class="meta-value">{recommendation.functional_intent.pattern.replace('_', ' ').title()}</span>
                    </div>
                    <div class="meta-item">
                        <span class="meta-label">Migration Complexity</span>
                        <span class="complexity-badge" style="background: {complexity_color}20; color: {complexity_color};">{recommendation.migration_complexity.title()}</span>
                    </div>
                </div>
            </div>

            <div class="rationale-section">
                <div class="rationale-label">Rationale</div>
                <p class="rationale-text">{recommendation.rationale}</p>
            </div>

            {"<div class='considerations-section'><div class='considerations-label'>Considerations</div><ul class='considerations-list'>" + considerations_html + "</ul></div>" if recommendation.considerations else ""}
        </div>"""

        # Build critical issues HTML
        critical_html = ""
        if report.critical_issues:
            for issue in report.critical_issues[:10]:
                critical_html += f'<div class="issue-item"><span class="issue-icon">⚠</span>{issue}</div>\n'
            if len(report.critical_issues) > 10:
                critical_html += f'<div class="more-items">... and {len(report.critical_issues) - 10} more issues</div>'
        else:
            critical_html = '<div class="no-issues">No critical issues found</div>'

        # Build warnings HTML
        warnings_html = ""
        if report.warnings:
            for warning in report.warnings[:8]:
                warnings_html += f'<li>{warning}</li>\n'
            if len(report.warnings) > 8:
                warnings_html += f'<li class="more-items">... and {len(report.warnings) - 8} more warnings</li>'
        else:
            warnings_html = '<li class="no-issues">No warnings</li>'

        # Build recommendations HTML
        recommendations_html = ""
        if report.recommendations:
            for i, rec in enumerate(report.recommendations, 1):
                recommendations_html += f"""
                <div class="recommendation-item">
                    <span class="rec-number">{i}</span>
                    <span class="rec-text">{rec}</span>
                </div>"""
        else:
            recommendations_html = '<div class="no-issues">No recommendations at this time</div>'

        # Build AI Readiness Analysis HTML
        ai_analysis_html = ""
        if ai_analysis:
            ai_score = ai_analysis.get('ai_readiness_score', 0)
            ai_score_color = "#10b981" if ai_score >= 0.7 else "#f59e0b" if ai_score >= 0.4 else "#ef4444"

            issues = ai_analysis.get('issues', [])
            impacts = ai_analysis.get('impacts', [])

            # Build issues list
            issues_html = ""
            for issue in issues:
                examples_html = ""
                if issue.get('examples'):
                    examples_html = f"<div class='ai-examples'>{', '.join(str(e) for e in issue['examples'][:3])}</div>"

                issues_html += f"""
                <div class="ai-issue-item">
                    <div class="ai-issue-icon">{issue['icon']}</div>
                    <div class="ai-issue-content">
                        <div class="ai-issue-category">{issue['category']}</div>
                        <div class="ai-issue-description">{issue['description']}</div>
                        {examples_html}
                    </div>
                </div>"""

            # Build impacts list
            impacts_html = ""
            for impact in impacts:
                impacts_html += f'<li>{impact}</li>'

            ai_analysis_html = f"""
        <div class="card ai-readiness-card">
            <div class="card-header">
                <div class="card-icon ai-icon" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">🤖</div>
                <div class="card-title">AI Readiness Analysis</div>
                <div class="ai-score-badge" style="background: {ai_score_color}20; color: {ai_score_color};">
                    {ai_score:.0%} Ready
                </div>
            </div>

            <div class="ai-intro">
                <h3>Why This Excel Data Isn't Conducive to AI Ingestion</h3>
                <p>The following issues were identified that would impede effective AI/ML processing of this data:</p>
            </div>

            <div class="ai-issues-grid">
                {issues_html}
            </div>

            <div class="ai-impacts-section">
                <h4>Impact on AI/ML Systems</h4>
                <ul class="ai-impacts-list">
                    {impacts_html}
                </ul>
            </div>
        </div>"""

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Data Quality Report | EIMR</title>
    <style>
        :root {{
            --primary: #3b82f6;
            --success: #10b981;
            --warning: #f59e0b;
            --danger: #ef4444;
            --gray-50: #f9fafb;
            --gray-100: #f3f4f6;
            --gray-200: #e5e7eb;
            --gray-300: #d1d5db;
            --gray-600: #4b5563;
            --gray-700: #374151;
            --gray-800: #1f2937;
            --gray-900: #111827;
        }}

        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 40px 20px;
            color: var(--gray-800);
        }}

        .container {{
            max-width: 900px;
            margin: 0 auto;
        }}

        .header {{
            background: white;
            border-radius: 16px;
            padding: 32px;
            margin-bottom: 24px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.1);
        }}

        .header-top {{
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            margin-bottom: 24px;
        }}

        .logo {{
            display: flex;
            align-items: center;
            gap: 12px;
        }}

        .logo-icon {{
            width: 48px;
            height: 48px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 24px;
            font-weight: bold;
        }}

        .logo-text {{
            font-size: 24px;
            font-weight: 700;
            color: var(--gray-900);
        }}

        .logo-subtitle {{
            font-size: 12px;
            color: var(--gray-600);
            text-transform: uppercase;
            letter-spacing: 1px;
        }}

        .timestamp {{
            font-size: 13px;
            color: var(--gray-600);
            text-align: right;
        }}

        .score-section {{
            display: flex;
            align-items: center;
            gap: 32px;
            padding: 24px;
            background: var(--gray-50);
            border-radius: 12px;
        }}

        .score-circle {{
            position: relative;
            width: 140px;
            height: 140px;
        }}

        .score-circle svg {{
            transform: rotate(-90deg);
        }}

        .score-circle-bg {{
            fill: none;
            stroke: var(--gray-200);
            stroke-width: 12;
        }}

        .score-circle-fill {{
            fill: none;
            stroke: {score_color};
            stroke-width: 12;
            stroke-linecap: round;
            stroke-dasharray: {report.overall_score * 377:.0f} 377;
            transition: stroke-dasharray 1s ease;
        }}

        .score-value-container {{
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            text-align: center;
        }}

        .score-percentage {{
            font-size: 32px;
            font-weight: 700;
            color: {score_color};
        }}

        .score-label {{
            font-size: 12px;
            color: var(--gray-600);
            text-transform: uppercase;
        }}

        .score-details {{
            flex: 1;
        }}

        .score-status {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 8px 16px;
            background: {score_color}20;
            color: {score_color};
            border-radius: 20px;
            font-weight: 600;
            font-size: 14px;
            margin-bottom: 16px;
        }}

        .score-description {{
            color: var(--gray-600);
            font-size: 14px;
            line-height: 1.6;
        }}

        .card {{
            background: white;
            border-radius: 16px;
            padding: 24px;
            margin-bottom: 24px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        }}

        .card-header {{
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 20px;
            padding-bottom: 16px;
            border-bottom: 1px solid var(--gray-200);
        }}

        .card-icon {{
            width: 40px;
            height: 40px;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
        }}

        .card-icon.sheets {{ background: #dbeafe; }}
        .card-icon.critical {{ background: #fee2e2; }}
        .card-icon.warnings {{ background: #fef3c7; }}
        .card-icon.recommendations {{ background: #d1fae5; }}

        .card-title {{
            font-size: 18px;
            font-weight: 600;
            color: var(--gray-900);
        }}

        .card-count {{
            margin-left: auto;
            background: var(--gray-100);
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 13px;
            color: var(--gray-600);
        }}

        .sheet-score {{
            display: flex;
            align-items: center;
            gap: 16px;
            padding: 12px 0;
            border-bottom: 1px solid var(--gray-100);
        }}

        .sheet-score:last-child {{
            border-bottom: none;
        }}

        .sheet-name {{
            width: 200px;
            font-weight: 500;
            color: var(--gray-700);
            font-size: 14px;
        }}

        .score-bar-container {{
            flex: 1;
            height: 8px;
            background: var(--gray-200);
            border-radius: 4px;
            overflow: hidden;
        }}

        .score-bar {{
            height: 100%;
            border-radius: 4px;
            transition: width 0.5s ease;
        }}

        .score-value {{
            width: 50px;
            text-align: right;
            font-weight: 600;
            font-size: 14px;
            color: var(--gray-700);
        }}

        .issue-item {{
            display: flex;
            align-items: flex-start;
            gap: 12px;
            padding: 12px 16px;
            background: #fef2f2;
            border-radius: 8px;
            margin-bottom: 8px;
            font-size: 14px;
            color: var(--gray-700);
        }}

        .issue-icon {{
            color: var(--danger);
            font-size: 16px;
        }}

        .warning-list {{
            list-style: none;
        }}

        .warning-list li {{
            padding: 10px 16px;
            background: #fffbeb;
            border-radius: 8px;
            margin-bottom: 8px;
            font-size: 14px;
            color: var(--gray-700);
            border-left: 3px solid var(--warning);
        }}

        .recommendation-item {{
            display: flex;
            align-items: flex-start;
            gap: 16px;
            padding: 16px;
            background: var(--gray-50);
            border-radius: 8px;
            margin-bottom: 8px;
        }}

        .rec-number {{
            width: 28px;
            height: 28px;
            background: var(--success);
            color: white;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 600;
            font-size: 14px;
            flex-shrink: 0;
        }}

        .rec-text {{
            font-size: 14px;
            color: var(--gray-700);
            line-height: 1.5;
        }}

        .no-issues {{
            padding: 24px;
            text-align: center;
            color: var(--gray-600);
            font-style: italic;
        }}

        .more-items {{
            color: var(--gray-500);
            font-style: italic;
            font-size: 13px;
        }}

        .footer {{
            text-align: center;
            padding: 24px;
            color: rgba(255,255,255,0.8);
            font-size: 13px;
        }}

        .footer a {{
            color: white;
            text-decoration: none;
        }}

        /* Recommendation Card Styles */
        .recommendation-card {{
            border: 2px solid #667eea;
            background: linear-gradient(to bottom right, white, #f8faff);
        }}

        .recommendation-hero {{
            display: flex;
            gap: 32px;
            padding: 24px;
            background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%);
            border-radius: 12px;
            margin-bottom: 20px;
        }}

        .target-system {{
            flex: 1;
        }}

        .target-label {{
            font-size: 12px;
            color: var(--gray-600);
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 8px;
        }}

        .target-name {{
            font-size: 28px;
            font-weight: 700;
            color: #667eea;
            line-height: 1.2;
        }}

        .recommendation-meta {{
            display: flex;
            flex-direction: column;
            gap: 12px;
        }}

        .meta-item {{
            display: flex;
            flex-direction: column;
            gap: 4px;
        }}

        .meta-label {{
            font-size: 11px;
            color: var(--gray-600);
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .meta-value {{
            font-size: 14px;
            font-weight: 600;
            color: var(--gray-800);
        }}

        .confidence-badge {{
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 600;
        }}

        .complexity-badge {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 13px;
            font-weight: 600;
        }}

        .rationale-section {{
            margin-bottom: 16px;
        }}

        .rationale-label {{
            font-size: 12px;
            color: var(--gray-600);
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 8px;
        }}

        .rationale-text {{
            font-size: 14px;
            color: var(--gray-700);
            line-height: 1.6;
        }}

        .considerations-section {{
            padding-top: 16px;
            border-top: 1px solid var(--gray-200);
        }}

        .considerations-label {{
            font-size: 12px;
            color: var(--gray-600);
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 12px;
        }}

        .considerations-list {{
            list-style: none;
            padding: 0;
        }}

        .considerations-list li {{
            padding: 8px 12px;
            background: var(--gray-50);
            border-radius: 6px;
            margin-bottom: 6px;
            font-size: 13px;
            color: var(--gray-700);
            border-left: 3px solid #667eea;
        }}

        /* AI Readiness Analysis Styles */
        .ai-readiness-card {{
            border: 2px solid #f5576c;
            background: linear-gradient(to bottom right, white, #fff5f5);
        }}

        .ai-score-badge {{
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 600;
        }}

        .ai-intro {{
            margin-bottom: 20px;
        }}

        .ai-intro h3 {{
            font-size: 16px;
            color: var(--gray-800);
            margin-bottom: 8px;
        }}

        .ai-intro p {{
            font-size: 14px;
            color: var(--gray-600);
            line-height: 1.5;
        }}

        .ai-issues-grid {{
            display: grid;
            gap: 12px;
            margin-bottom: 20px;
        }}

        .ai-issue-item {{
            display: flex;
            gap: 12px;
            padding: 16px;
            background: var(--gray-50);
            border-radius: 10px;
            border-left: 3px solid #f5576c;
        }}

        .ai-issue-icon {{
            font-size: 24px;
            flex-shrink: 0;
        }}

        .ai-issue-content {{
            flex: 1;
        }}

        .ai-issue-category {{
            font-size: 14px;
            font-weight: 600;
            color: var(--gray-800);
            margin-bottom: 4px;
        }}

        .ai-issue-description {{
            font-size: 13px;
            color: var(--gray-600);
            line-height: 1.5;
        }}

        .ai-examples {{
            margin-top: 8px;
            font-size: 12px;
            color: var(--gray-500);
            font-family: monospace;
            background: var(--gray-100);
            padding: 6px 10px;
            border-radius: 4px;
        }}

        .ai-impacts-section {{
            padding-top: 16px;
            border-top: 1px solid var(--gray-200);
        }}

        .ai-impacts-section h4 {{
            font-size: 14px;
            color: var(--gray-700);
            margin-bottom: 12px;
        }}

        .ai-impacts-list {{
            list-style: none;
            padding: 0;
        }}

        .ai-impacts-list li {{
            padding: 10px 14px;
            background: #fef2f2;
            border-radius: 6px;
            margin-bottom: 8px;
            font-size: 13px;
            color: var(--gray-700);
            line-height: 1.5;
            position: relative;
            padding-left: 28px;
        }}

        .ai-impacts-list li::before {{
            content: "→";
            position: absolute;
            left: 10px;
            color: #f5576c;
            font-weight: bold;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="header-top">
                <div class="logo">
                    <div class="logo-icon">E</div>
                    <div>
                        <div class="logo-text">EIMR</div>
                        <div class="logo-subtitle">Data Quality Report</div>
                    </div>
                </div>
                <div class="timestamp">
                    Generated: {datetime.now().strftime("%B %d, %Y at %H:%M")}
                </div>
            </div>

            <div class="score-section">
                <div class="score-circle">
                    <svg viewBox="0 0 140 140">
                        <circle class="score-circle-bg" cx="70" cy="70" r="60"/>
                        <circle class="score-circle-fill" cx="70" cy="70" r="60"/>
                    </svg>
                    <div class="score-value-container">
                        <div class="score-percentage">{report.overall_score:.0%}</div>
                        <div class="score-label">Quality</div>
                    </div>
                </div>
                <div class="score-details">
                    <div class="score-status">
                        <span>{score_icon}</span>
                        <span>{score_status}</span>
                    </div>
                    <p class="score-description">
                        This report analyzes {len(report.sheet_scores)} sheet(s) across your workbook.
                        {'Your data quality is excellent and ready for migration.' if report.overall_score >= 0.8 else 'Some data quality improvements are recommended before migration.' if report.overall_score >= 0.6 else 'Significant data quality issues need to be addressed before migration.'}
                    </p>
                </div>
            </div>
        </div>

        {recommendation_html}

        <div class="card">
            <div class="card-header">
                <div class="card-icon sheets">📊</div>
                <div class="card-title">Sheet Quality Scores</div>
                <div class="card-count">{len(report.sheet_scores)} sheets</div>
            </div>
            {sheet_bars_html}
        </div>

        <div class="card">
            <div class="card-header">
                <div class="card-icon critical">🚨</div>
                <div class="card-title">Critical Issues</div>
                <div class="card-count">{len(report.critical_issues)} issues</div>
            </div>
            {critical_html}
        </div>

        <div class="card">
            <div class="card-header">
                <div class="card-icon warnings">⚠️</div>
                <div class="card-title">Warnings</div>
                <div class="card-count">{len(report.warnings)} warnings</div>
            </div>
            <ul class="warning-list">
                {warnings_html}
            </ul>
        </div>

        <div class="card">
            <div class="card-header">
                <div class="card-icon recommendations">💡</div>
                <div class="card-title">Recommendations</div>
                <div class="card-count">{len(report.recommendations)} items</div>
            </div>
            {recommendations_html}
        </div>

        {ai_analysis_html}

        <div class="footer">
            Generated by <strong>Excel Intake Modernization Recommender (EIMR)</strong>
        </div>
    </div>
</body>
</html>"""

        return html
