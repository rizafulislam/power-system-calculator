"""Economic dispatch and transient stability (equal area criterion) tabs."""

import math
import tkinter as tk
from tkinter import ttk

from ..core import dispatch, stability
from ..core.util import fmt_num, parse_float
from .widgets import ACCENT, BAD, BG, GOOD, MUTED, CalcTab, EntryTable

UNIT_COLS = [("a ($/h)", 8, "500"), ("b ($/MWh)", 9, "5.3"), ("c ($/MW²h)", 10, "0.004"),
             ("Pmin MW", 8, "0"), ("Pmax MW", 8, "1000")]


class DispatchTab(CalcTab):
    title = "Economic Dispatch"
    subtitle = ("Lowest-cost sharing of load between generators, losses neglected. "
                "Cost of each unit: F = a + b·P + c·P²  ($/h). Solved by λ-iteration with generator limits.")
    wrap = 500

    def build(self):
        self.demand = self.field("Total demand, PD", 800, "MW")
        self.section("Generating units")
        bar = ttk.Frame(self.form, style="Card.TFrame")
        bar.grid(row=self.next_row(), column=0, columnspan=4, sticky="w")
        ttk.Label(bar, text="Number of units").pack(side="left")
        self.n = tk.StringVar(value="3")
        ttk.Spinbox(bar, from_=1, to=30, textvariable=self.n, width=5,
                    command=lambda: self.table.set_row_count(self.n.get())).pack(side="left", padx=6)
        self.table = EntryTable(self.form, UNIT_COLS)
        self.table.grid(row=self.next_row(), column=0, columnspan=4, sticky="w", pady=4)
        self.buttons()
        self.note("Example: Hadi Saadat, Example 7.4 (answer λ = 8.5 $/MWh).")
        self.example(run=False)

    def example(self, run=True):
        self.demand.set("800")
        self.n.set("3")
        self.table.set([[500, 5.3, 0.004, 0, 1000], [400, 5.5, 0.006, 0, 1000], [200, 5.8, 0.009, 0, 1000]])
        if run:
            self.calculate()

    def compute(self):
        self.table.set_row_count(self.n.get())
        units = []
        for k, row in enumerate(self.table.get(), 1):
            a, b, c, pmin, pmax = (parse_float(v, f"Unit {k} {n}") for v, n in zip(row, ("a", "b", "c", "Pmin", "Pmax")))
            units.append({"a": a, "b": b, "c": c, "pmin": pmin, "pmax": pmax})
        res = dispatch.economic_dispatch(units, self.f(self.demand, "Demand"))
        r = self.res
        r.h("Optimal schedule")
        r.kv("Incremental cost λ", fmt_num(res["lambda"], 5), "$/MWh")
        r.line("  Each unit runs at  P = (λ − b) / 2c, held inside its limits.", "muted")
        r.line("")
        r.line(f"  {'Unit':>4} {'P (MW)':>12} {'dF/dP ($/MWh)':>15} {'Cost ($/h)':>13}  Limit", "key")
        for k, u in enumerate(res["units"], 1):
            r.line(f"  {k:>4} {u['P']:>12.3f} {u['ic']:>15.4f} {u['cost']:>13.2f}  {u['limit']}")
        r.line(f"  {'Sum':>4} {res['total_P']:>12.3f} {'':>15} {res['total_cost']:>13.2f}", "key")
        r.line("")
        r.kv("Total cost", f"{res['total_cost']:.2f}", "$/h")


class StabilityTab(CalcTab):
    title = "Transient Stability"
    subtitle = ("Equal area criterion for a machine connected to an infinite bus. Give the maximum power "
                "transfer (Pmax = E·V/X) before, during and after the fault, in per unit. "
                "Use 0 during the fault for a bolted 3-phase fault at the machine terminals.")
    wrap = 450

    def build(self):
        self.pm = self.field("Mechanical input, Pm", 0.8, "pu")
        self.p1 = self.field("Pmax before fault", 1.8, "pu")
        self.p2 = self.field("Pmax during fault", 0, "pu")
        self.p3 = self.field("Pmax after fault cleared", 1.8, "pu")
        self.section("For clearing time (optional)")
        self.h = self.field("Inertia constant, H", 5, "MJ/MVA")
        self.fr = self.field("Frequency", 60, "Hz")
        self.tc = self.field("Actual clearing time", "", "s (check stability)")
        self.buttons()
        self.note("Example: Hadi Saadat, Example 11.3 (δcr ≈ 84.77°, tcr ≈ 0.26 s).")

        self.plot = tk.Canvas(self.results_area, height=280, bg=BG, highlightthickness=1,
                              highlightbackground="#d7dde8")
        self.res.pack_forget()
        self.plot.pack(side="bottom", fill="x", pady=(8, 0))
        self.res.pack(side="top", fill="both", expand=True)
        self.plot.bind("<Configure>", lambda e: self.draw())
        self.last = None

    def example(self):
        for var, v in ((self.pm, 0.8), (self.p1, 1.8), (self.p2, 0), (self.p3, 1.8), (self.h, 5), (self.fr, 60),
                       (self.tc, "")):
            var.set(v)
        self.calculate()

    def compute(self):
        pm = self.f(self.pm, "Pm")
        p1, p2, p3 = self.f(self.p1, "Pmax before"), self.f(self.p2, "Pmax during"), self.f(self.p3, "Pmax after")
        h = self.f(self.h, "H") if self.h.get().strip() else None
        fr = self.f(self.fr, "Frequency") if self.fr.get().strip() else 50.0
        tc = self.f(self.tc, "Clearing time") if self.tc.get().strip() else None
        res = stability.equal_area(pm, p1, p2, p3, h, fr, tc)
        self.last = (pm, p1, p2, p3, res)
        r = self.res
        r.h("Equal area criterion")
        r.kv("Initial angle δ0", f"{res['delta0_deg']:.4f}", "°")
        r.kv("Maximum angle δmax", f"{res['delta_max_deg']:.4f}", "°")
        r.kv("Critical clearing angle δcr", f"{res['delta_cr_deg']:.4f}", "°")
        r.line("  δ0 = sin⁻¹(Pm/Pmax1),  δmax = 180° − sin⁻¹(Pm/Pmax3)", "muted")
        r.line("  cos δcr = [Pm(δmax−δ0) + Pmax3·cos δmax − Pmax2·cos δ0] / (Pmax3 − Pmax2)", "muted")
        if res["t_cr_s"] is not None:
            r.h("Critical clearing time")
            r.kv("tcr", f"{res['t_cr_s']:.4f} s   ({res['t_cr_s'] * fr:.2f} cycles)")
            if res["formula_tcr"]:
                r.line("  tcr = √[ 4H(δcr − δ0) / (ωs·Pm) ]   (Pmax during fault = 0)", "muted")
            else:
                r.line("  Found by solving the swing equation numerically (RK4) during the fault.", "muted")
        if "stable" in res:
            r.h(f"Fault cleared at t = {tc} s")
            r.kv("Clearing angle δc", f"{res['delta_clear_deg']:.4f}", "°")
            r.kv("Accelerating area A1", fmt_num(res["A1"]), "pu·rad")
            r.kv("Decelerating area available A2", fmt_num(res["A2_available"]), "pu·rad")
            if res["stable"]:
                r.line("  STABLE  (A2 ≥ A1)", "good")
            else:
                r.line("  UNSTABLE  (A2 < A1) - the machine loses synchronism", "bad")
        self.draw()

    def draw(self):
        c = self.plot
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if not self.last or w < 100:
            c.create_text(w / 2, h / 2, text="Power–angle curves appear here after you calculate.", fill=MUTED)
            return
        pm, p1, p2, p3, res = self.last
        ml, mr, mt, mb = 48, 150, 22, 30
        ymax = max(p1, p3) * 1.1
        X = lambda d: ml + (w - ml - mr) * d / 180  # noqa: E731
        Y = lambda p: mt + (h - mt - mb) * (1 - p / ymax)  # noqa: E731
        d0, dcr, dmax = res["delta0_deg"], res["delta_cr_deg"], res["delta_max_deg"]

        # shaded areas: A1 (accelerating) and A2 (decelerating) at the critical angle
        a1 = [(X(d0), Y(pm))] + [(X(d), Y(p2 * math.sin(math.radians(d)))) for d in frange(d0, dcr)] + [(X(dcr), Y(pm))]
        a2 = [(X(dcr), Y(pm))] + [(X(d), Y(p3 * math.sin(math.radians(d)))) for d in frange(dcr, dmax)] + [(X(dmax), Y(pm))]
        c.create_polygon(*sum(a1, ()), fill="#fde2e1", outline="")
        c.create_polygon(*sum(a2, ()), fill="#dff3e4", outline="")

        c.create_line(ml, Y(0), w - mr, Y(0), fill="#9aa3b2")
        c.create_line(ml, mt, ml, Y(0), fill="#9aa3b2")
        for d in range(0, 181, 30):
            c.create_text(X(d), Y(0) + 12, text=f"{d}°", fill=MUTED, font="SmallFont")
        for p in (0, ymax / 2, ymax / 1.1):
            c.create_text(ml - 6, Y(p), text=f"{p:.2f}", anchor="e", fill=MUTED, font="SmallFont")

        for pmax, color, dash in ((p1, ACCENT, ()), (p2, BAD, (4, 3)), (p3, GOOD, ())):
            if pmax > 0:
                pts = [(X(d), Y(pmax * math.sin(math.radians(d)))) for d in frange(0, 180)]
                c.create_line(*sum(pts, ()), fill=color, width=2, dash=dash, smooth=True)
        c.create_line(X(0), Y(pm), X(180), Y(pm), fill="#444", dash=(2, 2))
        c.create_text(X(180) - 4, Y(pm) - 8, text="Pm", anchor="e", font="SmallFont")
        for d, label in ((d0, "δ0"), (dcr, "δcr"), (dmax, "δmax")):
            c.create_line(X(d), Y(0), X(d), mt, fill="#c0c6d0", dash=(2, 3))
            c.create_text(X(d), mt + 2, text=label, anchor="n", font="SmallFont")
        lx = w - mr + 16
        for k, (txt, col) in enumerate((("Before fault", ACCENT), ("During fault", BAD), ("After clearing", GOOD))):
            c.create_line(lx, mt + 10 + 16 * k, lx + 18, mt + 10 + 16 * k, fill=col, width=2)
            c.create_text(lx + 24, mt + 10 + 16 * k, text=txt, anchor="w", font="SmallFont")


def frange(a, b, n=90):
    if b <= a:
        return [a]
    return [a + (b - a) * i / n for i in range(n + 1)]
