"""Desktop GUI for the educational classical acceptance-sampling planner.

The UI is intentionally designed as a teaching interface rather than a bare
calculator.  It shows the final sampling decision first, then exposes the
classical method step by step with readable equations and intermediate values.

Only presentation lives in this file.  All statistical calculations remain in
``acceptance_sampling`` so the GUI never duplicates or changes the math.
"""

from __future__ import annotations

import sys
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from acceptance_sampling import design_sampling_plan  # noqa: E402


# ---------------------------------------------------------------------------
# Visual constants
# ---------------------------------------------------------------------------
BG = "#F4F7FB"
CARD = "#FFFFFF"
TEXT = "#152033"
MUTED = "#607089"
PRIMARY = "#2356D8"
PRIMARY_DARK = "#183FA5"
PRIMARY_SOFT = "#EAF0FF"
SUCCESS = "#157347"
SUCCESS_SOFT = "#E9F7EF"
WARNING = "#8A5A00"
WARNING_SOFT = "#FFF6DD"
BORDER = "#DCE4F0"
FORMULA_BG = "#F8FAFD"

TITLE_FONT = ("Segoe UI", 22, "bold")
SUBTITLE_FONT = ("Segoe UI", 10)
SECTION_FONT = ("Segoe UI", 12, "bold")
BODY_FONT = ("Segoe UI", 10)
SMALL_FONT = ("Segoe UI", 9)
BIG_RESULT_FONT = ("Segoe UI", 24, "bold")
RESULT_LABEL_FONT = ("Segoe UI", 9, "bold")
MATH_FONT = ("Cambria Math", 15)
MATH_SMALL_FONT = ("Cambria Math", 12)


class ToolTip:
    """Small hover tooltip for field explanations."""

    def __init__(self, widget: tk.Widget, text: str) -> None:
        self.widget = widget
        self.text = text
        self.window: tk.Toplevel | None = None
        widget.bind("<Enter>", self._show, add="+")
        widget.bind("<Leave>", self._hide, add="+")

    def _show(self, _event: tk.Event | None = None) -> None:
        if self.window is not None:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5
        self.window = tk.Toplevel(self.widget)
        self.window.wm_overrideredirect(True)
        self.window.wm_geometry(f"+{x}+{y}")
        tk.Label(
            self.window,
            text=self.text,
            justify="left",
            wraplength=300,
            bg="#1F2937",
            fg="white",
            padx=10,
            pady=7,
            font=SMALL_FONT,
        ).pack()

    def _hide(self, _event: tk.Event | None = None) -> None:
        if self.window is not None:
            self.window.destroy()
            self.window = None


class ScrollableFrame(ttk.Frame):
    """A vertically scrollable frame using only Tkinter/ttk."""

    def __init__(self, parent: tk.Widget, **kwargs) -> None:
        super().__init__(parent, **kwargs)

        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, borderwidth=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.content = ttk.Frame(self.canvas, style="App.TFrame")

        self._window = self.canvas.create_window((0, 0), window=self.content, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.content.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind("<Configure>", self._resize_content)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel, add="+")

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _resize_content(self, event: tk.Event) -> None:
        self.canvas.itemconfigure(self._window, width=event.width)

    def _on_mousewheel(self, event: tk.Event) -> None:
        if self.winfo_ismapped():
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


class AcceptanceSamplingApp(tk.Tk):
    """Educational desktop UI for the classical acceptance-sampling method."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Classical Acceptance Sampling Plan Designer")
        self.geometry("1180x820")
        self.minsize(980, 700)
        self.configure(bg=BG)

        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self._configure_styles()

        self.vars = {
            "aql": tk.StringVar(value="0.02"),
            "lql": tk.StringVar(value="0.06"),
            "alpha": tk.StringVar(value="0.05"),
            "beta": tk.StringVar(value="0.10"),
        }
        self.plan = None

        self._build_header()
        self._build_body()

    # ------------------------------------------------------------------
    # Styling and layout
    # ------------------------------------------------------------------
    def _configure_styles(self) -> None:
        self.style.configure("App.TFrame", background=BG)
        self.style.configure("Card.TFrame", background=CARD)
        self.style.configure("Soft.TFrame", background=PRIMARY_SOFT)
        self.style.configure("Success.TFrame", background=SUCCESS_SOFT)
        self.style.configure("Warning.TFrame", background=WARNING_SOFT)

        self.style.configure("Title.TLabel", background=BG, foreground=TEXT, font=TITLE_FONT)
        self.style.configure("Subtitle.TLabel", background=BG, foreground=MUTED, font=SUBTITLE_FONT)
        self.style.configure("Section.TLabel", background=CARD, foreground=TEXT, font=SECTION_FONT)
        self.style.configure("Body.TLabel", background=CARD, foreground=TEXT, font=BODY_FONT)
        self.style.configure("Muted.TLabel", background=CARD, foreground=MUTED, font=SMALL_FONT)
        self.style.configure("Soft.TLabel", background=PRIMARY_SOFT, foreground=TEXT, font=BODY_FONT)
        self.style.configure("Success.TLabel", background=SUCCESS_SOFT, foreground=SUCCESS, font=BODY_FONT)
        self.style.configure("Warning.TLabel", background=WARNING_SOFT, foreground=WARNING, font=BODY_FONT)

        self.style.configure(
            "Primary.TButton",
            font=("Segoe UI", 10, "bold"),
            padding=(16, 10),
            background=PRIMARY,
            foreground="white",
            borderwidth=0,
        )
        self.style.map(
            "Primary.TButton",
            background=[("active", PRIMARY_DARK), ("pressed", PRIMARY_DARK)],
            foreground=[("disabled", "#D6DCEA"), ("!disabled", "white")],
        )

        self.style.configure(
            "Secondary.TButton",
            font=("Segoe UI", 9, "bold"),
            padding=(10, 7),
            background="#EEF2F7",
            foreground=TEXT,
            borderwidth=0,
        )
        self.style.map("Secondary.TButton", background=[("active", "#E1E7EF")])

        self.style.configure("TNotebook", background=BG, borderwidth=0)
        self.style.configure(
            "TNotebook.Tab",
            font=("Segoe UI", 10, "bold"),
            padding=(16, 9),
            background="#E8EDF5",
            foreground=MUTED,
        )
        self.style.map(
            "TNotebook.Tab",
            background=[("selected", CARD)],
            foreground=[("selected", PRIMARY)],
        )

        self.style.configure("TEntry", padding=8, fieldbackground="white")

    def _build_header(self) -> None:
        header = ttk.Frame(self, style="App.TFrame", padding=(28, 22, 28, 14))
        header.pack(fill="x")

        ttk.Label(
            header,
            text="Classical Acceptance Sampling Plan Designer",
            style="Title.TLabel",
        ).pack(anchor="w")

        ttk.Label(
            header,
            text=(
                "A learning-first tool for designing a single acceptance-sampling plan "
                "while keeping the classical calculation process visible."
            ),
            style="Subtitle.TLabel",
            wraplength=1040,
        ).pack(anchor="w", pady=(6, 0))

        note = ttk.Frame(header, style="Soft.TFrame", padding=(12, 8))
        note.pack(fill="x", pady=(12, 0))
        ttk.Label(
            note,
            text=(
                "Educational design choice: modern libraries can jump directly to a final plan. "
                "This project deliberately reconstructs the classical OR → Ac → nP → Poisson process."
            ),
            style="Soft.TLabel",
            wraplength=1010,
        ).pack(anchor="w")

    def _build_body(self) -> None:
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=24, pady=(0, 22))

        calculator = ttk.Frame(notebook, style="App.TFrame")
        learn = ttk.Frame(notebook, style="App.TFrame")
        notebook.add(calculator, text="Calculate")
        notebook.add(learn, text="Learn the method")

        self._build_calculator(calculator)
        self._build_learning_tab(learn)

    # ------------------------------------------------------------------
    # Calculator tab
    # ------------------------------------------------------------------
    def _build_calculator(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=0)
        parent.columnconfigure(1, weight=1)
        parent.rowconfigure(0, weight=1)

        input_card = self._card(parent, padding=18)
        input_card.grid(row=0, column=0, sticky="ns", padx=(0, 14), pady=14)
        input_card.configure(width=315)
        input_card.grid_propagate(False)

        ttk.Label(input_card, text="Plan inputs", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            input_card,
            text="Enter defect rates as decimals (for example, 2% = 0.02).",
            style="Muted.TLabel",
            wraplength=270,
        ).pack(anchor="w", pady=(4, 14))

        fields = [
            (
                "AQL",
                "aql",
                "Acceptable Quality Level",
                "The defect rate that represents acceptable / good quality.",
            ),
            (
                "LQL / LTPD",
                "lql",
                "Limiting Quality Level",
                "The defect rate that represents poor quality and should rarely be accepted.",
            ),
            (
                "Producer's risk  α",
                "alpha",
                "Probability of rejecting a good lot",
                "At the AQL, α is the probability that the sampling plan rejects the lot.",
            ),
            (
                "Consumer's risk  β",
                "beta",
                "Probability of accepting a poor lot",
                "At the LQL, β is the probability that the sampling plan still accepts the lot.",
            ),
        ]

        for short_name, key, subtitle, help_text in fields:
            self._input_field(input_card, short_name, key, subtitle, help_text)

        ttk.Button(
            input_card,
            text="Calculate sampling plan",
            command=self.calculate,
            style="Primary.TButton",
        ).pack(fill="x", pady=(18, 6))

        ttk.Button(
            input_card,
            text="Reset example values",
            command=self._reset_example,
            style="Secondary.TButton",
        ).pack(fill="x")

        output = ScrollableFrame(parent)
        output.grid(row=0, column=1, sticky="nsew", pady=14)
        self.output_frame = output.content
        self.output_frame.columnconfigure(0, weight=1)

        self._build_empty_state()

    def _input_field(
        self,
        parent: ttk.Frame,
        label: str,
        key: str,
        subtitle: str,
        help_text: str,
    ) -> None:
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(fill="x", pady=(0, 12))

        label_row = ttk.Frame(row, style="Card.TFrame")
        label_row.pack(fill="x")
        ttk.Label(label_row, text=label, style="Body.TLabel", font=("Segoe UI", 10, "bold")).pack(
            side="left"
        )
        help_label = tk.Label(
            label_row,
            text="?",
            bg=CARD,
            fg=PRIMARY,
            font=("Segoe UI", 9, "bold"),
            cursor="question_arrow",
        )
        help_label.pack(side="left", padx=(6, 0))
        ToolTip(help_label, help_text)

        ttk.Label(row, text=subtitle, style="Muted.TLabel", wraplength=265).pack(anchor="w", pady=(2, 5))
        ttk.Entry(row, textvariable=self.vars[key], width=28).pack(fill="x")

    def _build_empty_state(self) -> None:
        self._clear_output()
        card = self._card(self.output_frame, padding=28)
        card.grid(row=0, column=0, sticky="ew")

        tk.Label(
            card,
            text="Start with four inputs",
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")
        tk.Label(
            card,
            text=(
                "The result will show the sampling decision first, then walk through every "
                "classical calculation used to reach it."
            ),
            bg=CARD,
            fg=MUTED,
            font=BODY_FONT,
            justify="left",
            wraplength=720,
        ).pack(anchor="w", pady=(7, 18))

        flow = tk.Frame(card, bg=FORMULA_BG, highlightbackground=BORDER, highlightthickness=1)
        flow.pack(fill="x")
        tk.Label(
            flow,
            text="AQL, LQL, α, β   →   OR   →   Ac   →   nP values   →   candidate n   →   final plan",
            bg=FORMULA_BG,
            fg=PRIMARY_DARK,
            font=MATH_SMALL_FONT,
            pady=18,
        ).pack(fill="x")

    def _clear_output(self) -> None:
        for child in self.output_frame.winfo_children():
            child.destroy()

    def _reset_example(self) -> None:
        defaults = {"aql": "0.02", "lql": "0.06", "alpha": "0.05", "beta": "0.10"}
        for key, value in defaults.items():
            self.vars[key].set(value)
        self._build_empty_state()

    # ------------------------------------------------------------------
    # Result rendering
    # ------------------------------------------------------------------
    def calculate(self) -> None:
        values = {}
        for key, label in (("aql", "AQL"), ("lql", "LQL"), ("alpha", "Alpha"), ("beta", "Beta")):
            try:
                values[key] = float(self.vars[key].get())
            except ValueError:
                messagebox.showerror("Invalid input", f"Enter {label} as a decimal fraction (for example, 0.05).")
                return

        try:
            plan = design_sampling_plan(**values)
        except ValueError as exc:
            messagebox.showerror("Invalid input", str(exc))
            return
        except Exception as exc:  # UI boundary; core remains independently testable.
            messagebox.showerror("Calculation error", f"Could not calculate the plan:\n{exc}")
            return

        self.plan = plan
        self._render_plan(plan)

    def _render_plan(self, plan) -> None:
        self._clear_output()
        row = 0

        # Final answer card -------------------------------------------------
        result_card = self._card(self.output_frame, padding=22)
        result_card.grid(row=row, column=0, sticky="ew", pady=(0, 12))
        row += 1

        ttk.Label(result_card, text="Final sampling plan", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            result_card,
            text="The decision rule you would use on the lot",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(2, 14))

        metrics = ttk.Frame(result_card, style="Card.TFrame")
        metrics.pack(fill="x")
        metrics.columnconfigure((0, 1), weight=1)

        self._metric_box(
            metrics,
            column=0,
            value=str(plan.sample_size),
            label="Sample size  n",
            note="units to inspect",
        )
        self._metric_box(
            metrics,
            column=1,
            value=str(plan.acceptance_number),
            label="Acceptance number  Ac",
            note="maximum defectives allowed",
        )

        decision = tk.Frame(
            result_card,
            bg=SUCCESS_SOFT,
            highlightbackground="#B9DEC9",
            highlightthickness=1,
            padx=16,
            pady=14,
        )
        decision.pack(fill="x", pady=(16, 0))
        tk.Label(
            decision,
            text=(
                f"Inspect {plan.sample_size} units.  Accept the lot if {plan.acceptance_number} or fewer "
                f"are defective; reject it if {plan.acceptance_number + 1} or more are defective."
            ),
            bg=SUCCESS_SOFT,
            fg=SUCCESS,
            font=("Segoe UI", 11, "bold"),
            justify="left",
            wraplength=760,
        ).pack(anchor="w")

        # Risk comparison card --------------------------------------------
        risk_card = self._card(self.output_frame, padding=18)
        risk_card.grid(row=row, column=0, sticky="ew", pady=(0, 12))
        row += 1
        ttk.Label(risk_card, text="Target vs. actual risks", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            risk_card,
            text="Compare the calculated risks with the requested targets. Either risk can exceed its target.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(2, 12))

        grid = ttk.Frame(risk_card, style="Card.TFrame")
        grid.pack(fill="x")
        grid.columnconfigure((0, 1), weight=1)
        self._risk_box(
            grid,
            column=0,
            symbol="α",
            title="Producer's risk",
            target=plan.alpha_target,
            actual=plan.alpha_actual,
        )
        self._risk_box(
            grid,
            column=1,
            symbol="β",
            title="Consumer's risk",
            target=plan.beta_target,
            actual=plan.beta_actual,
        )

        # Method overview --------------------------------------------------
        overview = self._card(self.output_frame, padding=18)
        overview.grid(row=row, column=0, sticky="ew", pady=(0, 12))
        row += 1
        ttk.Label(overview, text="How the plan was calculated", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            overview,
            text=(
                "The program follows the same classical route used with Operating-Ratio and nP tables, "
                "but reconstructs the table values from the Poisson equations instead of loading Excel files."
            ),
            style="Muted.TLabel",
            wraplength=780,
        ).pack(anchor="w", pady=(3, 14))

        flow = tk.Frame(overview, bg=FORMULA_BG, highlightbackground=BORDER, highlightthickness=1)
        flow.pack(fill="x")
        tk.Label(
            flow,
            text="AQL / LQL   →   OR   →   Ac   →   Pa   →   nP (λ)   →   n range   →   Poisson check   →   final n",
            bg=FORMULA_BG,
            fg=PRIMARY_DARK,
            font=MATH_SMALL_FONT,
            pady=15,
        ).pack(fill="x")

        # Step-by-step solution -------------------------------------------
        step_card = self._card(self.output_frame, padding=18)
        step_card.grid(row=row, column=0, sticky="ew", pady=(0, 12))
        row += 1
        ttk.Label(step_card, text="Step-by-step solution", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            step_card,
            text="Each step mirrors the classical method so the calculation can be followed as a worked example.",
            style="Muted.TLabel",
            wraplength=780,
        ).pack(anchor="w", pady=(3, 14))

        self._render_steps(step_card, plan)

        # Candidate table --------------------------------------------------
        candidates = self._card(self.output_frame, padding=18)
        candidates.grid(row=row, column=0, sticky="ew", pady=(0, 16))
        ttk.Label(candidates, text="Candidate sample sizes", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            candidates,
            text=(
                "After the classical nP step defines the candidate range, each integer n is evaluated with the "
                "Poisson model. The selected row is the final plan."
            ),
            style="Muted.TLabel",
            wraplength=780,
        ).pack(anchor="w", pady=(3, 10))
        self._candidate_table(candidates, plan)

    def _metric_box(
        self,
        parent: ttk.Frame,
        *,
        column: int,
        value: str,
        label: str,
        note: str,
    ) -> None:
        box = tk.Frame(
            parent,
            bg=PRIMARY_SOFT,
            highlightbackground="#CFDAF9",
            highlightthickness=1,
            padx=18,
            pady=16,
        )
        box.grid(row=0, column=column, sticky="nsew", padx=(0, 7) if column == 0 else (7, 0))
        tk.Label(box, text=value, bg=PRIMARY_SOFT, fg=PRIMARY_DARK, font=BIG_RESULT_FONT).pack(anchor="w")
        tk.Label(box, text=label, bg=PRIMARY_SOFT, fg=TEXT, font=RESULT_LABEL_FONT).pack(anchor="w")
        tk.Label(box, text=note, bg=PRIMARY_SOFT, fg=MUTED, font=SMALL_FONT).pack(anchor="w", pady=(2, 0))

    def _risk_box(
        self,
        parent: ttk.Frame,
        *,
        column: int,
        symbol: str,
        title: str,
        target: float,
        actual: float,
    ) -> None:
        box = tk.Frame(
            parent,
            bg=FORMULA_BG,
            highlightbackground=BORDER,
            highlightthickness=1,
            padx=16,
            pady=14,
        )
        box.grid(row=0, column=column, sticky="nsew", padx=(0, 7) if column == 0 else (7, 0))
        tk.Label(box, text=f"{symbol}  {title}", bg=FORMULA_BG, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(
            anchor="w"
        )
        tk.Label(
            box,
            text=f"Target  {target:.2%}     →     Actual  {actual:.2%}",
            bg=FORMULA_BG,
            fg=PRIMARY_DARK,
            font=MATH_SMALL_FONT,
        ).pack(anchor="w", pady=(8, 0))

    def _render_steps(self, parent: ttk.Frame, plan) -> None:
        pa_aql = 1.0 - plan.alpha_target
        pa_lql = plan.beta_target
        min_n = min(candidate.sample_size for candidate in plan.candidates)
        max_n = max(candidate.sample_size for candidate in plan.candidates)

        steps = [
            (
                "1",
                "Operating Ratio",
                "Compare the poor-quality point with the acceptable-quality point.",
                f"OR =  LQL ⁄ AQL  =  {plan.lql:.6g} ⁄ {plan.aql:.6g}  =  {plan.operating_ratio:.6g}",
                "The Operating Ratio determines which acceptance-number row is appropriate.",
            ),
            (
                "2",
                "Acceptance Number",
                "Reconstruct the classical Operating-Ratio table and choose the closest Ac row.",
                f"OR = {plan.operating_ratio:.6g}   →   Ac = {plan.acceptance_number}",
                "Ac is the maximum number of defective units that still allows the lot to be accepted.",
            ),
            (
                "3",
                "Acceptance probabilities",
                "Translate the two risk requirements into probabilities of accepting the lot.",
                f"Pₐ(AQL) = 1 − α = {pa_aql:.6g}      Pₐ(LQL) = β = {pa_lql:.6g}",
                "At good quality we want a high probability of acceptance; at poor quality we want a low one.",
            ),
            (
                "4",
                "nP values",
                "Solve the Poisson acceptance equation for λ = n·p at both quality points.",
                f"λ₁ = n·AQL = {plan.lambda_aql:.6g}      λ₂ = n·LQL = {plan.lambda_lql:.6g}",
                "These are the same nP values that would traditionally be read from a printed lookup table.",
            ),
            (
                "5",
                "Candidate sample-size range",
                "Convert the two nP values into two estimates of the required sample size.",
                (
                    f"n₁ = λ₁ ⁄ AQL = {plan.n_from_aql:.6g}      "
                    f"n₂ = λ₂ ⁄ LQL = {plan.n_from_lql:.6g}"
                ),
                f"After rounding the estimates outward and requiring n > Ac, candidates run from {min_n} to {max_n}.",
            ),
            (
                "6",
                "Poisson evaluation",
                "Evaluate every candidate n at both quality points to obtain the actual α′ and β′.",
                "α′ = 1 − P(X ≤ Ac | n·AQL)      β′ = P(X ≤ Ac | n·LQL)",
                "The candidate table below shows the resulting risks for every integer sample size.",
            ),
            (
                "7",
                "Final plan",
                "Choose the candidate whose α′/β′ ratio is closest to the requested α/β ratio.",
                (
                    f"n = {plan.sample_size}      Ac = {plan.acceptance_number}      "
                    f"α′ = {plan.alpha_actual:.5f}      β′ = {plan.beta_actual:.5f}"
                ),
                "This is the final single-sampling decision rule produced by the classical procedure.",
            ),
        ]

        for index, (number, title, intro, formula, note) in enumerate(steps):
            self._step_block(parent, number, title, intro, formula, note, last=index == len(steps) - 1)

    def _step_block(
        self,
        parent: ttk.Frame,
        number: str,
        title: str,
        intro: str,
        formula: str,
        note: str,
        *,
        last: bool,
    ) -> None:
        outer = ttk.Frame(parent, style="Card.TFrame")
        outer.pack(fill="x", pady=(0, 0 if last else 15))

        top = ttk.Frame(outer, style="Card.TFrame")
        top.pack(fill="x")

        badge = tk.Label(
            top,
            text=number,
            bg=PRIMARY,
            fg="white",
            width=3,
            height=1,
            font=("Segoe UI", 9, "bold"),
        )
        badge.pack(side="left", anchor="n")

        heading = ttk.Frame(top, style="Card.TFrame")
        heading.pack(side="left", fill="x", expand=True, padx=(10, 0))
        ttk.Label(heading, text=title, style="Body.TLabel", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        ttk.Label(heading, text=intro, style="Muted.TLabel", wraplength=720).pack(anchor="w", pady=(2, 0))

        formula_box = tk.Frame(
            outer,
            bg=FORMULA_BG,
            highlightbackground=BORDER,
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        formula_box.pack(fill="x", padx=(38, 0), pady=(9, 6))
        tk.Label(
            formula_box,
            text=formula,
            bg=FORMULA_BG,
            fg=PRIMARY_DARK,
            font=MATH_FONT,
            justify="center",
            wraplength=730,
        ).pack(fill="x")

        ttk.Label(outer, text=note, style="Muted.TLabel", wraplength=730).pack(anchor="w", padx=(38, 0))

    def _candidate_table(self, parent: ttk.Frame, plan) -> None:
        frame = ttk.Frame(parent, style="Card.TFrame")
        frame.pack(fill="x")

        columns = ("n", "alpha", "beta", "ratio", "status")
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=min(8, len(plan.candidates)))
        tree.heading("n", text="n")
        tree.heading("alpha", text="α′ actual")
        tree.heading("beta", text="β′ actual")
        tree.heading("ratio", text="α′ / β′")
        tree.heading("status", text="Selection")

        tree.column("n", width=70, anchor="center")
        tree.column("alpha", width=120, anchor="center")
        tree.column("beta", width=120, anchor="center")
        tree.column("ratio", width=120, anchor="center")
        tree.column("status", width=130, anchor="center")

        tree.tag_configure("selected", background=SUCCESS_SOFT, foreground=SUCCESS)

        for candidate in plan.candidates:
            selected = candidate.sample_size == plan.sample_size
            tree.insert(
                "",
                "end",
                values=(
                    candidate.sample_size,
                    f"{candidate.alpha_actual:.5f}",
                    f"{candidate.beta_actual:.5f}",
                    f"{candidate.alpha_beta_ratio:.5f}",
                    "Final plan" if selected else "",
                ),
                tags=("selected",) if selected else (),
            )

        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        tree.pack(side="left", fill="x", expand=True)

    # ------------------------------------------------------------------
    # Learning tab
    # ------------------------------------------------------------------
    def _build_learning_tab(self, parent: ttk.Frame) -> None:
        scroll = ScrollableFrame(parent)
        scroll.pack(fill="both", expand=True, pady=14)
        body = scroll.content
        body.columnconfigure(0, weight=1)

        sections = [
            (
                "What is acceptance sampling?",
                (
                    "When a lot contains thousands of products, inspecting every item can be slow, expensive, or "
                    "impractical. Acceptance sampling uses a smaller sample to decide whether the entire lot should "
                    "be accepted or rejected."
                ),
            ),
            (
                "What are n and Ac?",
                (
                    "n is the number of units inspected. Ac is the maximum number of defective units allowed while "
                    "still accepting the lot. Example: n = 150 and Ac = 3 means inspect 150 units; accept with 0–3 "
                    "defectives and reject with 4 or more."
                ),
            ),
            (
                "The four inputs",
                (
                    "AQL describes acceptable quality. LQL (or LTPD) describes poor quality. α is the producer's risk "
                    "of rejecting a lot at the AQL. β is the consumer's risk of accepting a lot at the LQL."
                ),
            ),
            (
                "Why this project keeps the classical method",
                (
                    "Modern statistical libraries can solve the final design problem more directly. This project does "
                    "not take that shortcut because its purpose is educational: the intermediate Operating Ratio, Ac, "
                    "nP values, candidate n values, and Poisson checks are the material students are expected to understand."
                ),
            ),
            (
                "Why the Excel tables are gone",
                (
                    "Printed or Excel tables contain values generated from the same probability equations used here. "
                    "This version computes those values directly with Python, so the project remains self-contained while "
                    "still showing the same classical path."
                ),
            ),
        ]

        for i, (title, text) in enumerate(sections):
            card = self._card(body, padding=20)
            card.grid(row=i, column=0, sticky="ew", pady=(0, 12))
            ttk.Label(card, text=title, style="Section.TLabel").pack(anchor="w")
            ttk.Label(card, text=text, style="Body.TLabel", wraplength=940, justify="left").pack(
                anchor="w", pady=(7, 0)
            )

        method = self._card(body, padding=20)
        method.grid(row=len(sections), column=0, sticky="ew", pady=(0, 14))
        ttk.Label(method, text="The classical workflow", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            method,
            text="The calculator tab shows this exact sequence with your own numbers.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(3, 12))

        flow = tk.Frame(method, bg=FORMULA_BG, highlightbackground=BORDER, highlightthickness=1)
        flow.pack(fill="x")
        tk.Label(
            flow,
            text=(
                "1. OR = LQL ⁄ AQL\n"
                "2. Select Ac from the Operating-Ratio relationship\n"
                "3. Pₐ(AQL) = 1 − α     and     Pₐ(LQL) = β\n"
                "4. Solve the nP (λ) values\n"
                "5. n₁ = λ₁ ⁄ AQL     and     n₂ = λ₂ ⁄ LQL\n"
                "6. Evaluate candidate n values with the Poisson model\n"
                "7. Select the final sampling plan"
            ),
            bg=FORMULA_BG,
            fg=PRIMARY_DARK,
            font=MATH_SMALL_FONT,
            justify="left",
            padx=20,
            pady=18,
        ).pack(anchor="w")

    # ------------------------------------------------------------------
    # Utility widgets
    # ------------------------------------------------------------------
    @staticmethod
    def _card(parent: tk.Widget, padding: int = 16) -> ttk.Frame:
        frame = ttk.Frame(parent, style="Card.TFrame", padding=padding)
        return frame


if __name__ == "__main__":
    AcceptanceSamplingApp().mainloop()
