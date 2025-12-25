"""
Excel Intake Modernization Recommender (EIMR)

AI-assisted tool for analyzing Excel intake forms and recommending
modern structured replacements.
"""

__version__ = "0.1.0"

from .main import EIMRPipeline
from .config import EIMRConfig

__all__ = ["EIMRPipeline", "EIMRConfig"]
