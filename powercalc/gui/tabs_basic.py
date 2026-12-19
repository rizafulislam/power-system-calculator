"""Per-unit, symmetrical components and power factor correction tabs."""

import math

from ..core import per_unit, pf_correction, symcomp
from ..core.util import fmt_complex, fmt_num, fmt_polar
from .widgets import CalcTab


class PerUnitTab(CalcTab):
    title = "Per-Unit System"
    subtitle = "Base values, ohm ↔ per-unit conversion, change of base and transformer base voltage. Leave a box empty to skip that part."

    def build(self):
        self.section("1. System base")
        self.s = self.field("Base power, S_base", 100, "MVA")
        self.v = self.field("Base voltage, V_base", 132, "kV (L-L)")

        self.section("2. Convert impedance at this base")
        self.z_ohm = self.field("Impedance in ohm", "10+j40", "Ω")
        self.z_pu = self.field("Impedance in per unit", "", "pu")

        self.section("3. Change of base")
        self.zo = self.field("Z on old base", "j0.1", "pu")
        self.so = self.field("Old base power", 50, "MVA")
        self.vo = self.field("Old base voltage", 11, "kV")
        self.sn = self.field("New base power", 100, "MVA")
        self.vn = self.field("New base voltage", 11, "kV")

        self.section("4. Base voltage across a transformer")
        self.vb1 = self.field("Base kV on known side", 11, "kV")
        self.vr1 = self.field("Transformer rating, that side", 11, "kV")
        self.vr2 = self.field("Transformer rating, other side", 132, "kV")
        self.buttons(("Clear", self.clear))

    def example(self):
        for var, v in [(self.s, 100), (self.v, 132), (self.z_ohm, "10+j40"), (self.z_pu, ""),
                       (self.zo, "j0.1"), (self.so, 50), (self.vo, 11), (self.sn, 100), (self.vn, 11),
                       (self.vb1, 11), (self.vr1, 11), (self.vr2, 132)]:
            var.set(v)
        self.calculate()

    def clear(self):
        for var in (self.z_ohm, self.z_pu, self.zo, self.vb1):
            var.set("")
        self.res.placeholder()

    def compute(self):
        s = self.f(self.s, "Base power", positive=True, allow_zero=False)
        v = self.f(self.v, "Base voltage", positive=True, allow_zero=False)
        b = per_unit.base_values(s, v)
        r = self.res
        r.h("System base")
        r.kv("S_base", fmt_num(s), "MVA")
        r.kv("V_base", fmt_num(v), "kV")
        r.kv("I_base = S / (√3 V)", fmt_num(b["I_base_A"]), "A")
        r.kv("Z_base = V² / S", fmt_num(b["Z_base_ohm"]), "Ω")
        r.kv("Y_base = 1 / Z_base", fmt_num(b["Y_base_S"], 6), "S")

        if self.z_ohm.get().strip():
            z = self.c(self.z_ohm, "Impedance in ohm")
            r.h("Ohm → per unit")
            r.kv("Z (Ω)", fmt_complex(z))
            r.kv("Z (pu) = Z / Z_base", fmt_complex(per_unit.ohm_to_pu(z, s, v)))
        if self.z_pu.get().strip():
            z = self.c(self.z_pu, "Impedance in per unit")
            r.h("Per unit → ohm")
            r.kv("Z (pu)", fmt_complex(z))
            r.kv("Z (Ω) = Z_pu × Z_base", fmt_complex(per_unit.pu_to_ohm(z, s, v)))

        if self.zo.get().strip():
            zo = self.c(self.zo, "Z on old base")
            so = self.f(self.so, "Old base power", positive=True, allow_zero=False)
            vo = self.f(self.vo, "Old base voltage", positive=True, allow_zero=False)
            sn = self.f(self.sn, "New base power", positive=True, allow_zero=False)
            vn = self.f(self.vn, "New base voltage", positive=True, allow_zero=False)
            zn = per_unit.change_base(zo, so, vo, sn, vn)
            r.h("Change of base")
            r.line("  Z_new = Z_old × (V_old / V_new)² × (S_new / S_old)", "muted")
            r.kv("Factor", fmt_num((vo / vn) ** 2 * (sn / so), 6))
            r.kv("Z on new base", fmt_complex(zn), "pu")

        if self.vb1.get().strip():
            vb1 = self.f(self.vb1, "Base kV on known side", positive=True, allow_zero=False)
            vr1 = self.f(self.vr1, "Transformer rating, that side", positive=True, allow_zero=False)
            vr2 = self.f(self.vr2, "Transformer rating, other side", positive=True, allow_zero=False)
            vb2 = per_unit.transformer_secondary_base(vb1, vr1, vr2)
            r.h("Transformer base voltage")
            r.kv("Base kV on other side", fmt_num(vb2), "kV")
            r.kv("Z_base on other side (at S_base)", fmt_num(vb2 ** 2 / s), "Ω")
            r.kv("I_base on other side", fmt_num(s * 1e3 / (math.sqrt(3) * vb2)), "A")


class SymCompTab(CalcTab):
    title = "Symmetrical Components"
    subtitle = "Convert between phase quantities (a, b, c) and sequence components (0, 1, 2) of phase a. Works for voltages or currents."

    DIRS = {"to_seq": "Phase (a, b, c)  →  Sequence (0, 1, 2)",
            "to_phase": "Sequence (0, 1, 2)  →  Phase (a, b, c)"}

    def build(self):
        self.direction = self.choice("Conversion", self.DIRS, "to_seq", width=34, command=self._relabel)
        self.section("Inputs")
        self.x1 = self.field("Va", "1∠0")
        self.x2 = self.field("Vb", "0.8∠-110")
        self.x3 = self.field("Vc", "1.2∠130")
        self.note("a = 1∠120°.   V0 = (Va+Vb+Vc)/3,  V1 = (Va+aVb+a²Vc)/3,  V2 = (Va+a²Vb+aVc)/3")
        self.buttons()

    def _relabel(self):
        names = ("Va", "Vb", "Vc") if self.direction() == "to_seq" else ("V0 (zero)", "V1 (positive)", "V2 (negative)")
        for var, n in zip((self.x1, self.x2, self.x3), names):
            var.label_widget.configure(text=n)

    def example(self):
        self.direction.set("to_seq")
        self._relabel()
        self.x1.set("1∠0"), self.x2.set("0.8∠-110"), self.x3.set("1.2∠130")
        self.calculate()

    def compute(self):
        a, b, c = (self.c(v, n) for v, n in ((self.x1, "first input"), (self.x2, "second input"), (self.x3, "third input")))
        r = self.res
        if self.direction() == "to_seq":
            r.h("Phase quantities")
            for n, x in zip(("Va", "Vb", "Vc"), (a, b, c)):
                r.kv(n, fmt_complex(x))
            out = symcomp.to_sequence(a, b, c)
            r.h("Sequence components (phase a)")
            for n, x in zip(("V0  zero", "V1  positive", "V2  negative"), out):
                r.kv(n, fmt_complex(x))
            if abs(out[1]) > 0:
                r.kv("Unbalance  |V2| / |V1|", f"{abs(out[2]) / abs(out[1]) * 100:.2f}", "%")
                r.kv("Zero-seq.  |V0| / |V1|", f"{abs(out[0]) / abs(out[1]) * 100:.2f}", "%")
        else:
            r.h("Sequence components (phase a)")
            for n, x in zip(("V0", "V1", "V2"), (a, b, c)):
                r.kv(n, fmt_complex(x))
            out = symcomp.to_phase(a, b, c)
            r.h("Phase quantities")
            for n, x in zip(("Va", "Vb", "Vc"), out):
                r.kv(n, fmt_complex(x))
            r.h("Line-to-line")
            va, vb, vc = out
            for n, x in (("Vab", va - vb), ("Vbc", vb - vc), ("Vca", vc - va)):
                r.kv(n, fmt_polar(x))


class PFCorrectionTab(CalcTab):
    title = "Power Factor Correction"
    subtitle = "Capacitor bank size needed to raise the power factor of a load."

    def build(self):
        self.p = self.field("Load active power, P", 100, "kW")
        self.pf1 = self.field("Present power factor", 0.7, "lagging")
        self.pf2 = self.field("Desired power factor", 0.95, "lagging")
        self.v = self.field("Supply voltage", 400, "V (L-L if 3-phase)")
        self.fr = self.field("Frequency", 50, "Hz")
        self.conn = self.choice("Connection", pf_correction.CONNECTIONS, "delta")
        self.buttons()

    def example(self):
        for var, v in ((self.p, 100), (self.pf1, 0.7), (self.pf2, 0.95), (self.v, 400), (self.fr, 50)):
            var.set(v)
        self.conn.set("delta")
        self.calculate()

    def compute(self):
        p = self.f(self.p, "Active power")
        res = pf_correction.pf_correction(
            p, self.f(self.pf1, "Present power factor"), self.f(self.pf2, "Desired power factor"),
            self.f(self.v, "Supply voltage"), self.f(self.fr, "Frequency"), self.conn())
        r = self.res
        r.h("Before and after")
        r.line(f"  {'':<22}{'Before':>14}{'After':>14}", "key")
        r.line(f"  {'Angle φ (°)':<22}{res['phi_old_deg']:>14.3f}{res['phi_new_deg']:>14.3f}")
        r.line(f"  {'Reactive power (kVAr)':<22}{res['Q_old_kVAr']:>14.3f}{res['Q_new_kVAr']:>14.3f}")
        r.line(f"  {'Apparent power (kVA)':<22}{res['S_old_kVA']:>14.3f}{res['S_new_kVA']:>14.3f}")
        r.line(f"  {'Line current (A)':<22}{res['I_line_old_A']:>14.3f}{res['I_line_new_A']:>14.3f}")
        r.h("Capacitor bank")
        r.line("  Qc = P (tan φ1 − tan φ2)", "muted")
        r.kv("Total Qc", fmt_num(res["Qc_kVAr"]), "kVAr")
        if self.conn() != "single":
            r.kv("Qc per phase", fmt_num(res["Qc_per_capacitor_kVAr"]), "kVAr")
        r.kv("Voltage across each capacitor", fmt_num(res["V_capacitor"]), "V")
        r.kv("Capacitance per phase", fmt_num(res["C_uF"]), "µF")
        r.kv("Capacitor current", fmt_num(res["I_cap_A"]), "A")
        r.kv("Line current reduced by", f"{(1 - res['I_line_new_A'] / res['I_line_old_A']) * 100:.2f}", "%")
