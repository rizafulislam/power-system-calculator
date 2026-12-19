"""Checks the calculators against hand calculations and textbook examples.

Run with:  python -m pytest
"""

import cmath
import math

import pytest

from powercalc.core import dispatch, faults, line, loadflow, per_unit, pf_correction, stability, symcomp
from powercalc.core.util import InputError, parse_complex, polar


# ---------- parsing ----------
@pytest.mark.parametrize("text,expected", [
    ("0.1+0.2j", 0.1 + 0.2j), ("0.1+j0.2", 0.1 + 0.2j), ("j0.25", 0.25j), ("-j0.1", -0.1j),
    ("0.5", 0.5), ("1∠90", 1j), ("1<-90", -1j), ("2@0", 2), ("0.02 + j 0.04", 0.02 + 0.04j), ("j", 1j),
])
def test_parse_complex(text, expected):
    assert parse_complex(text) == pytest.approx(expected, abs=1e-12)


def test_parse_complex_bad():
    with pytest.raises(InputError):
        parse_complex("abc")


# ---------- per unit ----------
def test_base_values():
    b = per_unit.base_values(100, 132)
    assert b["Z_base_ohm"] == pytest.approx(174.24)
    assert b["I_base_A"] == pytest.approx(437.39, rel=1e-4)


def test_change_base():
    # 0.1 pu on 50 MVA, 11 kV  ->  100 MVA, 11 kV  = 0.2 pu
    assert per_unit.change_base(0.1, 50, 11, 100, 11) == pytest.approx(0.2)
    # Saadat Ex 3.11 style: 0.2 pu on 30 MVA 13.8 kV -> 100 MVA 13.8 kV
    assert per_unit.change_base(0.15, 30, 13.8, 100, 13.8) == pytest.approx(0.5)


# ---------- symmetrical components ----------
def test_symcomp_roundtrip_and_balanced():
    va, vb, vc = polar(1, 0), polar(1, -120), polar(1, 120)
    v0, v1, v2 = symcomp.to_sequence(va, vb, vc)
    assert abs(v0) < 1e-12 and abs(v2) < 1e-12 and v1 == pytest.approx(1)
    back = symcomp.to_phase(0.1 + 0.2j, 1, 0.3j)
    assert symcomp.to_sequence(*back) == pytest.approx((0.1 + 0.2j, 1, 0.3j))


# ---------- faults ----------
def test_three_phase_fault():
    r = faults.fault_analysis(0.25j, 0.35j, 0.1j, "3ph")
    assert abs(r["I_fault_pu"]) == pytest.approx(4.0)


def test_slg_fault_saadat_10_5():
    # Grainger/Saadat style: Z1=j0.25, Z2=j0.35, Z0=j0.1, Vf=1 -> If = 3/(j0.7) = 4.2857 pu
    r = faults.fault_analysis(0.25j, 0.35j, 0.1j, "slg")
    assert abs(r["I_fault_pu"]) == pytest.approx(3 / 0.7)
    ia, ib, ic = r["I_phase"]
    assert abs(ib) < 1e-12 and abs(ic) < 1e-12
    assert abs(r["V_phase"][0]) < 1e-12   # faulted phase voltage is zero


def test_ll_fault():
    r = faults.fault_analysis(0.25j, 0.35j, 0.1j, "ll")
    # |Ib| = sqrt(3)/(0.6)
    assert abs(r["I_fault_pu"]) == pytest.approx(math.sqrt(3) / 0.6)
    assert abs(r["I_phase"][0]) < 1e-12


def test_dlg_fault():
    r = faults.fault_analysis(0.25j, 0.35j, 0.1j, "dlg")
    i0, i1, i2 = r["I_seq"]
    assert abs(i0 + i1 + i2) < 1e-12          # Ia = 0
    vb, vc = r["V_phase"][1:]
    assert abs(vb) < 1e-12 and abs(vc) < 1e-12


def test_fault_amps():
    r = faults.fault_analysis(0.2j, 0.2j, 0.05j, "3ph", s_base_mva=100, v_base_kv=11)
    assert r["fault_MVA"] == pytest.approx(500)
    assert r["I_fault_A"] == pytest.approx(5 * 100e6 / (math.sqrt(3) * 11e3))


# ---------- transmission line ----------
def test_short_line():
    r = line.line_performance(0.2, 0.4, 0, 20, 33, 10, 0.8, model="short")
    assert r["A"] == 1 and r["C"] == 0
    vs = r["Vr_phase"] + r["B"] * r["Ir"]
    assert r["Vs_phase"] == pytest.approx(vs)
    assert r["regulation_pct"] > 0


def test_long_line_abcd_identity():
    r = line.line_performance(0.03, 0.35, 4.2, 300, 220, 150, 0.85, model="long")
    assert r["AD_minus_BC"] == pytest.approx(1 + 0j, abs=1e-9)


def test_medium_pi_abcd_identity():
    r = line.line_performance(0.1, 0.5, 3.0, 150, 132, 50, 0.8, model="medium_pi")
    assert r["AD_minus_BC"] == pytest.approx(1 + 0j, abs=1e-12)


def test_long_line_saadat_5_4():
    # Saadat Ex 5.4: 345 kV, 130 mile... uses z=0.036+j0.3 ohm/km, y=j4.22 uS/km, 250 km
    r = line.line_performance(0.036, 0.3, 4.22, 250, 345, 0, 1.0, model="long")
    assert abs(r["Zc"]) == pytest.approx(267.1, rel=2e-3)


# ---------- load flow ----------
def test_load_flow_saadat_3bus_nr_and_gs():
    for method in ("nr", "gs"):
        r = loadflow.solve_load_flow(loadflow.EXAMPLE_BUSES, loadflow.EXAMPLE_LINES, 100, method=method)
        assert r["converged"]
        v = r["V"]
        assert abs(v[1]) == pytest.approx(0.97168, abs=2e-4)
        assert math.degrees(cmath.phase(v[1])) == pytest.approx(-2.6964, abs=2e-3)
        assert abs(v[2]) == pytest.approx(1.04, abs=1e-6)
        assert math.degrees(cmath.phase(v[2])) == pytest.approx(-0.4988, abs=2e-3)
        s1 = r["S_generation"][0]
        assert s1.real == pytest.approx(218.423, abs=0.01)
        assert s1.imag == pytest.approx(140.852, abs=0.01)
        assert r["S_generation"][2].imag == pytest.approx(146.177, abs=0.01)
        assert r["total_loss"].real == pytest.approx(18.423, abs=0.01)


def test_load_flow_two_slacks_rejected():
    buses = [dict(b, type=1) for b in loadflow.EXAMPLE_BUSES]
    with pytest.raises(InputError):
        loadflow.solve_load_flow(buses, loadflow.EXAMPLE_LINES)


# ---------- PF correction ----------
def test_pf_correction():
    r = pf_correction.pf_correction(100, 0.7, 0.95, 400, 50, "star")
    expected = 100 * (math.tan(math.acos(0.7)) - math.tan(math.acos(0.95)))
    assert r["Qc_kVAr"] == pytest.approx(expected)
    # star: C per phase = Qc / (w V_L^2)
    assert r["C_uF"] == pytest.approx(expected * 1e3 / (2 * math.pi * 50 * 400 ** 2) * 1e6)


# ---------- economic dispatch ----------
def test_economic_dispatch_saadat_7_4():
    # Saadat Ex 7.4: demand 800 MW -> lambda = 8.5, P = 400, 250, 150
    units = [
        {"a": 500, "b": 5.3, "c": 0.004, "pmin": 0, "pmax": 1000},
        {"a": 400, "b": 5.5, "c": 0.006, "pmin": 0, "pmax": 1000},
        {"a": 200, "b": 5.8, "c": 0.009, "pmin": 0, "pmax": 1000},
    ]
    r = dispatch.economic_dispatch(units, 800)
    assert r["lambda"] == pytest.approx(8.5, abs=1e-6)
    assert [u["P"] for u in r["units"]] == pytest.approx([400, 250, 150], abs=1e-4)


def test_economic_dispatch_limits():
    units = [
        {"a": 500, "b": 5.3, "c": 0.004, "pmin": 200, "pmax": 450},
        {"a": 400, "b": 5.5, "c": 0.006, "pmin": 150, "pmax": 350},
        {"a": 200, "b": 5.8, "c": 0.009, "pmin": 100, "pmax": 225},
    ]
    r = dispatch.economic_dispatch(units, 975)
    assert r["total_P"] == pytest.approx(975, abs=1e-5)
    assert r["units"][0]["P"] == pytest.approx(450)   # at its max


# ---------- stability ----------
def test_equal_area_bolted_fault():
    # Saadat Ex 11.3 style: Pm=0.8, Pmax=1.8 pre & post, 0 during fault, H=5, 60 Hz
    r = stability.equal_area(0.8, 1.8, 0.0, 1.8, h=5, freq_hz=60)
    assert r["delta0_deg"] == pytest.approx(26.388, abs=1e-2)
    assert r["delta_cr_deg"] == pytest.approx(84.775, abs=1e-2)
    assert r["t_cr_s"] == pytest.approx(0.2606, abs=1e-3)


def test_swing_matches_formula_when_pmax_fault_zero():
    t_formula = stability.equal_area(0.8, 1.8, 0.0, 1.8, h=5, freq_hz=60)["t_cr_s"]
    t_num = stability._swing_time_to_angle(0.8, 0.0, 5, 60, math.asin(0.8 / 1.8), math.radians(84.775))
    assert t_num == pytest.approx(t_formula, abs=1e-3)


def test_stability_verdict():
    r = stability.equal_area(0.8, 1.8, 0.0, 1.8, h=5, freq_hz=60, t_clear=0.2)
    assert r["stable"] is True
    r = stability.equal_area(0.8, 1.8, 0.0, 1.8, h=5, freq_hz=60, t_clear=0.35)
    assert r["stable"] is False
