# Power System Calculator

[![Build Windows app](https://github.com/rizafulislam/power-system-calculator/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/rizafulislam/power-system-calculator/actions/workflows/build.yml)

If you are checking an undergraduate power system problem by hand, knowing only the final answer makes it hard to spot where a sign or per-unit conversion drifted. I built this offline Python and Tkinter desktop calculator (Department of EEE, JUST) to solve standard steady-state and transient problems while displaying intermediate values—`ABCD` constants, sequence currents, `Y_bus`, and solver convergence history—alongside each result.

All numerical solvers live in `powercalc/core/` using plain Python and NumPy with no GUI coupling, so the math can be read and tested independently of Tkinter.

## Windows downloads (v1.0.0)

Both versions run offline on 64-bit Windows and include Python and the required packages.

- [Windows installer (.exe)](https://github.com/rizafulislam/power-system-calculator/releases/download/v1.0.0/PowerSystemCalculator-Setup-1.0.0.exe) — Run the installer and follow the setup prompts.
- [Portable version (.zip)](https://github.com/rizafulislam/power-system-calculator/releases/download/v1.0.0/PowerSystemCalculator-Portable-1.0.0.zip) — Extract the entire ZIP, then open `PowerSystemCalculator.exe` from the extracted folder. Keep the `_internal` folder alongside it.

[View the latest release and notes](https://github.com/rizafulislam/power-system-calculator/releases/latest)

![Load flow tab](docs/screenshot-loadflow.png)

> Educational use only: the solvers implement idealized textbook formulations (lossless economic dispatch, symmetrical-component fault models, single-machine-infinite-bus equal-area criterion). This tool is not validated for utility operations, protection relay settings, or commercial design.

## Modules

| Module | Formulations Implemented |
|---|---|
| `powercalc/core/per_unit.py` | Base current/impedance/admittance, Ω ↔ pu, change of base, transformer turns-ratio base propagation |
| `powercalc/core/line.py` | Short, medium (nominal π / T), and long transmission-line models: `ABCD`, `V_s`, `I_s`, voltage regulation, efficiency, `Z_c`, SIL |
| `powercalc/core/faults.py` | 3-phase, SLG, LL, and DLG fault calculations from `Z_1`, `Z_2`, `Z_0` in pu and amperes |
| `powercalc/core/symcomp.py` | Phase ↔ symmetrical sequence conversion and unbalance factor |
| `powercalc/core/loadflow.py` | `Y_bus` assembly (off-nominal tap ratios), Newton–Raphson (polar) and Gauss–Seidel load flow, line flows and losses, JSON case I/O |
| `powercalc/core/dispatch.py` | Economic load dispatch via λ-iteration with generator limits (transmission losses neglected) |
| `powercalc/core/stability.py` | Equal-area criterion (`δ_0`, `δ_cr`, `δ_max`, critical clearing time via RK4 swing integration, stability verdict, power–angle curve) |
| `powercalc/core/pf_correction.py` | Shunt capacitor kVAr and µF sizing for single-phase, star, and delta banks |

Worked examples in the GUI follow Hadi Saadat, *Power System Analysis*. Complex inputs accept `0.1+j0.2`, `0.2j`, `j0.25`, `1∠30`, or `1<30`.

![Fault analysis tab](docs/screenshot-fault.png)
![Transient stability tab](docs/screenshot-stability.png)

## Running from Source and Tests

Requires Python 3.10 or newer with Tkinter:

```bash
pip install -r requirements.txt
python main.py
```

Run the automated test suite (31 textbook reference checks + 8 boundary, inertia validation, and non-convergence tests):

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

Windows PowerShell uses the same commands from the repository root.

## Building the Windows app

The [GitHub Actions workflow](.github/workflows/build.yml) runs the test suite before packaging the app with PyInstaller and creating the installer with Inno Setup. The [v1.0.0 release build](https://github.com/rizafulislam/power-system-calculator/actions/runs/50532705904) produced both Windows downloads.

To build locally, run `build.bat` from the project folder on Windows. Install Inno Setup 6 if you also want to create the installer.

## Limitations

- Single-machine-infinite-bus stability ignores damping, exciter/governor dynamics, and multi-machine interactions.
- Economic dispatch ignores transmission losses and ramp/reserve constraints.
- Load flow does not automatically switch PV buses to PQ when reactive-power (`Q`) limits are hit.
- Fault calculations assume balanced positive/negative/zero-sequence equivalents supplied by the user.

## Project Structure

```text
main.py                      Application entry point
powercalc/core/              Pure Python + NumPy solvers (no GUI imports)
powercalc/gui/               Tkinter interface organized by tab group
tests/test_core.py           Textbook-reference verification tests (31 tests)
tests/test_boundary.py       Boundary, infeasible input, and non-convergence tests (8 tests)
assets/                      Application icon files
docs/                        GUI screenshots
.github/workflows/build.yml  Automated test and Windows packaging workflow
```

## References

- H. Saadat, *Power System Analysis*, McGraw-Hill / PSA Publishing.
- J. J. Grainger and W. D. Stevenson, *Power System Analysis*, McGraw-Hill.

## License

[MIT](LICENSE) © 2026 Md. Rizaful Islam
