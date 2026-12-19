"""Transmission line and fault analysis tabs."""


from ..core import faults, line
from ..core.util import fmt_complex, fmt_num, fmt_polar
from .widgets import CalcTab


class LineTab(CalcTab):
    title = "Transmission Line"
    subtitle = "ABCD parameters, sending-end voltage and current, regulation and efficiency of a 3-phase line."

    INPUT_MODES = {"xb": "R, X (Ω/km) and B (µS/km)", "lc": "R (Ω/km), L (mH/km) and C (nF/km)"}

    def build(self):
        self.mode = self.choice("Line constants given as", self.INPUT_MODES, "xb", width=32, command=self._relabel)
        self.section("Line constants (per km, per phase)")
        self.r = self.field("Resistance R", 0.1, "Ω/km")
        self.x = self.field("Reactance X", 0.5, "Ω/km")
        self.b = self.field("Susceptance B", 3.0, "µS/km")
        self.length = self.field("Length", 150, "km")
        self.fr = self.field("Frequency", 50, "Hz")
        self.model = self.choice("Line model", line.MODELS, "auto", width=32)
        self.note("Auto: short below 80 km, medium (nominal π) up to 250 km, long above 250 km.")
        self.section("Receiving-end load")
        self.vr = self.field("Receiving-end voltage", 132, "kV (L-L)")
        self.p = self.field("Load power", 50, "MW (3φ)")
        self.pf = self.field("Power factor", 0.8)
        self.lag = self.choice("Power factor type", {"lag": "Lagging", "lead": "Leading"}, "lag")
        self.buttons()

    def _relabel(self):
        if self.mode() == "xb":
            self.x.label_widget.configure(text="Reactance X"), self.x.unit_widget.configure(text="Ω/km")
            self.b.label_widget.configure(text="Susceptance B"), self.b.unit_widget.configure(text="µS/km")
        else:
            self.x.label_widget.configure(text="Inductance L"), self.x.unit_widget.configure(text="mH/km")
            self.b.label_widget.configure(text="Capacitance C"), self.b.unit_widget.configure(text="nF/km")

    def example(self):
        self.mode.set("xb"), self._relabel(), self.model.set("auto"), self.lag.set("lag")
        for var, v in ((self.r, 0.1), (self.x, 0.5), (self.b, 3.0), (self.length, 150), (self.fr, 50),
                       (self.vr, 132), (self.p, 50), (self.pf, 0.8)):
            var.set(v)
        self.calculate()

    def compute(self):
        f = self.f(self.fr, "Frequency", positive=True, allow_zero=False)
        rr = self.f(self.r, "Resistance", positive=True)
        x = self.f(self.x, "Reactance / inductance", positive=True)
        b = self.f(self.b, "Susceptance / capacitance", positive=True)
        if self.mode() == "lc":
            x, b = line.lc_to_xb(x, b, f)
        res = line.line_performance(rr, x, b, self.f(self.length, "Length"), self.f(self.vr, "Receiving voltage"),
                                    self.f(self.p, "Load power"), self.f(self.pf, "Power factor"),
                                    lagging=self.lag() == "lag", model=self.model(), freq_hz=f)
        r = self.res
        r.h(f"Model used: {line.MODELS[res['model']]}")
        if self.mode() == "lc":
            r.kv("X = 2πfL", fmt_num(x), "Ω/km")
            r.kv("B = 2πfC", fmt_num(b), "µS/km")
        r.kv("Total series impedance Z", fmt_complex(res["Z"]), "Ω")
        r.kv("Total shunt admittance Y", fmt_complex(res["Y"], 6), "S")
        if res["model"] == "long":
            r.kv("Propagation constant γ", fmt_complex(res["gamma_per_km"], 6), "/km")
            r.kv("Characteristic impedance Zc", fmt_complex(res["Zc"]), "Ω")
            r.kv("Surge impedance loading (SIL)", fmt_num(res["SIL_MW"]), "MW")
            r.kv("Wavelength", fmt_num(res["wavelength_km"], 1), "km")
        r.h("ABCD constants")
        for k, unit in (("A", ""), ("B", "Ω"), ("C", "S"), ("D", "")):
            r.kv(k, fmt_complex(res[k], 6), unit)
        r.kv("Check: AD − BC", fmt_complex(res["AD_minus_BC"], 6), "(should be 1)")
        r.h("Receiving end")
        r.kv("Vr (phase)", fmt_polar(res["Vr_phase"] / 1e3), "kV")
        r.kv("Ir", fmt_polar(res["Ir"]), "A")
        r.kv("Sr", fmt_complex(res["Sr_MVA"]), "MVA")
        r.h("Sending end")
        r.kv("Vs (phase)", fmt_polar(res["Vs_phase"] / 1e3), "kV")
        r.kv("Vs (line-to-line)", fmt_num(res["Vs_line_kV"]), "kV")
        r.kv("Is", fmt_polar(res["Is"]), "A")
        r.kv("Ss", fmt_complex(res["Ss_MVA"]), "MVA")
        r.kv("Sending-end power factor", fmt_num(res["pf_sending"]))
        r.h("Performance")
        r.kv("Line losses", fmt_num(res["loss_MW"]), "MW")
        r.kv("Efficiency", f"{res['efficiency_pct']:.3f}", "%")
        r.kv("No-load receiving voltage |Vs|/|A|", fmt_num(res["Vr_noload_line_kV"]), "kV")
        r.kv("Voltage regulation", f"{res['regulation_pct']:.3f}", "%")
        if res["regulation_pct"] < 0:
            r.line("  Negative regulation: the receiving voltage rises at no load (Ferranti effect).", "muted")


class FaultTab(CalcTab):
    title = "Fault Analysis"
    subtitle = ("Fault current and voltages at a bus from its Thevenin sequence impedances (per unit). "
                "Enter impedances as complex numbers, e.g. j0.25.")

    def build(self):
        self.kind = self.choice("Fault type", faults.FAULT_TYPES, "slg", width=34)
        self.section("Thevenin impedances at the fault (pu)")
        self.z1 = self.field("Positive sequence Z1", "j0.25", "pu")
        self.z2 = self.field("Negative sequence Z2", "j0.35", "pu")
        self.z0 = self.field("Zero sequence Z0", "j0.1", "pu")
        self.zf = self.field("Fault impedance Zf", "0", "pu")
        self.vf = self.field("Pre-fault voltage Vf", "1∠0", "pu")
        self.section("Base (optional, for amperes)")
        self.sb = self.field("Base power", 100, "MVA")
        self.vb = self.field("Base voltage at fault bus", 20, "kV")
        self.buttons(("Compare all fault types", self.compare))

    def example(self):
        self.kind.set("slg")
        for var, v in ((self.z1, "j0.25"), (self.z2, "j0.35"), (self.z0, "j0.1"), (self.zf, "0"),
                       (self.vf, "1∠0"), (self.sb, 100), (self.vb, 20)):
            var.set(v)
        self.calculate()

    def _inputs(self):
        z = [self.c(v, n) for v, n in ((self.z1, "Z1"), (self.z2, "Z2"), (self.z0, "Z0"),
                                        (self.zf, "Zf"), (self.vf, "Vf"))]
        sb = self.f(self.sb, "Base power") if self.sb.get().strip() else None
        vb = self.f(self.vb, "Base voltage") if self.vb.get().strip() else None
        return z, sb, vb

    def compute(self):
        (z1, z2, z0, zf, vf), sb, vb = self._inputs()
        res = faults.fault_analysis(z1, z2, z0, self.kind(), zf, vf, sb, vb)
        r = self.res
        r.h(faults.FAULT_TYPES[self.kind()])
        r.kv("Fault current", fmt_polar(res["I_fault_pu"]), "pu")
        if "I_fault_A" in res:
            r.kv("Fault current", fmt_num(res["I_fault_A"], 2), "A")
            r.kv("Base current", fmt_num(res["I_base_A"], 2), "A")
        if "fault_MVA" in res:
            r.kv("Fault level", fmt_num(res["fault_MVA"], 2), "MVA")
        r.h("Sequence currents (phase a)")
        for n, x in zip(("Ia0", "Ia1", "Ia2"), res["I_seq"]):
            r.kv(n, fmt_complex(x), "pu")
        r.h("Phase currents")
        for k, (n, x) in enumerate(zip(("Ia", "Ib", "Ic"), res["I_phase"])):
            amps = f"   = {fmt_num(res['I_phase_A'][k], 2)} A" if "I_phase_A" in res else ""
            r.kv(n, fmt_polar(x) + " pu" + amps)
        r.h("Sequence voltages at fault")
        for n, x in zip(("Va0", "Va1", "Va2"), res["V_seq"]):
            r.kv(n, fmt_complex(x), "pu")
        r.h("Phase voltages at fault (to ground)")
        for k, (n, x) in enumerate(zip(("Va", "Vb", "Vc"), res["V_phase"])):
            kv = f"   = {fmt_num(res['V_phase_kV'][k], 3)} kV" if "V_phase_kV" in res else ""
            r.kv(n, fmt_polar(x) + " pu" + kv)
        va, vb_, vc = res["V_phase"]
        r.h("Line-to-line voltages")
        for n, x in (("Vab", va - vb_), ("Vbc", vb_ - vc), ("Vca", vc - va)):
            r.kv(n, fmt_polar(x), "pu")

    def compare(self):
        try:
            (z1, z2, z0, zf, vf), sb, vb = self._inputs()
            self.res.clear()
            r = self.res
            r.h("All fault types at this bus")
            amps = sb and vb
            r.line(f"  {'Fault type':<38}{'|If| (pu)':>12}" + (f"{'|If| (A)':>14}" if amps else ""), "key")
            for k, name in faults.FAULT_TYPES.items():
                res = faults.fault_analysis(z1, z2, z0, k, zf, vf, sb, vb)
                line_ = f"  {name:<38}{abs(res['I_fault_pu']):>12.4f}"
                if amps:
                    line_ += f"{res['I_fault_A']:>14.1f}"
                r.line(line_)
            r.line("")
            r.line("  For SLG and DLG faults, If is the current into ground (3·Ia0).", "muted")
            r.line("  For an LL fault, If is the current in phase b.", "muted")
        except Exception as e:
            self.res.clear()
            self.res.line("Please check your input:", "bad")
            self.res.line(str(e))
