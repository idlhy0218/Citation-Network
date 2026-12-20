"""Exercise the real desktop widgets without network requests or saved credentials."""
import os
import tkinter as tk
import unittest
from unittest.mock import patch

from src.gui import app


class DesktopTest(unittest.TestCase):
    @staticmethod
    def cancel_timers(root):
        for timer in root.tk.call("after", "info"):
            root.tk.call("after", "cancel", timer)

    def setUp(self):
        self.enter = self.enterContext if hasattr(self, "enterContext") else self._patch
        self.enter(patch.object(app, "load_dotenv"))
        self.enter(patch.dict(os.environ, {"ZOTERO_USER_ID": "10", "ZOTERO_API_KEY": "sample"}))
        self.enter(patch.object(app.CitationNetworkGUI, "_auto_load_tree"))
        self.dialog = self.enter(patch.object(app, "messagebox"))
        try:
            self.window = w = app.CitationNetworkGUI()
        except tk.TclError as exc:
            if "display" not in str(exc):
                raise
            self.skipTest("No display")
        # CTk also schedules global DPI/font checks against this temporary Tcl root.
        self.addCleanup(w.destroy)
        self.addCleanup(self.cancel_timers, w)
        w.attributes("-alpha", 0)
        self.errors = []
        w.report_callback_exception = lambda cls, err, tb: self.errors.append(str(err))
        w.geometry("970x605")
        w.tree_data = {
            "a": {"name": "History", "children": ["b"], "parent_key": None},
            "b": {"name": "Migration", "children": [], "parent_key": "a"},
            "c": {"name": "Education", "children": [], "parent_key": None},
        }
        w.roots_data = ["a", "c"]
        w.selected_collection_key.set("b")
        w._render_tree()
        w.update()

    def _patch(self, patcher):
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_panels_and_build(self):
        w = self.window
        w.collection_search_var.set("education")
        w.update()
        self.assertEqual(w.selected_collection_key.get(), "b")
        self.assertFalse(w.process_all_var.get())
        w.collection_search_var.set("")
        w.update()
        self.assertEqual(w.collection_tree.selection(), ("b",))
        for toggle in [w.btn_toggle_mid, w.btn_toggle_left, w.btn_toggle_detail, w.btn_toggle_right]:
            toggle.invoke()
            w.update()
            self.assertTrue(w.btn_start.winfo_ismapped())
            toggle.invoke()
            w.update()
        self.assertEqual(len(w.paned.panes()), 2)
        w.toggle_detail_panel()
        self.assertEqual(len(w.paned.panes()), 3)
        w.update()
        self.assertTrue(w.meta_empty_box.winfo_ismapped())
        w.generate_obsidian_notes.set(False)
        papers = {k: {"title": name, "citekey": k, "doi": k} for k, name in
                  [("one", "Social networks"), ("two", "Urban change"), ("three", "Employment")]}
        cites = {"one": ["two", "three"], "two": ["three"]}
        incoming = {"two": ["one"], "three": ["one", "two"]}
        with patch.object(app, "ZoteroClient") as zotero, patch.object(app, "OpenAlexClient") as api:
            fetch = zotero.return_value.get_papers_in_subtree
            fetch.return_value = {"b": {"papers": list(papers.values())}}
            api.return_value.build_citation_network.return_value = cites, incoming, papers

            def poll():
                if not w.is_running and w.btn_start.cget("state") == "normal":
                    w.quit()
                else:
                    w.after(30, poll)
            w.btn_start.invoke()
            w.after(30, poll)
            w.after(5000, w.quit)
            w.mainloop()
            w.update()
            self.assertFalse(w.is_running)
            self.dialog.showerror.assert_not_called()
            self.assertEqual(fetch.call_args.args[0], "b")
            zotero.return_value.get_all_collections_with_papers.assert_not_called()

        graph = w.graph_view
        self.assertEqual(len(graph.nodes), 3)
        self.assertEqual(len(graph.edges), 3)
        self.assertEqual((w._m_papers, w._m_doi, w._m_edges), ("3", "3", "3"))
        graph.search_var.set("Urban")
        graph.fit_view()
        graph.redraw()
        w._on_graph_node_selected("one")
        w.update()
        self.assertEqual(w.lbl_meta_title.cget("text"), "Social networks")
        self.assertEqual(w.lbl_cites_cnt.cget("text"), "2")
        graph.toggle_settings_panel()
        w.update()
        self.assertTrue(graph.btn_reset_palette.winfo_ismapped())
        self.assertFalse(self.errors, self.errors)
