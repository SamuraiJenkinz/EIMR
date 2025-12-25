"""
Excel file parsing with merged cell handling.

Uses pandas for data loading and openpyxl for structural inspection.
"""

import pandas as pd
from openpyxl import load_workbook
from pathlib import Path
from typing import Dict, List, Tuple
import logging

from ..models.types import ProfiledWorkbook, SheetMetadata, ColumnProfile

logger = logging.getLogger(__name__)


class ExcelParser:
    """Parse Excel files with structural metadata extraction."""

    def __init__(self, file_path: str):
        """Initialize parser with file path."""
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"Excel file not found: {file_path}")

        if self.file_path.suffix.lower() not in ['.xlsx', '.xlsm']:
            raise ValueError(f"Unsupported file format: {self.file_path.suffix}")

    def parse(self) -> ProfiledWorkbook:
        """
        Parse Excel file and return profiled workbook.

        Returns:
            ProfiledWorkbook with metadata and column profiles
        """
        logger.info(f"Parsing Excel file: {self.file_path}")

        # Load all sheets with pandas
        all_sheets = pd.read_excel(self.file_path, sheet_name=None)

        # Load with openpyxl for structural inspection
        wb_openpyxl = load_workbook(self.file_path, data_only=True)

        sheets_metadata = {}
        column_profiles = {}

        for sheet_name, df in all_sheets.items():
            logger.info(f"Processing sheet: {sheet_name}")

            # Get openpyxl worksheet
            ws = wb_openpyxl[sheet_name] if sheet_name in wb_openpyxl.sheetnames else None

            # Extract sheet metadata
            metadata = self._profile_sheet(df, ws)
            sheets_metadata[sheet_name] = metadata

            # Profile columns
            profiles = self._profile_columns(df)
            column_profiles[sheet_name] = profiles

        wb_openpyxl.close()

        return ProfiledWorkbook(
            file_path=str(self.file_path),
            file_size_bytes=self.file_path.stat().st_size,
            sheet_count=len(all_sheets),
            sheets=sheets_metadata,
            column_profiles=column_profiles
        )

    def _profile_sheet(self, df: pd.DataFrame, ws) -> SheetMetadata:
        """Profile a single sheet."""
        # Calculate sparsity
        total_cells = df.shape[0] * df.shape[1]
        null_cells = df.isna().sum().sum()
        sparsity = null_cells / total_cells if total_cells > 0 else 0.0

        # Detect merged cells
        merged_ranges = []
        has_formulas = False

        if ws is not None:
            # Get merged cell ranges
            for merged_cell in ws.merged_cells:
                merged_ranges.append(str(merged_cell))

            # Check for formulas (sample first few rows)
            for row in ws.iter_rows(max_row=min(10, ws.max_row)):
                for cell in row:
                    if hasattr(cell, 'value') and isinstance(cell.value, str):
                        if cell.value.startswith('='):
                            has_formulas = True
                            break
                if has_formulas:
                    break

        return SheetMetadata(
            name=ws.title if ws else "Unknown",
            row_count=len(df),
            column_count=len(df.columns),
            merged_cells=merged_ranges,
            has_formulas=has_formulas,
            sparsity=float(sparsity)
        )

    def _profile_columns(self, df: pd.DataFrame) -> List[ColumnProfile]:
        """Profile all columns in a DataFrame."""
        profiles = []

        for col_name in df.columns:
            series = df[col_name]
            total = len(series)

            # Calculate basic statistics
            null_count = int(series.isna().sum())
            completeness = 1.0 - (null_count / total) if total > 0 else 0.0

            unique_count = int(series.nunique())
            uniqueness = unique_count / total if total > 0 else 0.0

            # Infer data type
            dtype_str = self._infer_column_type(series)

            # Get sample values (non-null)
            sample_values = series.dropna().head(5).tolist()

            # Entropy calculation (normalized)
            entropy = self._calculate_entropy(series)

            profile = ColumnProfile(
                name=str(col_name),
                data_type=dtype_str,
                completeness=completeness,
                uniqueness=uniqueness,
                entropy=entropy,
                sample_values=sample_values,
                null_count=null_count,
                unique_count=unique_count
            )

            profiles.append(profile)

        return profiles

    def _infer_column_type(self, series: pd.Series) -> str:
        """Infer column data type."""
        # Check pandas dtype first
        if pd.api.types.is_integer_dtype(series):
            return "integer"
        elif pd.api.types.is_float_dtype(series):
            return "number"
        elif pd.api.types.is_bool_dtype(series):
            return "boolean"
        elif pd.api.types.is_datetime64_any_dtype(series):
            return "datetime"

        # For object dtype, try to infer more specific type
        non_null = series.dropna()
        if len(non_null) == 0:
            return "null"

        # Check if all values are strings
        if all(isinstance(v, str) for v in non_null):
            return "string"

        return "mixed"

    def _calculate_entropy(self, series: pd.Series) -> float:
        """
        Calculate normalized entropy for a series.

        Returns value between 0 (all same) and 1 (maximum diversity).
        """
        import numpy as np
        from scipy.stats import entropy as scipy_entropy

        # Get value counts
        value_counts = series.value_counts(normalize=True, dropna=True)

        if len(value_counts) <= 1:
            return 0.0

        # Calculate entropy
        ent = scipy_entropy(value_counts)

        # Normalize by maximum possible entropy
        max_entropy = np.log(len(value_counts))

        normalized = ent / max_entropy if max_entropy > 0 else 0.0

        return float(min(1.0, max(0.0, normalized)))

    def get_dataframes(self) -> Dict[str, pd.DataFrame]:
        """Get raw DataFrames for all sheets."""
        return pd.read_excel(self.file_path, sheet_name=None)
