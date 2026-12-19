"""Reusable widgets: scrollable panel, results box, entry tables and the base class for every tab."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ..core.util import InputError, fmt_complex, fmt_num, parse_complex, parse_float

BG = "#ffffff"
PANEL = "#f5f7fa"
ACCENT = "#1f5fbf"
TEXT = "#1d2433"
MUTED = "#5b6578"
GOOD = "#1a7f37"
BAD = "#c62828"


class ScrollFrame(ttk.Frame):
    """A frame that scrolls vertically when its content is taller than the window."""

    def __init__(self, master, **kw):
        super().__init__(master, **kw)
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, borderwidth=0)
        self.vbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas, style="Card.TFrame", padding=(14, 10))
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.vbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.vbar.pack(side="right", fill="y")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        self.bind("<Enter>", self._bind_wheel)
        self.bind("<Leave>", self._unbind_wheel)

    def _bind_wheel(self, _e=None):
        self.canvas.bind_all("<MouseWheel>", self._on_wheel)
        self.canvas.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-2, "units"))
        self.canvas.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(2, "units"))

    def _unbind_wheel(self, _e=None):
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_wheel(self, e):
        if self.inner.winfo_reqheight() > self.canvas.winfo_height():
            self.canvas.yview_scroll(int(-e.delta / 120) * 2, "units")


class ResultBox(ttk.Frame):
    """Read-only text area with headings, aligned key/value lines and colored verdicts."""

    def __init__(self, master, **kw):
        super().__init__(master, **kw)
        self.text = tk.Text(self, wrap="none", font="ResultFont", bg=BG, fg=TEXT, relief="flat",
                            padx=14, pady=10, borderwidth=0, highlightthickness=1,
                            highlightbackground="#d7dde8", insertwidth=0)
        ys = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        xs = ttk.Scrollbar(self, orient="horizontal", command=self.text.xview)
        self.text.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.text.tag_configure("h", font="ResultHead", foreground=ACCENT, spacing1=8, spacing3=4)
        self.text.tag_configure("muted", foreground=MUTED)
        self.text.tag_configure("good", foreground=GOOD, font="ResultHead")
        self.text.tag_configure("bad", foreground=BAD, font="ResultHead")
        self.text.tag_configure("key", foreground=MUTED)
        self.text.bind("<Key>", self._readonly)
        self.placeholder()

    @staticmethod
    def _readonly(e):
        # allow copy / select-all, block typing
        if (e.state & 0x4) and e.keysym.lower() in ("c", "a"):
            if e.keysym.lower() == "a":
                e.widget.tag_add("sel", "1.0", "end")
                return "break"
            return None
        if e.keysym in ("Left", "Right", "Up", "Down", "Prior", "Next", "Home", "End"):
            return None
        return "break"

    def placeholder(self):
        self.clear()
        self.line("Enter your values on the left and press  Calculate  (or F5).", "muted")
        self.line("Try  Load example  to see a worked textbook problem.", "muted")
        self.line("")
        self.line("Complex numbers:  0.1+j0.2   0.2j   j0.25   1∠30   1<30", "muted")

    def clear(self):
        self.text.delete("1.0", "end")

    def h(self, title):
        self.text.insert("end", title + "\n", "h")

    def line(self, s="", tag=None):
        self.text.insert("end", s + "\n", tag or ())

    def kv(self, key, value, unit="", width=34):
        width = max(width, len(key) + 2)
        self.text.insert("end", f"  {key:<{width}}", "key")
        self.text.insert("end", f"{value} {unit}".rstrip() + "\n")

    def get(self):
        return self.text.get("1.0", "end").strip()


class EntryTable(ttk.Frame):
    """A simple grid of entry boxes (and optional drop-downs) used for bus, line and unit data."""

    def __init__(self, master, columns, **kw):
        """columns: list of (header, width, default) or (header, width, default, [choices])."""
        super().__init__(master, style="Card.TFrame", **kw)
        self.columns = columns
        self.rows = []
        for c, col in enumerate(columns):
            ttk.Label(self, text=col[0], style="TableHead.TLabel", anchor="center").grid(
                row=0, column=c + 1, padx=2, pady=(0, 4), sticky="ew")
        ttk.Label(self, text="#", style="TableHead.TLabel").grid(row=0, column=0, padx=(0, 4))

    def set_row_count(self, n):
        n = max(1, int(n))
        while len(self.rows) < n:
            r = len(self.rows) + 1
            lbl = ttk.Label(self, text=str(r), style="Muted.TLabel")
            lbl.grid(row=r, column=0, padx=(0, 4))
            cells = [lbl]
            for c, col in enumerate(self.columns):
                var = tk.StringVar(value=str(col[2]).replace("{n}", str(r)))
                if len(col) > 3:
                    w = ttk.Combobox(self, textvariable=var, values=col[3], width=col[1], state="readonly")
                else:
                    w = ttk.Entry(self, textvariable=var, width=col[1], justify="center")
                w.grid(row=r, column=c + 1, padx=2, pady=2, sticky="ew")
                cells.append((w, var))
            self.rows.append(cells)
        while len(self.rows) > n:
            cells = self.rows.pop()
            cells[0].destroy()
            for w, _ in cells[1:]:
                w.destroy()

    def get(self):
        return [[var.get() for _, var in cells[1:]] for cells in self.rows]

    def set(self, data):
        self.set_row_count(len(data))
        for cells, values in zip(self.rows, data):
            for (_, var), v in zip(cells[1:], values):
                var.set(str(v))


class CalcTab(ttk.Frame):
    """Base class: input panel on the left, results on the right."""

    title = "Calculator"
    subtitle = ""

    def __init__(self, master, app):
        super().__init__(master, style="Card.TFrame")
        self.app = app
        paned = ttk.PanedWindow(self, orient="horizontal")
        paned.pack(fill="both", expand=True)

        left = ttk.Frame(paned, style="Card.TFrame")
        self.scroll = ScrollFrame(left)
        self.scroll.pack(fill="both", expand=True)
        self.form = self.scroll.inner

        right = ttk.Frame(paned, style="Card.TFrame", padding=(6, 10, 12, 10))
        bar = ttk.Frame(right, style="Card.TFrame")
        bar.pack(fill="x", pady=(0, 6))
        ttk.Label(bar, text="Results", style="Section.TLabel").pack(side="left")
        ttk.Button(bar, text="Save…", command=self.save_results, style="Small.TButton").pack(side="right")
        ttk.Button(bar, text="Copy", command=self.copy_results, style="Small.TButton").pack(side="right", padx=4)
        self.results_area = ttk.Frame(right, style="Card.TFrame")
        self.results_area.pack(fill="both", expand=True)
        self.res = ResultBox(self.results_area)
        self.res.pack(fill="both", expand=True)

        paned.add(left, weight=self.left_weight)
        paned.add(right, weight=3)
        self.paned = paned
        self._sash_set = False
        paned.bind("<Configure>", self._initial_sash)
        self._wrapped = []

        ttk.Label(self.form, text=self.title, style="Title.TLabel").grid(row=0, column=0, columnspan=4, sticky="w")
        if self.subtitle:
            sub = ttk.Label(self.form, text=self.subtitle, style="Muted.TLabel", wraplength=self.wrap)
            sub.grid(row=1, column=0, columnspan=4, sticky="w", pady=(0, 8))
            self._wrapped.append(sub)
        self._row = 2
        self.build()
        self.scroll.canvas.bind("<Configure>", self._rewrap, add="+")

    left_weight = 2
    left_fraction = 0.44
    wrap = 430

    def _initial_sash(self, e):
        if not self._sash_set and e.width > 200:
            self._sash_set = True
            self.paned.sashpos(0, int(e.width * self.left_fraction))

    def _rewrap(self, e):
        for lbl in self._wrapped:
            lbl.configure(wraplength=max(200, e.width - 40))

    # ----- form helpers -----
    def next_row(self):
        self._row += 1
        return self._row

    def section(self, text):
        ttk.Label(self.form, text=text, style="Section.TLabel").grid(
            row=self.next_row(), column=0, columnspan=4, sticky="w", pady=(12, 4))

    def note(self, text):
        lbl = ttk.Label(self.form, text=text, style="Muted.TLabel", wraplength=self.wrap)
        lbl.grid(row=self.next_row(), column=0, columnspan=4, sticky="w", pady=(0, 4))
        self._wrapped.append(lbl)

    def field(self, label, default="", unit="", width=13):
        r = self.next_row()
        lbl = ttk.Label(self.form, text=label)
        lbl.grid(row=r, column=0, sticky="w", pady=3, padx=(0, 10))
        var = tk.StringVar(value=str(default))
        ent = ttk.Entry(self.form, textvariable=var, width=width)
        ent.grid(row=r, column=1, sticky="ew", pady=3)
        ent.bind("<Return>", lambda e: self.calculate())
        u = ttk.Label(self.form, text=unit, style="Muted.TLabel")
        u.grid(row=r, column=2, sticky="w", padx=(6, 0))
        var.label_widget, var.unit_widget = lbl, u
        return var

    def choice(self, label, options, default_key, width=26, command=None):
        """options: dict key -> display text. Returns a getter for the selected key."""
        r = self.next_row()
        ttk.Label(self.form, text=label).grid(row=r, column=0, sticky="w", pady=3, padx=(0, 10))
        keys, names = list(options), list(options.values())
        var = tk.StringVar(value=options[default_key])
        cb = ttk.Combobox(self.form, textvariable=var, values=names, state="readonly", width=width)
        cb.grid(row=r, column=1, columnspan=2, sticky="ew", pady=3)
        if command:
            cb.bind("<<ComboboxSelected>>", lambda e: command())

        def get():
            return keys[names.index(var.get())]

        def set_(key):
            var.set(options[key])

        get.set = set_
        return get

    def buttons(self, *extra):
        r = self.next_row()
        f = ttk.Frame(self.form, style="Card.TFrame")
        f.grid(row=r, column=0, columnspan=4, sticky="w", pady=(14, 4))
        ttk.Button(f, text="Calculate", style="Accent.TButton", command=self.calculate).pack(side="left")
        for text, cmd in extra:
            ttk.Button(f, text=text, command=cmd).pack(side="left", padx=(8, 0))
        if hasattr(self, "example"):
            ttk.Button(f, text="Load example", command=self.example).pack(side="left", padx=(8, 0))
        return f

    # ----- parsing helpers -----
    @staticmethod
    def f(var, name, **kw):
        return parse_float(var.get(), name, **kw)

    @staticmethod
    def c(var, name):
        return parse_complex(var.get(), name)

    # ----- actions -----
    def calculate(self):
        try:
            self.res.clear()
            self.compute()
            self.res.text.see("1.0")
        except InputError as e:
            self.res.clear()
            self.res.line("Please check your input:", "bad")
            self.res.line(str(e))
        except Exception as e:  # never crash the app on a bad number
            self.res.clear()
            self.res.line("Could not calculate:", "bad")
            self.res.line(f"{type(e).__name__}: {e}")

    def compute(self):
        raise NotImplementedError

    def build(self):
        raise NotImplementedError

    def copy_results(self):
        self.clipboard_clear()
        self.clipboard_append(self.res.get())
        self.app.status(f"{self.title}: results copied to clipboard")

    def save_results(self):
        path = filedialog.asksaveasfilename(
            title="Save results", defaultextension=".txt",
            initialfile=self.title.replace(" ", "_") + "_results.txt",
            filetypes=[("Text file", "*.txt"), ("All files", "*.*")])
        if path:
            try:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(self.res.get() + "\n")
                self.app.status(f"Saved {path}")
            except OSError as e:
                messagebox.showerror("Save failed", str(e))


__all__ = ["CalcTab", "EntryTable", "ResultBox", "ScrollFrame", "fmt_complex", "fmt_num",
           "BG", "PANEL", "ACCENT", "TEXT", "MUTED", "GOOD", "BAD"]
