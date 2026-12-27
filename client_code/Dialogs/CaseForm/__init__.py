from anvil import *

from ._anvil_designer import CaseFormTemplate
from ... import state

LIMITS = {"title": 120, "setup": 2000, "days": 12000, "result": 2000, "lesson": 2000}


class CaseForm(CaseFormTemplate):
    """Admins: the owner's own walk-in case for #walkin. Invisible to everybody until it is written and switched on.
    Server: get_walkin_draft, save_walkin_case."""

    def __init__(self, **properties):
        super().__init__(**properties)
        for k, n in LIMITS.items():
            state.set_control_attr(getattr(self, k + "_box"), "maxlength", str(n))
        r = state.call("get_walkin_draft")
        self.save_button.enabled = bool(r)
        if r:
            for k in LIMITS:
                getattr(self, k + "_box").text = r["case"][k]
            self.shown_box.checked = r["shown"]

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = state.call("save_walkin_case", {k: getattr(self, k + "_box").text or "" for k in LIMITS}, bool(self.shown_box.checked))
        if r:
            state.toast("Saved. Everybody can read it now." if r["shown"] else "Saved. Only admins see it.", "ok")

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self.raise_event("x-close-alert")
