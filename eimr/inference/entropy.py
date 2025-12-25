"""
Quality scoring and entropy calculation.

Calculates comprehensive quality metrics for columns.
"""

import pandas as pd
import numpy as np
from scipy.stats import entropy as scipy_entropy
from typing import Dict
import logging

from ..models.types import ColumnProfile, QualityScore

logger = logging.getLogger(__name__)


class QualityScorer:
    """Calculate quality scores for columns."""

    def __init__(self):
        """Initialize quality scorer."""
        # Configurable weights
        self.weights = {
            'completeness': 0.4,
            'uniqueness': 0.2,
            'validity': 0.3,
            'entropy': 0.1
        }

    def calculate_quality_scores(
        self,
        profiles: list[ColumnProfile]
    ) -> Dict[str, QualityScore]:
        """
        Calculate quality scores for all columns.

        Args:
            profiles: List of column profiles

        Returns:
            Dict mapping column name to quality scores
        """
        scores = {}

        for profile in profiles:
            score = self._calculate_column_quality(profile)
            scores[profile.name] = score

        return scores

    def _calculate_column_quality(self, profile: ColumnProfile) -> QualityScore:
        """Calculate quality score for a single column."""
        # Completeness is already calculated
        completeness = profile.completeness

        # Uniqueness is already calculated
        uniqueness = profile.uniqueness

        # Validity: check data type consistency
        validity = self._calculate_validity(profile)

        # Entropy is already calculated
        entropy = profile.entropy

        # Weighted overall score (clamp to handle floating point precision)
        overall = min(1.0, (
            self.weights['completeness'] * completeness +
            self.weights['uniqueness'] * uniqueness +
            self.weights['validity'] * validity +
            self.weights['entropy'] * entropy
        ))

        return QualityScore(
            completeness=completeness,
            uniqueness=uniqueness,
            validity=validity,
            entropy=entropy,
            overall=overall
        )

    def _calculate_validity(self, profile: ColumnProfile) -> float:
        """
        Calculate validity score.

        For now, this is based on data type consistency.
        Could be extended with regex validation, range checks, etc.
        """
        # If data type is consistent, validity is 1.0
        if profile.data_type in ['integer', 'number', 'boolean', 'datetime']:
            return 1.0

        # For string types, check if sample values are reasonable length
        if profile.data_type == 'string':
            if not profile.sample_values:
                return 1.0

            text_values = [v for v in profile.sample_values if isinstance(v, str)]
            if not text_values:
                return 1.0

            # Check if any values are suspiciously long (> 10000 chars)
            max_length = max(len(v) for v in text_values)
            if max_length > 10000:
                return 0.8

            return 1.0

        # Mixed types get lower validity
        if profile.data_type == 'mixed':
            return 0.5

        return 1.0
