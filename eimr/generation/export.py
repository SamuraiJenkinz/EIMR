"""
Data export to CSV and Parquet formats.

Exports cleaned data from Excel sheets.
"""

import pandas as pd
from pathlib import Path
import logging
from typing import Dict

logger = logging.getLogger(__name__)


class DataExporter:
    """Export data to various formats."""

    def __init__(self):
        """Initialize exporter."""
        pass

    def export_to_csv(
        self,
        dataframes: Dict[str, pd.DataFrame],
        output_dir: str | Path
    ) -> Dict[str, str]:
        """
        Export DataFrames to CSV files.

        Args:
            dataframes: Dict mapping sheet name to DataFrame
            output_dir: Output directory path

        Returns:
            Dict mapping sheet name to output file path
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        exported = {}

        for sheet_name, df in dataframes.items():
            # Sanitize filename
            safe_name = self._sanitize_filename(sheet_name)
            output_path = output_dir / f"{safe_name}.csv"

            logger.info(f"Exporting {sheet_name} to CSV: {output_path}")

            # Export
            df.to_csv(output_path, index=False)

            exported[sheet_name] = str(output_path)

        return exported

    def export_to_parquet(
        self,
        dataframes: Dict[str, pd.DataFrame],
        output_dir: str | Path
    ) -> Dict[str, str]:
        """
        Export DataFrames to Parquet files.

        Args:
            dataframes: Dict mapping sheet name to DataFrame
            output_dir: Output directory path

        Returns:
            Dict mapping sheet name to output file path
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        exported = {}

        for sheet_name, df in dataframes.items():
            # Sanitize filename
            safe_name = self._sanitize_filename(sheet_name)
            output_path = output_dir / f"{safe_name}.parquet"

            logger.info(f"Exporting {sheet_name} to Parquet: {output_path}")

            # Convert object columns to string to handle mixed types
            df_clean = df.copy()
            for col in df_clean.columns:
                if df_clean[col].dtype == 'object':
                    df_clean[col] = df_clean[col].astype(str).replace('nan', '')

            # Export with optimal settings
            try:
                df_clean.to_parquet(
                    output_path,
                    engine='pyarrow',
                    compression='snappy',
                    index=False
                )
            except Exception as e:
                logger.warning(f"Parquet export failed for {sheet_name}: {e}. Skipping.")
                continue

            exported[sheet_name] = str(output_path)

        return exported

    def _sanitize_filename(self, name: str) -> str:
        """Sanitize name for filename."""
        import re

        # Replace special characters with underscores
        sanitized = re.sub(r'[^\w\s-]', '_', name)
        sanitized = re.sub(r'[\s]+', '_', sanitized)
        sanitized = sanitized.strip('_')

        return sanitized or 'unnamed'
