from anvil import *

from ._anvil_designer import DeskRowTemplate
from ... import deskbox, deskmath as D, router, state

TONE = {"none": "bad", "nodate": "bad", "late": "bad", "today": "now", "quiet": "quiet", "ok": ""}


class DeskRow(DeskRowTemplate):
    """One open deal on the desk: who, what, stage, price, and the next step with its day, saved in place.
    item = {deal, you, day}; a deal with example=True only shows itself."""

    def __init__(self, **properties):
        super().__init__(**properties)
        d, n = self.item["deal"], self.dom_nodes
        self.box = deskbox.Box(d["id"], d, self.item["you"])
        self.fixed = bool(d.get("example"))
        name = d.get("client") or d.get("work") or "A deal"
        n["client"].textContent = name
        n["work"].textContent = d.get("work") or "" if d.get("client") else ""
        n["row"].setAttribute("aria-label", name)
        n["stage"].textContent = D.STAGE_NAME.get(d.get("stage") or "lead", "")
        c = D.cents(d.get("price"))
        n["price"].textContent = D.money(c, self.box.cur) if c else ""
        self.next_box.visible = self.on_box.visible = not self.fixed
        n["next_tx"].hidden = n["on_tx"].hidden = not self.fixed
        if self.fixed:
            n["next_tx"].textContent = d.get("next") or "Nothing yet"
            n["on_tx"].textContent = state.short_date(d.get("next_on"))
        else:
            n["a"].setAttribute("href", router.href("deal", d["id"], "deal"))
            state.set_control_attr(self.on_box, "type", "date")
            deskbox.limit(self.next_box, D.FIELDS["next"], aria_label="Next step for %s" % name)
            state.set_control_attr(self.on_box, "aria-label", "Day of the next step for %s" % name)
            deskbox.bind(self.next_box, lambda: self.box.get("next"), self._put("next"))
            deskbox.bind(self.on_box, lambda: self.box.get("next_on"), self._put("next_on"))
        self._warn()

    def _put(self, k):
        def put(v):
            ok = self.box.put({k: v})
            self._warn()
            return ok
        return put

    def _warn(self):
        w, el = D.warnings(self.box.deal, self.item["day"]), self.dom_nodes["warn"]
        el.textContent = ". ".join(x[1] for x in w)
        el.className = "wn " + (TONE[w[0][0]] or (TONE[w[1][0]] if len(w) > 1 else "") if w else "")
