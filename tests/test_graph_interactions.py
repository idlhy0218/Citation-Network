"""Exercise real Tk wrapping, pointer events and drag scheduling without network access."""
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

import customtkinter as ctk
from src.gui.graph_view import GraphView


class GraphInteractionTest(unittest.TestCase):
    @staticmethod
    def cancel_timers(root):
        for timer in root.tk.call("after", "info"):
            root.tk.call("after", "cancel", timer)

    def setUp(self):
        try:
            self.root = ctk.CTk()
        except tk.TclError as exc:
            if "display" not in str(exc):
                raise
            self.skipTest("No display")
        # CTk also schedules global DPI/font checks against this temporary Tcl root.
        self.addCleanup(self.root.destroy)
        self.addCleanup(self.cancel_timers, self.root)
        self.root.geometry("860x540")
        self.root.attributes("-alpha", 0)
        self.errors = []
        self.root.report_callback_exception = lambda cls, error, tb: self.errors.append(str(error))
        self.g = g = GraphView(self.root)
        g.pack(fill="both", expand=True)
        self.root.update()
        self.c = g.canvas
        papers = {str(i): dict(title="A long title " * 60, authors=["Long Name " * 20, "B"],
                               citekey=f"Paper{i}", year=2026, citation_count=123456)
                  for i in range(105)}
        cites = {"0": [str(i) for i in range(1, 100)], "100": ["0"]}
        incoming = {str(i): ["0"] for i in range(1, 100)}
        incoming["0"] = ["100"]
        with patch.object(g, "wake_simulation"), patch.object(g, "_simulate_step"):
            g.load_graph_data(cites, incoming, papers)
        g.zoom = 1.0
        g.offset_x = g.offset_y = 0
        for i, (key, node) in enumerate(g.nodes.items()):
            x, y = (0, 0) if not i else ((i % 2 * 2 - 1) * (95 + i), (i % 9 - 4) * 50)
            g.pos[i] = (x, y)
            node.update(x=x, y=y)
        g.redraw()
        self.x, self.y = map(round, g._world_to_screen(0, 0))

    def test_card_fits_and_rows_never_overlap(self):
        c, g = self.c, self.g
        original = self.root.tk.call("tk", "scaling")
        self.addCleanup(self.root.tk.call, "tk", "scaling", original)
        for scale in (1.33, 2.0, 2.66):
            self.root.tk.call("tk", "scaling", scale)
            for w, h in ((230, 205), (300, 350), (810, 500)):
                for title in ("한글 제목과 English 제목 " * 20, "W" * 240, "Short"):
                    g.nodes["0"]["title"] = title
                    for x, y in ((4, 4), (w-4, h-4), (w//2, h//2)):
                        g.nodes["0"].update(zip(("x", "y"), g._screen_to_world(x, y)))
                        g._draw_tooltip("0", w, h)
                        card, *rows = c.find_withtag("tooltip")
                        left, top, right, bottom = c.bbox(card)
                        self.assertTrue(0 <= left < right <= w and 0 <= top < bottom <= h)
                        self.assertGreaterEqual(len(rows), 1)
                        if h >= 350:
                            self.assertEqual(len(rows), 3)
                        for item in rows:
                            a, b, d, e = c.bbox(item)
                            self.assertTrue(left < a < d < right and top < b < e < bottom)
                            top = e

    def test_drag_reuses_hover_geometry_and_tracks_release(self):
        c, g = self.c, self.g
        x, y = self.x + 4, self.y + 2
        g.on_node_selected = Mock()
        g.wake_simulation(energy=0.25)
        x0, y0 = g.pos[0].copy()
        sx, sy = g._world_to_screen(x0, y0)
        c.event_generate("<Motion>", x=x, y=y)
        self.assertTrue(c.find_withtag("tooltip"))
        layer = c.find_withtag("focus_layer")
        self.assertEqual(len(layer), 102)
        with patch.object(g.renderer, "render") as raster, patch.object(g, "_simulate_step") as physics:
            c.event_generate("<ButtonPress-1>", x=x, y=y)
            self.assertIsNone(g._anim_timer_id)
            self.assertEqual(c.itemcget("focus_link", "arrow"), "none")
            self.assertFalse(c.find_withtag("tooltip"))
            for i in range(1, 65):
                c.event_generate("<B1-Motion>", x=x+i, y=y-i)
                cx, cy = g._world_to_screen(*g.pos[0])
                self.assertAlmostEqual(cx, sx+i, delta=0.001)
                self.assertAlmostEqual(cy, sy-i, delta=0.001)
            self.assertEqual(c.find_withtag("focus_layer"), layer)
            raster.assert_not_called()
            physics.assert_not_called()
            g.on_node_selected.assert_not_called()
        c.event_generate("<ButtonRelease-1>", x=x+70, y=y-65)
        self.assertAlmostEqual(g.pos[0, 0], x0+70, delta=0.001)
        self.assertAlmostEqual(g.pos[0, 1], y0-65, delta=0.001)
        self.assertFalse(g.pinned.any())
        self.assertIsNone(g.dragged_doi)
        self.assertFalse(c.find_withtag("focus_layer"))
        g.on_node_selected.assert_called_once_with("0")
        c.event_generate("<Motion>", x=x+70, y=y-65)
        c.event_generate("<Leave>")
        self.assertFalse(c.find_withtag("tooltip"))
        g.load_graph_data({}, {}, {})
        self.assertFalse(c.find_withtag("focus_layer"))
        self.assertFalse(self.errors, self.errors)
