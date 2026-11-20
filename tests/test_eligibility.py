from datetime import date
from types import SimpleNamespace

import pytest

from app.ai.eligibility import (
    _calculate_requirement_period_utilization,
    check_employee_eligibility,
)


def make_allocation(
    percentage: float,
    start_date: date | None,
    end_date: date | None,
    status: str = "active",
):
    return SimpleNamespace(
        allocation_percentage=percentage,
        start_date=start_date,
        end_date=end_date,
        status=status,
    )


def make_employee(allocations):
    return SimpleNamespace(
        status="active",
        skills=[],
        certifications=[],
        allocations=allocations,
        experience_years=5.0,
        availability_status="available",
    )


def make_requirement(
    start_date: date | None = None,
    end_date: date | None = None,
):
    return SimpleNamespace(
        start_date=start_date,
        end_date=end_date,
        required_skills=[],
        required_proficiency=None,
        required_experience=0.0,
        required_certifications=[],
    )


def test_open_ended_requirement_handles_active_allocation():
    employee = make_employee([
        make_allocation(
            40.0,
            date(2026, 1, 1),
            None,
        )
    ])
    requirement = make_requirement(
        start_date=date(2026, 1, 1),
        end_date=None,
    )

    result = check_employee_eligibility(
        employee,
        requirement,
        today=date(2026, 1, 1),
    )

    assert result.eligible is True
    assert result.reasons == []
    assert _calculate_requirement_period_utilization(
        employee,
        requirement,
    ) == 40.0


def test_requirement_with_defined_end_date_excludes_later_allocation():
    employee = make_employee([
        make_allocation(
            60.0,
            date(2026, 4, 1),
            None,
        )
    ])
    requirement = make_requirement(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 3, 31),
    )

    assert _calculate_requirement_period_utilization(
        employee,
        requirement,
    ) == 0.0


def test_allocation_ending_before_requirement_start_is_excluded():
    employee = make_employee([
        make_allocation(
            60.0,
            date(2025, 12, 1),
            date(2025, 12, 31),
        )
    ])
    requirement = make_requirement(
        start_date=date(2026, 1, 1),
        end_date=None,
    )

    assert _calculate_requirement_period_utilization(
        employee,
        requirement,
    ) == 0.0


def test_overlapping_allocation_is_included():
    employee = make_employee([
        make_allocation(
            35.0,
            date(2025, 12, 15),
            date(2026, 1, 15),
        )
    ])
    requirement = make_requirement(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 3, 31),
    )

    assert _calculate_requirement_period_utilization(
        employee,
        requirement,
    ) == 35.0


def test_full_utilization_makes_employee_ineligible():
    employee = make_employee([
        make_allocation(
            100.0,
            date(2026, 1, 1),
            None,
        )
    ])
    requirement = make_requirement(
        start_date=date(2026, 1, 1),
        end_date=None,
    )

    result = check_employee_eligibility(
        employee,
        requirement,
        today=date(2026, 1, 1),
    )

    assert result.eligible is False
    assert (
        "Employee has no remaining allocation capacity "
        "during the staffing requirement period."
        in result.reasons
    )


def test_multiple_active_allocations_are_summed_and_inactive_ignored():
    employee = make_employee([
        make_allocation(
            30.0,
            date(2026, 1, 1),
            None,
        ),
        make_allocation(
            25.0,
            date(2026, 2, 1),
            None,
        ),
        make_allocation(
            50.0,
            date(2026, 1, 1),
            None,
            status="inactive",
        ),
    ])
    requirement = make_requirement(
        start_date=date(2026, 1, 1),
        end_date=None,
    )

    assert _calculate_requirement_period_utilization(
        employee,
        requirement,
    ) == 55.0


def test_missing_requirement_start_and_end_dates_are_open_ended():
    employee = make_employee([
        make_allocation(
            20.0,
            date(2026, 1, 1),
            date(2026, 1, 31),
        )
    ])
    requirement = make_requirement(
        start_date=None,
        end_date=None,
    )

    assert _calculate_requirement_period_utilization(
        employee,
        requirement,
    ) == 20.0


def test_utilization_remains_capped_at_employee_capacity():
    employee = make_employee([
        make_allocation(
            70.0,
            date(2026, 1, 1),
            None,
        ),
        make_allocation(
            50.0,
            date(2026, 1, 1),
            None,
        ),
    ])
    requirement = make_requirement(
        start_date=date(2026, 1, 1),
        end_date=None,
    )

    assert _calculate_requirement_period_utilization(
        employee,
        requirement,
    ) == 100.0
