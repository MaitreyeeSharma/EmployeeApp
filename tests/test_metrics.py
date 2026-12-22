import pandas as pd
import pytest

from workforce.metrics import (
    CONVERSION_COLUMN,
    headcount,
    monthly_workforce,
    previous_period,
    recruitment_metrics,
    workforce_metrics,
)


@pytest.mark.parametrize(
    ("when", "expected"),
    [
        ("2022-12-31", 0),
        ("2023-01-01", 1),
        ("2023-06-01", 2),
        ("2024-01-05", 3),
        ("2024-01-09", 3),
        ("2024-01-10", 2),
    ],
)
def test_headcount_boundaries(employees: pd.DataFrame, when: str, expected: int) -> None:
    assert headcount(employees, when) == expected


def test_exit_date_excluded_from_headcount(employees: pd.DataFrame) -> None:
    assert headcount(employees, "2024-01-10") == 2


def test_period_movements_reconcile(employees: pd.DataFrame) -> None:
    result = workforce_metrics(employees, "2024-01-01", "2024-01-31")

    assert (result.opening, result.closing, result.hires, result.exits) == (2, 2, 1, 1)
    assert result.attrition_pct == 50
    assert result.net_movement == result.closing - result.opening


def test_empty_workforce_has_undefined_attrition(employees: pd.DataFrame) -> None:
    assert workforce_metrics(employees.iloc[:0], "2024-01-01", "2024-01-31").attrition_pct is None


def test_workforce_metrics_rejects_inverted_period(employees: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="before end date"):
        workforce_metrics(employees, "2024-02-01", "2024-01-01")


def test_recruitment_metrics_rejects_inverted_period(applications: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="before end date"):
        recruitment_metrics(applications, "2024-02-01", "2024-01-01")


def test_partial_period_months_are_clipped(employees: pd.DataFrame) -> None:
    monthly = monthly_workforce(employees, "2024-01-15", "2024-02-05")

    assert len(monthly) == 2
    assert monthly["Month"].tolist() == [pd.Timestamp("2024-01-31"), pd.Timestamp("2024-02-05")]
    assert monthly["Headcount"].tolist() == [2, 2]
    assert monthly["Hires"].sum() == 0


def test_previous_period_has_equal_length() -> None:
    start, end = previous_period("2024-02-01", "2024-02-10")

    assert (start, end) == (pd.Timestamp("2024-01-22"), pd.Timestamp("2024-01-31"))


def test_cohort_censoring(applications: pd.DataFrame) -> None:
    funnel, summary = recruitment_metrics(applications, "2024-01-01", "2024-01-31")

    assert funnel["Count"].tolist() == [2, 2, 1, 1, 1, 0]
    assert summary["median_time_to_hire_days"] is None


def test_stage_conversion(applications: pd.DataFrame) -> None:
    funnel, _ = recruitment_metrics(applications, "2024-01-01", "2024-01-31")
    conversion = funnel[CONVERSION_COLUMN]

    assert pd.isna(conversion.iloc[0])
    assert conversion.iloc[1:].tolist() == [100.0, 50.0, 100.0, 100.0, 0.0]


def test_median_time_to_hire(applications: pd.DataFrame) -> None:
    _, summary = recruitment_metrics(applications, "2024-01-01", "2024-02-29")

    assert summary["median_time_to_hire_days"] == 31
    assert summary["offer_acceptance_pct"] == 100
    assert (summary["applications"], summary["offers"], summary["hired"]) == (2, 1, 1)


def test_no_offers_gives_undefined_acceptance(applications: pd.DataFrame) -> None:
    _, summary = recruitment_metrics(applications, "2025-01-01", "2025-01-31")

    assert summary["applications"] == 0
    assert summary["offer_acceptance_pct"] is None
