from anvil import *
import anvil.js

from ._anvil_designer import TableAskTemplate


class TableAsk(TableAskTemplate):
    """A question you can put to the other side. Raises x-ask(id) on its panel. item = {id, q, asked, answer, about, locked}"""

    def __init__(self, **properties):
        super().__init__(**properties)
        t, n = self.item, self.dom_nodes
        n["q"].textContent = t["q"]
        n["a"].textContent = t["answer"]
        n["n"].textContent = t["about"]
        n["a"].hidden = n["n"].hidden = not t["asked"]
        n["row"].classList.toggle("on", bool(t["asked"]))
        n["ask"].disabled = bool(t["asked"] or t["locked"])
        n["ask"].setAttribute("data-key", t["id"])
        n["ask"].addEventListener("click", anvil.js.report_exceptions(lambda e: self.parent.raise_event("x-ask", id=t["id"])))
