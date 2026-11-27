"""Earned value management for a construction project.

Reads a CSV of activities with planned value (PV), earned value (EV),
actual cost (AC) and budget at completion (BAC), then computes the
standard earned value metrics: cost variance, schedule variance, CPI,
SPI, estimate at completion (EAC), estimate to complete (ETC), variance
at completion (VAC) and to-complete performance index (TCPI).
"""

from .model import Activity, ProjectMetrics, compute_metrics, load_activities

__all__ = ["Activity", "ProjectMetrics", "compute_metrics", "load_activities"]

__version__ = "1.0.0"
