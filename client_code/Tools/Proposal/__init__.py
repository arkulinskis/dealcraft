import json

from anvil import *
from anvil.js import window

from ._anvil_designer import ProposalTemplate
from ... import deskbox, deskmath as D, px, state

PLAIN = {"title": "title", "client": "client", "contact": "contact", "problem": "problem", "outcome": "outcome", "measure": "measure", "deposit": "deposit", "days_pay": "days", "valid": "valid",
         "start": "start", "terms": "terms", "o1_name": "o1_name", "o1_what": "o1_what", "o1_price": "o1_price", "o2_name": "o2_name", "o2_what": "o2_what", "o3_name": "o3_name",
         "o3_what": "o3_what", "o3_price": "o3_price"}
YOURS = ["tax1_name", "tax1_rate", "tax2_name", "tax2_rate", "name", "business", "reach", "cur"]   # kept on the deal and for the next proposal
AMOUNTS = ("o1_price", "o2_price", "o3_price")
EXAMPLE: dict = {"title": "Bread that is on the tables by seven", "client": "Larch Court Hotel", "contact": "Marta Lind", "sent_on": "2026-03-02", "cur": "$",
                 "problem": "Your bread arrives between seven and nine. On eleven mornings last month breakfast opened without it, and guests said so.",
                 "outcome": "Fresh bread is in your kitchen before seven, every day, and one person answers the phone when something changes.",
                 "measure": "Fewer than two late deliveries in the first three months. We count them together.",
                 "o1_name": "Weekdays", "o1_what": "80 loaves a day, Monday to Friday\nDelivered before 7", "o1_price": "4,800",
                 "o2_name": "Every morning", "o2_what": "80 loaves a day, seven days\nDelivered before 7\nChange the number until 6 pm the day before", "o2_price": "6,700", "best": "2",
                 "o3_name": "Every morning, and events", "o3_what": "Everything in the second option\nUp to 200 extra loaves a month for events\nA tasting for your guests, twice a year", "o3_price": "8,900",
                 "tax1_name": "Tax", "tax1_rate": "10", "deposit": "25", "days": "14", "valid": "30", "start": "First delivery one week after your yes", "terms": "Prices are for each month\nEither side can stop with 30 days of notice",
                 "name": "Jonas Weir", "business": "Crumb and Weir bakery", "reach": "jonas@example.com"}


class Proposal(ProposalTemplate):
    """The proposal builder. The sums come from deskmath.proposal; the paper, the PDF (printing), the Word file and the text all show that same result."""

    def __init__(self, box, page, **properties):
        super().__init__(**properties)
        self.box, self.page, self._example = box, page, False
        for name, k in PLAIN.items():
            b = getattr(self, name + "_box")
            deskbox.limit(b, D.FIELDS[k])
            deskbox.bind(b, self._get(k), self._put(k))
        deskbox.limit(self.o2_price_box, 20)
        deskbox.bind(self.o2_price_box, lambda: box.deal.get("o2_price") or box.get("price", "proposal"), self._put_main_price)
        for k in YOURS:
            b = getattr(self, k + "_box")
            deskbox.limit(b, D.YOU[k])
            deskbox.bind(b, self._get_you(k), self._put_you(k))
        for b in (self.deposit_box, self.days_pay_box, self.valid_box, self.days_box):
            state.set_control_attr(b, "inputmode", "numeric")
        self.best_box.items = [("No suggestion", ""), ("Option A", "1"), ("Option B", "2"), ("Option C", "3")]
        self.best_box.selected_value = box.deal.get("best") or ""
        self._rate = deskbox.day_rate()
        px.set_text(self.dom_nodes["days_note"], "From the day rate you worked out in this browser: %s." % D.money(self._rate, box.cur) if self._rate else "")
        self.days_row.visible = bool(self._rate)
        self._draw()

    def _get(self, k):
        return lambda: self.box.get(k, "proposal")

    def _put(self, k):
        def put(v):
            if k in AMOUNTS and v and D.cents(v) is None:
                state.toast("\u201c%s\u201d isn't an amount. Type a number, such as 4,000." % v[:30], "error")
                return False
            ok = self.box.put({self.box.key(k, "proposal"): v})
            self._draw()
            self.page.refresh()
            return ok
        return put

    def _put_main_price(self, v):
        """Option B is the price of the deal when details carry over."""
        if v and D.cents(v) is None:
            state.toast("\u201c%s\u201d isn't an amount. Type a number, such as 6,000." % v[:30], "error")
            return False
        ok = self.box.put({"o2_price": "", "price": v} if self.box.carry else {"o2_price": v})
        self._draw()
        self.page.refresh()
        return ok

    def _get_you(self, k):
        return lambda: self.box.deal.get(k) or self.box.you.get(k) or ""

    def _put_you(self, k):
        def put(v):
            if k.endswith("_rate") and v and D.rate_thousandths(v) is None:
                state.toast("A tax rate is a number from 0 to 100, with at most three decimals.", "error")
                return False
            ok = self.box.put({k: v}) and self.box.put_you({k: v})
            self._draw()
            return ok
        return put

    def _model(self):
        if self._example:
            return dict(D.proposal(EXAMPLE, {}, True, EXAMPLE["sent_on"]), example=True)
        return D.proposal(self.box.deal, self.box.you, self.box.carry, px.today())

    def _draw(self):
        p = self._model()
        window.DCD.paper(self.dom_nodes["paper"], json.dumps(p))
        g = [] if self._example else D.gaps(p)
        self.gaps_box.visible = bool(g)
        self.gaps_panel.items = [{"text": x} for x in g]
        self.example_button.text = "Back to mine" if self._example else "See an example"
        self.sent_button.visible = not self._example

    @handle("best_box", "change")
    def best_box_change(self, **event_args):
        self.box.put({"best": self.best_box.selected_value})
        self._draw()

    @handle("days_box", "pressed_enter")
    def days_box_enter(self, **event_args):
        self.days_button_click()

    @handle("days_button", "click")
    def days_button_click(self, **event_args):
        c = D.cents(self.days_box.text)
        if not c or c > 100000:
            state.toast("Type the number of days, for example 10.", "error")
            return
        price = self._rate * c // 100
        if self._put_main_price(D.money(price, "$").replace("$", "")):
            self.o2_price_box.text = self.box.deal.get("o2_price") or self.box.get("price", "proposal")

    @handle("example_button", "click")
    def example_button_click(self, **event_args):
        self._example = not self._example
        self._draw()

    def _name(self, p):
        return "Proposal " + (p["client"] or p["title"])

    @handle("print_button", "click")
    def print_button_click(self, **event_args):
        window.DCD.print()

    @handle("word_button", "click")
    def word_button_click(self, **event_args):
        p = self._model()
        window.DCD.word(json.dumps(p), self._name(p) + ".docx")

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        p = self._model()
        text = ("EXAMPLE. The names and numbers are invented.\n\n" if self._example else "") + D.as_text(p)
        if window.DCD.copy(text):
            state.toast("Copied. Paste it into your email.", "ok")
        else:
            window.DCD.save(self._name(p) + ".txt", "text/plain", text)

    @handle("sent_button", "click")
    def sent_button_click(self, **event_args):
        day = px.today()
        changes = {"stage": "sent", "sent_on": day, "next": "Ask if the proposal arrived", "next_on": D.add_days(day, 3)}
        for k in YOURS:   # what this client saw stays as it was, whatever you change for the next one
            if not self.box.deal.get(k) and self.box.you.get(k):
                changes[k] = self.box.you[k]
        if self.box.put(changes):
            self.page.refresh()
            state.toast("Noted. Next step in 3 days: ask if it arrived.", "ok")
