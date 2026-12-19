"""Economic load dispatch (losses neglected) by the lambda-iteration method."""

from .util import InputError


def economic_dispatch(units, demand_mw, tol=1e-9, max_iter=200):
    """units: list of dicts with a, b, c (cost = a + bP + cP^2, $/h) and pmin, pmax (MW)."""
    if not units:
        raise InputError("Add at least one generating unit.")
    for k, u in enumerate(units, 1):
        if u["c"] <= 0:
            raise InputError(f"Unit {k}: coefficient c must be greater than zero.")
        if u["pmax"] < u["pmin"]:
            raise InputError(f"Unit {k}: Pmax must not be smaller than Pmin.")
    pmin_total = sum(u["pmin"] for u in units)
    pmax_total = sum(u["pmax"] for u in units)
    if not pmin_total - 1e-9 <= demand_mw <= pmax_total + 1e-9:
        raise InputError(
            f"Demand {demand_mw:g} MW is outside what the units can supply "
            f"({pmin_total:g} - {pmax_total:g} MW).")

    def output(lam):
        ps = []
        for u in units:
            p = (lam - u["b"]) / (2 * u["c"])
            ps.append(min(max(p, u["pmin"]), u["pmax"]))
        return ps

    lo = min(u["b"] + 2 * u["c"] * u["pmin"] for u in units)
    hi = max(u["b"] + 2 * u["c"] * u["pmax"] for u in units)
    it = 0
    for it in range(1, max_iter + 1):
        lam = (lo + hi) / 2
        total = sum(output(lam))
        if abs(total - demand_mw) < tol:
            break
        if total < demand_mw:
            lo = lam
        else:
            hi = lam
    ps = output(lam)
    rows = []
    for u, p in zip(units, ps):
        cost = u["a"] + u["b"] * p + u["c"] * p * p
        ic = u["b"] + 2 * u["c"] * p
        at_limit = "Pmin" if abs(p - u["pmin"]) < 1e-6 else ("Pmax" if abs(p - u["pmax"]) < 1e-6 else "")
        rows.append({"P": p, "cost": cost, "ic": ic, "limit": at_limit})
    return {"lambda": lam, "units": rows, "total_cost": sum(r["cost"] for r in rows),
            "total_P": sum(ps), "iterations": it}
