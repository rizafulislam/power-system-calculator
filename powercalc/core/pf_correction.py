"""Power factor correction with shunt capacitors."""

import math

from .util import SQRT3, InputError

CONNECTIONS = {"single": "Single-phase", "star": "3-phase, star (Y) bank", "delta": "3-phase, delta (Δ) bank"}


def pf_correction(p_kw, pf_old, pf_new, v_volts, freq_hz=50.0, connection="star"):
    """v_volts is the supply voltage (line-to-line for 3-phase)."""
    if p_kw <= 0 or v_volts <= 0 or freq_hz <= 0:
        raise InputError("Power, voltage and frequency must be greater than zero.")
    if not (0 < pf_old <= 1 and 0 < pf_new <= 1):
        raise InputError("Power factors must be between 0 and 1.")
    if pf_new < pf_old:
        raise InputError("The new power factor should be higher than the old one.")
    phi1, phi2 = math.acos(pf_old), math.acos(pf_new)
    q1 = p_kw * math.tan(phi1)
    q2 = p_kw * math.tan(phi2)
    qc = q1 - q2                                   # kVAr total
    w = 2 * math.pi * freq_hz
    qc_var = qc * 1e3
    if connection == "single":
        c = qc_var / (w * v_volts ** 2)
        v_cap, q_per = v_volts, qc
        i_old = p_kw * 1e3 / (v_volts * pf_old)
        i_new = p_kw * 1e3 / (v_volts * pf_new)
    elif connection in ("star", "delta"):
        v_cap = v_volts / SQRT3 if connection == "star" else v_volts
        q_per = qc / 3
        c = (q_per * 1e3) / (w * v_cap ** 2)
        i_old = p_kw * 1e3 / (SQRT3 * v_volts * pf_old)
        i_new = p_kw * 1e3 / (SQRT3 * v_volts * pf_new)
    else:
        raise InputError(f"Unknown connection '{connection}'.")
    return {
        "phi_old_deg": math.degrees(phi1), "phi_new_deg": math.degrees(phi2),
        "Q_old_kVAr": q1, "Q_new_kVAr": q2, "Qc_kVAr": qc,
        "S_old_kVA": p_kw / pf_old, "S_new_kVA": p_kw / pf_new,
        "Qc_per_capacitor_kVAr": q_per, "V_capacitor": v_cap,
        "C_uF": c * 1e6, "I_line_old_A": i_old, "I_line_new_A": i_new,
        "I_cap_A": q_per * 1e3 / v_cap,
    }
