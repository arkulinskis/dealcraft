import json

from anvil import *
from anvil.js import window

from ._anvil_designer import RateTemplate
from ... import deskbox, px, state

FIELDS = ["keep", "tax", "costs", "week", "off", "unpaid", "hours", "cur"]


class Rate(RateTemplate):
    """#rate: a day rate from what someone wants to keep. The sum is DCRate.calc (theme/assets/dc-rate.js), shared with the plain
    page /day-rate-calculator; the numbers are kept in this browser only."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        raw = state.store_get(deskbox.RATE_KEY)
        try:
            d = json.loads(raw) if raw else None
        except ValueError:
            d = None
        self._fill(d or json.loads(window.JSON.stringify(window.DCRate.EXAMPLE)))
        self.reset_button.visible = bool(d)
        for k in FIELDS:
            b = getattr(self, k + "_box")
            deskbox.limit(b, 4 if k == "cur" else 20)
            if k != "cur":
                state.set_control_attr(b, "inputmode", "decimal")
            b.add_event_handler("change", self._typed)
        if state.me():
            px.set_text(self.dom_nodes["use"], "Use it on a deal")
            self.dom_nodes["use"].setAttribute("href", "#desk")
        self._draw()

    def _fill(self, d):
        for k in FIELDS:
            getattr(self, k + "_box").text = str(d.get(k) or "")

    def _typed(self, **event_args):
        state.store_set(deskbox.RATE_KEY, json.dumps(self._read()))
        self.reset_button.visible = True
        self._draw()

    def _read(self):
        return {k: getattr(self, k + "_box").text or "" for k in FIELDS}

    def _draw(self):
        r, n = json.loads(window.DCRate.calcJson(json.dumps(self._read()))), self.dom_nodes
        for k in FIELDS:
            state.set_control_attr(getattr(self, k + "_box"), "aria-invalid", "true" if r["errors"].get(k) else None)
        self.sum_box.visible = r["ok"]
        px.set_text(n["errors"], " ".join(r["errors"][k] for k in FIELDS if r["errors"].get(k)))
        if not r["ok"]:
            px.set_text(n["day"], "Not yet")
            px.set_text(n["hour"], "")
            return

        def money(x):
            return str(window.DCRate.money(x, r["cur"]))

        def days(x):
            return str(window.DCRate.days(x))
        px.set_text(n["day"], money(r["day"]) + " a day")
        px.set_text(n["hour"], "%s an hour. The proposal builder rounds the day up to %s." % (money(r["hour"]), money(r["round"])))
        n["sum"].textContent = ""
        for label, value, cls in [("You want to keep", money(float(r["before"]) - float(r["tax"])), ""), ("Your tax", "+ " + money(r["tax"]), ""), ("Your costs", "+ " + money(r["costs"]), ""),
                                  ("Clients have to pay you", money(r["needed"]), "tot"), ("Working days in the year", days(r["work"]), ""), ("Days nobody pays for", "- " + days(r["unpaid"]), ""),
                                  ("Paid days", days(r["paid"]), "tot"), ("Divide the two", money(r["day"]), "tot")]:
            row = window.document.createElement("div")
            row.className = cls
            for tag, text in (("dt", label), ("dd", value)):
                el = window.document.createElement(tag)
                el.textContent = text
                row.appendChild(el)
            n["sum"].appendChild(row)
        px.set_text(n["off"], "Before you give 20%% off this rate: for the same income you would work %s more days." % days(r["more20"]))

    @handle("reset_button", "click")
    def reset_button_click(self, **event_args):
        if confirm("The numbers you typed in this browser are replaced by the example.", title="Show the example again?", buttons=[("Keep mine", False), ("Show the example", True)]):
            state.store_set(deskbox.RATE_KEY, None)
            self._fill(json.loads(window.JSON.stringify(window.DCRate.EXAMPLE)))
            self.reset_button.visible = False
            self._draw()
