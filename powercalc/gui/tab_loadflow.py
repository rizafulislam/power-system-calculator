"""Load flow tab with editable bus and line tables."""

import json
import math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import numpy as np

from ..core import loadflow
from ..core.util import InputError, fmt_rect, parse_float
from .widgets import CalcTab, EntryTable

TYPE_NAMES = ["Slack", "PV", "PQ"]
TYPE_CODES = {"Slack": loadflow.SLACK, "PV": loadflow.PV, "PQ": loadflow.PQ}

BUS_COLS = [("Type", 6, "PQ", TYPE_NAMES), ("|V| pu", 7, "1.0"), ("δ (°)", 6, "0"), ("Pg MW", 7, "0"),
            ("Qg MVAr", 7, "0"), ("Pload MW", 8, "0"), ("Qload MVAr", 9, "0")]
LINE_COLS = [("From", 5, "1"), ("To", 5, "2"), ("R pu", 7, "0.01"), ("X pu", 7, "0.05"),
             ("B/2 pu", 7, "0"), ("Tap", 5, "1")]
METHODS = {"nr": "Newton-Raphson", "gs": "Gauss-Seidel"}


class LoadFlowTab(CalcTab):
    title = "Load Flow"
    subtitle = ("Power flow solution by Newton-Raphson or Gauss-Seidel. Slack bus: give |V| and δ. "
                "PV bus: give |V| and Pg. PQ bus: give the load. Line data in per unit on the system base; "
                "B/2 is half the total line charging; Tap is the off-nominal ratio at the 'From' bus (1 for lines).")
    left_weight = 3
    left_fraction = 0.5
    wrap = 560

    def build(self):
        top = ttk.Frame(self.form, style="Card.TFrame")
        top.grid(row=self.next_row(), column=0, columnspan=4, sticky="w", pady=(0, 6))
        self.base = tk.StringVar(value="100")
        self.tol = tk.StringVar(value="0.000001")
        self.maxit = tk.StringVar(value="100")
        self.method_var = tk.StringVar(value=METHODS["nr"])
        ttk.Label(top, text="Base MVA").grid(row=0, column=0, sticky="w")
        ttk.Entry(top, textvariable=self.base, width=8).grid(row=0, column=1, padx=(6, 16))
        ttk.Label(top, text="Method").grid(row=0, column=2, sticky="w")
        ttk.Combobox(top, textvariable=self.method_var, values=list(METHODS.values()), state="readonly",
                     width=15).grid(row=0, column=3, padx=(6, 0))
        ttk.Label(top, text="Tolerance").grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Entry(top, textvariable=self.tol, width=8).grid(row=1, column=1, padx=(6, 16), pady=(6, 0))
        ttk.Label(top, text="Max iterations").grid(row=1, column=2, sticky="w", pady=(6, 0))
        ttk.Entry(top, textvariable=self.maxit, width=8).grid(row=1, column=3, sticky="w", padx=(6, 0), pady=(6, 0))

        self.section("Bus data")
        bar = ttk.Frame(self.form, style="Card.TFrame")
        bar.grid(row=self.next_row(), column=0, columnspan=4, sticky="w")
        ttk.Label(bar, text="Number of buses").pack(side="left")
        self.nbus = tk.StringVar(value="3")
        ttk.Spinbox(bar, from_=2, to=60, textvariable=self.nbus, width=5,
                    command=lambda: self.bus_table.set_row_count(self.nbus.get())).pack(side="left", padx=6)
        self.bus_table = EntryTable(self.form, BUS_COLS)
        self.bus_table.grid(row=self.next_row(), column=0, columnspan=4, sticky="w", pady=4)
        self.bus_table.set_row_count(3)

        self.section("Line / transformer data")
        bar = ttk.Frame(self.form, style="Card.TFrame")
        bar.grid(row=self.next_row(), column=0, columnspan=4, sticky="w")
        ttk.Label(bar, text="Number of lines").pack(side="left")
        self.nline = tk.StringVar(value="3")
        ttk.Spinbox(bar, from_=1, to=120, textvariable=self.nline, width=5,
                    command=lambda: self.line_table.set_row_count(self.nline.get())).pack(side="left", padx=6)
        self.line_table = EntryTable(self.form, LINE_COLS)
        self.line_table.grid(row=self.next_row(), column=0, columnspan=4, sticky="w", pady=4)
        self.line_table.set_row_count(3)

        self.buttons(("Open case…", self.open_case), ("Save case…", self.save_case))
        self.note("Example: Hadi Saadat, Power System Analysis, Example 6.9 (3-bus system).")
        self.example(run=False)

    # ----- data in/out -----
    def example(self, run=True):
        self.set_case({"base_mva": 100, "buses": loadflow.EXAMPLE_BUSES, "lines": loadflow.EXAMPLE_LINES})
        if run:
            self.calculate()

    def set_case(self, case):
        self.base.set(str(case.get("base_mva", 100)))
        names = {v: k for k, v in TYPE_CODES.items()}
        buses = [[names[int(b["type"])], b.get("v", 1.0), b.get("angle", 0), b.get("pg", 0), b.get("qg", 0),
                  b.get("pl", 0), b.get("ql", 0)] for b in case["buses"]]
        lines = [[l["from"], l["to"], l["r"], l["x"], l.get("b_half", 0), l.get("tap", 1)] for l in case["lines"]]
        self.bus_table.set(buses)
        self.line_table.set(lines)
        self.nbus.set(str(len(buses)))
        self.nline.set(str(len(lines)))

    def get_case(self):
        self.bus_table.set_row_count(self.nbus.get())
        self.line_table.set_row_count(self.nline.get())
        buses = []
        for k, row in enumerate(self.bus_table.get(), 1):
            t, v, ang, pg, qg, pl, ql = row
            p = lambda s, n: parse_float(s, f"Bus {k} {n}")  # noqa: E731
            buses.append({"type": TYPE_CODES[t], "v": p(v, "|V|"), "angle": p(ang, "angle"), "pg": p(pg, "Pg"),
                          "qg": p(qg, "Qg"), "pl": p(pl, "Pload"), "ql": p(ql, "Qload")})
        lines = []
        for k, row in enumerate(self.line_table.get(), 1):
            fr, to, r, x, bh, tap = row
            p = lambda s, n: parse_float(s, f"Line {k} {n}")  # noqa: E731
            lines.append({"from": int(p(fr, "From")), "to": int(p(to, "To")), "r": p(r, "R"), "x": p(x, "X"),
                          "b_half": p(bh, "B/2"), "tap": p(tap, "Tap") if tap.strip() else 1.0})
        return {"base_mva": parse_float(self.base.get(), "Base MVA", positive=True, allow_zero=False),
                "buses": buses, "lines": lines}

    def open_case(self):
        path = filedialog.askopenfilename(title="Open load flow case",
                                          filetypes=[("Load flow case", "*.json"), ("All files", "*.*")])
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as fh:
                self.set_case(json.load(fh))
            self.app.status(f"Opened {path}")
        except (OSError, ValueError, KeyError, TypeError) as e:
            messagebox.showerror("Could not open case", f"This file is not a valid case.\n\n{e}")

    def save_case(self):
        try:
            case = self.get_case()
        except InputError as e:
            messagebox.showerror("Please check your input", str(e))
            return
        path = filedialog.asksaveasfilename(title="Save load flow case", defaultextension=".json",
                                            initialfile="load_flow_case.json",
                                            filetypes=[("Load flow case", "*.json")])
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(case, fh, indent=2)
            self.app.status(f"Saved {path}")

    # ----- solve -----
    def compute(self):
        case = self.get_case()
        method = [k for k, v in METHODS.items() if v == self.method_var.get()][0]
        tol = parse_float(self.tol.get(), "Tolerance", positive=True, allow_zero=False)
        maxit = int(parse_float(self.maxit.get(), "Max iterations", positive=True, allow_zero=False))
        res = loadflow.solve_load_flow(case["buses"], case["lines"], case["base_mva"], method, tol, maxit)
        r = self.res
        if res["converged"]:
            r.line(f"Converged in {res['iterations']} iterations ({METHODS[method]}).", "good")
        else:
            r.line(f"Did NOT converge after {res['iterations']} iterations - results below are not valid.", "bad")
            r.line("Try more iterations, the other method, or check the data.", "muted")

        r.h("Bus results")
        r.line(f"  {'Bus':>3} {'Type':>5} {'|V| pu':>9} {'δ (°)':>9} {'Pg MW':>10} {'Qg MVAr':>10}"
               f" {'Pl MW':>9} {'Ql MVAr':>9}", "key")
        names = {v: k for k, v in TYPE_CODES.items()}
        for i, (b, v, sg) in enumerate(zip(case["buses"], res["V"], res["S_generation"]), 1):
            r.line(f"  {i:>3} {names[b['type']]:>5} {abs(v):>9.4f} {math.degrees(np.angle(v)):>9.4f}"
                   f" {sg.real:>10.3f} {sg.imag:>10.3f} {b['pl']:>9.3f} {b['ql']:>9.3f}")
        tg = sum(res["S_generation"])
        tl = complex(sum(b["pl"] for b in case["buses"]), sum(b["ql"] for b in case["buses"]))
        r.line(f"  {'Total':<29} {tg.real:>10.3f} {tg.imag:>10.3f} {tl.real:>9.3f} {tl.imag:>9.3f}", "key")

        r.h("Line flows and losses")
        r.line(f"  {'Line':>7} {'P(i→j) MW':>11} {'Q(i→j)':>9} {'P(j→i) MW':>11} {'Q(j→i)':>9}"
               f" {'Loss MW':>9} {'Loss MVAr':>10}", "key")
        for fl in res["flows"]:
            r.line(f"  {fl['from']:>3}-{fl['to']:<3} {fl['S_from'].real:>11.3f} {fl['S_from'].imag:>9.3f}"
                   f" {fl['S_to'].real:>11.3f} {fl['S_to'].imag:>9.3f} {fl['loss'].real:>9.3f} {fl['loss'].imag:>10.3f}")
        r.kv("Total losses", f"{res['total_loss'].real:.3f} MW,  {res['total_loss'].imag:.3f} MVAr")

        y = res["Ybus"]
        r.h("Bus admittance matrix Ybus (pu)")
        if len(y) <= 8:
            for i in range(len(y)):
                r.line("  " + "  ".join(f"{fmt_rect(y[i, j], 3):>18}" for j in range(len(y))))
        else:
            r.line("  (shown only for systems with up to 8 buses)", "muted")

        r.h("Convergence (largest mismatch per iteration)")
        for k, e in enumerate(res["history"][:30]):
            r.line(f"  iter {k:>3}:  {e:.3e}")
        if len(res["history"]) > 30:
            r.line(f"  … {len(res['history']) - 30} more", "muted")
