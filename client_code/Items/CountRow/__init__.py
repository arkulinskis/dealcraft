from anvil import *
from anvil.js import window

from ._anvil_designer import CountRowTemplate


class CountRow(CountRowTemplate):
    """One counted answer, with a square for every deal (filled = won). item = {name, n, won, text}"""

    def __init__(self, **properties):
        super().__init__(**properties)
        t, n = self.item, self.dom_nodes
        n["name"].textContent, n["n"].textContent = t["name"], t["text"]
        for i in range(min(t["n"], 40)):
            x = window.document.createElement("i")
            if i < t["won"]:
                x.className = "w"
            n["pips"].appendChild(x)
