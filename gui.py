"""
Graphical simulator (Tkinter + matplotlib).

Module owner: Benjamin Delali Ahorsode (shared code)

Change any setting on the left and the simulation reruns straight away, so
you can see on screen how the quantum, the switch cost or the MLFQ levels
change the schedule.
"""
from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from scheduler import charts
from scheduler.compare import COMPARISON_HEADERS, best_summary, comparison_rows, report
from scheduler.context_switch import cost_sweep, sweep_summary, sweep_table
from scheduler.core import Params
from scheduler.loader import load_processes
from scheduler.registry import load_algorithms, run_algorithms

DATA_DIR = Path(__file__).resolve().parent / "data"


class SimulatorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("CPU Scheduling Simulator - OS200 Group 28")
        self.geometry("1280x780")
        self.minsize(1000, 620)
        self.processes = []
        self.results = []
        self._pending = None

        self.algorithms, missing = load_algorithms()
        self._build_controls()
        self._build_tabs()
        self.status = tk.StringVar()
        ttk.Label(self, textvariable=self.status, anchor="w", relief="sunken").grid(
            row=1, column=0, columnspan=2, sticky="ew")
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self.missing_note = ("   Modules not added yet: " + ", ".join(missing)) if missing else ""

        files = sorted(str(p.relative_to(DATA_DIR.parent)) for p in DATA_DIR.glob("*.*")
                       if p.suffix in (".csv", ".json"))
        self.file_box["values"] = files
        if files:
            self.file_var.set(files[0])
        self.load_file()

    # ---------- left panel: input and parameters ----------
    def _build_controls(self) -> None:
        panel = ttk.Frame(self, padding=10)
        panel.grid(row=0, column=0, sticky="ns")

        ttk.Label(panel, text="Input file", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=2, sticky="w")
        self.file_var = tk.StringVar()
        self.file_box = ttk.Combobox(panel, textvariable=self.file_var, width=26)
        self.file_box.grid(row=1, column=0, sticky="ew")
        self.file_box.bind("<<ComboboxSelected>>", lambda e: self.load_file())
        self.file_box.bind("<Return>", lambda e: self.load_file())
        ttk.Button(panel, text="Browse...", command=self.browse).grid(row=1, column=1, padx=(4, 0))

        ttk.Label(panel, text="Parameters", font=("Segoe UI", 10, "bold")).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(14, 2))
        self.vars: dict[str, tk.StringVar] = {}
        fields = [
            ("quantum", "RR time quantum", "4"),
            ("cs_cost", "Context-switch cost", "0"),
            ("mlfq_quanta", "MLFQ quanta (e.g. 4,8)", "4,8"),
            ("mlfq_boost", "MLFQ boost period (0 = off)", "0"),
            ("aging_interval", "Aging interval (0 = off)", "5"),
            ("aging_step", "Aging step", "1"),
        ]
        for i, (key, label, default) in enumerate(fields, start=3):
            ttk.Label(panel, text=label).grid(row=i, column=0, sticky="w", pady=2)
            var = tk.StringVar(value=default)
            if key == "mlfq_quanta":
                widget = ttk.Entry(panel, textvariable=var, width=8)
            else:
                widget = ttk.Spinbox(panel, textvariable=var, from_=0, to=100, width=6)
            widget.grid(row=i, column=1, sticky="e", pady=2)
            var.trace_add("write", lambda *_: self.schedule_run())
            self.vars[key] = var

        row = 3 + len(fields)
        ttk.Label(panel, text="Algorithms", font=("Segoe UI", 10, "bold")).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(14, 2))
        self.algo_vars: dict[str, tk.BooleanVar] = {}
        for j, algo in enumerate(self.algorithms, start=row + 1):
            var = tk.BooleanVar(value=True)
            ttk.Checkbutton(panel, text=f"{algo.name}  ({algo.owner})", variable=var,
                            command=self.schedule_run).grid(row=j, column=0, columnspan=2, sticky="w")
            self.algo_vars[algo.name] = var
        row += len(self.algorithms) + 1
        ttk.Button(panel, text="Run simulation", command=self.run).grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=(14, 0))

    def browse(self) -> None:
        path = filedialog.askopenfilename(initialdir=DATA_DIR, title="Choose a process file",
                                          filetypes=[("Process files", "*.csv *.json"), ("All files", "*.*")])
        if path:
            self.file_var.set(path)
            self.load_file()

    # ---------- right panel: tabs ----------
    def _build_tabs(self) -> None:
        self.tabs = ttk.Notebook(self)
        self.tabs.grid(row=0, column=1, sticky="nsew", padx=(0, 10), pady=10)

        self.gantt_canvas = self._chart_tab("Gantt chart")

        compare = ttk.Frame(self.tabs, padding=6)
        self.tabs.add(compare, text="Comparison")
        self.table = ttk.Treeview(compare, columns=COMPARISON_HEADERS, show="headings", height=7)
        for h in COMPARISON_HEADERS:
            self.table.heading(h, text=h)
            self.table.column(h, width=170 if h == "Algorithm" else 95, anchor="w" if h == "Algorithm" else "e")
        self.table.pack(fill="x")
        self.summary = tk.StringVar()
        ttk.Label(compare, textvariable=self.summary, justify="left", padding=(0, 6)).pack(anchor="w")
        self.compare_canvas = self._canvas(compare)

        steps = ttk.Frame(self.tabs, padding=6)
        self.tabs.add(steps, text="Step by step")
        top = ttk.Frame(steps)
        top.pack(fill="x")
        ttk.Label(top, text="Algorithm:").pack(side="left")
        self.step_algo = tk.StringVar()
        self.step_box = ttk.Combobox(top, textvariable=self.step_algo, state="readonly", width=34)
        self.step_box.pack(side="left", padx=6)
        self.step_box.bind("<<ComboboxSelected>>", lambda e: self.show_steps())
        self.step_text = self._text(steps)

        switch = ttk.Frame(self.tabs, padding=6)
        self.tabs.add(switch, text="Context-switch cost")
        top = ttk.Frame(switch)
        top.pack(fill="x")
        ttk.Label(top, text="Costs to compare:").pack(side="left")
        self.sweep_var = tk.StringVar(value="0,1,2,3,4,5")
        entry = ttk.Entry(top, textvariable=self.sweep_var, width=18)
        entry.pack(side="left", padx=6)
        entry.bind("<Return>", lambda e: self.show_sweep())
        ttk.Button(top, text="Update", command=self.show_sweep).pack(side="left")
        self.sweep_canvas = self._canvas(switch)
        self.sweep_text = self._text(switch, height=9)

        inputs = ttk.Frame(self.tabs, padding=6)
        self.tabs.add(inputs, text="Input")
        cols = ("PID", "Arrival", "Burst", "Priority")
        self.input_table = ttk.Treeview(inputs, columns=cols, show="headings")
        for c in cols:
            self.input_table.heading(c, text=c)
            self.input_table.column(c, width=100, anchor="center")
        self.input_table.pack(fill="both", expand=True)

    def _canvas(self, parent) -> FigureCanvasTkAgg:
        canvas = FigureCanvasTkAgg(charts.Figure(layout="constrained"), master=parent)
        canvas.get_tk_widget().pack(fill="both", expand=True)
        return canvas

    def _text(self, parent, height: int | None = None) -> tk.Text:
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=height is None, pady=(6, 0))
        text = tk.Text(frame, font=("Consolas", 10), wrap="none", height=height or 30)
        scroll = ttk.Scrollbar(frame, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        text.pack(side="left", fill="both", expand=True)
        return text

    @staticmethod
    def _set_text(widget: tk.Text, content: str) -> None:
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", content)
        widget.configure(state="disabled")

    def _chart_tab(self, title: str) -> FigureCanvasTkAgg:
        frame = ttk.Frame(self.tabs, padding=6)
        self.tabs.add(frame, text=title)
        return self._canvas(frame)

    # ---------- running ----------
    def read_params(self) -> Params:
        def number(key):
            text = self.vars[key].get().strip()
            if not text.lstrip("-").isdigit():
                raise ValueError(f"'{text}' is not a whole number")
            return int(text)
        quanta = tuple(int(x) for x in self.vars["mlfq_quanta"].get().replace(" ", "").split(",") if x)
        params = Params(quantum=number("quantum"), cs_cost=number("cs_cost"), mlfq_quanta=quanta,
                        mlfq_boost=number("mlfq_boost"), aging_interval=number("aging_interval"),
                        aging_step=number("aging_step"))
        params.validate()
        return params

    def selected(self) -> list[str]:
        return [name for name, var in self.algo_vars.items() if var.get()]

    def load_file(self) -> None:
        try:
            self.processes = load_processes(self.file_var.get())
        except (ValueError, OSError) as error:
            self.status.set(f"Could not load file: {error}")
            return
        self.input_table.delete(*self.input_table.get_children())
        for p in self.processes:
            self.input_table.insert("", "end", values=(p.pid, p.arrival, p.burst, p.priority))
        self.run()

    def schedule_run(self) -> None:
        """Rerun shortly after the user stops typing."""
        if self._pending:
            self.after_cancel(self._pending)
        self._pending = self.after(350, self.run)

    def run(self) -> None:
        self._pending = None
        if not self.processes:
            return
        try:
            params = self.read_params()
            self.params = params
            self.results = run_algorithms(self.processes, params, self.selected())
        except ValueError as error:
            self.status.set(f"Check the parameters: {error}")
            return
        self.show_results()
        self.status.set(f"{len(self.processes)} processes, {len(self.results)} algorithms. "
                        f"Change a setting to rerun.{self.missing_note}")

    def show_results(self) -> None:
        charts.gantt_figure(self.results, self.gantt_canvas.figure)
        self.gantt_canvas.draw_idle()

        self.table.delete(*self.table.get_children())
        for row in comparison_rows(self.results):
            self.table.insert("", "end", values=row)
        self.summary.set(best_summary(self.results))
        charts.comparison_figure(self.results, self.compare_canvas.figure)
        self.compare_canvas.draw_idle()

        names = [r.name for r in self.results]
        self.step_box["values"] = names
        current = self.step_algo.get().split(" (")[0]
        match = next((n for n in names if n.split(" (")[0] == current), names[0] if names else "")
        self.step_algo.set(match)
        self.show_steps()
        self.show_sweep()

    def show_steps(self) -> None:
        result = next((r for r in self.results if r.name == self.step_algo.get()), None)
        self._set_text(self.step_text, report(result) if result else "")

    def show_sweep(self) -> None:
        try:
            costs = sorted({int(x) for x in self.sweep_var.get().replace(" ", "").split(",") if x})
            if not costs or min(costs) < 0:
                raise ValueError("enter costs such as 0,1,2,4")
        except ValueError as error:
            self.status.set(f"Context-switch costs: {error}")
            return
        if not self.results:
            return
        rows = cost_sweep(self.processes, self.params, costs, self.selected())
        charts.sweep_figure(rows, self.sweep_canvas.figure)
        self.sweep_canvas.draw_idle()
        self._set_text(self.sweep_text, sweep_summary(rows) + "\n\n" + sweep_table(rows))


def run_gui() -> None:
    app = SimulatorApp()
    app.mainloop()


if __name__ == "__main__":
    run_gui()
