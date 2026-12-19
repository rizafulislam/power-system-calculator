"""Fault analysis at one bus using Thevenin sequence impedances (per unit)."""

from .per_unit import base_values
from .symcomp import to_phase
from .util import InputError

FAULT_TYPES = {
    "3ph": "Three-phase (balanced) fault",
    "slg": "Single line-to-ground fault (phase a)",
    "ll": "Line-to-line fault (phases b-c)",
    "dlg": "Double line-to-ground fault (b-c-g)",
}


def _check(den, what):
    if abs(den) < 1e-12:
        raise InputError(f"The impedance sum for {what} is zero - check the sequence impedances.")


def fault_analysis(z1, z2, z0, fault_type, zf=0j, vf=1 + 0j, s_base_mva=None, v_base_kv=None):
    """Return sequence/phase currents and voltages at the fault point."""
    if fault_type == "3ph":
        _check(z1 + zf, "a three-phase fault")
        i1 = vf / (z1 + zf)
        i2 = i0 = 0j
    elif fault_type == "slg":
        den = z1 + z2 + z0 + 3 * zf
        _check(den, "an SLG fault")
        i0 = i1 = i2 = vf / den
    elif fault_type == "ll":
        den = z1 + z2 + zf
        _check(den, "an LL fault")
        i1 = vf / den
        i2 = -i1
        i0 = 0j
    elif fault_type == "dlg":
        z0f = z0 + 3 * zf
        _check(z2 + z0f, "a DLG fault")
        den = z1 + z2 * z0f / (z2 + z0f)
        _check(den, "a DLG fault")
        i1 = vf / den
        i2 = -i1 * z0f / (z2 + z0f)
        i0 = -i1 * z2 / (z2 + z0f)
    else:
        raise InputError(f"Unknown fault type '{fault_type}'.")

    v0 = -z0 * i0
    v1 = vf - z1 * i1
    v2 = -z2 * i2
    ia, ib, ic = to_phase(i0, i1, i2)
    va, vb, vc = to_phase(v0, v1, v2)

    if fault_type == "3ph":
        i_fault = ia
    elif fault_type == "slg":
        i_fault = 3 * i0
    elif fault_type == "ll":
        i_fault = ib
    else:  # dlg: current to ground
        i_fault = 3 * i0

    out = {
        "fault_type": fault_type,
        "I_seq": (i0, i1, i2), "V_seq": (v0, v1, v2),
        "I_phase": (ia, ib, ic), "V_phase": (va, vb, vc),
        "I_fault_pu": i_fault,
    }
    if s_base_mva and v_base_kv:
        b = base_values(s_base_mva, v_base_kv)
        out["I_base_A"] = b["I_base_A"]
        out["I_fault_A"] = abs(i_fault) * b["I_base_A"]
        out["I_phase_A"] = tuple(abs(i) * b["I_base_A"] for i in (ia, ib, ic))
        out["V_phase_kV"] = tuple(abs(v) * v_base_kv / 3 ** 0.5 for v in (va, vb, vc))
        if fault_type == "3ph":
            out["fault_MVA"] = abs(i_fault) * abs(vf) * s_base_mva
    return out
