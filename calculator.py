import os
import re
import sys
import math
import tkinter as tk
from tkinter import ttk, messagebox


def get_resource_path(relative_path):
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


_ONES = [
    "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
    "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
    "Seventeen", "Eighteen", "Nineteen",
]
_TENS = [
    "", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety",
]


def _under_hundred(n):
    if n < 20:
        return _ONES[n]
    tens, rem = divmod(n, 10)
    return _TENS[tens] + (f" {_ONES[rem]}" if rem else "")


def _under_thousand(n):
    hundreds, rem = divmod(n, 100)
    parts = []
    if hundreds:
        parts.append(f"{_ONES[hundreds]} Hundred")
    if rem:
        parts.append(_under_hundred(rem))
    return " ".join(parts)


def _int_to_south_asian_words(n):
    if n == 0:
        return "Zero"
    parts = []
    crore, n = divmod(n, 10000000)
    if crore:
        parts.append(f"{_int_to_south_asian_words(crore)} Crore")
    lac, n = divmod(n, 100000)
    if lac:
        parts.append(f"{_under_hundred(lac)} Lac")
    thousand, n = divmod(n, 1000)
    if thousand:
        parts.append(f"{_under_hundred(thousand)} Thousand")
    if n:
        parts.append(_under_thousand(n))
    return " ".join(parts)


def format_south_asian_amount(value_str):
    cleaned = str(value_str).strip().replace(",", "")
    if cleaned in ("", "Cannot divide by zero", "Invalid input"):
        return ""
    try:
        num = float(cleaned)
    except ValueError:
        return ""
    if math.isnan(num) or math.isinf(num):
        return ""

    rounded = round(num, 2)
    if abs(rounded) == 0.0:
        rounded = 0.0

    sign = "-" if rounded < 0 else ""
    abs_val = abs(rounded)
    whole = int(abs_val)
    frac = int(round((abs_val - whole) * 100))
    if frac == 100:
        whole += 1
        frac = 0

    whole_str = str(whole)
    if len(whole_str) > 3:
        last3 = whole_str[-3:]
        rest = whole_str[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        groups.reverse()
        grouped_whole = ",".join(groups) + "," + last3
    else:
        grouped_whole = whole_str

    return f"{sign}{grouped_whole}.{frac:02d}"


def number_to_words(value_str):
    cleaned = str(value_str).strip().replace(",", "")
    if cleaned in ("", "Cannot divide by zero", "Invalid input"):
        return ""
    try:
        num = float(cleaned)
    except ValueError:
        return ""
    if math.isnan(num) or math.isinf(num):
        return ""

    prefix = "Minus " if num < 0 else ""
    num = abs(num)

    rounded = round(num, 2)
    whole = int(rounded)
    frac = int(round((rounded - whole) * 100))
    if frac == 100:
        whole += 1
        frac = 0

    whole_words = _int_to_south_asian_words(whole)
    if frac > 0:
        frac_words = _under_hundred(frac)
        return f"{prefix}{whole_words} Point {frac_words} Only."
    return f"{prefix}{whole_words} Only."


def format_in_word_tk(value_str):
    words_str = number_to_words(value_str)
    if not words_str:
        return ""
    return f"In Word Tk. {words_str}"


class Win7SmartCalculator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("HT Calculator By Rakib")
        self.resizable(True, True)
        self.minsize(330, 420)
        self.configure(bg="#E6EEF7")

        icon_path = get_resource_path("calculator.ico")
        if os.path.exists(icon_path):
            try:
                self.iconbitmap(default=icon_path)
            except Exception:
                pass

        self.current = "0"
        self.pending_value = None
        self.pending_op = None
        self.reset_next = False
        self.memory = 0.0
        self.last_op = None
        self.last_operand = None

        self.pinned = True
        self.tape_visible = False
        self.bulk_visible = False

        self.expr_var = tk.StringVar(value="")
        self.disp_var = tk.StringVar(value="0")
        self.mem_var = tk.StringVar(value="")
        self.total_var = tk.StringVar(value=format_south_asian_amount("0"))
        self.words_var = tk.StringVar(value=format_in_word_tk("0"))
        self.bulk_op_var = tk.StringVar(value="+")
        self.bulk_result_var = tk.StringVar(value="Result: 0.00")

        self._build_menu()
        self._build_layout()
        self._bind_keys()
        self.attributes("-topmost", True)
        self.focus_set()

    def _focus_calculator(self):
        self.focus_set()

    def _update_words(self, value_str=None):
        target = self.disp_var.get() if value_str is None else value_str
        self.total_var.set(format_south_asian_amount(target))
        self.words_var.set(format_in_word_tk(target))

    def copy_total(self):
        text = self.total_var.get().strip()
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)
        self._focus_calculator()

    def copy_words(self):
        text = self.words_var.get().strip()
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)
        self._focus_calculator()

    def _build_menu(self):
        menubar = tk.Menu(self)

        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="Toggle Side Preview (Ctrl+H)", command=self.toggle_tape)
        view_menu.add_command(label="Toggle Bulk Invoice Paste (Ctrl+B)", command=self.toggle_bulk)
        view_menu.add_separator()
        view_menu.add_command(label="Toggle Always on Top (Ctrl+T)", command=self.toggle_pin)
        menubar.add_cascade(label="View", menu=view_menu)

        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="Copy Total (Ctrl+C)", command=self.copy_total)
        edit_menu.add_command(label="Copy In Word (Ctrl+W)", command=self.copy_words)
        edit_menu.add_command(label="Paste Number (Ctrl+V)", command=self.paste_display)
        edit_menu.add_separator()
        edit_menu.add_command(label="Copy Full Preview", command=self.copy_tape)
        edit_menu.add_command(label="Clear Preview", command=self.clear_tape)
        edit_menu.add_separator()
        edit_menu.add_command(label="Reset Everything (Delete)", command=self.reset_all)
        menubar.add_cascade(label="Edit", menu=edit_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Shortcuts", command=self._show_shortcuts)
        help_menu.add_command(label="About", command=self._show_about)
        menubar.add_cascade(label="Help", menu=help_menu)
        self.config(menu=menubar)

    def _show_shortcuts(self):
        messagebox.showinfo(
            "Keyboard Shortcuts",
            "0-9, .        : Enter numbers\n"
            "+, -, *, /    : Basic operations\n"
            "Enter / =     : Calculate result\n"
            "Backspace     : Remove last digit\n"
            "Esc           : Clear current calculation (C)\n"
            "Delete        : Full fresh reset (All panels & memory)\n"
            "Ctrl+T        : Toggle Always on Top Pin\n"
            "Ctrl+H        : Toggle Side Preview Panel\n"
            "Ctrl+B        : Toggle Bulk Paste Panel\n"
            "Ctrl+W        : Copy In Word line\n"
            "Ctrl+Shift+C  : Copy Total amount",
        )

    def _show_about(self):
        messagebox.showinfo(
            "About",
            "App Name: HT Calculator By Rakib\n"
            "Version: 2.0 (Windows 7 Edition)\n"
            "Designed By: Rakib (TechSomadhan)\n"
            "Developed By: Rakib (TechSomadhan)\n\n"
            "Key Features:\n"
            "- Resizable Windows 7 Classic Layout\n"
            "- Always on Top Pin (ON by default)\n"
            "- Optional Step-by-Step Side Preview\n"
            "- Word / Excel Bulk Row Calculator\n"
            "- South Asian Total & In Word (Lac / Crore)",
        )

    def _add_hover(self, btn, normal_bg, hover_bg):
        btn.bind("<Enter>", lambda e: btn.configure(bg=hover_bg))
        btn.bind("<Leave>", lambda e: btn.configure(bg=normal_bg))

    def _build_layout(self):
        outer = tk.Frame(self, bg="#E6EEF7", padx=10, pady=8)
        outer.pack(fill="both", expand=True)
        outer.rowconfigure(1, weight=1)
        outer.columnconfigure(0, weight=1)

        self.outer = outer

        toolbar = tk.Frame(outer, bg="#E6EEF7")
        toolbar.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 8))

        self.pin_btn = tk.Button(
            toolbar,
            text="Pin: ON",
            font=("Segoe UI", 8, "bold"),
            bg="#FFE08A",
            activebackground="#FFD15C",
            fg="#1A2636",
            relief="flat",
            bd=1,
            highlightbackground="#C9A23F",
            highlightthickness=1,
            cursor="hand2",
            padx=9,
            pady=3,
            command=self.toggle_pin,
        )
        self.pin_btn.pack(side="left", padx=(0, 5))

        self.tape_btn = tk.Button(
            toolbar,
            text="Preview: OFF",
            font=("Segoe UI", 8, "bold"),
            bg="#F4F8FC",
            activebackground="#D8E6F6",
            fg="#1F3550",
            relief="flat",
            bd=1,
            highlightbackground="#AEC2D9",
            highlightthickness=1,
            cursor="hand2",
            padx=9,
            pady=3,
            command=self.toggle_tape,
        )
        self.tape_btn.pack(side="left", padx=(0, 5))

        self.bulk_btn = tk.Button(
            toolbar,
            text="Bulk Paste: OFF",
            font=("Segoe UI", 8, "bold"),
            bg="#F4F8FC",
            activebackground="#D8E6F6",
            fg="#1F3550",
            relief="flat",
            bd=1,
            highlightbackground="#AEC2D9",
            highlightthickness=1,
            cursor="hand2",
            padx=9,
            pady=3,
            command=self.toggle_bulk,
        )
        self.bulk_btn.pack(side="left", padx=(0, 5))

        reset_btn = tk.Button(
            toolbar,
            text="Reset All",
            font=("Segoe UI", 8, "bold"),
            bg="#FBE9E7",
            activebackground="#F5C6C2",
            fg="#8E241E",
            relief="flat",
            bd=1,
            highlightbackground="#D9A39F",
            highlightthickness=1,
            cursor="hand2",
            padx=8,
            pady=3,
            command=self.reset_all,
        )
        reset_btn.pack(side="right")

        calc_frame = tk.Frame(outer, bg="#E6EEF7")
        calc_frame.grid(row=1, column=0, sticky="nsew")
        for c in range(5):
            calc_frame.columnconfigure(c, weight=1, uniform="calc_col")
        for r in range(1, 7):
            calc_frame.rowconfigure(r, weight=1, uniform="calc_row")

        disp_box = tk.Frame(
            calc_frame,
            bg="#FFFFFF",
            highlightbackground="#7E97B4",
            highlightthickness=1,
            padx=10,
            pady=7,
        )
        disp_box.grid(row=0, column=0, columnspan=5, sticky="ew", pady=(0, 8))
        disp_box.bind("<Button-1>", lambda e: self._focus_calculator())

        top_row = tk.Frame(disp_box, bg="#FFFFFF")
        top_row.pack(fill="x")
        mem_lbl = tk.Label(
            top_row,
            textvariable=self.mem_var,
            font=("Segoe UI", 8, "bold"),
            fg="#1D4E89",
            bg="#FFFFFF",
            width=2,
            anchor="w",
        )
        mem_lbl.pack(side="left")
        mem_lbl.bind("<Button-1>", lambda e: self._focus_calculator())

        expr_lbl = tk.Label(
            top_row,
            textvariable=self.expr_var,
            font=("Segoe UI", 9),
            fg="#5A6E85",
            bg="#FFFFFF",
            anchor="e",
            width=22,
        )
        expr_lbl.pack(side="right", fill="x", expand=True)
        expr_lbl.bind("<Button-1>", lambda e: self._focus_calculator())

        main_disp = tk.Label(
            disp_box,
            textvariable=self.disp_var,
            font=("Consolas", 21, "bold"),
            fg="#0F1D2E",
            bg="#FFFFFF",
            anchor="e",
            width=14,
        )
        main_disp.pack(fill="x")
        main_disp.bind("<Button-1>", lambda e: self._focus_calculator())

        rows = [
            [("MC", "mem"), ("MR", "mem"), ("MS", "mem"), ("M+", "mem"), ("M-", "mem")],
            [("←", "ctrl"), ("CE", "ctrl"), ("C", "clear"), ("±", "ctrl"), ("√", "ctrl")],
            [("7", "num"), ("8", "num"), ("9", "num"), ("/", "op"), ("%", "ctrl")],
            [("4", "num"), ("5", "num"), ("6", "num"), ("*", "op"), ("1/x", "ctrl")],
            [("1", "num"), ("2", "num"), ("3", "num"), ("-", "op"), ("=", "eq")],
            [("0", "num"), (".", "num"), ("+", "op")],
        ]

        palette = {
            "num": ("#FFFFFF", "#EBF3FC", "#111D2C", "#B8C9DC", ("Segoe UI", 11, "bold")),
            "op": ("#DCE8F7", "#C6DBF3", "#10325C", "#96B2D3", ("Segoe UI", 11, "bold")),
            "ctrl": ("#EDF3FA", "#DCE7F5", "#1F3550", "#B0C4DA", ("Segoe UI", 10, "bold")),
            "clear": ("#FBEAEA", "#F6D3D3", "#8B1E1E", "#D6A3A3", ("Segoe UI", 10, "bold")),
            "mem": ("#D6E2F0", "#C1D3E8", "#1D3B5E", "#9CB4CE", ("Segoe UI", 9, "bold")),
            "eq": ("#1E62B5", "#164E94", "#FFFFFF", "#15498A", ("Segoe UI", 13, "bold")),
        }

        def make_btn(parent, text, kind, cmd):
            bg, hover, fg, border, fnt = palette[kind]
            b = tk.Button(
                parent,
                text=text,
                font=fnt,
                bg=bg,
                fg=fg,
                activebackground=hover,
                activeforeground=fg,
                relief="flat",
                bd=0,
                highlightbackground=border,
                highlightthickness=1,
                cursor="hand2",
                takefocus=0,
                command=cmd,
            )
            self._add_hover(b, bg, hover)
            return b

        for r_idx, row in enumerate(rows, start=1):
            if r_idx < 6:
                for c_idx, (label, kind) in enumerate(row):
                    btn = make_btn(calc_frame, label, kind, lambda t=label: self.on_button(t))
                    if label == "=":
                        btn.grid(row=r_idx, column=c_idx, rowspan=2, sticky="nsew", padx=2, pady=2)
                    else:
                        btn.grid(row=r_idx, column=c_idx, sticky="nsew", padx=2, pady=2, ipady=5)
            else:
                zero_btn = make_btn(calc_frame, "0", "num", lambda: self.on_button("0"))
                zero_btn.grid(row=6, column=0, columnspan=2, sticky="nsew", padx=2, pady=2, ipady=5)

                dot_btn = make_btn(calc_frame, ".", "num", lambda: self.on_button("."))
                dot_btn.grid(row=6, column=2, sticky="nsew", padx=2, pady=2, ipady=5)

                plus_btn = make_btn(calc_frame, "+", "op", lambda: self.on_button("+"))
                plus_btn.grid(row=6, column=3, sticky="nsew", padx=2, pady=2, ipady=5)

        # Side Preview Panel (hidden by default)
        self.tape_frame = tk.LabelFrame(
            outer,
            text="Calculation Preview (+ - * /)",
            font=("Segoe UI", 8, "bold"),
            bg="#E6EEF7",
            fg="#1F3B5B",
            padx=6,
            pady=4,
        )

        tape_inner = tk.Frame(self.tape_frame, bg="#E6EEF7")
        tape_inner.pack(fill="both", expand=True)

        self.tape_text = tk.Text(
            tape_inner,
            width=26,
            height=13,
            font=("Consolas", 9),
            bg="#FFFFFF",
            fg="#111111",
            relief="flat",
            highlightbackground="#B0C4DA",
            highlightthickness=1,
            state="disabled",
            wrap="word",
        )
        tape_scroll = tk.Scrollbar(tape_inner, command=self.tape_text.yview)
        self.tape_text.configure(yscrollcommand=tape_scroll.set)
        self.tape_text.pack(side="left", fill="both", expand=True)
        tape_scroll.pack(side="right", fill="y")

        tape_actions = tk.Frame(self.tape_frame, bg="#E6EEF7")
        tape_actions.pack(fill="x", pady=(4, 0))
        tk.Button(
            tape_actions, text="Copy All", font=("Segoe UI", 8, "bold"),
            bg="#DCE8F7", relief="flat", highlightbackground="#9CB4CE",
            highlightthickness=1, cursor="hand2", takefocus=0, command=self.copy_tape
        ).pack(side="left", expand=True, fill="x", padx=(0, 2))
        tk.Button(
            tape_actions, text="Clear", font=("Segoe UI", 8, "bold"),
            bg="#EDF3FA", relief="flat", highlightbackground="#B0C4DA",
            highlightthickness=1, cursor="hand2", takefocus=0, command=self.clear_tape
        ).pack(side="left", expand=True, fill="x", padx=(2, 0))

        # Word / Excel Bulk Invoice Paste Panel
        self.bulk_frame = tk.LabelFrame(
            outer,
            text="Bulk Paste (Word / Excel Rows)",
            font=("Segoe UI", 8, "bold"),
            bg="#E6EEF7",
            fg="#1F3B5B",
            padx=6,
            pady=4,
        )

        tk.Label(
            self.bulk_frame,
            text="Paste rows (text + numbers supported):",
            font=("Segoe UI", 8),
            bg="#E6EEF7",
            fg="#2B4058",
            anchor="w",
        ).pack(fill="x")

        self.bulk_input = tk.Text(
            self.bulk_frame,
            width=28,
            height=8,
            font=("Consolas", 9),
            bg="#FFFFFF",
            relief="flat",
            highlightbackground="#B0C4DA",
            highlightthickness=1,
        )
        self.bulk_input.pack(fill="both", expand=True, pady=(2, 4))

        op_row = tk.Frame(self.bulk_frame, bg="#E6EEF7")
        op_row.pack(fill="x", pady=(0, 4))
        tk.Label(op_row, text="Operation:", font=("Segoe UI", 8), bg="#E6EEF7").pack(side="left")
        op_combo = ttk.Combobox(
            op_row,
            textvariable=self.bulk_op_var,
            values=["+", "-", "*", "/", "Average"],
            state="readonly",
            width=9,
        )
        op_combo.pack(side="left", padx=4)
        tk.Button(
            op_row,
            text="Calculate",
            font=("Segoe UI", 8, "bold"),
            bg="#1E62B5",
            fg="#FFFFFF",
            activebackground="#164E94",
            activeforeground="#FFFFFF",
            relief="flat",
            cursor="hand2",
            padx=8,
            takefocus=0,
            command=self.calculate_bulk,
        ).pack(side="right")

        tk.Label(
            self.bulk_frame,
            textvariable=self.bulk_result_var,
            font=("Consolas", 9, "bold"),
            bg="#FFFFFF",
            fg="#0B4F24",
            highlightbackground="#A8C9B3",
            highlightthickness=1,
            anchor="w",
            padx=5,
            pady=3,
        ).pack(fill="x", pady=(0, 3))

        bulk_btns = tk.Frame(self.bulk_frame, bg="#E6EEF7")
        bulk_btns.pack(fill="x")
        tk.Button(
            bulk_btns, text="Send to Calc", font=("Segoe UI", 8, "bold"),
            bg="#DCE8F7", relief="flat", highlightbackground="#9CB4CE",
            highlightthickness=1, cursor="hand2", takefocus=0, command=self.send_bulk_to_calc
        ).pack(side="left", expand=True, fill="x", padx=(0, 2))
        tk.Button(
            bulk_btns,
            text="Clear Rows",
            font=("Segoe UI", 8, "bold"),
            bg="#EDF3FA",
            relief="flat",
            highlightbackground="#B0C4DA",
            highlightthickness=1,
            cursor="hand2",
            takefocus=0,
            command=self._clear_bulk_rows,
        ).pack(side="left", expand=True, fill="x", padx=(2, 0))

        # Separate Total box with its own Copy button
        total_frame = tk.LabelFrame(
            outer,
            text="Total",
            font=("Segoe UI", 8, "bold"),
            bg="#E6EEF7",
            fg="#1F3B5B",
            padx=6,
            pady=3,
        )
        total_frame.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(8, 0))

        total_entry = tk.Entry(
            total_frame,
            textvariable=self.total_var,
            font=("Consolas", 10, "bold"),
            fg="#0F1D2E",
            readonlybackground="#FFFFFF",
            state="readonly",
            relief="flat",
            highlightbackground="#B0C4DA",
            highlightthickness=1,
            takefocus=0,
        )
        total_entry.pack(side="left", fill="x", expand=True, padx=(0, 6), ipady=3)
        total_entry.bind("<Button-1>", lambda e: self._focus_calculator())

        tk.Button(
            total_frame,
            text="Copy Total",
            font=("Segoe UI", 8, "bold"),
            bg="#DCE8F7",
            activebackground="#C6DBF3",
            fg="#10325C",
            relief="flat",
            highlightbackground="#96B2D3",
            highlightthickness=1,
            cursor="hand2",
            padx=10,
            pady=2,
            takefocus=0,
            command=self.copy_total,
        ).pack(side="right")

        # Separate In Word box with its own Copy button
        words_frame = tk.LabelFrame(
            outer,
            text="In Word",
            font=("Segoe UI", 8, "bold"),
            bg="#E6EEF7",
            fg="#1F3B5B",
            padx=6,
            pady=3,
        )
        words_frame.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(4, 0))

        words_entry = tk.Entry(
            words_frame,
            textvariable=self.words_var,
            font=("Segoe UI", 9, "bold"),
            fg="#0F1D2E",
            readonlybackground="#FFFFFF",
            state="readonly",
            relief="flat",
            highlightbackground="#B0C4DA",
            highlightthickness=1,
            takefocus=0,
        )
        words_entry.pack(side="left", fill="x", expand=True, padx=(0, 6), ipady=3)
        words_entry.bind("<Button-1>", lambda e: self._focus_calculator())

        tk.Button(
            words_frame,
            text="Copy Word",
            font=("Segoe UI", 8, "bold"),
            bg="#DCE8F7",
            activebackground="#C6DBF3",
            fg="#10325C",
            relief="flat",
            highlightbackground="#96B2D3",
            highlightthickness=1,
            cursor="hand2",
            padx=10,
            pady=2,
            takefocus=0,
            command=self.copy_words,
        ).pack(side="right")

    def _sync_panel_weights(self):
        self.outer.columnconfigure(0, weight=1)
        self.outer.columnconfigure(1, weight=1 if self.tape_visible else 0)
        self.outer.columnconfigure(2, weight=1 if self.bulk_visible else 0)

    def _bind_keys(self):
        self.bind_all("<KeyPress>", self._on_global_keypress)
        self.bind_all("<Control-t>", lambda e: self._shortcut(self.toggle_pin))
        self.bind_all("<Control-T>", lambda e: self._shortcut(self.toggle_pin))
        self.bind_all("<Control-h>", lambda e: self._shortcut(self.toggle_tape))
        self.bind_all("<Control-H>", lambda e: self._shortcut(self.toggle_tape))
        self.bind_all("<Control-b>", lambda e: self._shortcut(self.toggle_bulk))
        self.bind_all("<Control-B>", lambda e: self._shortcut(self.toggle_bulk))
        self.bind_all("<Control-w>", lambda e: self._shortcut(self.copy_words))
        self.bind_all("<Control-W>", lambda e: self._shortcut(self.copy_words))
        self.bind_all("<Control-Shift-C>", lambda e: self._shortcut(self.copy_total))
        self.bind_all("<Control-Shift-c>", lambda e: self._shortcut(self.copy_total))

    def _shortcut(self, fn):
        fn()
        return "break"

    def _on_global_keypress(self, event):
        focused = self.focus_get()
        keysym = event.keysym

        # Delete always resets the entire calculator fresh from anywhere
        if keysym == "Delete":
            self.reset_all()
            return "break"

        # Allow normal editing inside Bulk Paste only when Bulk Paste has focus
        if focused is self.bulk_input:
            return None

        # Skip modifier-held shortcuts (Ctrl+C, Ctrl+V, etc.)
        if event.state & 0x4:
            return None

        if keysym in ("BackSpace",):
            self.on_button("←")
            return "break"
        if keysym in ("Return", "KP_Enter", "equal"):
            self.on_button("=")
            return "break"
        if keysym == "Escape":
            self.on_button("C")
            return "break"

        kp_map = {
            "KP_0": "0", "KP_1": "1", "KP_2": "2", "KP_3": "3", "KP_4": "4",
            "KP_5": "5", "KP_6": "6", "KP_7": "7", "KP_8": "8", "KP_9": "9",
            "KP_Decimal": ".", "KP_Add": "+", "KP_Subtract": "-",
            "KP_Multiply": "*", "KP_Divide": "/",
        }
        if keysym in kp_map:
            self.on_button(kp_map[keysym])
            return "break"

        if event.char and event.char in "0123456789.+-*/%":
            self.on_button(event.char)
            return "break"
        return None

    @staticmethod
    def fmt(val):
        if isinstance(val, float):
            if val.is_integer():
                return str(int(val))
            return f"{val:.10g}"
        return str(val)

    def _to_float(self, s):
        try:
            return float(s.replace(",", ""))
        except ValueError:
            return 0.0

    def log_tape(self, line):
        self.tape_text.configure(state="normal")
        self.tape_text.insert("end", line + "\n")
        self.tape_text.see("end")
        self.tape_text.configure(state="disabled")

    def clear_tape(self):
        self.tape_text.configure(state="normal")
        self.tape_text.delete("1.0", "end")
        self.tape_text.configure(state="disabled")
        self._focus_calculator()

    def _clear_bulk_rows(self):
        self.bulk_input.delete("1.0", "end")
        self.bulk_result_var.set("Result: 0.00")
        self._focus_calculator()

    def reset_all(self):
        self.current = "0"
        self.pending_value = None
        self.pending_op = None
        self.last_op = None
        self.last_operand = None
        self.reset_next = False
        self.memory = 0.0
        self.mem_var.set("")
        self.expr_var.set("")
        self.disp_var.set("0")
        self._update_words("0")
        self.bulk_op_var.set("+")
        self.bulk_input.delete("1.0", "end")
        self.bulk_result_var.set("Result: 0.00")
        self.tape_text.configure(state="normal")
        self.tape_text.delete("1.0", "end")
        self.tape_text.configure(state="disabled")
        self._focus_calculator()

    def copy_tape(self):
        content = self.tape_text.get("1.0", "end").strip()
        if content:
            self.clipboard_clear()
            self.clipboard_append(content)
        self._focus_calculator()

    def copy_display(self):
        self.clipboard_clear()
        self.clipboard_append(self.disp_var.get())
        self._focus_calculator()

    def paste_display(self):
        if self.focus_get() is self.bulk_input:
            return
        try:
            raw = self.clipboard_get().strip().replace(",", "")
            val = float(raw)
            self.current = self.fmt(val)
            self.disp_var.set(self.current)
            self._update_words(self.current)
            self.reset_next = False
        except Exception:
            pass
        self._focus_calculator()

    def toggle_pin(self):
        self.pinned = not self.pinned
        self.attributes("-topmost", self.pinned)
        self.pin_btn.configure(
            text="Pin: ON" if self.pinned else "Pin: OFF",
            bg="#FFE08A" if self.pinned else "#F4F8FC",
            highlightbackground="#C9A23F" if self.pinned else "#AEC2D9",
        )
        self._focus_calculator()

    def toggle_tape(self):
        self.tape_visible = not self.tape_visible
        if self.tape_visible:
            self.tape_frame.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
            self.tape_btn.configure(text="Preview: ON", bg="#CFE2F3", highlightbackground="#7FA6CE")
        else:
            self.tape_frame.grid_forget()
            self.tape_btn.configure(text="Preview: OFF", bg="#F4F8FC", highlightbackground="#AEC2D9")
        self._sync_panel_weights()
        self._focus_calculator()

    def toggle_bulk(self):
        self.bulk_visible = not self.bulk_visible
        if self.bulk_visible:
            self.bulk_frame.grid(row=1, column=2, sticky="nsew", padx=(8, 0))
            self.bulk_btn.configure(text="Bulk Paste: ON", bg="#CFE2F3", highlightbackground="#7FA6CE")
            self.bulk_input.focus_set()
        else:
            self.bulk_frame.grid_forget()
            self.bulk_btn.configure(text="Bulk Paste: OFF", bg="#F4F8FC", highlightbackground="#AEC2D9")
            self._focus_calculator()
        self._sync_panel_weights()

    def _apply_op(self, a, b, op):
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op == "/":
            if b == 0:
                raise ZeroDivisionError("Cannot divide by zero")
            return a / b
        return b

    def on_button(self, label):
        self._focus_calculator()

        if self.current in ("Cannot divide by zero", "Invalid input"):
            if label not in ("C", "CE"):
                self.current = "0"
                self.disp_var.set("0")
                self._update_words("0")

        if label in "0123456789":
            if self.reset_next or self.current == "0":
                self.current = label
                self.reset_next = False
            else:
                self.current += label
            self.disp_var.set(self.current)
            self._update_words(self.current)
            return

        if label == ".":
            if self.reset_next:
                self.current = "0."
                self.reset_next = False
            elif "." not in self.current:
                self.current += "."
            self.disp_var.set(self.current)
            self._update_words(self.current)
            return

        if label == "←":
            if self.reset_next:
                self.reset_next = False
            self.current = self.current[:-1] if len(self.current) > 1 else "0"
            if self.current in ("-", ""):
                self.current = "0"
            self.disp_var.set(self.current)
            self._update_words(self.current)
            return

        if label == "CE":
            self.current = "0"
            self.disp_var.set("0")
            self._update_words("0")
            return

        if label == "C":
            self.current = "0"
            self.pending_value = None
            self.pending_op = None
            self.last_op = None
            self.last_operand = None
            self.reset_next = False
            self.expr_var.set("")
            self.disp_var.set("0")
            self._update_words("0")
            return

        if label == "±":
            val = -self._to_float(self.current)
            self.current = self.fmt(val)
            self.disp_var.set(self.current)
            self._update_words(self.current)
            return

        if label == "√":
            val = self._to_float(self.current)
            if val < 0:
                self.current = "Invalid input"
            else:
                res = math.sqrt(val)
                self.log_tape(f"√({self.fmt(val)}) = {self.fmt(res)}")
                self.current = self.fmt(res)
            self.disp_var.set(self.current)
            self._update_words(self.current)
            self.reset_next = True
            return

        if label == "1/x":
            val = self._to_float(self.current)
            if val == 0:
                self.current = "Cannot divide by zero"
            else:
                res = 1.0 / val
                self.log_tape(f"1 / {self.fmt(val)} = {self.fmt(res)}")
                self.current = self.fmt(res)
            self.disp_var.set(self.current)
            self._update_words(self.current)
            self.reset_next = True
            return

        if label == "%":
            val = self._to_float(self.current)
            base = self.pending_value if self.pending_value is not None else 0.0
            res = base * (val / 100.0)
            self.current = self.fmt(res)
            self.disp_var.set(self.current)
            self._update_words(self.current)
            self.reset_next = True
            return

        if label in ("MC", "MR", "MS", "M+", "M-"):
            cur = self._to_float(self.current)
            if label == "MC":
                self.memory = 0.0
            elif label == "MR":
                self.current = self.fmt(self.memory)
                self.disp_var.set(self.current)
                self._update_words(self.current)
                self.reset_next = True
            elif label == "MS":
                self.memory = cur
                self.reset_next = True
            elif label == "M+":
                self.memory += cur
                self.reset_next = True
            elif label == "M-":
                self.memory -= cur
                self.reset_next = True
            self.mem_var.set("M" if self.memory != 0 else "")
            return

        if label in ("+", "-", "*", "/"):
            val = self._to_float(self.current)
            if self.pending_op is not None and not self.reset_next:
                try:
                    res = self._apply_op(self.pending_value, val, self.pending_op)
                    self.log_tape(
                        f"{self.fmt(self.pending_value)} {self.pending_op} {self.fmt(val)} = {self.fmt(res)}"
                    )
                    self.pending_value = res
                    self.current = self.fmt(res)
                    self.disp_var.set(self.current)
                    self._update_words(self.current)
                except ZeroDivisionError:
                    self.current = "Cannot divide by zero"
                    self.disp_var.set(self.current)
                    self._update_words(self.current)
                    self.pending_op = None
                    self.pending_value = None
                    return
            else:
                self.pending_value = val
            self.pending_op = label
            self.expr_var.set(f"{self.fmt(self.pending_value)} {label}")
            self.reset_next = True
            return

        if label == "=":
            val = self._to_float(self.current)
            try:
                if self.pending_op is not None:
                    a = self.pending_value
                    op = self.pending_op
                    res = self._apply_op(a, val, op)
                    self.log_tape(f"{self.fmt(a)} {op} {self.fmt(val)} = {self.fmt(res)}")
                    self.last_op = op
                    self.last_operand = val
                    self.pending_op = None
                    self.pending_value = None
                    self.expr_var.set("")
                    self.current = self.fmt(res)
                    self.disp_var.set(self.current)
                    self._update_words(self.current)
                    self.reset_next = True
                elif self.last_op is not None:
                    res = self._apply_op(val, self.last_operand, self.last_op)
                    self.log_tape(
                        f"{self.fmt(val)} {self.last_op} {self.fmt(self.last_operand)} = {self.fmt(res)}"
                    )
                    self.current = self.fmt(res)
                    self.disp_var.set(self.current)
                    self._update_words(self.current)
                    self.reset_next = True
            except ZeroDivisionError:
                self.current = "Cannot divide by zero"
                self.disp_var.set(self.current)
                self._update_words(self.current)
                self.pending_op = None
                self.pending_value = None
                self.expr_var.set("")
                self.reset_next = True

    def _extract_row_numbers(self):
        raw_lines = self.bulk_input.get("1.0", "end").splitlines()
        numbers = []
        pattern = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
        for line in raw_lines:
            cleaned = line.strip()
            if not cleaned:
                continue
            matches = pattern.findall(cleaned)
            if matches:
                num = float(matches[-1].replace(",", ""))
                numbers.append(num)
        return numbers

    def calculate_bulk(self):
        nums = self._extract_row_numbers()
        if not nums:
            self.bulk_result_var.set("Result: No numbers found")
            self._focus_calculator()
            return None

        op = self.bulk_op_var.get()
        try:
            if op == "+":
                res = sum(nums)
            elif op == "-":
                res = nums[0]
                for n in nums[1:]:
                    res -= n
            elif op == "*":
                res = 1.0
                for n in nums:
                    res *= n
            elif op == "/":
                res = nums[0]
                for n in nums[1:]:
                    if n == 0:
                        raise ZeroDivisionError("Cannot divide by zero")
                    res /= n
            elif op == "Average":
                res = sum(nums) / len(nums)
            else:
                res = sum(nums)
        except ZeroDivisionError:
            self.bulk_result_var.set("Result: Divide by zero")
            self._focus_calculator()
            return None

        formatted = self.fmt(res)
        total_fmt = format_south_asian_amount(formatted)
        self.bulk_result_var.set(f"Result ({len(nums)} rows): {total_fmt}")
        self._update_words(formatted)
        if op != "Average":
            joined = f" {op} ".join(self.fmt(n) for n in nums)
        else:
            joined = "AVG(" + ", ".join(self.fmt(n) for n in nums) + ")"
        self.log_tape(f"[Bulk] {joined} = {formatted}")
        self._focus_calculator()
        return formatted

    def send_bulk_to_calc(self):
        formatted = self.calculate_bulk()
        if formatted is not None:
            self.current = formatted
            self.disp_var.set(formatted)
            self._update_words(formatted)
            self.reset_next = True
        self._focus_calculator()


if __name__ == "__main__":
    app = Win7SmartCalculator()
    app.mainloop()
