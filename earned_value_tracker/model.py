"""Core earned value data model and calculations."""

import csv
from dataclasses import dataclass, field


@dataclass
class Activity:
    """One work package with its earned value figures to date."""

    name: str
    pv: float  # Planned value: budgeted cost of work scheduled
    ev: float  # Earned value: budgeted cost of work performed
    ac: float  # Actual cost: cost incurred for the work performed
    bac: float  # Budget at completion: total budget for this activity

    @property
    def cost_variance(self) -> float:
        """EV minus AC. Negative means over budget."""
        return self.ev - self.ac

    @property
    def schedule_variance(self) -> float:
        """EV minus PV. Negative means behind schedule."""
        return self.ev - self.pv

    @property
    def cpi(self) -> float | None:
        """Cost performance index. Below 1.0 means over budget."""
        if self.ac == 0:
            return None
        return self.ev / self.ac

    @property
    def spi(self) -> float | None:
        """Schedule performance index. Below 1.0 means behind schedule."""
        if self.pv == 0:
            return None
        return self.ev / self.pv

    @property
    def percent_complete(self) -> float | None:
        """Earned value as a share of the activity budget."""
        if self.bac == 0:
            return None
        return self.ev / self.bac

    @property
    def percent_spent(self) -> float | None:
        """Actual cost as a share of the activity budget."""
        if self.bac == 0:
            return None
        return self.ac / self.bac


@dataclass
class ProjectMetrics:
    """Project level earned value metrics, computed from all activities."""

    activities: list[Activity] = field(default_factory=list)

    @property
    def pv(self) -> float:
        return sum(a.pv for a in self.activities)

    @property
    def ev(self) -> float:
        return sum(a.ev for a in self.activities)

    @property
    def ac(self) -> float:
        return sum(a.ac for a in self.activities)

    @property
    def bac(self) -> float:
        return sum(a.bac for a in self.activities)

    @property
    def cost_variance(self) -> float:
        return self.ev - self.ac

    @property
    def schedule_variance(self) -> float:
        return self.ev - self.pv

    @property
    def cpi(self) -> float | None:
        if self.ac == 0:
            return None
        return self.ev / self.ac

    @property
    def spi(self) -> float | None:
        if self.pv == 0:
            return None
        return self.ev / self.pv

    @property
    def eac(self) -> float | None:
        """Estimate at completion, assuming current CPI continues.

        EAC = BAC / CPI. Returns None when CPI cannot be computed.
        """
        if self.cpi is None or self.cpi == 0:
            return None
        return self.bac / self.cpi

    @property
    def etc(self) -> float | None:
        """Estimate to complete: the cost still needed to finish."""
        if self.eac is None:
            return None
        return self.eac - self.ac

    @property
    def vac(self) -> float | None:
        """Variance at completion: BAC minus EAC. Negative means overrun."""
        if self.eac is None:
            return None
        return self.bac - self.eac

    @property
    def tcpi(self) -> float | None:
        """To-complete performance index: the CPI needed from now on
        to finish within the original budget."""
        remaining_budget = self.bac - self.ac
        if remaining_budget == 0:
            return None
        return (self.bac - self.ev) / remaining_budget

    @property
    def percent_complete(self) -> float | None:
        if self.bac == 0:
            return None
        return self.ev / self.bac

    @property
    def percent_spent(self) -> float | None:
        if self.bac == 0:
            return None
        return self.ac / self.bac

    @property
    def cost_status(self) -> str:
        if self.cpi is None:
            return "unknown"
        if self.cpi >= 1.0:
            return "on or under budget"
        if self.cpi >= 0.9:
            return "slightly over budget"
        return "over budget"

    @property
    def schedule_status(self) -> str:
        if self.spi is None:
            return "unknown"
        if self.spi >= 1.0:
            return "on or ahead of schedule"
        if self.spi >= 0.9:
            return "slightly behind schedule"
        return "behind schedule"

    def flagged_activities(self) -> list[Activity]:
        """Activities over budget or behind schedule, worst first."""
        flagged = [
            a
            for a in self.activities
            if (a.cpi is not None and a.cpi < 1.0)
            or (a.spi is not None and a.spi < 1.0)
        ]
        return sorted(
            flagged,
            key=lambda a: min(
                a.cpi if a.cpi is not None else 1.0,
                a.spi if a.spi is not None else 1.0,
            ),
        )


def compute_metrics(activities: list[Activity]) -> ProjectMetrics:
    """Build project level metrics from a list of activities."""
    return ProjectMetrics(activities=activities)


def load_activities(path: str) -> list[Activity]:
    """Load activities from a CSV file.

    Expected columns: activity, pv, ev, ac, bac. The header row is
    required. Values are read as numbers; blank values count as zero.
    """
    activities: list[Activity] = []
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {"activity", "pv", "ev", "ac", "bac"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(
                "CSV is missing required column(s): "
                + ", ".join(sorted(missing))
            )
        for row_number, row in enumerate(reader, start=2):
            try:
                activities.append(
                    Activity(
                        name=(row["activity"] or "").strip(),
                        pv=_number(row.get("pv"), "pv", row_number),
                        ev=_number(row.get("ev"), "ev", row_number),
                        ac=_number(row.get("ac"), "ac", row_number),
                        bac=_number(row.get("bac"), "bac", row_number),
                    )
                )
            except ValueError as exc:
                raise ValueError(f"Row {row_number}: {exc}") from exc
    if not activities:
        raise ValueError("CSV contains no activity rows.")
    return activities


def _number(raw: str | None, column: str, row_number: int) -> float:
    if raw is None or raw.strip() == "":
        return 0.0
    try:
        return float(raw)
    except ValueError:
        raise ValueError(
            f"column '{column}' is not a number: {raw!r}"
        ) from None
