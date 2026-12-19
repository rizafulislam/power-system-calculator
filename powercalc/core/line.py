"""Transmission line performance: short, medium (nominal-pi / nominal-T) and long line models."""

import cmath
import math

from .util import SQRT3, InputError

MODELS = {
    "auto": "Auto (by length)",
    "short": "Short line",
    "medium_pi": "Medium line - nominal π",
    "medium_t": "Medium line - nominal T",
    "long": "Long line - exact (distributed)",
}


def abcd(z_total, y_total, model, z_per_km=None, y_per_km=None, length_km=None):
    if model == "short":
        return 1 + 0j, z_total, 0j, 1 + 0j
    if model == "medium_pi":
        a = 1 + y_total * z_total / 2
        return a, z_total, y_total * (1 + y_total * z_total / 4), a
    if model == "medium_t":
        a = 1 + y_total * z_total / 2
        return a, z_total * (1 + y_total * z_total / 4), y_total, a
    if model == "long":
        if abs(y_per_km) == 0:
            raise InputError("Long line model needs a non-zero shunt susceptance B.")
        gamma = cmath.sqrt(z_per_km * y_per_km)
        zc = cmath.sqrt(z_per_km / y_per_km)
        gl = gamma * length_km
        return cmath.cosh(gl), zc * cmath.sinh(gl), cmath.sinh(gl) / zc, cmath.cosh(gl)
    raise InputError(f"Unknown line model '{model}'.")


def line_performance(r_per_km, x_per_km, b_per_km_us, length_km, vr_kv, p_mw, pf,
                     lagging=True, model="auto", freq_hz=50.0):
    """Sending-end conditions for a 3-phase line feeding a load at the receiving end.

    r, x in ohm/km; b in micro-siemens/km; vr_kv line-to-line; p_mw total 3-phase.
    """
    if length_km <= 0:
        raise InputError("Line length must be greater than zero.")
    if vr_kv <= 0:
        raise InputError("Receiving-end voltage must be greater than zero.")
    if not 0 < pf <= 1:
        raise InputError("Power factor must be between 0 and 1.")
    if p_mw < 0:
        raise InputError("Load power cannot be negative.")

    if model == "auto":
        model = "short" if length_km < 80 else ("medium_pi" if length_km <= 250 else "long")
    if model == "long" and b_per_km_us == 0:
        raise InputError("Long line model needs a non-zero shunt susceptance B.")

    z = complex(r_per_km, x_per_km)
    y = complex(0, b_per_km_us * 1e-6)
    Z, Y = z * length_km, y * length_km
    A, B, C, D = abcd(Z, Y, model, z, y, length_km)

    vr = vr_kv * 1e3 / SQRT3 + 0j                       # phase voltage, reference
    phi = math.acos(pf) * (-1 if lagging else 1)
    ir_mag = p_mw * 1e6 / (SQRT3 * vr_kv * 1e3 * pf) if p_mw > 0 else 0.0
    ir = cmath.rect(ir_mag, phi)

    vs = A * vr + B * ir
    is_ = C * vr + D * ir
    s_s = 3 * vs * is_.conjugate()
    s_r = 3 * vr * ir.conjugate()

    vr_noload = abs(vs) / abs(A)
    regulation = (vr_noload - abs(vr)) / abs(vr) * 100
    efficiency = (s_r.real / s_s.real * 100) if s_s.real > 0 else float("nan")

    out = {
        "model": model, "Z": Z, "Y": Y, "A": A, "B": B, "C": C, "D": D,
        "AD_minus_BC": A * D - B * C,
        "Vr_phase": vr, "Ir": ir, "Vs_phase": vs, "Is": is_,
        "Vs_line_kV": abs(vs) * SQRT3 / 1e3,
        "Ss_MVA": s_s / 1e6, "Sr_MVA": s_r / 1e6,
        "loss_MW": (s_s.real - s_r.real) / 1e6,
        "regulation_pct": regulation, "efficiency_pct": efficiency,
        "pf_sending": math.cos(cmath.phase(vs) - cmath.phase(is_)) if abs(is_) > 0 else float("nan"),
        "Vr_noload_line_kV": vr_noload * SQRT3 / 1e3,
    }
    if model == "long":
        gamma = cmath.sqrt(z * y)
        out["gamma_per_km"] = gamma
        out["Zc"] = cmath.sqrt(z / y)
        out["SIL_MW"] = (vr_kv ** 2) / abs(out["Zc"])
        out["wavelength_km"] = 2 * math.pi / gamma.imag if gamma.imag else float("inf")
    return out


def lc_to_xb(l_mh_per_km, c_nf_per_km, freq_hz):
    """Convert L (mH/km) and C (nF/km) to X (ohm/km) and B (µS/km)."""
    w = 2 * math.pi * freq_hz
    return w * l_mh_per_km * 1e-3, w * c_nf_per_km * 1e-9 * 1e6
