from anvil import *

from ._anvil_designer import WalkRowTemplate
from ... import px, state


class WalkRow(WalkRowTemplate):
    """One day of the walk-in log. item = {id, day, places, owners, trials, sold, learned, tomorrow}. Raises x-edit(day), x-delete(id, day)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        t, n = self.item, self.dom_nodes
        px.set_text(n["day"], px.date(t["day"], "long"))
        px.set_text(n["nums"], ", ".join(["%s walked into" % state.plural(int(t.get("places") or 0), "place"), "%s spoken to" % state.plural(int(t.get("owners") or 0), "owner"),
                                          "%d will try it" % int(t.get("trials") or 0), "%d paid" % int(t.get("sold") or 0)]))
        px.set_text(n["learned"], t.get("learned") or "")
        px.set_text(n["tomorrow"], "Next time: " + t["tomorrow"] if t.get("tomorrow") else "")
        state.set_control_attr(self.edit_button, "aria-label", "Change " + state.short_date(t["day"]))
        state.set_control_attr(self.delete_button, "aria-label", "Delete " + state.short_date(t["day"]))

    @handle("edit_button", "click")
    def edit_button_click(self, **event_args):
        self.parent.raise_event("x-edit", day=self.item["day"])

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        self.parent.raise_event("x-delete", id=self.item["id"], day=self.item["day"])
