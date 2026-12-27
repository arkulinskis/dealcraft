from anvil import *

from ._anvil_designer import DraftPickTemplate


class DraftPick(DraftPickTemplate):
    """One of the five follow-up drafts to choose. item = {i, name, when, on}. Raises x-pick(i) on the panel."""

    def __init__(self, **properties):
        super().__init__(**properties)
        t, n = self.item, self.dom_nodes
        n["name"].textContent, n["when"].textContent = t["name"], t["when"]
        n["b"].setAttribute("aria-pressed", "true" if t["on"] else "false")
        n["b"].setAttribute("data-key", "d%d" % t["i"])

    def pick(self, event):
        self.parent.raise_event("x-pick", i=self.item["i"])
