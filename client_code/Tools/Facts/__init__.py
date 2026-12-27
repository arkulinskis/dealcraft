from anvil import *

from ._anvil_designer import FactsTemplate
from ... import deskbox, deskmath as D, px, router, state

BOXES = ["client", "contact", "work", "price", "next", "next_on", "sent_on", "problem", "outcome", "note"]


class Facts(FactsTemplate):
    """The deal itself: who, what, how much, what happens next. Every field saves when it is left."""

    def __init__(self, box, page, **properties):
        super().__init__(**properties)
        self.box, self.page = box, page
        for k in BOXES:
            b = getattr(self, k + "_box")
            deskbox.limit(b, D.FIELDS[k])
            if k.endswith("_on"):
                state.set_control_attr(b, "type", "date")
            deskbox.bind(b, self._get(k), self._put(k))
        self.stage_box.items = [(name, k) for k, name in D.STAGES]
        self.stage_box.selected_value = box.deal.get("stage") or "lead"
        self.delete_button.text = "Delete this deal" if not box.local else "Clear this deal from the browser"
        self._warn()

    def _get(self, k):
        return lambda: self.box.get(k)

    def _put(self, k):
        def put(v):
            ok = self.box.put({k: v})
            self._warn()
            self.page.refresh()
            return ok
        return put

    def _warn(self):
        w = [x for x in D.warnings(self.box.deal, px.today()) if x[0] not in ("ok", "today")]
        px.set_text(self.dom_nodes["warn"], (". ".join(x[1] for x in w) + ".") if w and (self.box.get("client") or self.box.get("work")) else "")

    @handle("stage_box", "change")
    def stage_box_change(self, **event_args):
        s = self.stage_box.selected_value
        changes = {"stage": s}
        if s == "sent" and not self.box.get("sent_on"):
            changes["sent_on"] = px.today()
        if not self.box.put(changes):
            self.stage_box.selected_value = self.box.deal.get("stage") or "lead"
            return
        self.sent_on_box.text = self.box.get("sent_on")
        self._warn()
        self.page.refresh()
        if s in D.CLOSED:
            router.go("deal", self.box.id, "review")

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if not confirm("The deal, its proposal and its review are gone for good.", title="Delete it?", buttons=[("Keep it", False), ("Delete", True)]):
            return
        if self.box.local:
            deskbox.clear_draft()
        elif not state.call("delete_desk_deal", self.box.id):
            return
        state.toast("Deleted", "ok")
        router.go("desk")
