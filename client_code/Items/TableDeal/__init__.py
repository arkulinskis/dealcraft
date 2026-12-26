from anvil import *

from ._anvil_designer import TableDealTemplate
from ... import lifetime


def _hand(label, d):
    if not d:
        return label + ": not played"
    if d["outcome"] != "deal":
        return label + ": walked away"
    return "%s: %s$%s%s" % (label, "-" if d["gain"] < 0 else "+", "{:,}".format(abs(d["gain"])),
                            ", nothing left behind" if not d["left"] else ", ${:,} left behind".format(d["left"]))


class TableDeal(TableDealTemplate):
    """A deal in the list on #table. item = a deal from get_tables plus signed_in."""

    def __init__(self, **properties):
        super().__init__(**properties)
        t, n = self.item, self.dom_nodes
        n["a"].setAttribute("href", "#table/" + t["id"])
        n["title"].textContent = t["title"]
        n["who"].textContent = "%s, %s" % (t["who"], t["role"])
        n["setup"].textContent = t["you"] + " " + t["setup"]
        done = t["done"]
        n["one"].textContent = _hand("First hand", done.get("a")) if done else "%d terms, about %d minutes" % (t["terms"], t["minutes"])
        n["two"].textContent = _hand("Second hand", done.get("b")) if done else ""
        n["go"].textContent = "Go on" if t["open_run"] else "Lifetime access" if t["locked"] and lifetime.gate_on() else \
            "Play again" if done.get("b") else "Second hand" if done else "Play" if t["signed_in"] or t["guest"] else "Free account"
