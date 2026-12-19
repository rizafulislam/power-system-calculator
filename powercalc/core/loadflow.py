"""Load flow: Ybus formation, Newton-Raphson (polar) and Gauss-Seidel methods."""

import numpy as np

from .util import InputError

SLACK, PV, PQ = 1, 2, 3
BUS_TYPE_NAMES = {SLACK: "Slack", PV: "PV", PQ: "PQ"}


def build_ybus(n_bus, lines):
    """lines: list of dicts with from, to, r, x, b_half (pu) and tap (off-nominal ratio, from side)."""
    y = np.zeros((n_bus, n_bus), dtype=complex)
    for k, ln in enumerate(lines, 1):
        i, j = int(ln["from"]) - 1, int(ln["to"]) - 1
        if not (0 <= i < n_bus and 0 <= j < n_bus) or i == j:
            raise InputError(f"Line {k}: bus numbers must be different and between 1 and {n_bus}.")
        z = complex(ln["r"], ln["x"])
        if abs(z) == 0:
            raise InputError(f"Line {k} ({i+1}-{j+1}) has zero impedance.")
        ys = 1 / z
        a = ln.get("tap", 1.0) or 1.0
        bh = 1j * ln.get("b_half", 0.0)
        y[i, i] += ys / a ** 2 + bh
        y[j, j] += ys + bh
        y[i, j] -= ys / a
        y[j, i] -= ys / a
    return y


def _prepare(buses, base_mva):
    n = len(buses)
    types = np.array([int(b["type"]) for b in buses])
    if (types == SLACK).sum() != 1:
        raise InputError("There must be exactly one Slack bus (type 1).")
    if not set(types) <= {SLACK, PV, PQ}:
        raise InputError("Bus type must be 1 (Slack), 2 (PV) or 3 (PQ).")
    vm = np.array([float(b.get("v", 1.0)) or 1.0 for b in buses])
    va = np.radians([float(b.get("angle", 0.0)) for b in buses])
    vm[types == PQ] = 1.0          # flat start for load buses
    va[types != SLACK] = 0.0
    pg = np.array([float(b.get("pg", 0)) for b in buses])
    qg = np.array([float(b.get("qg", 0)) for b in buses])
    pl = np.array([float(b.get("pl", 0)) for b in buses])
    ql = np.array([float(b.get("ql", 0)) for b in buses])
    s_spec = ((pg - pl) + 1j * (qg - ql)) / base_mva
    return n, types, vm, va, s_spec, pl, ql


def newton_raphson(ybus, buses, base_mva=100.0, tol=1e-6, max_iter=50):
    n, types, vm, va, s_spec, *_ = _prepare(buses, base_mva)
    pv = np.where(types == PV)[0]
    pq = np.where(types == PQ)[0]
    pvpq = np.r_[pv, pq]
    v = vm * np.exp(1j * va)
    history = []
    for it in range(1, max_iter + 1):
        mis = v * np.conj(ybus @ v) - s_spec
        f = np.r_[mis[pvpq].real, mis[pq].imag]
        err = np.max(np.abs(f)) if f.size else 0.0
        history.append(err)
        if err < tol:
            return v, it - 1, True, history
        ibus = ybus @ v
        dv = np.diag(v)
        dvn = np.diag(v / np.abs(v))
        ds_dvm = dv @ np.conj(ybus @ dvn) + np.conj(np.diag(ibus)) @ dvn
        ds_dva = 1j * dv @ np.conj(np.diag(ibus) - ybus @ dv)
        j = np.block([
            [ds_dva[np.ix_(pvpq, pvpq)].real, ds_dvm[np.ix_(pvpq, pq)].real],
            [ds_dva[np.ix_(pq, pvpq)].imag, ds_dvm[np.ix_(pq, pq)].imag],
        ])
        try:
            dx = -np.linalg.solve(j, f)
        except np.linalg.LinAlgError:
            raise InputError("The Jacobian is singular - check that every bus is connected.") from None
        va = np.angle(v)
        vm = np.abs(v)
        va[pvpq] += dx[:len(pvpq)]
        vm[pq] += dx[len(pvpq):]
        v = vm * np.exp(1j * va)
    return v, max_iter, False, history


def gauss_seidel(ybus, buses, base_mva=100.0, tol=1e-6, max_iter=500, accel=1.0):
    n, types, vm, va, s_spec, *_ = _prepare(buses, base_mva)
    v = vm * np.exp(1j * va)
    vset = vm.copy()
    history = []
    for diag in np.diag(ybus):
        if abs(diag) == 0:
            raise InputError("A bus has no connection (zero diagonal in Ybus).")
    for it in range(1, max_iter + 1):
        v_old = v.copy()
        for i in range(n):
            if types[i] == SLACK:
                continue
            s_i = s_spec[i]
            if types[i] == PV:
                q = -np.imag(np.conj(v[i]) * (ybus[i] @ v))
                s_i = s_spec[i].real + 1j * q
            sigma = ybus[i] @ v - ybus[i, i] * v[i]
            v_new = (np.conj(s_i) / np.conj(v[i]) - sigma) / ybus[i, i]
            if types[i] == PV:
                v[i] = vset[i] * np.exp(1j * np.angle(v_new))
            else:
                v[i] = v[i] + accel * (v_new - v[i])
        err = np.max(np.abs(v - v_old))
        history.append(err)
        if err < tol:
            return v, it, True, history
    return v, max_iter, False, history


def solve_load_flow(buses, lines, base_mva=100.0, method="nr", tol=None, max_iter=None, accel=1.6):
    if base_mva <= 0:
        raise InputError("Base MVA must be greater than zero.")
    n = len(buses)
    if n < 2:
        raise InputError("A load flow needs at least two buses.")
    ybus = build_ybus(n, lines)
    if method == "nr":
        v, iters, conv, hist = newton_raphson(ybus, buses, base_mva, tol or 1e-6, max_iter or 50)
    else:
        v, iters, conv, hist = gauss_seidel(ybus, buses, base_mva, tol or 1e-6, max_iter or 1000, accel)

    s_inj = v * np.conj(ybus @ v) * base_mva          # MVA injected at each bus
    pl = np.array([float(b.get("pl", 0)) for b in buses])
    ql = np.array([float(b.get("ql", 0)) for b in buses])
    s_gen = s_inj + (pl + 1j * ql)

    flows = []
    for ln in lines:
        i, j = int(ln["from"]) - 1, int(ln["to"]) - 1
        ys = 1 / complex(ln["r"], ln["x"])
        a = ln.get("tap", 1.0) or 1.0
        bh = 1j * ln.get("b_half", 0.0)
        iij = ys / a ** 2 * v[i] - ys / a * v[j] + bh * v[i]
        iji = ys * v[j] - ys / a * v[i] + bh * v[j]
        sij = v[i] * np.conj(iij) * base_mva
        sji = v[j] * np.conj(iji) * base_mva
        flows.append({"from": i + 1, "to": j + 1, "S_from": sij, "S_to": sji, "loss": sij + sji,
                      "I_pu": abs(iij)})
    total_loss = sum(f["loss"] for f in flows)
    return {"V": v, "Ybus": ybus, "iterations": iters, "converged": conv, "history": hist,
            "S_injection": s_inj, "S_generation": s_gen, "flows": flows, "total_loss": total_loss,
            "method": method}


# Hadi Saadat, Power System Analysis, Example 6.7/6.9 (3-bus system, 100 MVA base)
EXAMPLE_BUSES = [
    {"type": SLACK, "v": 1.05, "angle": 0, "pg": 0, "qg": 0, "pl": 0, "ql": 0},
    {"type": PQ, "v": 1.0, "angle": 0, "pg": 0, "qg": 0, "pl": 400, "ql": 250},
    {"type": PV, "v": 1.04, "angle": 0, "pg": 200, "qg": 0, "pl": 0, "ql": 0},
]
EXAMPLE_LINES = [
    {"from": 1, "to": 2, "r": 0.02, "x": 0.04, "b_half": 0.0, "tap": 1.0},
    {"from": 1, "to": 3, "r": 0.01, "x": 0.03, "b_half": 0.0, "tap": 1.0},
    {"from": 2, "to": 3, "r": 0.0125, "x": 0.025, "b_half": 0.0, "tap": 1.0},
]
