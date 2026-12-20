"""
src/graph_view.py
=================
Interactive, Obsidian-style Citation Graph View widget for CustomTkinter.
Supports:
- Force-directed layout with a lightweight interactive node layer
- High-contrast node halos and a light canvas
- Smooth Zoom (centered at mouse cursor) & Pan (click-and-drag)
- Hover Focus (fades unrelated nodes/edges) & Clean Tooltip Card
- Node Search / Filter
- Minimal, decluttered toolbar (No Load Cache, on-demand build rendering only)
"""
import os
import math
import time
import random
import colorsys
import numpy as np
import tkinter as tk
from PIL import Image, ImageTk
import customtkinter as ctk

from src.gui.graph_render import GraphRenderer

GRAPH_THEME = {
    "canvas_bg": "#F8FAFA",
    "dot_grid": "#D8DCE8",          # Crisp subtle grid
    "node_regular": "#3C5264",      # Dark solid slate (High contrast!)
    "node_hub": "#186454",          # Accent lavender/purple
    "node_highlight": "#C47326",    # Warm amber for focus/selection
    "node_search": "#C47326",       # Warm amber for search matches
    "node_dimmed": "#969EB2",       # Noticeable matte gray for non-connected
    "edge_default": "#7E9297",      # Crisp dark slate hairline edge (High contrast!)
    "edge_highlight": "#186454",    # Active edge purple
    "edge_dimmed": "#C2C6D4",       # Subdued faded edge
    "text_primary": "#202E33",      # Dark slate
    "text_muted": "#43565D",        # Muted slate (darker for high readability)
    "tooltip_bg": "#202E33",        # Dark slate matte card
    "tooltip_border": "#3E4354",
    "badge_bg": "#F7F9F9",
}


class GraphView(ctk.CTkFrame):
    """
    An interactive, organic Obsidian-style Graph View widget.
    """
    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color=GRAPH_THEME["canvas_bg"], corner_radius=8, **kwargs)

        self.cites: dict[str, list[str]] = {}
        self.cited_by: dict[str, list[str]] = {}
        self.all_papers: dict[str, dict] = {}

        # Graph node data: {doi: {x, y, vx, vy, radius, citekey, title, authors, year, ...}}
        self.nodes: dict[str, dict] = {}
        self.edges: list[tuple[str, str]] = []

        # Offscreen Vector Renderer & Canvas Image State
        self.renderer = GraphRenderer()
        self._bg_image_id = None
        self._current_photo = None
        self._frame_times: list[float] = []
        self.anim_tick_ms = 16

        # Vectorized NumPy Physics Arrays
        self.doi_list: list[str] = []
        self.doi_to_idx: dict[str, int] = {}
        self.pos = None        # shape (n, 2)
        self.vel = None        # shape (n, 2)
        self.radii = None      # shape (n,)
        self.pinned = None     # shape (n,)
        self.edge_indices = None  # shape (E, 2)

        # Viewport transformation
        self.zoom = 1.0
        self.offset_x = 0.0
        self.offset_y = 0.0

        # Interaction state
        self.hovered_doi: str | None = None
        self.selected_doi: str | None = None
        self.dragged_doi: str | None = None
        self._layer_doi = None
        self._focus_links = []
        self._grab_offset = (0, 0)
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.is_panning = False
        self.search_query = ""
        self.on_node_selected = None  # Callback signature: fn(doi: str | None)

        # Obsidian Graph Settings Parameters
        self.show_settings = False
        self.setting_node_size = 9.0     # Base radius (slider 4-22)
        self.setting_distance = 170.0    # Spring rest length (slider 80-320)
        self.setting_repel = 14000.0     # Repulsion (slider 4000-35000)
        self.setting_gravity = 0.0008    # Center pull (slider 0.0001-0.0050)

        # Live Physics Engine Parameters
        self.alpha = 0.0                 # Physics activity/temperature
        self.is_animating = False
        self._anim_timer_id = None
        self.k_repulse = self.setting_repel
        self.k_spring = 0.045
        self.spring_len = self.setting_distance
        self.k_gravity = self.setting_gravity
        self.damping = 0.82

        # Interactive Spectrum Color Palette State
        self.target_color_mode = "node"  # "node" | "hub" | "link"
        self.spec_w = 148
        self.spec_h = 24
        self.spec_img = self._generate_spectrum_image(self.spec_w, self.spec_h)
        self.spec_photo = ImageTk.PhotoImage(self.spec_img)

        # Smooth resize debouncing state
        self._last_canvas_w = 0
        self._last_canvas_h = 0
        self._resize_redraw_id = None

        self._init_ui()

    # ------------------------------------------------------------------
    # UI Setup
    # ------------------------------------------------------------------
    def _init_ui(self):
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # 1. Sleek Top Toolbar
        self.toolbar = ctk.CTkFrame(self, fg_color="#FFFFFF", height=38, corner_radius=0, border_width=0, border_color="#DBE3E2")
        self.toolbar.grid(row=0, column=0, sticky="ew", padx=4, pady=(4, 0))
        self.toolbar.grid_columnconfigure(1, weight=1)

        # Title & Count Badge
        left_box = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        left_box.grid(row=0, column=0, padx=8, pady=4, sticky="w")

        lbl_title = ctk.CTkLabel(
            left_box,
            text="Citations",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=GRAPH_THEME["text_primary"]
        )
        lbl_title.pack(side="left", padx=(0, 6))

        self.lbl_stats = ctk.CTkLabel(
            left_box,
            text="",
            font=ctk.CTkFont(size=11),
            fg_color="transparent",
            text_color=GRAPH_THEME["text_muted"],
            corner_radius=4,
            padx=6,
            pady=1
        )


        def fit_stats(event):
            if event.width >= 480 * ctk.ScalingTracker.get_widget_scaling(self):
                self.lbl_stats.pack(side="left")
            else:
                self.lbl_stats.pack_forget()
        self.toolbar.bind("<Configure>",fit_stats,add="+")

        # Minimal Controls on Right
        btn_box = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        btn_box.grid(row=0, column=2, padx=6, pady=4, sticky="e")

        self.btn_zoom_in = ctk.CTkButton(
            btn_box,
            text="+",
            width=26,
            height=26,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#EEF3F2",
            hover_color="#DEE9E6",
            text_color=GRAPH_THEME["text_primary"],
            command=lambda: self._zoom_step(1.25)
        )
        self.btn_zoom_in.pack(side="left", padx=2)

        self.btn_zoom_out = ctk.CTkButton(
            btn_box,
            text="-",
            width=26,
            height=26,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#EEF3F2",
            hover_color="#DEE9E6",
            text_color=GRAPH_THEME["text_primary"],
            command=lambda: self._zoom_step(0.8)
        )
        self.btn_zoom_out.pack(side="left", padx=2)

        self.btn_reset = ctk.CTkButton(
            btn_box,
            text="Fit",
            width=32,
            height=26,
            font=ctk.CTkFont(size=11),
            fg_color="#EEF3F2",
            hover_color="#DEE9E6",
            text_color=GRAPH_THEME["text_primary"],
            command=self.fit_view
        )
        self.btn_reset.pack(side="left", padx=2)

        self.btn_relayout = ctk.CTkButton(
            btn_box,
            text="Layout",
            width=46,
            height=26,
            font=ctk.CTkFont(size=11),
            fg_color="#EEF3F2",
            hover_color="#DEE9E6",
            text_color=GRAPH_THEME["text_primary"],
            command=self.recompute_layout
        )
        self.btn_relayout.pack(side="left", padx=2)

        self.btn_settings = ctk.CTkButton(
            btn_box,
            text="Style",
            width=50,
            height=26,
            font=ctk.CTkFont(size=11),
            fg_color="#EEF3F2",
            hover_color="#DEE9E6",
            text_color=GRAPH_THEME["text_primary"],
            command=self.toggle_settings_panel
        )
        self.btn_settings.pack(side="left", padx=(2, 0))

        # 2. Obsidian-Style Sliders & Spectrum Palette Panel (Collapsible)
        self.settings_card = ctk.CTkFrame(
            self,
            fg_color="#FFFFFF",
            corner_radius=4,
            border_width=1,
            border_color="#DBE3E2"
        )
        self.settings_card.grid_columnconfigure((0, 1, 2, 3), weight=1)

        # Slider 1: Node Size
        box_size = ctk.CTkFrame(self.settings_card, fg_color="transparent")
        box_size.grid(row=0, column=0, padx=6, pady=4, sticky="ew")
        self.lbl_size = ctk.CTkLabel(box_size, text="Node Size: 9px", font=ctk.CTkFont(size=11), text_color=GRAPH_THEME["text_muted"])
        self.lbl_size.pack(anchor="w")
        self.slider_size = ctk.CTkSlider(box_size, from_=4, to=22, number_of_steps=18, fg_color="#EEF3F2", progress_color="#186454", button_color="#186454", button_hover_color="#114A40", height=14, command=self._on_size_slider)
        self.slider_size.set(self.setting_node_size)
        self.slider_size.pack(fill="x", pady=(2, 0))

        # Slider 2: Link Distance
        box_dist = ctk.CTkFrame(self.settings_card, fg_color="transparent")
        box_dist.grid(row=0, column=1, padx=6, pady=4, sticky="ew")
        self.lbl_dist = ctk.CTkLabel(box_dist, text="Distance: 170", font=ctk.CTkFont(size=11), text_color=GRAPH_THEME["text_muted"])
        self.lbl_dist.pack(anchor="w")
        self.slider_dist = ctk.CTkSlider(box_dist, from_=80, to=320, number_of_steps=24, fg_color="#EEF3F2", progress_color="#186454", button_color="#186454", button_hover_color="#114A40", height=14, command=self._on_dist_slider)
        self.slider_dist.set(self.setting_distance)
        self.slider_dist.pack(fill="x", pady=(2, 0))

        # Slider 3: Repel Force
        box_rep = ctk.CTkFrame(self.settings_card, fg_color="transparent")
        box_rep.grid(row=0, column=2, padx=6, pady=4, sticky="ew")
        self.lbl_repel = ctk.CTkLabel(box_rep, text="Repel: 14.0k", font=ctk.CTkFont(size=11), text_color=GRAPH_THEME["text_muted"])
        self.lbl_repel.pack(anchor="w")
        self.slider_repel = ctk.CTkSlider(box_rep, from_=4000, to=35000, number_of_steps=31, fg_color="#EEF3F2", progress_color="#186454", button_color="#186454", button_hover_color="#114A40", height=14, command=self._on_repel_slider)
        self.slider_repel.set(self.setting_repel)
        self.slider_repel.pack(fill="x", pady=(2, 0))

        # Slider 4: Center Force
        box_grav = ctk.CTkFrame(self.settings_card, fg_color="transparent")
        box_grav.grid(row=0, column=3, padx=6, pady=4, sticky="ew")
        self.lbl_grav = ctk.CTkLabel(box_grav, text="Center: 0.0008", font=ctk.CTkFont(size=11), text_color=GRAPH_THEME["text_muted"])
        self.lbl_grav.pack(anchor="w")
        self.slider_grav = ctk.CTkSlider(box_grav, from_=0.0001, to=0.0050, number_of_steps=25, fg_color="#EEF3F2", progress_color="#186454", button_color="#186454", button_hover_color="#114A40", height=14, command=self._on_grav_slider)
        self.slider_grav.set(self.setting_gravity)
        self.slider_grav.pack(fill="x", pady=(2, 0))

        # Row 1: Interactive Spectrum Color Palette Bar
        palette_frame = ctk.CTkFrame(self.settings_card, fg_color="transparent")
        palette_frame.grid(row=1, column=0, columnspan=4, padx=6, pady=(3, 6), sticky="ew")

        lbl_target = ctk.CTkLabel(
            palette_frame,
            text="Palette",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=GRAPH_THEME["text_muted"]
        )
        lbl_target.pack(side="left", padx=(2, 6))

        self.btn_color_node = ctk.CTkButton(
            palette_frame,
            text="Node",
            width=54,
            height=24,
            font=ctk.CTkFont(size=11),
            fg_color="#186454",
            text_color="#FFFFFF",
            hover_color="#114A40",
            command=lambda: self._set_target_color_mode("node")
        )
        self.btn_color_node.pack(side="left", padx=2)

        self.btn_color_hub = ctk.CTkButton(
            palette_frame,
            text="Hub",
            width=50,
            height=24,
            font=ctk.CTkFont(size=11),
            fg_color="#EEF3F2",
            text_color=GRAPH_THEME["text_primary"],
            hover_color="#DEE9E6",
            command=lambda: self._set_target_color_mode("hub")
        )
        self.btn_color_hub.pack(side="left", padx=2)

        self.btn_color_link = ctk.CTkButton(
            palette_frame,
            text="Link",
            width=50,
            height=24,
            font=ctk.CTkFont(size=11),
            fg_color="#EEF3F2",
            text_color=GRAPH_THEME["text_primary"],
            hover_color="#DEE9E6",
            command=lambda: self._set_target_color_mode("link")
        )
        self.btn_color_link.pack(side="left", padx=2)

        palette_tools = ctk.CTkFrame(self.settings_card, fg_color="transparent")
        palette_tools.grid(row=2, column=0, columnspan=4, padx=6, pady=(0, 5), sticky="ew")
        # Interactive Spectrum Canvas
        self.canvas_spectrum = tk.Canvas(
            palette_tools,
            width=self.spec_w,
            height=self.spec_h,
            highlightthickness=1,
            highlightbackground="#CAD4D2",
            cursor="crosshair"
        )
        self.canvas_spectrum.create_image(0, 0, image=self.spec_photo, anchor="nw")
        self.canvas_spectrum.pack(side="left", padx=(0, 4))
        self.canvas_spectrum.bind("<Button-1>", self._on_spectrum_click)
        self.canvas_spectrum.bind("<B1-Motion>", self._on_spectrum_click)

        # Preview Swatch & Hex Label
        self.swatch_preview = ctk.CTkLabel(
            palette_tools,
            text="",
            width=22,
            height=22,
            fg_color=GRAPH_THEME["node_regular"],
            corner_radius=4
        )
        self.swatch_preview.pack(side="left", padx=4)

        self.lbl_color_hex = ctk.CTkLabel(
            palette_tools,
            text=GRAPH_THEME["node_regular"],
            font=ctk.CTkFont(size=11, family="Consolas"),
            text_color=GRAPH_THEME["text_primary"]
        )
        self.lbl_color_hex.pack(side="left", padx=4)

        # Reset Palette Button
        self.btn_reset_palette = ctk.CTkButton(
            palette_tools,
            text="Reset",
            width=56,
            height=24,
            font=ctk.CTkFont(size=10),
            fg_color="#EEF3F2",
            text_color=GRAPH_THEME["text_muted"],
            hover_color="#DEE9E6",
            command=self._reset_palette_colors
        )
        self.btn_reset_palette.pack(side="left", padx=(2, 0))

        # 3. Main Interactive Canvas
        self.canvas = tk.Canvas(
            self,
            bg=GRAPH_THEME["canvas_bg"],
            highlightthickness=0,
            bd=0
        )
        self.canvas.grid(row=2, column=0, sticky="nsew", padx=6, pady=2)

        # Mouse event bindings
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<ButtonPress-1>", self._on_mouse_down)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_up)
        self.canvas.bind("<ButtonPress-3>", self._on_right_mouse_down)
        self.canvas.bind("<B3-Motion>", self._on_right_mouse_drag)
        self.canvas.bind("<Motion>", self._on_mouse_move)
        self.canvas.bind("<Leave>", self._on_mouse_leave)
        self.canvas.bind("<ButtonRelease-3>", self._on_right_mouse_up)
        self.canvas.bind("<MouseWheel>", self._on_mouse_wheel)
        self.canvas.bind("<Button-4>", lambda e: self._zoom_step(1.2, e.x, e.y))
        self.canvas.bind("<Button-5>", lambda e: self._zoom_step(0.8, e.x, e.y))

        # 4. Bottom Filter Bar
        bottom_bar = ctk.CTkFrame(self, fg_color="#FFFFFF", height=32, corner_radius=4, border_width=1, border_color="#DBE3E2")
        bottom_bar.grid(row=3, column=0, sticky="ew", padx=6, pady=(2, 6))
        bottom_bar.grid_columnconfigure(0, weight=1)

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self._on_search_changed())

        self.entry_search = ctk.CTkEntry(
            bottom_bar,
            textvariable=self.search_var,
            placeholder_text="Filter nodes by citekey, title, author...",
            font=ctk.CTkFont(size=11),
            fg_color="#F8FAFA",
            border_color="#CAD4D2",
            text_color=GRAPH_THEME["text_primary"],
            height=26
        )
        ctk.CTkLabel(bottom_bar, text="Filter", font=ctk.CTkFont(size=12), text_color=GRAPH_THEME["text_muted"]).grid(row=0, column=0,padx=(8, 2))
        bottom_bar.grid_columnconfigure(0, weight=0)
        bottom_bar.grid_columnconfigure(1, weight=1)
        self.entry_search.grid(row=0, column=1, sticky="ew", padx=6, pady=5)
        self.entry_search.bind("<Escape>", lambda _: self.search_var.set(""))

    def toggle_settings_panel(self):
        self.show_settings = not self.show_settings
        if self.show_settings:
            self.settings_card.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 4))
            self.btn_settings.configure(fg_color="#186454", hover_color="#114A40", text_color="#FFFFFF")
        else:
            self.settings_card.grid_remove()
            self.btn_settings.configure(fg_color="#EEF3F2", hover_color="#DEE9E6", text_color=GRAPH_THEME["text_primary"])

    def _on_size_slider(self, val):
        self.setting_node_size = float(val)
        self.lbl_size.configure(text=f"Node Size: {int(val)}px")
        for i, doi in enumerate(self.doi_list):
            n = self.nodes[doi]
            local_degree = n["in_deg"] * 2.5 + n["out_deg"] * 1.0
            r = self.setting_node_size + min(local_degree * 1.8, 22.0)
            n["radius"] = r
            if self.radii is not None and i < len(self.radii):
                self.radii[i] = r
        self.redraw()

    def _on_dist_slider(self, val):
        self.setting_distance = float(val)
        self.spring_len = self.setting_distance
        self.lbl_dist.configure(text=f"Distance: {int(val)}")
        self.wake_simulation(energy=0.45)

    def _on_repel_slider(self, val):
        self.setting_repel = float(val)
        self.k_repulse = self.setting_repel
        self.lbl_repel.configure(text=f"Repel: {val/1000:.1f}k")
        self.wake_simulation(energy=0.45)

    def _on_grav_slider(self, val):
        self.setting_gravity = float(val)
        self.k_gravity = self.setting_gravity
        self.lbl_grav.configure(text=f"Center: {val:.4f}")
        self.wake_simulation(energy=0.45)

    # ------------------------------------------------------------------
    # Spectrum Color Palette Helpers
    # ------------------------------------------------------------------
    def _generate_spectrum_image(self, width: int, height: int):
        img = Image.new("RGB", (width, height))
        pixels = []
        gray_w = 36
        rainbow_w = max(width - gray_w, 1)

        for y in range(height):
            # Top row is lighter/vivid, bottom row is deeper/darker
            val = 1.0 - (y / max(height - 1, 1)) * 0.70
            sat = 0.35 + (y / max(height - 1, 1)) * 0.55

            for x in range(width):
                if x < gray_w:
                    ratio = x / float(gray_w)
                    gray = int(255 * (1.0 - ratio * 0.85 * (1.0 - (y / height) * 0.4)))
                    pixels.append((gray, gray, gray))
                else:
                    hue = (x - gray_w) / float(rainbow_w)
                    r, g, b = colorsys.hsv_to_rgb(hue, sat, val)
                    pixels.append((int(r * 255), int(g * 255), int(b * 255)))

        img.putdata(pixels)
        return img

    def _set_target_color_mode(self, mode: str):
        self.target_color_mode = mode
        self.btn_color_node.configure(
            fg_color="#186454" if mode == "node" else "#EEF3F2",
            text_color="#FFFFFF" if mode == "node" else GRAPH_THEME["text_primary"]
        )
        self.btn_color_hub.configure(
            fg_color="#186454" if mode == "hub" else "#EEF3F2",
            text_color="#FFFFFF" if mode == "hub" else GRAPH_THEME["text_primary"]
        )
        self.btn_color_link.configure(
            fg_color="#186454" if mode == "link" else "#EEF3F2",
            text_color="#FFFFFF" if mode == "link" else GRAPH_THEME["text_primary"]
        )

        curr_hex = GRAPH_THEME["node_regular"] if mode == "node" else (
            GRAPH_THEME["node_hub"] if mode == "hub" else GRAPH_THEME["edge_default"]
        )
        self.swatch_preview.configure(fg_color=curr_hex)
        self.lbl_color_hex.configure(text=curr_hex)

    def _on_spectrum_click(self, event):
        x = max(0, min(event.x, self.spec_w - 1))
        y = max(0, min(event.y, self.spec_h - 1))
        r, g, b = self.spec_img.getpixel((x, y))
        hex_code = f"#{r:02X}{g:02X}{b:02X}"

        # Draw reticle on spectrum canvas
        self.canvas_spectrum.delete("reticle")
        self.canvas_spectrum.create_oval(
            x - 3, y - 3, x + 3, y + 3,
            outline="#FFFFFF", width=1.5, tags="reticle"
        )
        self.canvas_spectrum.create_oval(
            x - 4, y - 4, x + 4, y + 4,
            outline="#000000", width=0.8, tags="reticle"
        )

        # Update swatch & label
        self.swatch_preview.configure(fg_color=hex_code)
        self.lbl_color_hex.configure(text=hex_code)

        # Apply to target and update nodes/links
        if self.target_color_mode == "node":
            GRAPH_THEME["node_regular"] = hex_code
            for n in self.nodes.values():
                if not n.get("is_hub", False):
                    n["base_color"] = hex_code
        elif self.target_color_mode == "hub":
            GRAPH_THEME["node_hub"] = hex_code
            for n in self.nodes.values():
                if n.get("is_hub", False):
                    n["base_color"] = hex_code
        elif self.target_color_mode == "link":
            GRAPH_THEME["edge_default"] = hex_code

        self.redraw()

    def _reset_palette_colors(self):
        GRAPH_THEME["node_regular"] = "#3C5264"
        GRAPH_THEME["node_hub"] = "#186454"
        GRAPH_THEME["edge_default"] = "#7E9297"
        for n in self.nodes.values():
            n["base_color"] = GRAPH_THEME["node_hub"] if n.get("is_hub", False) else GRAPH_THEME["node_regular"]
        self._set_target_color_mode(self.target_color_mode)
        self.canvas_spectrum.delete("reticle")
        self.redraw()

    # ------------------------------------------------------------------
    # Data Loading & Component Layout
    # ------------------------------------------------------------------
    def _apply_component_layout(self):
        """
        Discovers connected components (citation chunks) and positions them in distinct
        radial sectors so individual research clusters are visually separated rather
        than collapsing into an overcrowded center.
        """
        n = len(self.doi_list)
        if n == 0:
            return

        # Build adjacency graph (undirected components)
        adj = {i: [] for i in range(n)}
        if len(self.edge_indices) > 0:
            for u, v in self.edge_indices:
                adj[u].append(v)
                adj[v].append(u)

        visited = set()
        components = []
        for i in range(n):
            if i not in visited:
                comp = []
                queue = [i]
                visited.add(i)
                while queue:
                    curr = queue.pop(0)
                    comp.append(curr)
                    for neighbor in adj[curr]:
                        if neighbor not in visited:
                            visited.add(neighbor)
                            queue.append(neighbor)
                components.append(comp)

        # Separate multi-node clusters from isolated singletons
        clusters = [c for c in components if len(c) > 1]
        singletons = [c[0] for c in components if len(c) == 1]

        # Sort clusters by size (descending)
        clusters.sort(key=len, reverse=True)

        new_pos = np.zeros((n, 2), dtype=np.float32)

        # 1. Position multi-node clusters in distinct radial sectors
        num_clusters = len(clusters)
        if num_clusters == 1:
            # Single main cluster: center around (0, 0) with gentle dispersion
            comp = clusters[0]
            m = len(comp)
            for idx_in_c, node_idx in enumerate(comp):
                theta = (2.0 * math.pi * idx_in_c) / max(m, 1)
                r = 60.0 + (idx_in_c * 8.0) if m > 10 else 50.0 + random.uniform(-15.0, 15.0)
                new_pos[node_idx] = [math.cos(theta) * r, math.sin(theta) * r]
        elif num_clusters > 1:
            # Spread cluster centers evenly across 360 degrees
            cluster_radius = max(280.0, 130.0 + num_clusters * 45.0)
            for c_idx, comp in enumerate(clusters):
                cluster_angle = (2.0 * math.pi * c_idx) / num_clusters
                cx = math.cos(cluster_angle) * cluster_radius
                cy = math.sin(cluster_angle) * cluster_radius
                m = len(comp)
                for idx_in_c, node_idx in enumerate(comp):
                    theta = (2.0 * math.pi * idx_in_c) / max(m, 1)
                    local_r = 40.0 + min(m * 6.0, 80.0) + random.uniform(-10.0, 10.0)
                    new_pos[node_idx] = [
                        cx + math.cos(theta) * local_r,
                        cy + math.sin(theta) * local_r
                    ]

        # 2. Position isolated singletons in an outer orbital ring
        num_singles = len(singletons)
        if num_singles > 0:
            orbit_radius = (max(280.0, 130.0 + num_clusters * 45.0) + 160.0) if num_clusters > 0 else 220.0
            for s_idx, node_idx in enumerate(singletons):
                angle = (2.0 * math.pi * s_idx) / max(num_singles, 1)
                r = orbit_radius + random.uniform(-25.0, 25.0)
                new_pos[node_idx] = [math.cos(angle) * r, math.sin(angle) * r]

        self.pos = new_pos
        self.vel = np.zeros((n, 2), dtype=np.float32)

        # Synchronize back to self.nodes dict
        for i, doi in enumerate(self.doi_list):
            self.nodes[doi]["x"] = float(self.pos[i, 0])
            self.nodes[doi]["y"] = float(self.pos[i, 1])
            self.nodes[doi]["vx"] = 0.0
            self.nodes[doi]["vy"] = 0.0

    def load_graph_data(
        self,
        cites: dict[str, list[str]],
        cited_by: dict[str, list[str]],
        all_papers: dict[str, dict]
    ):
        """
        Populates graph data on build completion and starts the live physics simulation.
        """
        self._pause_layout()
        self.is_panning = False
        self.selected_doi = self.hovered_doi = self.dragged_doi = None
        if callable(self.on_node_selected):
            self.on_node_selected(None)
        self.cites = cites
        self.cited_by = cited_by
        self.all_papers = all_papers

        self.nodes = {}
        self.edges = []

        all_dois = list(all_papers.keys())
        if not all_dois:
            self.lbl_stats.configure(text="0 nodes")
            self.pos = None
            self.vel = None
            self.radii = None
            self.pinned = None
            self.edge_indices = None
            self.doi_list = []
            self.doi_to_idx = {}
            self.redraw()
            return

        # Prepare Nodes
        for i, doi in enumerate(all_dois):
            p = all_papers[doi]
            citekey = p.get('citekey', '') or doi[:10]
            title = p.get('title') or 'Untitled'
            authors = p.get('authors') or []
            year = str(p.get('year', ''))
            citation_count = p.get('citation_count', 0)
            if not isinstance(citation_count, (int, float)):
                try:
                    citation_count = int(citation_count)
                except (ValueError, TypeError):
                    citation_count = 0

            in_deg = len(cited_by.get(doi, []))
            out_deg = len(cites.get(doi, []))

            # Dynamic node radius based strictly on local connectivity within this folder/collection
            local_degree = (in_deg * 2.5) + (out_deg * 1.0)
            radius = self.setting_node_size + min(local_degree * 1.8, 22.0)

            # Hub nodes: papers with high local connections in this folder
            is_hub = (in_deg >= 2) or (local_degree >= 5)
            base_color = GRAPH_THEME["node_hub"] if is_hub else GRAPH_THEME["node_regular"]

            self.nodes[doi] = {
                "doi": doi,
                "citekey": citekey,
                "title": title,
                "authors": authors,
                "year": year,
                "citation_count": citation_count,
                "in_deg": in_deg,
                "out_deg": out_deg,
                "radius": radius,
                "is_hub": is_hub,
                "base_color": base_color,
                "x": 0.0,
                "y": 0.0,
                "vx": 0.0,
                "vy": 0.0,
                "is_pinned": False,
            }

        # Prepare Edges: (source_doi, target_doi)
        for src_doi, targets in cites.items():
            if src_doi not in self.nodes:
                continue
            for tgt_doi in targets:
                if tgt_doi in self.nodes and tgt_doi != src_doi:
                    self.edges.append((src_doi, tgt_doi))

        self.lbl_stats.configure(text=f"{len(self.nodes)} nodes • {len(self.edges)} links")

        # Initialize NumPy Vectorized State
        self.doi_list = list(self.nodes.keys())
        self.doi_to_idx = {doi: i for i, doi in enumerate(self.doi_list)}
        n = len(self.doi_list)

        self.pos = np.zeros((n, 2), dtype=np.float32)
        self.vel = np.zeros((n, 2), dtype=np.float32)
        self.radii = np.array([self.nodes[d]["radius"] for d in self.doi_list], dtype=np.float32)
        self.pinned = np.zeros(n, dtype=bool)

        edge_list = []
        for s, t in self.edges:
            if s in self.doi_to_idx and t in self.doi_to_idx:
                edge_list.append((self.doi_to_idx[s], self.doi_to_idx[t]))
        self.edge_indices = np.array(edge_list, dtype=np.int32) if edge_list else np.empty((0, 2), dtype=np.int32)

        # Apply component-aware radial layout
        self._apply_component_layout()

        # Fast initial relaxation
        self._simulate_step(dt=0.35, steps=50)
        self.fit_view()

        # Wake up live simulation loop to breathe and settle
        self.wake_simulation(energy=0.8)

    # ------------------------------------------------------------------
    # Live Interactive Physics Loop (Elastic, Spring-like Motion)
    # ------------------------------------------------------------------
    def _pause_layout(self):
        if self._anim_timer_id is not None:
            self.after_cancel(self._anim_timer_id)
            self._anim_timer_id = None
        self.is_animating = False
        self.alpha = 0.0

    def wake_simulation(self, energy: float = 0.5):
        """Wakes up the physics simulation loop with given energy level."""
        if self.dragged_doi:
            return
        self.alpha = max(self.alpha, energy)
        if not self.is_animating:
            self.is_animating = True
            self._physics_loop_tick()

    def _physics_loop_tick(self):
        """Dynamic 60FPS/40FPS animation tick with quick stabilization to conserve CPU."""
        if not self.nodes or self.pos is None:
            self.is_animating = False
            return

        self._anim_timer_id = None
        if self.dragged_doi:
            self.is_animating = False
            return

        if self.alpha > 0.015:
            t_start = time.perf_counter()
            self._simulate_step(dt=0.32, steps=1, alpha_scale=self.alpha)
            self.alpha *= 0.93

            self.redraw()

            # Dynamic frame interval: 16ms target, fallback to 25ms if render exceeds 16ms
            t_render = (time.perf_counter() - t_start) * 1000.0
            self._frame_times.append(t_render)
            if len(self._frame_times) > 10:
                self._frame_times.pop(0)
            avg_t = sum(self._frame_times) / len(self._frame_times)
            self.anim_tick_ms = 25 if avg_t > 16.0 else 16

            self._anim_timer_id = self.after(self.anim_tick_ms, self._physics_loop_tick)
        else:
            self.is_animating = False
            self.alpha = 0.0
            self.redraw()

    def _simulate_step(self, dt: float = 0.32, steps: int = 1, alpha_scale: float = 1.0):
        """
        Vectorized NumPy Physics Engine:
        Calculates Coulomb repulsion, edge spring tension, collision prevention,
        and center gravity in sub-millisecond C speeds.
        """
        n = len(self.doi_list)
        if n <= 1 or self.pos is None or len(self.pos) != n:
            return

        effective_rep = self.k_repulse * alpha_scale
        effective_spring = self.k_spring * alpha_scale

        for _ in range(steps):
            # Pairwise differences: diff[i, j] = pos[i] - pos[j]
            diff = self.pos[:, np.newaxis, :] - self.pos[np.newaxis, :, :]  # (n, n, 2)
            dist_sq = np.sum(diff ** 2, axis=-1) + 0.1  # (n, n)
            dist = np.sqrt(dist_sq)

            # Avoid division by zero on diagonal
            np.fill_diagonal(dist, 1.0)
            np.fill_diagonal(dist_sq, 1.0)

            dir_vec = diff / dist[:, :, np.newaxis]

            # 1. Coulomb Repulsion (expanded to 800px cutoff so distinct chunks continue repelling)
            rep_mask = (dist_sq < 640000.0)
            np.fill_diagonal(rep_mask, False)
            rep_mag = np.where(rep_mask, effective_rep / dist_sq, 0.0)

            # 2. Hard Collision Prevention (prevents node overlap with generous spacing)
            min_dist_matrix = self.radii[:, np.newaxis] + self.radii[np.newaxis, :] + 22.0
            col_mask = (dist < min_dist_matrix)
            np.fill_diagonal(col_mask, False)
            overlap_mag = np.where(col_mask, (min_dist_matrix - dist) * (12.0 * alpha_scale), 0.0)

            total_pairwise_mag = rep_mag + overlap_mag
            total_forces = np.sum(dir_vec * total_pairwise_mag[:, :, np.newaxis], axis=1)  # (n, 2)

            # 3. Center Gravity
            total_forces -= self.pos * (self.k_gravity * alpha_scale)

            # 4. Attraction along edges (Elastic Springs)
            if len(self.edge_indices) > 0:
                src_idx = self.edge_indices[:, 0]
                tgt_idx = self.edge_indices[:, 1]

                edge_diff = self.pos[tgt_idx] - self.pos[src_idx]  # (E, 2)
                edge_dist = np.linalg.norm(edge_diff, axis=1, keepdims=True) + 0.01  # (E, 1)
                edge_disp = edge_dist - self.spring_len
                edge_force_mag = edge_disp * effective_spring
                edge_forces = (edge_diff / edge_dist) * edge_force_mag  # (E, 2)

                np.add.at(total_forces, src_idx, edge_forces)
                np.add.at(total_forces, tgt_idx, -edge_forces)

            # 5. Integrate velocity and position
            unpinned = ~self.pinned
            self.vel[unpinned] = (self.vel[unpinned] + total_forces[unpinned] * dt) * self.damping
            self.pos[unpinned] += self.vel[unpinned] * dt

        # Synchronize positions to self.nodes dict for full compatibility
        for i, doi in enumerate(self.doi_list):
            self.nodes[doi]["x"] = float(self.pos[i, 0])
            self.nodes[doi]["y"] = float(self.pos[i, 1])
            self.nodes[doi]["vx"] = float(self.vel[i, 0])
            self.nodes[doi]["vy"] = float(self.vel[i, 1])
            self.nodes[doi]["is_pinned"] = bool(self.pinned[i])

    def recompute_layout(self):
        """Unpins nodes, reapplies component layout, and shakes layout to find optimal equilibrium."""
        if self.pinned is not None:
            self.pinned[:] = False
        for n in self.nodes.values():
            n["is_pinned"] = False
        self._apply_component_layout()
        self._simulate_step(dt=0.35, steps=50)
        self.fit_view()
        self.wake_simulation(energy=0.9)

    # ------------------------------------------------------------------
    # Viewport & Coordinate Utilities
    # ------------------------------------------------------------------
    def fit_view(self):
        """Centers and scales the graph to fit comfortably in view."""
        w = max(self.canvas.winfo_width(), 350)
        h = max(self.canvas.winfo_height(), 250)

        if not self.nodes:
            self.zoom = 1.0
            self.offset_x = 0.0
            self.offset_y = 0.0
            self.redraw()
            return

        xs = [n["x"] for n in self.nodes.values()]
        ys = [n["y"] for n in self.nodes.values()]

        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        span_x = max(max_x - min_x + 90.0, 100.0)
        span_y = max(max_y - min_y + 90.0, 100.0)

        zoom_x = (w * 0.82) / span_x
        zoom_y = (h * 0.82) / span_y
        self.zoom = min(max(min(zoom_x, zoom_y), 0.15), 2.0)

        mid_x = (min_x + max_x) / 2.0
        mid_y = (min_y + max_y) / 2.0

        self.offset_x = -mid_x * self.zoom
        self.offset_y = -mid_y * self.zoom

        self.redraw()

    def _world_to_screen(self, wx: float, wy: float) -> tuple[float, float]:
        cx = self.canvas.winfo_width() / 2.0
        cy = self.canvas.winfo_height() / 2.0
        return cx + self.offset_x + (wx * self.zoom), cy + self.offset_y + (wy * self.zoom)

    def _screen_to_world(self, sx: float, sy: float) -> tuple[float, float]:
        cx = self.canvas.winfo_width() / 2.0
        cy = self.canvas.winfo_height() / 2.0
        return (sx - cx - self.offset_x) / self.zoom, (sy - cy - self.offset_y) / self.zoom

    def _zoom_step(self, factor: float, center_x=None, center_y=None):
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        if center_x is None:
            center_x = cw / 2.0
        if center_y is None:
            center_y = ch / 2.0

        old_zoom = self.zoom
        new_zoom = min(max(old_zoom * factor, 0.15), 5.0)
        if new_zoom == old_zoom:
            return

        cx = cw / 2.0
        cy = ch / 2.0
        wx = (center_x - cx - self.offset_x) / old_zoom
        wy = (center_y - cy - self.offset_y) / old_zoom

        self.zoom = new_zoom
        self.offset_x = center_x - cx - (wx * self.zoom)
        self.offset_y = center_y - cy - (wy * self.zoom)

        self.redraw()

    # ------------------------------------------------------------------
    # Rendering (Offscreen Anti-Aliased Vector Rasterization + Canvas Overlays)
    # ------------------------------------------------------------------
    def redraw(self):
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        if cw <= 10 or ch <= 10:
            return

        self._layer_doi = None
        self._focus_links = []
        # Placeholder when no data loaded yet
        if not self.nodes:
            if self._bg_image_id:
                self.canvas.itemconfigure(self._bg_image_id, state="hidden")
            self.canvas.delete("overlay")
            self._draw_empty_placeholder(cw, ch)
            return

        # Active / highlighted set
        movable = self.dragged_doi or self.hovered_doi
        active_node = movable or self.selected_doi
        focus_links = []
        cx, cy = cw / 2 + self.offset_x, ch / 2 + self.offset_y
        screen = {doi: (cx + node["x"] * self.zoom, cy + node["y"] * self.zoom)
                  for doi, node in self.nodes.items()}
        connected_dois = set()
        if active_node and active_node in self.nodes:
            connected_dois.add(active_node)
            connected_dois.update(self.cites.get(active_node, []))
            connected_dois.update(self.cited_by.get(active_node, []))

        scene = {
            "bg_color": GRAPH_THEME["canvas_bg"],
            "edges": [],
            "rings": [],
            "nodes": [],
        }

        # 1. Build Edges in Scene
        for src_doi, tgt_doi in self.edges:
            ns = self.nodes.get(src_doi)
            nt = self.nodes.get(tgt_doi)
            if not ns or not nt:
                continue

            if movable in (src_doi, tgt_doi):
                outgoing = src_doi == movable
                focus_links.append((tgt_doi if outgoing else src_doi, outgoing))
                continue
            sx, sy = screen[src_doi]
            tx, ty = screen[tgt_doi]

            # Cull offscreen edges
            if (sx < -80 and tx < -80) or (sx > cw + 80 and tx > cw + 80) or \
               (sy < -80 and ty < -80) or (sy > ch + 80 and ty > ch + 80):
                continue

            if active_node:
                if src_doi == active_node or tgt_doi == active_node:
                    edge_color = GRAPH_THEME["edge_highlight"]
                    edge_width = 2.0
                else:
                    edge_color = GRAPH_THEME["edge_dimmed"]
                    edge_width = 1.0
            else:
                edge_color = GRAPH_THEME["edge_default"]
                edge_width = 1.3

            # Trim edge to node border
            dx = tx - sx
            dy = ty - sy
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < 0.001:
                continue

            if dist > (ns["radius"] + nt["radius"]) * self.zoom:
                target_r = nt["radius"] * self.zoom + 1.0
                trimmed_tx = tx - (dx / dist) * target_r
                trimmed_ty = ty - (dy / dist) * target_r
                trimmed_sx = sx + (dx / dist) * (ns["radius"] * self.zoom)
                trimmed_sy = sy + (dy / dist) * (ns["radius"] * self.zoom)
            else:
                trimmed_sx, trimmed_sy = sx, sy
                trimmed_tx, trimmed_ty = tx, ty

            # Arrowhead vector triangle
            arrow_points = None
            line_ex, line_ey = trimmed_tx, trimmed_ty
            if dist > 32.0:
                arrow_len = min(8.0 * max(self.zoom, 0.7), 12.0)
                arrow_w = min(4.5 * max(self.zoom, 0.7), 7.0)
                ux = dx / dist
                uy = dy / dist
                px = -uy
                py = ux
                bx = trimmed_tx - ux * arrow_len
                by = trimmed_ty - uy * arrow_len
                w1 = (bx + px * arrow_w, by + py * arrow_w)
                w2 = (bx - px * arrow_w, by - py * arrow_w)
                arrow_points = [(trimmed_tx, trimmed_ty), w1, w2]
                line_ex, line_ey = bx, by

            scene["edges"].append({
                "sx": trimmed_sx,
                "sy": trimmed_sy,
                "ex": line_ex,
                "ey": line_ey,
                "color": edge_color,
                "width": edge_width,
                "arrow_points": arrow_points,
            })

        # 2. Build Focus Ring in Scene
        if not movable and active_node and active_node in self.nodes:
            an = self.nodes[active_node]
            asx, asy = self._world_to_screen(an["x"], an["y"])
            ar = max(an["radius"] * self.zoom, 4.0)
            scene["rings"].append({
                "x": asx,
                "y": asy,
                "radius": ar + 3.5,
                "color": "#C47326",
                "width": 2.0,
            })

        # 3. Build Nodes in Scene
        query = self.search_query.strip().lower()
        labels = []

        for doi, n in self.nodes.items():
            if doi == movable:
                continue
            sx, sy = screen[doi]
            r = max(n["radius"] * self.zoom, 4.0)

            if sx < -50 or sx > cw + 50 or sy < -50 or sy > ch + 50:
                continue

            matches_search = bool(query and (
                query in n["citekey"].lower() or
                query in n["title"].lower() or
                any(query in a.lower() for a in n["authors"])
            ))

            is_focus = (doi == active_node)
            is_connected = (doi in connected_dois)

            if matches_search:
                core_fill = GRAPH_THEME["node_search"]
                border_color = "#C7923E"
                border_w = 2.0
            elif active_node:
                if is_focus:
                    core_fill = GRAPH_THEME["node_highlight"]
                    border_color = GRAPH_THEME["text_primary"]
                    border_w = 2.0
                elif is_connected:
                    core_fill = n["base_color"]
                    border_color = core_fill
                    border_w = 1.4
                else:
                    core_fill = GRAPH_THEME["node_dimmed"]
                    border_color = core_fill
                    border_w = 1.0
            else:
                core_fill = n["base_color"]
                border_color = core_fill
                border_w = 1.2

            if self.zoom >= 0.70 or is_focus or matches_search or is_connected:
                priority = (is_focus, matches_search, is_connected, n["is_hub"], r)
                labels.append((priority, n["citekey"], sx, sy))
            scene["nodes"].append({
                "x": sx,
                "y": sy,
                "radius": r,
                "fill": core_fill,
                "outline": border_color,
                "outline_width": border_w,
            })

        # 4. Offscreen Vector Rasterization (Skia / Pillow Fallback)
        photo = self.renderer.render(cw, ch, scene, is_animating=self.is_animating, existing_photo=self._current_photo)
        self._current_photo = photo

        # 5. Canvas Image Update (Single Image Item Reused via itemconfigure)
        if self._bg_image_id is None:
            self._bg_image_id = self.canvas.create_image(0, 0, anchor="nw", image=photo, tags="graph_bg")
            self.canvas.tag_lower(self._bg_image_id)
        else:
            self.canvas.itemconfigure(self._bg_image_id, image=photo, state="normal")
            self.canvas.tag_lower(self._bg_image_id)

        # 6. Clear Overlays (Labels & Tooltips Only)
        self.canvas.delete("overlay")

        # 7. Draw Citekey Text Labels (Native Subpixel Font Rendering)
        # Index occupied regions in canvas coordinates to avoid an all-pairs scan.
        occupied = {}

        def cells(x1, y1, x2, y2):
            for i in range(int(x1 // 64), int(x2 // 64) + 1):
                for j in range(int(y1 // 32), int(y2 // 32) + 1):
                    yield i, j

        def reserve(rect):
            for cell in cells(*rect):
                occupied.setdefault(cell, []).append(rect)

        def available(x1, y1, x2, y2):
            if x1 < 0 or y1 < 0 or x2 > cw or y2 > ch:
                return False
            for cell in cells(x1, y1, x2, y2):
                for a,b,c,d in occupied.get(cell, ()):
                    if x1 < c and a < x2 and y1 < d and b < y2:
                        return False
            return True

        for node in scene["nodes"]:
            x, y, radius = node["x"], node["y"], node["radius"]
            reserve((x-radius, y-radius, x+radius, y+radius))

        if movable:
            x, y = screen[movable]
            r = max(4, self.nodes[movable]["radius"] * self.zoom) + 5
            reserve((x-r, y-r, x+r, y+r))
            self._create_focus_layer(movable, focus_links)
            if not self.dragged_doi:
                self._draw_tooltip(movable, cw, ch)
                box = self.canvas.bbox("tooltip")
                if box:
                    reserve(box)

        font_sz = max(int(9 * min(self.zoom, 1.2)), 8)
        for priority, text, sx, sy in sorted(labels, key=lambda row: row[0], reverse=True):
            focus, match, connected, _, radius = priority
            fill = "text_primary" if focus or match or connected or not active_node else "text_muted"
            item = self.canvas.create_text(
                sx, sy, text=text, font=("Segoe UI", font_sz, "bold" if focus or match else "normal"),
                fill=GRAPH_THEME[fill], tags=("overlay", "citekey"))
            x1, y1, x2, y2 = self.canvas.bbox(item)
            dx, dy = (x2 - x1) / 2 + 2, (y2 - y1) / 2 + 1
            gap = radius + (5 if focus else 2)
            for x,y in ((sx, sy+gap+dy), (sx, sy-gap-dy), (sx+gap+dx, sy), (sx-gap-dx, sy)):
                rect = (x-dx, y-dy, x+dx, y+dy)
                if available(*rect):
                    self.canvas.coords(item, x, y)
                    reserve(rect)
                    break
            else:
                self.canvas.delete(item)

        # 8. Draw Hover Tooltip on Top
        if movable:
            self.canvas.tag_raise("focus_layer")
            self.canvas.tag_raise("tooltip")

    def _draw_empty_placeholder(self, cw: float, ch: float):
        x, y = cw / 2, ch / 2 - 34
        dots = [(-43, -6), (-18, -21), (-8, 11), (18, -8), (44, -22), (37, 16)]
        for a,b in ((0,1),(0,2),(1,2),(1,3),(2,3),(3,4),(3,5)):
            ax,ay = dots[a]
            bx,by = dots[b]
            self.canvas.create_line(x+ax,y+ay,x+bx,y+by, fill="#A3BAB6", width=1.5, tags="overlay")
        for i,(dx,dy) in enumerate(dots):
            r = 7 if i==3 else 4
            color = GRAPH_THEME["node_hub"] if i in (1,3) else "#8DA3A4"
            self.canvas.create_oval(x+dx-r,y+dy-r,x+dx+r,y+dy+r,fill=color,outline="",tags="overlay")
        self.canvas.create_text(x, y+51, text="Citation graph", font=("Segoe UI", 13, "bold"),
                                fill=GRAPH_THEME["text_primary"], tags="overlay")
        self.canvas.create_text(x, y+81, text="Select a collection, then choose Build network.",
                                font=("Segoe UI", 10), width=max(140,cw-30),
                                fill=GRAPH_THEME["text_muted"], justify="center", tags="overlay")

    def _draw_tooltip(self, doi: str, cw: float, ch: float):
        """Size each block using Tk's actual wrapped text, including font fallback."""
        c = self.canvas
        c.delete("tooltip")
        n = self.nodes[doi]
        sx, sy = self._world_to_screen(n["x"], n["y"])
        margin, pad, gap = 6, 12, 5
        width = min(400, int(cw) - 2 * margin)
        inner = width - 2 * pad
        room = int(ch) - 2 * (margin + pad)
        if inner < 40 or room < 16:
            return

        authors = n["authors"] or []
        author = str(authors[0]) if authors else "Unknown"
        if len(authors) > 1:
            author += " et al."
        year = f" ({n['year']})" if n["year"] else ""
        blocks = (
            (n["title"] or "Untitled", ("Segoe UI", 10, "bold"), "#FFFFFF", 3),
            (f"[{n['citekey']}]{year}  •  {author}", ("Segoe UI", 9), "#D1D5E2", 2),
            (f"In-Folder Cites: {n['out_deg']}  |  Cited By: {n['in_deg']}  |  Total Cites: {n['citation_count']}",
             ("Segoe UI", 9), "#F2C483", 3),
        )
        tags = ("overlay", "tooltip")
        card = c.create_rectangle(0, 0, 0, 0, fill=GRAPH_THEME["tooltip_bg"],
                                  outline=GRAPH_THEME["tooltip_border"], tags=tags)
        top = pad
        for text, font, color, lines in blocks:
            # Measure on the same canvas used for drawing. Character counts and
            # fixed line heights fail for Korean, mixed scripts and high DPI.
            text = " ".join(str(text).split()) or "—"
            item = c.create_text(pad + 1, top, anchor="nw", text="Ag한", width=inner-4,
                                 font=font, fill=color, tags=tags)
            _, y1, _, y2 = c.bbox(item)
            limit = min(room, (y2 - y1) * lines)
            if limit < y2 - y1:
                c.delete(item)
                break

            def fits(value):
                c.itemconfigure(item, text=value)
                x1, y1, x2, y2 = c.bbox(item)
                return y2 - y1 <= limit and x2 - x1 <= inner

            if not fits(text):
                lo, hi = 0, len(text)
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    if fits(text[:mid].rstrip() + "…"):
                        lo = mid
                    else:
                        hi = mid - 1
                fits(text[:lo].rstrip() + "…")
            bottom = c.bbox(item)[3]
            room -= bottom - top + gap
            top = bottom + gap

        if top == pad:
            c.delete("tooltip")
            return
        height = top - gap + pad
        offset = max(n["radius"] * self.zoom, 4) + 12
        x, y = sx + offset, sy - 30
        if x + width > cw - margin:
            x = sx - offset - width
        if x < margin:
            x = sx - width / 2
            y = sy + offset if sy + offset + height <= ch - margin else sy - offset - height
        x = min(max(margin, x), cw - margin - width)
        y = min(max(margin, y), ch - margin - height)
        c.coords(card, 0, 0, width, height)
        c.move("tooltip", round(x), round(y))

    def _simplify_hub_links(self):
        # Retain every connection. Wide strokes and arrowheads are costly on
        # Windows for very high-degree nodes. Restore them on the drop redraw.
        if self.dragged_doi and len(self._focus_links) > 64:
            self.canvas.itemconfigure("focus_link", width=1, arrow="none")

    def _create_focus_layer(self, doi, links):
        """Keep movable geometry separate from the expensive static raster."""
        self._layer_doi = doi
        self._focus_links = []
        c = self.canvas
        tags = ("overlay", "focus_layer")
        for other, outgoing in links:
            node = self.nodes[other]
            end = self._world_to_screen(node["x"], node["y"])
            line = c.create_line(0, 0, 0, 0, width=2, fill=GRAPH_THEME["edge_highlight"],
                                 arrow="last" if outgoing else "first", tags=(*tags, "focus_link"))
            self._focus_links.append((line, *end, max(4, node["radius"] * self.zoom)))
        self._simplify_hub_links()
        self._halo = c.create_oval(0, 0, 0, 0, outline=GRAPH_THEME["node_highlight"], width=2, tags=tags)
        self._dot = c.create_oval(0, 0, 0, 0, fill=GRAPH_THEME["node_highlight"],
                                  outline=GRAPH_THEME["text_primary"], width=2, tags=tags)
        self._move_focus_layer()

    def _move_focus_layer(self):
        node = self.nodes[self._layer_doi]
        x, y = self._world_to_screen(node["x"], node["y"])
        r = max(4, node["radius"] * self.zoom)
        coords = self.canvas.coords
        for line, tx, ty, radius in self._focus_links:
            dx, dy = tx - x, ty - y
            length = math.hypot(dx, dy)
            if length <= radius + r + 2:
                coords(line, -50, -50, -50, -50)
                continue
            ux, uy = dx / length, dy / length
            coords(line, x + r*ux, y + r*uy, tx - radius*ux, ty - radius*uy)
        coords(self._halo, x-r-4, y-r-4, x+r+4, y+r+4)
        coords(self._dot, x-r, y-r, x+r, y+r)

    # ------------------------------------------------------------------
    # Mouse & Event Handlers
    # ------------------------------------------------------------------
    def _find_node_at(self, sx: float, sy: float) -> str | None:
        if not self.doi_list or self.pos is None:
            return None
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        cx = cw / 2.0
        cy = ch / 2.0
        screen_pos = np.array([cx + self.offset_x, cy + self.offset_y], dtype=np.float32) + (self.pos * self.zoom)
        diff = screen_pos - np.array([sx, sy], dtype=np.float32)
        dist_sq = np.sum(diff ** 2, axis=1)

        r = np.maximum(self.radii * self.zoom, 8.0)
        hits = np.where(dist_sq <= (r ** 2))[0]
        if len(hits) > 0:
            return self.doi_list[hits[-1]]
        return None

    def _on_mouse_down(self, event):
        hit_doi = self._find_node_at(event.x, event.y)
        self.drag_start_x, self.drag_start_y = event.x, event.y
        self.hovered_doi = None
        self.selected_doi = hit_doi
        if hit_doi:
            self._pause_layout()
            self.dragged_doi = hit_doi
            node = self.nodes[hit_doi]
            x, y = self._world_to_screen(node["x"], node["y"])
            self._grab_offset = (x - event.x, y - event.y)
            self.pinned[self.doi_to_idx[hit_doi]] = True
            node["is_pinned"] = True
            self.canvas.delete("tooltip")
            if self._layer_doi != hit_doi:
                self.redraw()
            else:
                self._simplify_hub_links()
        else:
            self.is_panning = True
            if callable(self.on_node_selected):
                self.on_node_selected(None)
            self.redraw()

    def select_and_focus_node(self, doi: str):
        """Focuses and highlights a specific node programmatically, centering viewport."""
        if doi not in self.nodes:
            return
        self.selected_doi = doi
        n = self.nodes[doi]
        self.offset_x = -n["x"] * self.zoom
        self.offset_y = -n["y"] * self.zoom
        self.wake_simulation(energy=0.35)
        if not self.is_animating:
            self.redraw()

    def _on_mouse_drag(self, event):
        dx = event.x - self.drag_start_x
        dy = event.y - self.drag_start_y

        if self.dragged_doi and self.dragged_doi in self.nodes:
            # Set pinned position directly to mouse world coordinates
            ox, oy = self._grab_offset
            wx, wy = self._screen_to_world(event.x + ox, event.y + oy)
            idx = self.doi_to_idx.get(self.dragged_doi)
            if idx is not None and self.pos is not None:
                self.pos[idx, 0] = wx
                self.pos[idx, 1] = wy
                self.vel[idx, 0] = 0.0
                self.vel[idx, 1] = 0.0
            n = self.nodes[self.dragged_doi]
            n["x"] = wx
            n["y"] = wy
            n["vx"] = 0.0
            n["vy"] = 0.0

            # Move existing items immediately, without rebuilding the raster or all-pairs forces.
            if self._layer_doi == self.dragged_doi:
                self._move_focus_layer()
            self.drag_start_x = event.x
            self.drag_start_y = event.y
        elif self.is_panning:
            self.offset_x += dx
            self.offset_y += dy
            self.drag_start_x = event.x
            self.drag_start_y = event.y
            self.redraw()

    def _on_mouse_up(self, event):
        doi = self.dragged_doi
        self.is_panning = False
        if not doi or doi not in self.nodes:
            return
        # A release can arrive before the last coalesced motion event.
        self._on_mouse_drag(event)
        self.pinned[self.doi_to_idx[doi]] = False
        self.nodes[doi]["is_pinned"] = False
        self.dragged_doi = None
        self.canvas.configure(cursor="")
        # Defer potentially expensive detail-panel population until the drop.
        if callable(self.on_node_selected):
            self.on_node_selected(doi)
        # Allow gentle spring wobble to settle naturally on small graphs.
        # Preserve the exact drop point on dense graphs until Layout is requested.
        if len(self.nodes) <= 100 and len(self.edges) <= 300:
            self.wake_simulation(energy=0.18)
        else:
            self.redraw()

    def _on_mouse_leave(self, event):
        if self.hovered_doi and not self.dragged_doi:
            self.hovered_doi = None
            self.canvas.configure(cursor="")
            self.redraw()

    def _on_right_mouse_down(self, event):
        if self.dragged_doi:
            return
        self._on_mouse_leave(event)
        self.is_panning = True
        self.drag_start_x = event.x
        self.drag_start_y = event.y

    def _on_right_mouse_drag(self, event):
        if self.is_panning:
            self.offset_x += (event.x - self.drag_start_x)
            self.offset_y += (event.y - self.drag_start_y)
            self.drag_start_x = event.x
            self.drag_start_y = event.y
            self.redraw()

    def _on_right_mouse_up(self, event):
        self.is_panning = False

    def _on_mouse_move(self, event):
        if self.is_panning or self.dragged_doi:
            return

        hit_doi = self._find_node_at(event.x, event.y)
        if hit_doi != self.hovered_doi:
            self.hovered_doi = hit_doi
            self.canvas.configure(cursor="hand2" if hit_doi else "")
            self.redraw()

    def _on_mouse_wheel(self, event):
        if self.dragged_doi:
            return
        factor = 1.15 if event.delta > 0 else 0.87
        self._zoom_step(factor, event.x, event.y)

    def _on_search_changed(self):
        self.search_query = self.search_var.get()
        self.redraw()

    def _on_canvas_configure(self, event):
        w = event.width
        h = event.height
        if abs(w - self._last_canvas_w) < 2 and abs(h - self._last_canvas_h) < 2:
            return
        self._last_canvas_w = w
        self._last_canvas_h = h
        if self._resize_redraw_id is not None:
            self.after_cancel(self._resize_redraw_id)
        # Throttled at 16ms for buttery 60fps divider resizing
        self._resize_redraw_id = self.after(16, self._do_resize_redraw)

    def _do_resize_redraw(self):
        self._resize_redraw_id = None
        self.redraw()
