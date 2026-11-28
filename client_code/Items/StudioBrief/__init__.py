from anvil import *

from ._anvil_designer import StudioBriefTemplate


class StudioBrief(StudioBriefTemplate):
    """A Pitch Clinic practice brief on #studio. item = a brief from get_studio_briefs {id, kind, title, situation}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        b = self.item
        n = self.dom_nodes
        n["a"].setAttribute("href", "#studio/practice/" + b["id"])
        n["kind"].textContent = "Cold email" if b["kind"] == "email" else "Mutual action plan"
        n["from"].textContent = b.get("module_title") or ""
        n["title"].textContent = b["title"]
        sit = b.get("situation") or ""
        n["sit"].textContent = sit if len(sit) <= 190 else sit[:187].rsplit(" ", 1)[0] + "..."
