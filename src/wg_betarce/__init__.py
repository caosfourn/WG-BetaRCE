"""WG-BetaRCE for continuous, preprocessed binary classification."""
from .core import WGBetaRCE, Result, history_cost, shift, lower_bound

__version__ = "1.0.0"
__all__ = ["WGBetaRCE", "Result", "history_cost", "shift", "lower_bound"]
