from anvil import *
import anvil.js

from ._anvil_designer import TableTermTemplate


class TableTerm(TableTermTemplate):
    """One term of a package with a step towards them (left) and towards you (right). Raises x-step(i, option) on its panel.
    item = {i, name, options, at, value (text), hint, hot (they just moved it), locked}"""

    def __init__(self, **properties):
        super().__init__(**properties)
        t, n = self.item, self.dom_nodes
        n["name"].textContent = t["name"]
        n["hint"].textContent = t.get("hint") or ""
        n["option"].textContent = t["options"][t["at"]]
        n["value"].textContent = t["value"]
        n["row"].classList.toggle("hot", bool(t.get("hot")))
        for key, node, step, words in (("l", n["less"], -1, "one step towards them"), ("m", n["more"], 1, "one step towards you")):
            node.setAttribute("data-key", "%s%d" % (key, t["i"]))
            node.setAttribute("aria-label", "%s: %s" % (t["name"], words))
            node.disabled = bool(t.get("locked")) or not 0 <= t["at"] + step < len(t["options"])
            node.addEventListener("click", anvil.js.report_exceptions(lambda e, s=step: self._step(s)))

    def _step(self, step):
        self.parent.raise_event("x-step", i=self.item["i"], option=self.item["at"] + step)
