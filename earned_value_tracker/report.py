"""Plain text and JSON status reports for earned value metrics."""

import json

from .model import ProjectMetrics

MONEY = "${:,.2f}"


def _fmt(value: float | None, fmt: str = "{:.2f}") -> str:
    if value is None:
        return "n/a"
    return fmt.format(value)


def _money(value: float | None) -> str:
    if value is None:
        return "n/a"
    return MONEY.format(value)


def render_text(metrics: ProjectMetrics, title: str = "Earned Value Status Report") -> str:
    """Render a readable plain text status report."""
    lines: list[str] = []
    lines.append(title)
    lines.append("=" * len(title))
    lines.append("")
    lines.append("Project totals")
    lines.append(f"  Planned value (PV):         {_money(metrics.pv)}")
    lines.append(f"  Earned value (EV):          {_money(metrics.ev)}")
    lines.append(f"  Actual cost (AC):           {_money(metrics.ac)}")
    lines.append(f"  Budget at completion (BAC): {_money(metrics.bac)}")
    lines.append("")
    lines.append("Variances")
    lines.append(
        f"  Cost variance (EV - AC):     {_money(metrics.cost_variance)}"
    )
    lines.append(
        f"  Schedule variance (EV - PV): {_money(metrics.schedule_variance)}"
    )
    lines.append("")
    lines.append("Performance indices")
    lines.append(f"  CPI: {_fmt(metrics.cpi)} ({metrics.cost_status})")
    lines.append(f"  SPI: {_fmt(metrics.spi)} ({metrics.schedule_status})")
    lines.append("")
    lines.append("Forecast")
    lines.append(f"  Estimate at completion (EAC): {_money(metrics.eac)}")
    lines.append(f"  Estimate to complete (ETC):   {_money(metrics.etc)}")
    lines.append(f"  Variance at completion (VAC): {_money(metrics.vac)}")
    lines.append(f"  TCPI to finish on budget:     {_fmt(metrics.tcpi)}")
    lines.append("")
    if metrics.percent_complete is not None:
        lines.append(
            f"Progress: {metrics.percent_complete:.1%} complete, "
            f"{metrics.percent_spent:.1%} of budget spent"
        )
        lines.append("")
    lines.append("Activity detail")
    header = (
        f"  {'Activity':<28} {'PV':>12} {'EV':>12} {'AC':>12} "
        f"{'CPI':>6} {'SPI':>6}"
    )
    lines.append(header)
    lines.append("  " + "-" * (len(header) - 2))
    for activity in metrics.activities:
        lines.append(
            f"  {activity.name[:28]:<28} "
            f"{activity.pv:>12,.2f} {activity.ev:>12,.2f} "
            f"{activity.ac:>12,.2f} "
            f"{_fmt(activity.cpi):>6} {_fmt(activity.spi):>6}"
        )
    flagged = metrics.flagged_activities()
    if flagged:
        lines.append("")
        lines.append("Flagged activities (over budget or behind schedule)")
        for activity in flagged:
            problems = []
            if activity.cpi is not None and activity.cpi < 1.0:
                problems.append(f"CPI {activity.cpi:.2f}")
            if activity.spi is not None and activity.spi < 1.0:
                problems.append(f"SPI {activity.spi:.2f}")
            lines.append(f"  - {activity.name}: {', '.join(problems)}")
    return "\n".join(lines) + "\n"


def render_json(metrics: ProjectMetrics) -> str:
    """Render the same metrics as a JSON document."""
    data = {
        "totals": {
            "pv": metrics.pv,
            "ev": metrics.ev,
            "ac": metrics.ac,
            "bac": metrics.bac,
        },
        "variances": {
            "cost_variance": metrics.cost_variance,
            "schedule_variance": metrics.schedule_variance,
        },
        "indices": {
            "cpi": metrics.cpi,
            "spi": metrics.spi,
            "tcpi": metrics.tcpi,
        },
        "forecast": {
            "eac": metrics.eac,
            "etc": metrics.etc,
            "vac": metrics.vac,
        },
        "status": {
            "cost": metrics.cost_status,
            "schedule": metrics.schedule_status,
            "percent_complete": metrics.percent_complete,
            "percent_spent": metrics.percent_spent,
        },
        "activities": [
            {
                "name": a.name,
                "pv": a.pv,
                "ev": a.ev,
                "ac": a.ac,
                "bac": a.bac,
                "cpi": a.cpi,
                "spi": a.spi,
                "cost_variance": a.cost_variance,
                "schedule_variance": a.schedule_variance,
            }
            for a in metrics.activities
        ],
    }
    return json.dumps(data, indent=2) + "\n"
