"""Transient stability: equal area criterion and swing equation."""

import math

from .util import InputError


def _swing_time_to_angle(pm, pmax_fault, h, f, d0, d_target, dt=1e-4, t_max=10.0):
    """Integrate the swing equation during the fault (RK4) until delta reaches d_target."""
    ws = 2 * math.pi * f
    k = ws / (2 * h)

    def acc(d):
        return k * (pm - pmax_fault * math.sin(d))

    d, w, t = d0, 0.0, 0.0
    while t < t_max:
        if d >= d_target:
            return t
        k1d, k1w = w, acc(d)
        k2d, k2w = w + dt / 2 * k1w, acc(d + dt / 2 * k1d)
        k3d, k3w = w + dt / 2 * k2w, acc(d + dt / 2 * k2d)
        k4d, k4w = w + dt * k3w, acc(d + dt * k3d)
        d_new = d + dt / 6 * (k1d + 2 * k2d + 2 * k3d + k4d)
        w += dt / 6 * (k1w + 2 * k2w + 2 * k3w + k4w)
        if d_new >= d_target:  # interpolate the crossing
            return t + dt * (d_target - d) / (d_new - d)
        d = d_new
        t += dt
    return float("inf")


def angle_at_time(pm, pmax_fault, h, f, d0, t_end, dt=1e-4):
    ws = 2 * math.pi * f
    k = ws / (2 * h)
    d, w, t = d0, 0.0, 0.0
    while t < t_end - 1e-12:
        step = min(dt, t_end - t)
        k1d, k1w = w, k * (pm - pmax_fault * math.sin(d))
        k2d, k2w = w + step / 2 * k1w, k * (pm - pmax_fault * math.sin(d + step / 2 * k1d))
        k3d, k3w = w + step / 2 * k2w, k * (pm - pmax_fault * math.sin(d + step / 2 * k2d))
        k4d, k4w = w + step * k3w, k * (pm - pmax_fault * math.sin(d + step * k3d))
        d += step / 6 * (k1d + 2 * k2d + 2 * k3d + k4d)
        w += step / 6 * (k1w + 2 * k2w + 2 * k3w + k4w)
        t += step
    return d


def equal_area(pm, pmax_pre, pmax_fault, pmax_post, h=None, freq_hz=50.0, t_clear=None):
    """All powers in per unit. Returns angles in degrees and the critical clearing time.

    When ``h`` is ``None``, only angles are computed (``t_cr_s`` is ``None``); supplying
    ``t_clear`` without ``h`` raises ``InputError``. When ``h`` is provided, it must be
    a finite positive number.
    """
    if pmax_pre <= 0 or pmax_post <= 0:
        raise InputError("Pre-fault and post-fault Pmax must be greater than zero.")
    if pm <= 0:
        raise InputError("Mechanical input Pm must be greater than zero.")
    if pmax_fault < 0:
        raise InputError("During-fault Pmax cannot be negative (use 0 for a bolted 3-phase fault).")
    if pm >= pmax_pre:
        raise InputError("Pm must be less than the pre-fault Pmax (no steady-state operating point).")
    if pm >= pmax_post:
        raise InputError("Pm ≥ post-fault Pmax: the system cannot be stable after the fault is cleared.")
    if pmax_fault >= pmax_post:
        raise InputError("During-fault Pmax should be smaller than post-fault Pmax.")

    d0 = math.asin(pm / pmax_pre)
    dmax = math.pi - math.asin(pm / pmax_post)
    cos_dcr = (pm * (dmax - d0) + pmax_post * math.cos(dmax) - pmax_fault * math.cos(d0)) / (pmax_post - pmax_fault)
    if cos_dcr > 1 or cos_dcr < -1:
        raise InputError("No critical clearing angle exists for these values (the system is always unstable).")
    dcr = math.acos(cos_dcr)
    if dcr < d0:
        raise InputError("No critical clearing angle exists for these values.")

    out = {"delta0_deg": math.degrees(d0), "delta_max_deg": math.degrees(dmax),
           "delta_cr_deg": math.degrees(dcr), "t_cr_s": None, "formula_tcr": False}
    if h is None:
        if t_clear is not None:
            raise InputError("Inertia constant H must be provided when clearing time t_clear is supplied.")
        return out
    if not math.isfinite(h) or h <= 0 or not math.isfinite(freq_hz) or freq_hz <= 0:
        raise InputError("H and frequency must be finite and greater than zero.")
    if pmax_fault == 0:
        ws = 2 * math.pi * freq_hz
        out["t_cr_s"] = math.sqrt(4 * h * (dcr - d0) / (ws * pm))
        out["formula_tcr"] = True
    else:
        out["t_cr_s"] = _swing_time_to_angle(pm, pmax_fault, h, freq_hz, d0, dcr)
    if t_clear is not None:
        if not math.isfinite(t_clear) or t_clear < 0:
            raise InputError("Clearing time must be finite and non-negative.")
        dc = angle_at_time(pm, pmax_fault, h, freq_hz, d0, t_clear)
        out["delta_clear_deg"] = math.degrees(dc)
        # Accelerating area A1 vs. available decelerating area A2max
        a1 = pm * (dc - d0) + pmax_fault * (math.cos(dc) - math.cos(d0))
        a2 = pmax_post * (math.cos(dc) - math.cos(dmax)) - pm * (dmax - dc) if dc < dmax else -1
        out["A1"], out["A2_available"] = a1, a2
        out["stable"] = dc < dmax and a2 >= a1
    return out
