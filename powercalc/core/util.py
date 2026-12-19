"""Small helpers shared by all calculators: parsing and formatting complex numbers."""

import cmath
import math
import re

SQRT3 = math.sqrt(3)


class InputError(ValueError):
    """Raised when the user types something the calculator cannot use."""


def polar(mag, angle_deg):
    """Complex number from magnitude and angle in degrees."""
    return cmath.rect(mag, math.radians(angle_deg))


_POLAR_RE = re.compile(r"^\s*([-+]?[\d.eE+-]+)\s*(?:∠|<|@|/_)\s*([-+]?[\d.eE+-]+)\s*(?:°|deg)?\s*$")


def parse_complex(text, name="value"):
    """Parse what a student would type for a complex number.

    Accepts:  0.1+0.2j   0.1+j0.2   j0.25   -j0.1   0.5   1∠30   1<30   1@-30
    """
    s = str(text).strip().replace(" ", "").replace("i", "j").replace("J", "j")
    if not s:
        raise InputError(f"'{name}' is empty.")
    m = _POLAR_RE.match(s)
    if m:
        try:
            return polar(float(m.group(1)), float(m.group(2)))
        except ValueError:
            raise InputError(f"Could not read '{text}' for {name}.") from None
    # Move a leading 'j' after the number: j0.2 -> 0.2j, -j0.2 -> -0.2j, +j0.2 -> +0.2j
    s = re.sub(r"(^|[+-])j([\d.]+(?:[eE][-+]?\d+)?)", r"\g<1>\g<2>j", s)
    if s in ("j", "+j"):
        s = "1j"
    elif s == "-j":
        s = "-1j"
    try:
        return complex(s)
    except ValueError:
        raise InputError(
            f"Could not read '{text}' for {name}.\n"
            "Use forms like 0.1+j0.2, 0.2j, 0.5 or 1∠30 (also 1<30)."
        ) from None


def parse_float(text, name="value", positive=False, allow_zero=True):
    try:
        v = float(str(text).strip())
    except ValueError:
        raise InputError(f"'{name}' must be a number (got '{text}').") from None
    if positive and (v < 0 or (v == 0 and not allow_zero)):
        raise InputError(f"'{name}' must be greater than zero.")
    if not math.isfinite(v):
        raise InputError(f"'{name}' must be a finite number.")
    return v


def fmt_num(x, digits=4):
    if abs(x) < 1e-10:       # hide floating-point noise like 4.6e-16
        return "0"
    ax = abs(x)
    if ax >= 1e6 or ax < 1e-4:
        return f"{x:.{digits}e}"
    return f"{x:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{x:.0f}"


def fmt_polar(z, digits=4):
    """'0.9710 ∠ -2.696°'"""
    z = complex(z.real if abs(z.real) > 1e-10 else 0.0, z.imag if abs(z.imag) > 1e-10 else 0.0)
    mag = abs(z)
    ang = math.degrees(cmath.phase(z)) if mag > 0 else 0.0
    return f"{fmt_num(mag, digits)} ∠ {ang:.3f}°"


def fmt_rect(z, digits=4):
    re_, im = z.real, z.imag
    sign = "+" if im >= 0 else "-"
    return f"{fmt_num(re_, digits)} {sign} j{fmt_num(abs(im), digits)}"


def fmt_complex(z, digits=4):
    """Both forms, e.g. '0.9707 - j0.0457  (0.9718 ∠ -2.696°)'"""
    return f"{fmt_rect(z, digits)}   ({fmt_polar(z, digits)})"
