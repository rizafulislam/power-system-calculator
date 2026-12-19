"""Boundary and failure-mode regression tests for powercalc.core."""

import pytest

from powercalc.core import dispatch, loadflow, per_unit, stability
from powercalc.core.util import InputError, parse_complex


def test_dispatch_rejects_infeasible_demands():
    units = [
        {"a": 100.0, "b": 7.0, "c": 0.005, "pmin": 50.0, "pmax": 200.0},
        {"a": 120.0, "b": 6.5, "c": 0.004, "pmin": 40.0, "pmax": 150.0},
    ]
    with pytest.raises(InputError):
        dispatch.economic_dispatch(units, demand_mw=80.0)   # below sum(pmin) = 90 MW
    with pytest.raises(InputError):
        dispatch.economic_dispatch(units, demand_mw=400.0)  # above sum(pmax) = 350 MW


def test_dispatch_rejects_invalid_unit_definitions():
    with pytest.raises(InputError):
        dispatch.economic_dispatch([], demand_mw=100.0)
    with pytest.raises(InputError):
        dispatch.economic_dispatch([{"a": 0, "b": 5, "c": 0.0, "pmin": 0, "pmax": 100}], demand_mw=50.0)
    with pytest.raises(InputError):
        dispatch.economic_dispatch([{"a": 0, "b": 5, "c": 0.01, "pmin": 120, "pmax": 80}], demand_mw=100.0)


def test_loadflow_rejects_zero_impedance_and_invalid_slack():
    buses = [
        {"id": 1, "type": 1, "v": 1.05, "ang": 0.0, "pg": 0.0, "qg": 0.0, "pl": 0.0, "ql": 0.0},
        {"id": 2, "type": 3, "v": 1.0, "ang": 0.0, "pg": 0.0, "qg": 0.0, "pl": 50.0, "ql": 20.0},
    ]
    with pytest.raises(InputError):
        loadflow.build_ybus(2, [{"from": 1, "to": 2, "r": 0.0, "x": 0.0}])
    no_slack = [dict(buses[0], type=3), buses[1]]
    with pytest.raises(InputError):
        loadflow.solve_load_flow(no_slack, [{"from": 1, "to": 2, "r": 0.01, "x": 0.05}])


def test_loadflow_reports_non_convergence_on_extreme_loading():
    buses = [
        {"id": 1, "type": 1, "v": 1.0, "ang": 0.0, "pg": 0.0, "qg": 0.0, "pl": 0.0, "ql": 0.0},
        {"id": 2, "type": 3, "v": 1.0, "ang": 0.0, "pg": 0.0, "qg": 0.0, "pl": 5000.0, "ql": 3000.0},
    ]
    lines = [{"from": 1, "to": 2, "r": 0.02, "x": 0.2}]
    res = loadflow.solve_load_flow(buses, lines, base_mva=100.0, method="nr", max_iter=5)
    assert res["converged"] is False


def test_stability_detects_unstable_post_fault_power_limit():
    # Post-fault peak power below mechanical input -> never stable
    with pytest.raises(InputError):
        stability.equal_area(pm=1.2, pmax_pre=2.0, pmax_fault=0.4, pmax_post=1.0)


def test_stability_clearing_time_exceeding_critical_is_unstable():
    res = stability.equal_area(pm=0.8, pmax_pre=2.0, pmax_fault=0.4, pmax_post=1.5, h=5.0, freq_hz=50.0, t_clear=1.5)
    assert res["stable"] is False


def test_stability_invalid_or_missing_inertia_handling():
    # Zero, negative, and nonfinite H must raise InputError (including with t_clear supplied)
    for bad_h in (0, 0.0, -5.0, float("nan"), float("inf")):
        with pytest.raises(InputError):
            stability.equal_area(0.8, 2.0, 0.0, 1.5, h=bad_h, t_clear=0.2)
    # Supplying t_clear without H must raise InputError
    with pytest.raises(InputError):
        stability.equal_area(0.8, 2.0, 0.0, 1.5, h=None, t_clear=0.2)
    # Angle-only calculation with H=None and no clearing time remains supported
    res = stability.equal_area(0.8, 2.0, 0.0, 1.5, h=None)
    assert res["t_cr_s"] is None
    assert "delta_cr_deg" in res


def test_per_unit_and_complex_parse_reject_invalid_inputs():
    with pytest.raises(InputError):
        per_unit.base_values(s_base_mva=0.0, v_base_kv=132.0)
    with pytest.raises(InputError):
        per_unit.base_values(s_base_mva=100.0, v_base_kv=-11.0)
    with pytest.raises(InputError):
        parse_complex("not-a-number")
