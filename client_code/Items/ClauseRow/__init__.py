from anvil import *

from ._anvil_designer import ClauseRowTemplate


class ClauseRow(ClauseRowTemplate):
    """One contract clause in plain words. item = a clause of clauses.CLAUSES + found, ok. Raises x-ok(id, on) on the panel."""

    def __init__(self, **properties):
        super().__init__(**properties)
        t, n = self.item, self.dom_nodes
        for k in ("name", "plain", "risk", "ask"):
            n[k].textContent = t[k]
        n["found"].hidden, n["lawyer"].hidden = not t["found"], not t["lawyer"]
        n["d"].classList.toggle("found", t["found"])
        self.ok_box.checked = t["ok"]

    @handle("ok_box", "change")
    def ok_box_change(self, **event_args):
        self.parent.raise_event("x-ok", id=self.item["id"], on=bool(self.ok_box.checked))
