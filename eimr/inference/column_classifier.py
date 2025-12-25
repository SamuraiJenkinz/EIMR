"""
Column semantic classification.

Detects column types like Status, Owner, Due Date, Evidence, etc.
"""

import pandas as pd
import re
from typing import Dict, List, Optional
import logging

from ..models.types import ColumnProfile

logger = logging.getLogger(__name__)


class ColumnClassifier:
    """Classify column semantics based on name and content."""

    # Semantic patterns mapped to valid semantic types
    PATTERNS = {
        "status": ["status", "state", "stage", "phase", "workflow", "priority", "severity", "urgency", "criticality", "category", "type", "classification", "tag"],
        "name": ["owner", "assignee", "assigned", "responsible", "creator", "author", "name", "title", "subject"],
        "date": ["date", "due", "deadline", "created", "updated", "timestamp"],
        "identifier": ["id", "key", "number", "code", "reference"],
        "text": ["description", "notes", "comments", "details", "evidence"],
        "email": ["email", "e-mail", "contact"],
        "phone": ["phone", "telephone", "mobile", "cell"],
        "url": ["url", "link", "website", "webpage"],
    }

    def __init__(self):
        """Initialize classifier."""
        pass

    def classify_columns(
        self,
        profiles: List[ColumnProfile]
    ) -> Dict[str, str]:
        """
        Classify columns into semantic types.

        Args:
            profiles: List of column profiles

        Returns:
            Dict mapping column name to semantic type
        """
        classifications = {}

        for profile in profiles:
            semantic_type = self._classify_column(profile)
            classifications[profile.name] = semantic_type

        return classifications

    def _classify_column(self, profile: ColumnProfile) -> str:
        """Classify a single column."""
        col_name_lower = profile.name.lower()

        # Check patterns
        for semantic_type, patterns in self.PATTERNS.items():
            if any(pattern in col_name_lower for pattern in patterns):
                return semantic_type

        # Check content patterns
        if profile.data_type == "datetime":
            return "date"

        # Check for email pattern in sample values
        if self._looks_like_email(profile.sample_values):
            return "email"

        # Check for phone pattern
        if self._looks_like_phone(profile.sample_values):
            return "phone"

        # Check for URL pattern
        if self._looks_like_url(profile.sample_values):
            return "url"

        # Check for enum/categorical (low uniqueness, high completeness)
        if profile.uniqueness < 0.1 and profile.completeness > 0.8:
            return "status"  # categorical is status-like

        # Long text fields (high average length)
        if self._looks_like_long_text(profile.sample_values):
            return "text"

        return "other"  # Default to 'other' not 'unknown'

    def _looks_like_email(self, sample_values: List) -> bool:
        """Check if values look like email addresses."""
        if not sample_values:
            return False

        email_pattern = re.compile(r'^[\w\.-]+@[\w\.-]+\.\w+$')
        matches = sum(
            1 for v in sample_values
            if isinstance(v, str) and email_pattern.match(v)
        )

        return matches / len(sample_values) > 0.5

    def _looks_like_phone(self, sample_values: List) -> bool:
        """Check if values look like phone numbers."""
        if not sample_values:
            return False

        phone_pattern = re.compile(r'^\+?[\d\s\-\(\)]+$')
        matches = sum(
            1 for v in sample_values
            if isinstance(v, str) and phone_pattern.match(v) and len(v) >= 10
        )

        return matches / len(sample_values) > 0.5

    def _looks_like_url(self, sample_values: List) -> bool:
        """Check if values look like URLs."""
        if not sample_values:
            return False

        url_pattern = re.compile(r'^https?://')
        matches = sum(
            1 for v in sample_values
            if isinstance(v, str) and url_pattern.match(v)
        )

        return matches / len(sample_values) > 0.5

    def _looks_like_long_text(self, sample_values: List) -> bool:
        """Check if values are long text fields."""
        if not sample_values:
            return False

        text_values = [v for v in sample_values if isinstance(v, str)]
        if not text_values:
            return False

        avg_length = sum(len(v) for v in text_values) / len(text_values)

        return avg_length > 100  # Average length > 100 chars

    def detect_lifecycle_states(self, df: pd.DataFrame, status_column: str) -> Optional[List[str]]:
        """
        Detect lifecycle states in a status column.

        Returns:
            List of unique states in order of appearance
        """
        if status_column not in df.columns:
            return None

        # Get unique non-null values
        states = df[status_column].dropna().unique().tolist()

        return states
