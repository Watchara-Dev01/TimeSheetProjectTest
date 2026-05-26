"""SOW Rules — pure-function deterministic rule layer.

Zero IO. Imported by the Auditor service.
Isolated for PBT (R-7) if added later.
"""

from .budget import check_budget_overrun
from .category import check_category_match
from .period import check_within_period
from .rate import check_rate_match
from .anomalies import detect_anomalies

__all__ = [
    "check_budget_overrun",
    "check_category_match",
    "check_within_period",
    "check_rate_match",
    "detect_anomalies",
]
