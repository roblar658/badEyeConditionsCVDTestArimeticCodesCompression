"""Brukervennlig og ryddig Tkinter GUI med egendefinert fanefelt, rullbart sidepanel og Matplotlib-plott."""

import os
import sys
import threading
from typing import Dict, List, Optional
import numpy as np
from PIL import Image

from src.models import CodecResult
from src.cvd import CVD_PROFILES, CVD_PIPELINE_CONFIG
from src.codecs import CODEC_NAMES
from src.pipeline import (
    generate_synthetic_test_image,
    ensure_default_assets,
    list_asset_images,
    evaluate_all_codecs,
    run_full_cvd_benchmark,
    export_results_csv,
)
from src.visualization import (
    plot_image_comparison,
    plot_coders_comparison,
    plot_cvd_matrix,
)

# Palett (lys, høy kontrast, uavhengig av OS mørk/lys-modus)
BG_APP = "#EEF2F6"
BG_CARD = "#FFFFFF"
BG_HEADER = "#0F172A"
BG_TABBAR = "#E2E8F0"
BORDER_COLOR = "#CBD5E1"
TEXT_PRIMARY = "#0F172A"
TEXT_SECONDARY = "#475569"
TEXT_MUTED = "#64748B"
ACCENT_BLUE = "#2563EB"
ACCENT_BLUE_HOVER = "#1D4ED8"
ACCENT_TEAL = "#0F766E"
ACCENT_TEAL_HOVER = "#115E59"
ACCENT_GREEN = "#059669"
ACCENT_RED = "#DC2626"


def _enable_windows_dpi_awareness() -> None:
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


def launch_gui() -> None:
    _enable_windows_dpi_awareness()

    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, font as tkfont
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

    class CVDJpegPipelineApp(tk.Tk):
        def __init__(self) -> None:
            super().__init__()
            self.title("CVD-Tilpasset JPEG Pipeline — 10 Aritmetiske Kodere")
            self.configure(bg=BG_APP)

            # Mål faktisk skjerm-DPI slik at bredder, radhøyder og vindu skalerer rent på Windows HiDPI
            try:
                self._dpi_scale = max(1.0, min(2.25, float(self.winfo_fpixels("1i")) / 96.0))
            except Exception:
                self._dpi_scale = 1.0

            sw = self.winfo_screenwidth()
            sh = self.winfo_screenheight()
            target_w = int(round(1260 * self._dpi_scale))
            target_h = int(round(780 * self._dpi_scale))
            win_w = min(target_w, int(sw * 0.94))
            win_h = min(target_h, int(sh * 0.88))
            min_w = min(int(round(920 * self._dpi_scale)), int(sw * 0.85))
            min_h = min(int(round(580 * self._dpi_scale)), int(sh * 0.80))
            pos_x = max(0, (sw - win_w) // 2)
            pos_y = max(0, (sh - win_h) // 2 - 12)
            self.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
            self.minsize(min_w, min_h)
            self._sidebar_width = min(int(round(325 * self._dpi_scale)), max(280, int(win_w * 0.34)))

            # Last inn bildebibliotek
            self.assets_dir = os.path.abspath(
                os.path.join(os.path.dirname(__file__), "..", "..", "assets", "bilder")
            )
            ensure_default_assets(self.assets_dir)
            self.asset_list = list_asset_images(self.assets_dir)
            default_item = next(
                (a for a in self.asset_list if a[0].startswith("ai_")),
                self.asset_list[0] if self.asset_list else None,
            )
            if default_item:
                im0 = Image.open(default_item[1]).convert("RGB")
                im0.thumbnail((384, 384), Image.LANCZOS)
                self.rgb_image: np.ndarray = np.array(im0, dtype=np.uint8)
                self.image_source_name = f"{default_item[0]} ({im0.width}×{im0.height})"
                self._default_asset_name = default_item[0]
            else:
                self.rgb_image = generate_synthetic_test_image(256, 256)
                self.image_source_name = "Innebygd testbilde (256×256)"
                self._default_asset_name = ""

            # Tilstand
            self.all_fe: Dict[str, Dict] = {}
            self.all_results: List[CodecResult] = []
            self.current_results: List[CodecResult] = []
            self.current_fe: Optional[Dict] = None
            self._busy = False
            self._active_tab = 0
            self._wrap_widgets: List[tk.Widget] = []
            self._sort_reverse: Dict[str, bool] = {}

            self._setup_styles()
            self._build_layout()
            self._select_tab(0)
            self._run_single_async()

        def _setup_styles(self) -> None:
            style = ttk.Style(self)
            try:
                style.theme_use("clam")
            except Exception:
                pass

            style.configure("App.TFrame", background=BG_APP)
            style.configure("Card.TFrame", background=BG_CARD)
            style.configure(
                "TCombobox",
                fieldbackground="#FFFFFF",
                background="#F1F5F9",
                foreground=TEXT_PRIMARY,
                selectbackground=ACCENT_BLUE,
                selectforeground="#FFFFFF",
                padding=4,
            )
            style.map(
                "TCombobox",
                fieldbackground=[("readonly", "#FFFFFF")],
                foreground=[("readonly", TEXT_PRIMARY)],
            )
            style.configure(
                "Horizontal.TProgressbar",
                troughcolor="#E2E8F0",
                background=ACCENT_BLUE,
                bordercolor="#CBD5E1",
                lightcolor=ACCENT_BLUE,
                darkcolor=ACCENT_BLUE,
                thickness=8,
            )
            base_font = tkfont.Font(family="Segoe UI", size=9)
            row_h = max(int(round(26 * self._dpi_scale)), base_font.metrics("linespace") + 10)
            style.configure(
                "Clean.Treeview",
                background="#FFFFFF",
                fieldbackground="#FFFFFF",
                foreground=TEXT_PRIMARY,
                rowheight=row_h,
                font=("Segoe UI", 9),
                borderwidth=0,
            )
            style.configure(
                "Clean.Treeview.Heading",
                background="#E2E8F0",
                foreground=TEXT_PRIMARY,
                font=("Segoe UI", 9, "bold"),
                relief="flat",
                padding=(6, 6),
            )
            style.map(
                "Clean.Treeview",
                background=[("selected", "#DBEAFE")],
                foreground=[("selected", TEXT_PRIMARY)],
            )
            style.map(
                "Clean.Treeview.Heading",
                background=[("active", "#CBD5E1")],
            )

        def _make_card(self, parent: tk.Widget, title: str) -> tk.Frame:
            """Oppretter et ryddig hvitt seksjonskort med tydelig ramme og overskrift."""
            card = tk.Frame(
                parent,
                bg=BG_CARD,
                highlightbackground=BORDER_COLOR,
                highlightthickness=1,
            )
            card.pack(fill="x", padx=2, pady=(0, 8))

            hdr = tk.Label(
                card,
                text=title,
                bg="#F8FAFC",
                fg=TEXT_PRIMARY,
                font=("Segoe UI", 9, "bold"),
                anchor="w",
                padx=10,
                pady=5,
            )
            hdr.pack(fill="x")
            tk.Frame(card, bg="#E2E8F0", height=1).pack(fill="x")

            body = tk.Frame(card, bg=BG_CARD, padx=10, pady=8)
            body.pack(fill="x")
            return body

        def _make_flat_button(
            self,
            parent: tk.Widget,
            text: str,
            command,
            bg: str = "#F1F5F9",
            fg: str = TEXT_PRIMARY,
            hover_bg: str = "#E2E8F0",
            bold: bool = False,
            pady: int = 5,
        ) -> tk.Button:
            btn = tk.Button(
                parent,
                text=text,
                command=command,
                bg=bg,
                fg=fg,
                activebackground=hover_bg,
                activeforeground=fg,
                font=("Segoe UI", 9, "bold" if bold else "normal"),
                relief="flat",
                bd=0,
                cursor="hand2",
                padx=8,
                pady=pady,
                highlightbackground=BORDER_COLOR if bg.startswith("#F") else bg,
                highlightthickness=1,
            )
            btn.bind("<Enter>", lambda _e: btn.configure(bg=hover_bg))
            btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
            return btn

        def _build_layout(self) -> None:
            # --- TOPP-BANNER (dynamisk høyde — klipper aldri tekst på HiDPI) ---
            header = tk.Frame(self, bg=BG_HEADER, padx=16, pady=10)
            header.pack(fill="x", side="top")

            hdr_left = tk.Frame(header, bg=BG_HEADER)
            hdr_left.pack(side="left", fill="x", expand=True)
            tk.Label(
                hdr_left,
                text="CVD-Tilpasset JPEG Pipeline",
                bg=BG_HEADER,
                fg="#FFFFFF",
                font=("Segoe UI", 12, "bold"),
                anchor="w",
            ).pack(anchor="w", pady=(0, 2))
            tk.Label(
                hdr_left,
                text="10 aritmetiske kodere vs. standard JPEG på tvers av fargeblindhet",
                bg=BG_HEADER,
                fg="#CBD5E1",
                font=("Segoe UI", 9),
                anchor="w",
            ).pack(anchor="w")

            self.lbl_hdr_badge = tk.Label(
                header,
                text="Klar",
                bg="#1E293B",
                fg="#E2E8F0",
                font=("Segoe UI", 9, "bold"),
                padx=12,
                pady=5,
            )
            self.lbl_hdr_badge.pack(side="right", anchor="center", padx=(12, 0))

            # --- HOVEDOMRÅDE ---
            main = tk.Frame(self, bg=BG_APP)
            main.pack(fill="both", expand=True, padx=10, pady=10)

            # --- VENSTRE KONTROLLPANEL (RULLBART + FAST BUNNLINJE) ---
            sidebar = tk.Frame(main, bg=BG_APP, width=self._sidebar_width)
            sidebar.pack(side="left", fill="y", padx=(0, 10))
            sidebar.pack_propagate(False)

            # Fast eksport-bunnlinje (overlappes aldri av innholdet over!)
            footer = tk.Frame(
                sidebar,
                bg=BG_CARD,
                highlightbackground=BORDER_COLOR,
                highlightthickness=1,
                padx=8,
                pady=8,
            )
            footer.pack(side="bottom", fill="x", pady=(6, 0))
            self._make_flat_button(
                footer, "Eksporter CSV", self._export_csv, pady=5
            ).pack(side="left", expand=True, fill="x", padx=(0, 4))
            self._make_flat_button(
                footer, "Lagre figur (PNG)", self._save_current_fig, pady=5
            ).pack(side="left", expand=True, fill="x", padx=(4, 0))

            # Rullbar beholder for kontrollkortene
            scroll_wrap = tk.Frame(sidebar, bg=BG_APP)
            scroll_wrap.pack(side="top", fill="both", expand=True)

            self.side_canvas = tk.Canvas(
                scroll_wrap, bg=BG_APP, highlightthickness=0, bd=0
            )
            side_vsb = ttk.Scrollbar(
                scroll_wrap, orient="vertical", command=self.side_canvas.yview
            )
            self.side_canvas.configure(yscrollcommand=side_vsb.set)
            side_vsb.pack(side="right", fill="y")
            self.side_canvas.pack(side="left", fill="both", expand=True)

            self.ctrl_inner = tk.Frame(self.side_canvas, bg=BG_APP, pady=2)
            self._side_win = self.side_canvas.create_window(
                (0, 0), window=self.ctrl_inner, anchor="nw"
            )

            self.ctrl_inner.bind("<Configure>", self._on_ctrl_inner_configure)
            self.side_canvas.bind("<Configure>", self._on_side_canvas_configure)
            self.side_canvas.bind("<Enter>", self._bind_mousewheel)
            self.side_canvas.bind("<Leave>", self._unbind_mousewheel)

            self._build_sidebar_cards(self.ctrl_inner)

            # --- HØYRE PANEL: EGENDEFINERT FANEFELT + INNHOLDSSTAKK ---
            right_panel = tk.Frame(
                main,
                bg=BG_CARD,
                highlightbackground=BORDER_COLOR,
                highlightthickness=1,
            )
            right_panel.pack(side="right", fill="both", expand=True)

            # Egendefinert fanefelt (garantert tydelig tekst uansett OS-tema!)
            self.tab_bar = tk.Frame(right_panel, bg=BG_TABBAR)
            self.tab_bar.pack(side="top", fill="x")

            tab_defs = [
                ("1. Bilde & CVD", 0),
                ("2. 10 Kodere vs JPEG", 1),
                ("3. CVD-Matrise", 2),
                ("4. Resultattabell", 3),
            ]
            self._tab_buttons: List[tk.Button] = []
            self._tab_indicators: List[tk.Frame] = []

            for label, idx in tab_defs:
                slot = tk.Frame(self.tab_bar, bg=BG_TABBAR)
                slot.pack(side="left", fill="x", expand=True, padx=(0, 1))

                btn = tk.Button(
                    slot,
                    text=label,
                    command=lambda i=idx: self._select_tab(i),
                    font=("Segoe UI", 9, "bold"),
                    fg=TEXT_SECONDARY,
                    bg=BG_TABBAR,
                    activebackground="#F1F5F9",
                    activeforeground=TEXT_PRIMARY,
                    relief="flat",
                    bd=0,
                    cursor="hand2",
                    padx=8,
                    pady=9,
                )
                btn.pack(fill="x")
                ind = tk.Frame(slot, bg=BG_TABBAR, height=3)
                ind.pack(fill="x")

                self._tab_buttons.append(btn)
                self._tab_indicators.append(ind)

            tk.Frame(right_panel, bg=BORDER_COLOR, height=1).pack(side="top", fill="x")

            # Innholdsstakk for fanene
            self.page_stack = tk.Frame(right_panel, bg=BG_CARD)
            self.page_stack.pack(side="top", fill="both", expand=True)
            self.page_stack.grid_rowconfigure(0, weight=1)
            self.page_stack.grid_columnconfigure(0, weight=1)

            self.pages: List[tk.Frame] = []
            for _ in range(4):
                p = tk.Frame(self.page_stack, bg=BG_CARD)
                p.grid(row=0, column=0, sticky="nsew")
                self.pages.append(p)

            self.fig_img, self.canvas_img = self._embed_figure(self.pages[0])
            self.fig_coders, self.canvas_coders = self._embed_figure(self.pages[1])
            self.fig_matrix, self.canvas_matrix = self._embed_figure(self.pages[2])
            self._build_table_tab(self.pages[3])

            # Hurtigtaster Ctrl+1..4 for fanebytte
            for idx in range(4):
                self.bind(f"<Control-Key-{idx + 1}>", lambda _e, i=idx: self._select_tab(i))

        def _build_sidebar_cards(self, parent: tk.Frame) -> None:
            # 1. Bildekilde
            c1 = self._make_card(parent, "1. Bildekilde")
            self.var_asset = tk.StringVar(value=self._default_asset_name)
            self.cb_asset = ttk.Combobox(
                c1,
                textvariable=self.var_asset,
                values=[a[0] for a in self.asset_list],
                state="readonly",
            )
            self.cb_asset.pack(fill="x", pady=(0, 6))
            self.cb_asset.bind("<<ComboboxSelected>>", self._on_asset_selected)

            row1 = tk.Frame(c1, bg=BG_CARD)
            row1.pack(fill="x", pady=(0, 6))
            self._make_flat_button(row1, "Last inn bilde...", self._load_image, pady=4).pack(
                side="left", expand=True, fill="x", padx=(0, 4)
            )
            self._make_flat_button(row1, "Oppdater", self._refresh_assets, pady=4).pack(
                side="left", expand=True, fill="x", padx=(4, 0)
            )

            self.lbl_img_info = tk.Label(
                c1,
                text=self.image_source_name,
                bg=BG_CARD,
                fg=TEXT_MUTED,
                font=("Segoe UI", 8),
                anchor="w",
                justify="left",
                wraplength=255,
            )
            self.lbl_img_info.pack(fill="x")
            self._wrap_widgets.append(self.lbl_img_info)

            # 2. Type fargeblindhet (CVD)
            c2 = self._make_card(parent, "2. Fargeblindhet (CVD)")
            self.var_profile = tk.StringVar(value=CVD_PROFILES[1])
            cb_prof = ttk.Combobox(
                c2, textvariable=self.var_profile, values=CVD_PROFILES, state="readonly"
            )
            cb_prof.pack(fill="x", pady=(0, 6))
            cb_prof.bind("<<ComboboxSelected>>", self._on_profile_changed)

            self.lbl_prof_desc = tk.Label(
                c2,
                text=CVD_PIPELINE_CONFIG[self.var_profile.get()]["desc"],
                bg=BG_CARD,
                fg=TEXT_SECONDARY,
                font=("Segoe UI", 8),
                anchor="w",
                justify="left",
                wraplength=255,
            )
            self.lbl_prof_desc.pack(fill="x", pady=(0, 6))
            self._wrap_widgets.append(self.lbl_prof_desc)

            self.var_adapt = tk.BooleanVar(value=True)
            chk = tk.Checkbutton(
                c2,
                text="Aktiver CVD-tilpasset farge & kvantisering",
                variable=self.var_adapt,
                bg=BG_CARD,
                fg=TEXT_PRIMARY,
                activebackground=BG_CARD,
                activeforeground=TEXT_PRIMARY,
                selectcolor="#FFFFFF",
                font=("Segoe UI", 8),
                anchor="w",
                justify="left",
                wraplength=240,
            )
            chk.pack(fill="x")
            self._wrap_widgets.append(chk)

            # 3. Kvalitet, koder og kjøring
            c3 = self._make_card(parent, "3. Kvalitet & Kjøring")
            self.var_quality = tk.IntVar(value=75)
            q_row = tk.Frame(c3, bg=BG_CARD)
            q_row.pack(fill="x")
            tk.Label(
                q_row, text="JPEG-kvalitet (Q):", bg=BG_CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 8)
            ).pack(side="left")
            self.lbl_q = tk.Label(
                q_row, text="75", bg="#DBEAFE", fg=ACCENT_BLUE, font=("Segoe UI", 8, "bold"), padx=6, pady=1
            )
            self.lbl_q.pack(side="right")

            ttk.Scale(
                c3,
                from_=15,
                to=95,
                orient="horizontal",
                variable=self.var_quality,
                command=lambda v: self.lbl_q.config(text=str(int(float(v)))),
            ).pack(fill="x", pady=(3, 8))

            tk.Label(
                c3, text="Fokusert koder (nøkkeltall):", bg=BG_CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 8), anchor="w"
            ).pack(fill="x", pady=(0, 2))
            self.var_codec = tk.StringVar(value=CODEC_NAMES[-1])
            cb_codec = ttk.Combobox(
                c3, textvariable=self.var_codec, values=CODEC_NAMES, state="readonly"
            )
            cb_codec.pack(fill="x", pady=(0, 8))
            cb_codec.bind(
                "<<ComboboxSelected>>",
                lambda _e: self._update_metrics_card(self.current_results) if self.current_results else None,
            )

            self.btn_run_single = self._make_flat_button(
                c3,
                "▶ Kjør valgt profil (11 kodere)",
                self._run_single_async,
                bg=ACCENT_BLUE,
                fg="#FFFFFF",
                hover_bg=ACCENT_BLUE_HOVER,
                bold=True,
                pady=6,
            )
            self.btn_run_single.pack(fill="x", pady=(0, 5))

            self.btn_run_full = self._make_flat_button(
                c3,
                "★ Full CVD-benchmark (5 × 11)",
                self._run_full_async,
                bg=ACCENT_TEAL,
                fg="#FFFFFF",
                hover_bg=ACCENT_TEAL_HOVER,
                bold=True,
                pady=6,
            )
            self.btn_run_full.pack(fill="x", pady=(0, 8))

            self.progress = ttk.Progressbar(
                c3, mode="determinate", maximum=100, style="Horizontal.TProgressbar"
            )
            self.progress.pack(fill="x", pady=(0, 4))

            self.lbl_status = tk.Label(
                c3,
                text="Klar.",
                bg=BG_CARD,
                fg=TEXT_MUTED,
                font=("Segoe UI", 8),
                anchor="w",
                justify="left",
                wraplength=255,
            )
            self.lbl_status.pack(fill="x")
            self._wrap_widgets.append(self.lbl_status)

            # 4. Nøkkeltall (ryddig 2-kolonne tabell)
            c4 = self._make_card(parent, "4. Nøkkeltall")
            self.lbl_metric_codec = tk.Label(
                c4,
                text="Beregner...",
                bg=BG_CARD,
                fg=ACCENT_BLUE,
                font=("Segoe UI", 9, "bold"),
                anchor="w",
                justify="left",
                wraplength=255,
            )
            self.lbl_metric_codec.pack(fill="x", pady=(0, 6))
            self._wrap_widgets.append(self.lbl_metric_codec)

            grid = tk.Frame(c4, bg=BG_CARD)
            grid.pack(fill="x")
            grid.grid_columnconfigure(0, weight=1)
            grid.grid_columnconfigure(1, weight=1)

            metric_rows = [
                ("size", "Størrelse:"),
                ("bpp", "Bits / piksel:"),
                ("cr", "Kompresjon:"),
                ("saving", "Sparing vs JPEG:"),
                ("rgb_psnr", "RGB PSNR:"),
                ("cvd_psnr", "CVD-PSNR:"),
                ("time", "Kodetid:"),
            ]
            self._metric_vals: Dict[str, tk.Label] = {}
            for r_i, (key, title_txt) in enumerate(metric_rows):
                tk.Label(
                    grid, text=title_txt, bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8), anchor="w"
                ).grid(row=r_i, column=0, sticky="w", pady=1)
                val_lbl = tk.Label(
                    grid, text="—", bg=BG_CARD, fg=TEXT_PRIMARY, font=("Segoe UI", 8, "bold"), anchor="e"
                )
                val_lbl.grid(row=r_i, column=1, sticky="e", pady=1)
                self._metric_vals[key] = val_lbl

            tk.Frame(c4, bg="#E2E8F0", height=1).pack(fill="x", pady=6)
            self.lbl_best_codec = tk.Label(
                c4,
                text="Beste i profil: —",
                bg=BG_CARD,
                fg=ACCENT_GREEN,
                font=("Segoe UI", 8, "bold"),
                anchor="w",
                justify="left",
                wraplength=255,
            )
            self.lbl_best_codec.pack(fill="x")
            self._wrap_widgets.append(self.lbl_best_codec)

        def _on_ctrl_inner_configure(self, _event=None) -> None:
            self.side_canvas.configure(scrollregion=self.side_canvas.bbox("all"))

        def _on_side_canvas_configure(self, event) -> None:
            self.side_canvas.itemconfigure(self._side_win, width=event.width)
            new_wrap = max(160, event.width - int(round(44 * self._dpi_scale)))
            for w in self._wrap_widgets:
                try:
                    w.configure(wraplength=new_wrap)
                except Exception:
                    pass

        def _bind_mousewheel(self, _event=None) -> None:
            self.side_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
            self.side_canvas.bind_all("<Button-4>", lambda _e: self.side_canvas.yview_scroll(-1, "units"))
            self.side_canvas.bind_all("<Button-5>", lambda _e: self.side_canvas.yview_scroll(1, "units"))

        def _unbind_mousewheel(self, _event=None) -> None:
            self.side_canvas.unbind_all("<MouseWheel>")
            self.side_canvas.unbind_all("<Button-4>")
            self.side_canvas.unbind_all("<Button-5>")

        def _on_mousewheel(self, event) -> None:
            delta = -1 if event.delta > 0 else 1
            self.side_canvas.yview_scroll(delta, "units")

        def _select_tab(self, idx: int) -> None:
            self._active_tab = idx
            for i, (btn, ind) in enumerate(zip(self._tab_buttons, self._tab_indicators)):
                if i == idx:
                    btn.configure(bg=BG_CARD, fg=TEXT_PRIMARY)
                    ind.configure(bg=ACCENT_BLUE)
                else:
                    btn.configure(bg=BG_TABBAR, fg=TEXT_SECONDARY)
                    ind.configure(bg=BG_TABBAR)
            self.pages[idx].tkraise()

        def _embed_figure(self, parent: tk.Frame):
            fig = Figure(figsize=(8.6, 5.6), dpi=100, facecolor=BG_CARD)
            canvas = FigureCanvasTkAgg(fig, master=parent)
            canvas.get_tk_widget().pack(side="top", fill="both", expand=True, padx=4, pady=(4, 0))

            tb_frame = tk.Frame(parent, bg="#F8FAFC", highlightbackground="#E2E8F0", highlightthickness=1)
            tb_frame.pack(side="bottom", fill="x")
            toolbar = NavigationToolbar2Tk(canvas, tb_frame, pack_toolbar=False)
            toolbar.update()
            toolbar.pack(side="left", fill="x", padx=4)
            return fig, canvas

        def _build_table_tab(self, parent: tk.Frame) -> None:
            top_strip = tk.Frame(parent, bg="#F8FAFC", padx=12, pady=8)
            top_strip.pack(side="top", fill="x")
            self.lbl_table_summary = tk.Label(
                top_strip,
                text="Klikk på en kolonneoverskrift for å sortere tabellen.",
                bg="#F8FAFC",
                fg=TEXT_SECONDARY,
                font=("Segoe UI", 9),
                anchor="w",
            )
            self.lbl_table_summary.pack(side="left")
            tk.Frame(parent, bg="#E2E8F0", height=1).pack(side="top", fill="x")

            wrap = tk.Frame(parent, bg=BG_CARD)
            wrap.pack(side="top", fill="both", expand=True, padx=8, pady=8)

            cols = ("profile", "codec", "bytes", "bpp", "cr", "saving", "rgb_psnr", "cvd_psnr", "time")
            headers = (
                "CVD-Profil",
                "Koder",
                "Størrelse (B)",
                "BPP",
                "Rate",
                "Sparing",
                "RGB PSNR",
                "CVD-PSNR",
                "Tid (ms)",
            )
            widths = tuple(int(round(w * self._dpi_scale)) for w in (155, 190, 96, 72, 78, 86, 86, 86, 78))
            self.tree = ttk.Treeview(wrap, columns=cols, show="headings", style="Clean.Treeview")
            for c, h, w in zip(cols, headers, widths):
                self.tree.heading(c, text=h, command=lambda col=c: self._sort_table(col))
                self.tree.column(
                    c,
                    width=w,
                    minwidth=int(round(60 * self._dpi_scale)),
                    anchor="w" if c in ("profile", "codec") else "e",
                    stretch=(c in ("profile", "codec")),
                )

            self.tree.tag_configure("even", background="#FFFFFF")
            self.tree.tag_configure("odd", background="#F8FAFC")

            vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
            hsb = ttk.Scrollbar(wrap, orient="horizontal", command=self.tree.xview)
            self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

            self.tree.grid(row=0, column=0, sticky="nsew")
            vsb.grid(row=0, column=1, sticky="ns")
            hsb.grid(row=1, column=0, sticky="ew")
            wrap.grid_rowconfigure(0, weight=1)
            wrap.grid_columnconfigure(0, weight=1)

        def _sort_table(self, col: str) -> None:
            reverse = self._sort_reverse.get(col, False)
            items = [(self.tree.set(k, col), k) for k in self.tree.get_children("")]

            def sort_key(pair):
                val = pair[0].replace(",", "").replace("%", "").replace(":1", "").replace("+", "").strip()
                try:
                    return (0, float(val))
                except ValueError:
                    return (1, val.lower())

            items.sort(key=sort_key, reverse=reverse)
            for idx, (_, k) in enumerate(items):
                self.tree.move(k, "", idx)
                self.tree.item(k, tags=("even" if idx % 2 == 0 else "odd",))
            self._sort_reverse[col] = not reverse

        def _on_profile_changed(self, _event=None) -> None:
            prof = self.var_profile.get()
            self.lbl_prof_desc.config(text=CVD_PIPELINE_CONFIG[prof]["desc"])

        def _load_image(self) -> None:
            path = filedialog.askopenfilename(
                title="Velg bilde",
                filetypes=[("Bilder", "*.png *.jpg *.jpeg *.bmp *.tiff *.webp"), ("Alle filer", "*.*")],
            )
            if not path:
                return
            try:
                im = Image.open(path).convert("RGB")
                im.thumbnail((384, 384), Image.LANCZOS)
                self.rgb_image = np.array(im, dtype=np.uint8)
                self.image_source_name = f"{os.path.basename(path)} ({im.width}×{im.height})"
                self.lbl_img_info.config(text=self.image_source_name)
                self._run_single_async()
            except Exception as e:
                messagebox.showerror("Feil ved lasting", str(e))

        def _refresh_assets(self) -> None:
            self.asset_list = list_asset_images(self.assets_dir)
            self.cb_asset["values"] = [a[0] for a in self.asset_list]
            self.lbl_status.config(text=f"Fant {len(self.asset_list)} bilder i assets/bilder/.")

        def _on_asset_selected(self, _event=None) -> None:
            sel = self.var_asset.get()
            match = next((p for name, p in self.asset_list if name == sel), None)
            if not match:
                return
            try:
                im = Image.open(match).convert("RGB")
                im.thumbnail((384, 384), Image.LANCZOS)
                self.rgb_image = np.array(im, dtype=np.uint8)
                self.image_source_name = f"{sel} ({im.width}×{im.height})"
                self.lbl_img_info.config(text=self.image_source_name)
                self._run_single_async()
            except Exception as e:
                messagebox.showerror("Feil ved lasting", str(e))

        def _set_busy(self, busy: bool, status_text: str) -> None:
            self._busy = busy
            state = "disabled" if busy else "normal"
            self.btn_run_single.configure(state=state)
            self.btn_run_full.configure(state=state)
            self.lbl_status.configure(text=status_text)
            self.lbl_hdr_badge.configure(text="Kjører..." if busy else "Klar")

        def _run_single_async(self) -> None:
            if self._busy:
                return
            prof = self.var_profile.get()
            q = int(self.var_quality.get())
            adapt = bool(self.var_adapt.get())
            self.progress["value"] = 25
            self._set_busy(True, f"Kjører 11 kodere for {prof.split(' ')[0]} (Q={q})...")

            def worker() -> None:
                fe, results = evaluate_all_codecs(self.rgb_image, prof, quality=q, use_adaptation=adapt)
                self.after(0, lambda: self._on_single_done(fe, results))

            threading.Thread(target=worker, daemon=True).start()

        def _on_single_done(self, fe: Dict, results: List[CodecResult]) -> None:
            self.progress["value"] = 100
            self.current_fe = fe
            self.current_results = results
            prof = self.var_profile.get()
            self._set_busy(False, f"Ferdig: 11 kodere analysert ({prof.split(' ')[0]}).")
            self._update_metrics_card(results)
            plot_image_comparison(self.fig_img, self.rgb_image, fe, prof)
            self.canvas_img.draw()
            plot_coders_comparison(self.fig_coders, results, prof)
            self.canvas_coders.draw()
            self._populate_table(results)

        def _run_full_async(self) -> None:
            if self._busy:
                return
            q = int(self.var_quality.get())
            adapt = bool(self.var_adapt.get())
            self.progress["value"] = 5
            self._set_busy(True, "Kjører full CVD-matrise (5 × 11 = 55 kjøringer)...")

            def prog(frac: float, prof: str) -> None:
                self.after(0, lambda: (
                    self.progress.configure(value=int(frac * 100)),
                    self.lbl_status.configure(text=f"Ferdig med {prof.split(' ')[0]} ({int(frac * 100)}%)..."),
                ))

            def worker() -> None:
                all_fe, all_res = run_full_cvd_benchmark(
                    self.rgb_image, quality=q, use_adaptation=adapt, progress_cb=prog
                )
                self.after(0, lambda: self._on_full_done(all_fe, all_res))

            threading.Thread(target=worker, daemon=True).start()

        def _on_full_done(self, all_fe: Dict[str, Dict], all_res: List[CodecResult]) -> None:
            self.progress["value"] = 100
            self.all_fe = all_fe
            self.all_results = all_res
            prof = self.var_profile.get()
            sub = [r for r in all_res if r.profile == prof]
            self.current_fe = all_fe[prof]
            self.current_results = sub
            self._set_busy(False, "Full CVD-benchmark ferdig! Viser CVD-matrise.")
            self._update_metrics_card(sub)
            plot_image_comparison(self.fig_img, self.rgb_image, all_fe[prof], prof)
            self.canvas_img.draw()
            plot_coders_comparison(self.fig_coders, sub, prof)
            self.canvas_coders.draw()
            plot_cvd_matrix(self.fig_matrix, all_res)
            self.canvas_matrix.draw()
            self._populate_table(all_res)
            self._select_tab(2)

        def _update_metrics_card(self, results: List[CodecResult]) -> None:
            sel_name = self.var_codec.get()
            match = next((r for r in results if r.codec == sel_name), results[-1])
            best = min(results, key=lambda r: r.bpp)

            self.lbl_metric_codec.configure(text=match.codec)
            self._metric_vals["size"].configure(text=f"{match.compressed_bytes:,} B")
            self._metric_vals["bpp"].configure(text=f"{match.bpp:.3f} BPP")
            self._metric_vals["cr"].configure(text=f"{match.compression_ratio:.2f}:1")

            sav_col = ACCENT_GREEN if match.saving_vs_std_jpeg_pct >= 0 else ACCENT_RED
            self._metric_vals["saving"].configure(
                text=f"{match.saving_vs_std_jpeg_pct:+.1f} %", fg=sav_col
            )
            self._metric_vals["rgb_psnr"].configure(text=f"{match.rgb_psnr_db:.2f} dB")
            self._metric_vals["cvd_psnr"].configure(text=f"{match.cvd_psnr_db:.2f} dB", fg=ACCENT_GREEN)
            self._metric_vals["time"].configure(text=f"{match.encode_time_ms:.1f} ms")
            self.lbl_best_codec.configure(text=f"Beste i profil: {best.codec} ({best.bpp:.3f} BPP)")

        def _populate_table(self, results: List[CodecResult]) -> None:
            for item in self.tree.get_children():
                self.tree.delete(item)
            for idx, r in enumerate(results):
                tag = "even" if idx % 2 == 0 else "odd"
                self.tree.insert(
                    "",
                    "end",
                    tags=(tag,),
                    values=(
                        r.profile,
                        r.codec,
                        f"{r.compressed_bytes:,}",
                        f"{r.bpp:.3f}",
                        f"{r.compression_ratio:.2f}:1",
                        f"{r.saving_vs_std_jpeg_pct:+.1f}%",
                        f"{r.rgb_psnr_db:.2f}",
                        f"{r.cvd_psnr_db:.2f}",
                        f"{r.encode_time_ms:.1f}",
                    ),
                )
            best = min(results, key=lambda r: r.bpp)
            self.lbl_table_summary.configure(
                text=f"Viser {len(results)} resultater — Lavest BPP: {best.codec} ({best.bpp:.3f} BPP, {best.profile.split(' ')[0]}). Klikk kolonne for sortering."
            )

        def _export_csv(self) -> None:
            rows = self.all_results if self.all_results else self.current_results
            if not rows:
                return
            path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
            if not path:
                return
            export_results_csv(rows, path)
            messagebox.showinfo("Eksport fullført", f"Lagret {len(rows)} rader til:\n{path}")

        def _save_current_fig(self) -> None:
            figs = {0: self.fig_img, 1: self.fig_coders, 2: self.fig_matrix}
            if self._active_tab not in figs:
                messagebox.showinfo("Info", "Velg en av visualiseringsfanene (1–3) for å lagre figur.")
                return
            path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
            if path:
                figs[self._active_tab].savefig(path, dpi=200, bbox_inches="tight")
                messagebox.showinfo("Lagret", f"Figur lagret til:\n{path}")

    app = CVDJpegPipelineApp()
    app.mainloop()
