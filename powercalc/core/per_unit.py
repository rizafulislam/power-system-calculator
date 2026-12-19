"""Per-unit system: base values and change of base."""

from .util import SQRT3, InputError


def base_values(s_base_mva, v_base_kv, three_phase=True):
    """Base current (A), impedance (ohm) and admittance (S)."""
    if s_base_mva <= 0 or v_base_kv <= 0:
        raise InputError("Base MVA and base kV must be greater than zero.")
    z_base = v_base_kv ** 2 / s_base_mva
    if three_phase:
        i_base = s_base_mva * 1e6 / (SQRT3 * v_base_kv * 1e3)
    else:
        i_base = s_base_mva * 1e6 / (v_base_kv * 1e3)
    return {"S_base_MVA": s_base_mva, "V_base_kV": v_base_kv,
            "I_base_A": i_base, "Z_base_ohm": z_base, "Y_base_S": 1 / z_base}


def change_base(z_pu_old, s_old_mva, v_old_kv, s_new_mva, v_new_kv):
    """Z_new = Z_old (V_old/V_new)^2 (S_new/S_old)"""
    for v in (s_old_mva, v_old_kv, s_new_mva, v_new_kv):
        if v <= 0:
            raise InputError("All base values must be greater than zero.")
    return z_pu_old * (v_old_kv / v_new_kv) ** 2 * (s_new_mva / s_old_mva)


def ohm_to_pu(z_ohm, s_base_mva, v_base_kv):
    return z_ohm / base_values(s_base_mva, v_base_kv)["Z_base_ohm"]


def pu_to_ohm(z_pu, s_base_mva, v_base_kv):
    return z_pu * base_values(s_base_mva, v_base_kv)["Z_base_ohm"]


def transformer_secondary_base(v_base_primary_kv, v_rated_primary_kv, v_rated_secondary_kv):
    """Base voltage carried through a transformer by its turns ratio."""
    if v_rated_primary_kv <= 0:
        raise InputError("Transformer rated voltage must be greater than zero.")
    return v_base_primary_kv * v_rated_secondary_kv / v_rated_primary_kv
