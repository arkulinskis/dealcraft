from anvil import *

from ._anvil_designer import HourRowTemplate
from ... import router


class HourRow(HourRowTemplate):
    """One line of the weekly selling hour. item = {k, kind, text, deal, tab, done}. Raises x-tick(k, done) on the panel."""

    def __init__(self, **properties):
        super().__init__(**properties)
        t, n = self.item, self.dom_nodes
        self.tick_box.text = t["text"]
        self.tick_box.checked = t["done"]
        n["row"].setAttribute("data-key", t["k"])
        n["row"].classList.toggle("done", t["done"])
        n["a"].hidden = not t["deal"]
        if t["deal"]:
            n["a"].setAttribute("href", router.href("deal", t["deal"], t["tab"]))
            n["a"].setAttribute("aria-label", "Open the deal: " + t["text"])

    @handle("tick_box", "change")
    def tick_box_change(self, **event_args):
        self.parent.raise_event("x-tick", k=self.item["k"], done=bool(self.tick_box.checked))
