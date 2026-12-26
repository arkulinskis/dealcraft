from anvil import *
import anvil.js

from ._anvil_designer import PrepTermTemplate
from ... import state


class PrepTerm(PrepTermTemplate):
    """One term of "Your own deal". item = {i, name, low, high, you, them, same}. Raises x-term(i, values) and x-remove(i) on its panel."""

    def __init__(self, **properties):
        super().__init__(**properties)
        t = self.item
        for key in ("name", "low", "high", "you", "them"):
            box = getattr(self, key + "_box")
            box.text = str(t.get(key) or "")
            state.set_control_attr(box, "maxlength", "60")
            box.add_event_handler("lost_focus", self._changed)
            box.add_event_handler("pressed_enter", self._changed)
        for box in (self.you_box, self.them_box):
            state.set_control_attr(box, "inputmode", "numeric")
        self.same_box.checked = bool(t.get("same"))
        self.same_box.add_event_handler("change", self._changed)
        n = self.dom_nodes
        n["row"].setAttribute("aria-label", "Term %d" % (t["i"] + 1))
        n["remove"].setAttribute("aria-label", "Remove term %d" % (t["i"] + 1))
        n["remove"].addEventListener("click", anvil.js.report_exceptions(lambda e: self.parent.raise_event("x-remove", i=t["i"])))

    def _changed(self, **event_args):
        values = {k: (getattr(self, k + "_box").text or "").strip() for k in ("name", "low", "high", "you", "them")}
        values["same"] = bool(self.same_box.checked)
        self.parent.raise_event("x-term", i=self.item["i"], values=values)
