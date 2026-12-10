"""commit-streak-badge: GitHub contribution streak SVG cards."""
from .streak import compute_stats, demo_days, demo_stats, validate_username
from .svg import render_card, render_error

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "compute_stats",
    "demo_days",
    "demo_stats",
    "render_card",
    "render_error",
    "validate_username",
]
