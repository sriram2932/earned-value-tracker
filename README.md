# earned-value-tracker

On site, the question is always the same: are we over budget, behind schedule, or both? This answers it from one CSV. It computes earned value management (EVM) metrics for a construction project: planned value, earned value, actual cost, cost and schedule variance, CPI, SPI, estimate at completion (EAC), estimate to complete (ETC), variance at completion (VAC) and the to-complete performance index (TCPI). It prints a plain text status report or JSON, and flags the activities that are over budget or behind schedule.

## What it does

- Reads activities from a CSV with columns `activity`, `pv`, `ev`,
  `ac` and `bac`.
- Computes project totals and the standard EVM indices.
- Forecasts the final cost (EAC) by assuming the current CPI
  continues, and reports the performance still needed to finish on
  budget (TCPI).
- Lists every activity with its own CPI and SPI, and flags the ones
  that need attention, worst first.

## Quick start

Requires Python 3.10 or later. No third party packages are needed.

```bash
python3 -m earned_value_tracker examples/single-storey-house.csv
```

For JSON output:

```bash
python3 -m earned_value_tracker examples/single-storey-house.csv --json
```

To save the report to a file:

```bash
python3 -m earned_value_tracker examples/single-storey-house.csv --output report.txt
```

## Input format

One row per activity. Values are in the project currency.

```csv
activity,pv,ev,ac,bac
Foundations and footings,45000,45000,48200,45000
Structural frame and roof,98000,86000,92400,98000
```

- `pv` is the planned value: the budgeted cost of the work scheduled
  to date.
- `ev` is the earned value: the budgeted cost of the work actually
  done.
- `ac` is the actual cost incurred for that work.
- `bac` is the budget at completion: the total budget for the
  activity.

Blank values count as zero. The sample file
`examples/single-storey-house.csv` is a single storey house project
with eight activities and a total budget of $321,000.

## Example output

```
Earned Value Status Report
==========================

Project totals
  Planned value (PV):         $321,000.00
  Earned value (EV):          $242,500.00
  Actual cost (AC):           $258,700.00
  Budget at completion (BAC): $321,000.00

Variances
  Cost variance (EV - AC):     -$16,200.00
  Schedule variance (EV - PV): -$78,500.00

Performance indices
  CPI: 0.94 (slightly over budget)
  SPI: 0.76 (behind schedule)

Forecast
  Estimate at completion (EAC): $342,444.12
  Estimate to complete (ETC):   $83,744.12
  Variance at completion (VAC): -$21,444.12
  TCPI to finish on budget:     1.26

Progress: 75.5% complete, 80.6% of budget spent
```

## How to read the numbers

- CPI below 1.0 means the work is costing more than budgeted.
  Above 1.0 means it is costing less.
- SPI below 1.0 means less work is done than planned. Above 1.0
  means the project is ahead of schedule.
- EAC is the forecast final cost if the current cost performance
  continues. VAC is the difference between the original budget and
  that forecast, so a negative VAC is a forecast overrun.
- TCPI above 1.0 means the remaining work has to be done more
  efficiently than planned to finish within the original budget.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Scope note

This is a learning and portfolio project. It implements the standard
textbook EVM formulas for a single reporting date, with no schedule
network, no resource loading and no multi-period tracking. The sample
data is illustrative, not a real project, and the figures are in
dollars as an example currency only.
