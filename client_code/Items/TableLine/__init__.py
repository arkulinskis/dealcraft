from anvil import *

from ._anvil_designer import TableLineTemplate


class TableLine(TableLineTemplate):
    """A line of text with a short mark in front and a figure behind it: offers, cards, tactics, habits, sources, closed deals.
    item = {who, head, text, value, tone ("you" | "them" | "t-good" | "t-bad" | ""), url, source (the words of the link)}"""

    def __init__(self, **properties):
        super().__init__(**properties)
        t, n = self.item, self.dom_nodes
        for key in ("who", "head", "text", "value"):
            n[key].textContent = t.get(key) or ""
            n[key].hidden = not t.get(key)
        if t.get("tone"):
            n["row"].classList.add(t["tone"])
        a, url = n["link"], t.get("url")
        a.hidden = not url
        if url:
            a.textContent = t.get("source") or url
            a.setAttribute("href", url)
            if not url.startswith("#"):
                a.setAttribute("target", "_blank")
                a.setAttribute("rel", "noopener")
