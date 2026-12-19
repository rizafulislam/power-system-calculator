"""Symmetrical components (Fortescue)."""

import cmath
import math

A = cmath.rect(1, math.radians(120))  # operator a = 1∠120°


def to_sequence(va, vb, vc):
    """Phase -> (zero, positive, negative) sequence of phase a."""
    v0 = (va + vb + vc) / 3
    v1 = (va + A * vb + A * A * vc) / 3
    v2 = (va + A * A * vb + A * vc) / 3
    return v0, v1, v2


def to_phase(v0, v1, v2):
    """(zero, positive, negative) of phase a -> phases a, b, c."""
    va = v0 + v1 + v2
    vb = v0 + A * A * v1 + A * v2
    vc = v0 + A * v1 + A * A * v2
    return va, vb, vc
