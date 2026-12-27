from anvil import *

from ._anvil_designer import ReviewTemplate
from ... import deskbox, deskmath as D, state, px


class Review(ReviewTemplate):
    """Three questions after a deal is won or lost. The pattern after ten of them is on #desk (deskmath.pattern)."""

    def __init__(self, box, page, **properties):
        super().__init__(**properties)
        self.box, self.page = box, page
        self.why_box.items = [("Choose the main reason", "")] + [(n, k) for k, n in D.WHY]
        self.source_box.items = [("Choose one", "")] + [(n, k) for k, n in D.SOURCE]
        for k in ("why_text", "again"):
            deskbox.limit(getattr(self, k + "_box"), D.FIELDS[k])
            deskbox.bind(getattr(self, k + "_box"), self._get(k), self._put(k))
        self._draw()

    def _get(self, k):
        return lambda: self.box.get(k)

    def _put(self, k):
        return lambda v: self.box.put({k: v})

    def _draw(self):
        b, closed = self.box, not D.is_open(self.box.deal)
        self.open_box.visible, self.ask_box.visible = not closed, closed
        self.why_box.selected_value, self.source_box.selected_value = b.get("why"), b.get("source")
        px.set_text(self.dom_nodes["head"], "You won it. Why?" if b.get("stage") == "won" else "You lost it. Why?")

    def _stage(self, s):
        if self.box.put({"stage": s}):
            self.page.refresh()
            self._draw()

    @handle("won_button", "click")
    def won_button_click(self, **event_args):
        self._stage("won")

    @handle("lost_button", "click")
    def lost_button_click(self, **event_args):
        self._stage("lost")

    @handle("reopen_button", "click")
    def reopen_button_click(self, **event_args):
        self._stage("talk")

    @handle("why_box", "change")
    def why_box_change(self, **event_args):
        self.box.put({"why": self.why_box.selected_value or ""})

    @handle("source_box", "change")
    def source_box_change(self, **event_args):
        self.box.put({"source": self.source_box.selected_value or ""})
