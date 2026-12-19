"""Main window: fonts, theme, menu and the tabs."""

import sys
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from .. import __app_name__, __author__, __version__
from .tab_loadflow import LoadFlowTab
from .tabs_basic import PerUnitTab, PFCorrectionTab, SymCompTab
from .tabs_line_fault import FaultTab, LineTab
from .tabs_operation import DispatchTab, StabilityTab
from .widgets import ACCENT, BG, MUTED, PANEL, TEXT

REPO_URL = "https://github.com/"  # replace with your repository link after publishing

TABS = [
    ("Per-Unit", PerUnitTab),
    ("Transmission Line", LineTab),
    ("Fault Analysis", FaultTab),
    ("Symmetrical Comp.", SymCompTab),
    ("Load Flow", LoadFlowTab),
    ("Economic Dispatch", DispatchTab),
    ("Stability", StabilityTab),
    ("PF Correction", PFCorrectionTab),
]


def resource(rel):
    """Path to a bundled file, both when run from source and from the installed .exe."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return base / rel


def enable_high_dpi():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


class App(tk.Tk):
    BASE_SIZE = 11

    def __init__(self):
        enable_high_dpi()
        super().__init__()
        self.title(f"{__app_name__}  v{__version__}")
        self.configure(bg=BG)
        self.minsize(900, 560)
        self._set_icon()
        self.size = self.BASE_SIZE
        self._fonts()
        self._style()
        self._menu()
        self._layout()
        self._fit_window()

    # ----- setup -----
    def _set_icon(self):
        try:
            if sys.platform == "win32":
                self.iconbitmap(default=str(resource("assets/icon.ico")))
            else:
                self._icon_img = tk.PhotoImage(file=str(resource("assets/icon.png")))
                self.iconphoto(True, self._icon_img)
        except (tk.TclError, OSError):
            pass

    def _fonts(self):
        families = set(tkfont.families(self))
        ui = next((f for f in ("Segoe UI", "Helvetica Neue", "DejaVu Sans", "Arial") if f in families), "TkDefaultFont")
        mono = next((f for f in ("Consolas", "Cascadia Mono", "Menlo", "DejaVu Sans Mono") if f in families), "TkFixedFont")
        self.ui_family, self.mono_family = ui, mono
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
            tkfont.nametofont(name).configure(family=ui)
        self.named = {
            "TkDefaultFont": (ui, 0, "normal"), "TkTextFont": (ui, 0, "normal"), "TkMenuFont": (ui, 0, "normal"),
            "TitleFont": (ui, 5, "bold"), "SectionFont": (ui, 1, "bold"), "AppTitle": (ui, 4, "bold"),
            "ResultFont": (mono, 0, "normal"), "ResultHead": (mono, 1, "bold"), "SmallFont": (ui, -2, "normal"),
            "ButtonFont": (ui, 0, "bold"),
        }
        self._font_refs = []  # keep custom fonts alive (Tk deletes them when the Python object goes)
        for name, (fam, delta, weight) in self.named.items():
            if name in tkfont.names(self):
                tkfont.nametofont(name).configure(family=fam, size=self.size + delta, weight=weight)
            else:
                self._font_refs.append(tkfont.Font(self, name=name, family=fam, size=self.size + delta,
                                                   weight=weight))

    def _apply_size(self):
        for name, (_, delta, _) in self.named.items():
            tkfont.nametofont(name).configure(size=max(6, self.size + delta))
        self.status(f"Text size {self.size}")

    def zoom(self, step):
        self.size = self.BASE_SIZE if step == 0 else min(22, max(8, self.size + step))
        self._apply_size()

    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=TEXT, font="TkDefaultFont")
        s.configure("Card.TFrame", background=BG)
        s.configure("Header.TFrame", background=ACCENT)
        s.configure("Header.TLabel", background=ACCENT, foreground="white", font="AppTitle")
        s.configure("HeaderSub.TLabel", background=ACCENT, foreground="#dce7fb")
        s.configure("TLabel", background=BG, foreground=TEXT)
        s.configure("Title.TLabel", font="TitleFont", foreground=TEXT, background=BG)
        s.configure("Section.TLabel", font="SectionFont", foreground=ACCENT, background=BG)
        s.configure("Muted.TLabel", foreground=MUTED, background=BG)
        s.configure("TableHead.TLabel", foreground=MUTED, background=BG, font="SmallFont")
        s.configure("Status.TLabel", background=PANEL, foreground=MUTED, padding=(10, 4))
        s.configure("TEntry", fieldbackground=BG, padding=4, bordercolor="#c5ccd8", lightcolor="#c5ccd8")
        s.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])
        s.configure("TCombobox", fieldbackground=BG, padding=3, arrowsize=14)
        s.map("TCombobox", fieldbackground=[("readonly", BG)], selectbackground=[("readonly", BG)],
              selectforeground=[("readonly", TEXT)])
        s.configure("TButton", padding=(12, 6), background=PANEL, bordercolor="#c5ccd8")
        s.map("TButton", background=[("active", "#e8edf5")])
        s.configure("Small.TButton", padding=(8, 2))
        s.configure("Accent.TButton", background=ACCENT, foreground="white", bordercolor=ACCENT, font="ButtonFont",
                    padding=(18, 6))
        s.map("Accent.TButton", background=[("active", "#174a97"), ("pressed", "#123b78")])
        s.configure("TNotebook", background=PANEL, borderwidth=0, tabmargins=(8, 6, 8, 0))
        s.configure("TNotebook.Tab", padding=(14, 7), background=PANEL, foreground=MUTED, borderwidth=0)
        s.map("TNotebook.Tab", background=[("selected", BG)], foreground=[("selected", ACCENT)],
              expand=[("selected", (0, 2, 0, 0))])
        s.configure("TPanedwindow", background="#e3e7ee")
        s.configure("TSpinbox", fieldbackground=BG, padding=3, arrowsize=12)
        self.option_add("*TCombobox*Listbox.font", "TkDefaultFont")
        self.option_add("*TCombobox*Listbox.background", BG)

    def _menu(self):
        m = tk.Menu(self)
        filem = tk.Menu(m, tearoff=False)
        filem.add_command(label="Copy results", accelerator="Ctrl+Shift+C", command=lambda: self.current().copy_results())
        filem.add_command(label="Save results…", accelerator="Ctrl+S", command=lambda: self.current().save_results())
        filem.add_separator()
        filem.add_command(label="Exit", command=self.destroy)
        m.add_cascade(label="File", menu=filem)
        view = tk.Menu(m, tearoff=False)
        view.add_command(label="Larger text", accelerator="Ctrl++", command=lambda: self.zoom(1))
        view.add_command(label="Smaller text", accelerator="Ctrl+-", command=lambda: self.zoom(-1))
        view.add_command(label="Reset text size", accelerator="Ctrl+0", command=lambda: self.zoom(0))
        m.add_cascade(label="View", menu=view)
        helpm = tk.Menu(m, tearoff=False)
        helpm.add_command(label="How to enter numbers", command=self.show_input_help)
        helpm.add_command(label="Project page", command=lambda: webbrowser.open(REPO_URL))
        helpm.add_command(label="About", command=self.show_about)
        m.add_cascade(label="Help", menu=helpm)
        self.config(menu=m)
        self.bind_all("<Control-plus>", lambda e: self.zoom(1))
        self.bind_all("<Control-equal>", lambda e: self.zoom(1))
        self.bind_all("<Control-KP_Add>", lambda e: self.zoom(1))
        self.bind_all("<Control-minus>", lambda e: self.zoom(-1))
        self.bind_all("<Control-KP_Subtract>", lambda e: self.zoom(-1))
        self.bind_all("<Control-0>", lambda e: self.zoom(0))
        self.bind_all("<Control-s>", lambda e: self.current().save_results())
        self.bind_all("<Control-Shift-C>", lambda e: self.current().copy_results())
        self.bind_all("<F5>", lambda e: self.current().calculate())

    def _layout(self):
        header = ttk.Frame(self, style="Header.TFrame", padding=(16, 10))
        header.pack(fill="x")
        ttk.Label(header, text="⚡ " + __app_name__, style="Header.TLabel").pack(side="left")
        ttk.Label(header, text="Offline calculator for power system problems   ·   F5 = Calculate   ·   Ctrl +/− = text size",
                  style="HeaderSub.TLabel").pack(side="right")

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True)
        self.tabs = []
        for name, cls in TABS:
            tab = cls(self.nb, self)
            self.nb.add(tab, text=name)
            self.tabs.append(tab)

        self.status_var = tk.StringVar(value=f"Ready  ·  v{__version__}")
        ttk.Label(self, textvariable=self.status_var, style="Status.TLabel").pack(fill="x", side="bottom")

    def _fit_window(self):
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(1360, int(sw * 0.92)), min(860, int(sh * 0.86))
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{max(0, (sh - h) // 3)}")
        if sw <= 1400 and sys.platform == "win32":
            try:
                self.state("zoomed")
            except tk.TclError:
                pass

    # ----- helpers -----
    def current(self):
        return self.tabs[self.nb.index("current")]

    def status(self, msg):
        self.status_var.set(msg)

    def show_about(self):
        messagebox.showinfo(
            "About",
            f"{__app_name__}\nVersion {__version__}\n\nBy {__author__}\n"
            "Department of EEE, Jashore University of Science & Technology\n\n"
            "Free and open source (MIT License). Works fully offline.")

    def show_input_help(self):
        messagebox.showinfo(
            "How to enter numbers",
            "Complex numbers (impedance, voltage, current):\n"
            "   0.1+j0.2     0.1+0.2j     j0.25     -j0.1\n"
            "   1∠30   or   1<30   or   1@30   (magnitude, angle in degrees)\n\n"
            "Plain numbers:  132   0.8   1e-6\n\n"
            "Press Enter in any box or F5 to calculate.\n"
            "Every tab has a 'Load example' button with a worked textbook problem.")


def main():
    app = App()
    app.mainloop()
