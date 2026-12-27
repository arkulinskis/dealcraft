from anvil import *
from anvil.js import window

from ._anvil_designer import DeskTemplate
from ... import deskbox, deskmath as D, px, router, state

HOUR = 3600
# What a visitor sees: invented rows, and the page says so.
EXAMPLE = [
    {"client": "Larch Court Hotel", "work": "Bread every morning", "price": "6,700", "stage": "sent", "next": "Ask Marta if the proposal arrived", "in": 0},
    {"client": "Quill and Co", "work": "A new website", "price": "9,500", "stage": "neg", "next": "", "in": None},
    {"client": "Harbour Physio", "work": "Bookkeeping, each month", "price": "450", "stage": "talk", "next": "Call Ida about the start date", "in": 2},
    {"client": "Nettle Tea House", "work": "Photos of the menu", "price": "1,200", "stage": "lead", "next": "Send two example photos", "in": 5},
]


class Desk(DeskTemplate):
    """#desk: a member's real deals on one page, this week's selling hour, and what won and lost deals have in common.
    Visitors see an example and can start with one deal in their browser. Server: server_code/Desk.py."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.me, self._cid = state.me(), None
        self.hour_panel.add_event_handler("x-tick", self._tick_line)
        self.guest_box.visible = not self.me
        self.add_box.visible = self.member_box.visible = self.data_box.visible = bool(self.me)
        self.draft_bar.visible = bool(self.me) and deskbox.has_draft()
        n = self.dom_nodes
        if not self.me:
            px.set_text(n["lead"], "Your real deals on one page, each with a next step and a day. The proposal, the price practice, the follow-ups and the contract check all start from the same deal, so you type it once.")
            d = deskbox.draft()
            if deskbox.has_draft():
                px.set_text(n["g_go"], "Go on with %s" % (d.get("client") or "your deal"))
            px.set_text(n["pipe_head"], "What it looks like")
            px.set_text(n["pipe_text"], "An example. These companies are invented.")
            day = px.today()
            rows = [dict(x, id="", example=True, next_on="" if x["in"] is None else D.add_days(day, x["in"])) for x in EXAMPLE]
            self.rows_panel.items = [{"deal": x, "you": {}, "day": day} for x in D.sort_open(rows, day)]
            return
        for box, name in ((self.add_client, "client"), (self.add_work, "work"), (self.add_price, "price")):
            deskbox.limit(box, D.FIELDS[name])
            box.add_event_handler("pressed_enter", self.add_button_click)
        self._load()
        self._clock()

    def _load(self):
        d = state.call("get_desk", px.today())
        if d:
            self.d = d
            self._draw()

    def _draw(self):
        d, n = self.d, self.dom_nodes
        day = d["day"]
        opened = D.sort_open(d["deals"], day)
        kinds = [D.warnings(x, day)[0][0] for x in opened]
        none, due = kinds.count("none"), kinds.count("late") + kinds.count("today")
        say = [state.plural(none, "deal") + (" has no next step" if none == 1 else " have no next step")] if none else []
        say += ["%s due" % state.plural(due, "step") + (" today or earlier" if due else "")] if due else []
        px.set_text(n["lead"], (". ".join(say) + ".") if say else "Every deal has a next step. Nothing is due today." if opened else "Add the first deal you are working on. A name is enough.")
        px.set_text(n["pipe_head"], "Open deals")
        px.set_text(n["pipe_text"], "%d of %d. Deals without a next step come first." % (len(opened), d["limit"]) if opened else "Up to %d on one page." % d["limit"])
        self.rows_panel.items = [{"deal": x, "you": d["you"], "day": day} for x in opened]
        self._hour()
        self._pattern()
        closed = [x for x in d["deals"] if not D.is_open(x)]
        closed.sort(key=lambda x: x.get("closed_on") or "", reverse=True)
        self.closed_box.visible = bool(closed)
        px.set_text(n["closed_head"], state.plural(len(closed), "closed deal"))
        cur = d["you"].get("cur") or "$"
        self.closed_panel.items = [{"head": x.get("client") or x.get("work") or "A deal", "tone": "t-good" if x["stage"] == "won" else "t-bad", "url": router.href("deal", x["id"], "review"),
                                    "source": "Open the review" if x.get("why") else "Answer the three questions", "text": "%s%s" % (D.STAGE_NAME[x["stage"]], ", " + state.short_date(x["closed_on"]) if x.get("closed_on") else ""),
                                    "value": D.money(D.cents(x["price"]), x.get("cur") or cur) if D.cents(x.get("price")) else ""} for x in closed[:60]]
        self.carry_box.checked = d["you"].get("carry") == "yes"

    # ---- deals
    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        values = {"client": self.add_client.text or "", "work": self.add_work.text or "", "price": self.add_price.text or ""}
        if not (values["client"].strip() or values["work"].strip()):
            state.toast("Type a client, or what the deal is about.", "error")
            state.focus(self.add_client)
            return
        if values["price"].strip() and D.cents(values["price"]) is None:
            state.toast("The price isn't an amount. Type a number, such as 6,000.", "error")
            return
        self._cid = self._cid or deskbox.new_id()   # pressing twice, or again after a lost connection, adds one deal
        if state.call("add_desk_deal", {k: v for k, v in values.items() if v.strip()}, self._cid, px.today()):
            self._cid = None
            self.add_client.text = self.add_work.text = self.add_price.text = ""
            self._load()

    @handle("claim_button", "click")
    def claim_button_click(self, **event_args):
        if deskbox.claim_draft():
            self.draft_bar.visible = False
            state.toast("It's on your desk now, and no longer in this browser.", "ok")
            self._load()

    # ---- the hour
    def _hour(self):
        h, n = self.d["hour"], self.dom_nodes
        items = h["items"] if h else []
        done = len([x for x in items if x["done"]])
        self.hour_panel.items = items
        self.hour_panel.visible = bool(items)
        self.hour_button.text = "Fill it again" if items else "Fill the list from my deals"
        px.set_text(n["hour_text"], "Five messages, two follow-ups, one ask. One hour, once a week." if not items else "All eight done. That was the hour." if done == len(items) else "%d of %d done. What you don't reach can wait until next week." % (done, len(items)))

    @handle("hour_button", "click")
    def hour_button_click(self, **event_args):
        r = state.call("plan_desk_hour", px.today())
        if r:
            self.d["hour"] = r["hour"]
            self._hour()

    def _tick_line(self, k, done, **event_args):
        key = state.focus_key()
        r = state.call("tick_desk_hour", k, done, self.d["hour"]["week"], px.today())
        if r:
            self.d["hour"] = r["hour"]
        self._hour()
        state.refocus(self.hour_panel, key)

    @handle("clock_button", "click")
    def clock_button_click(self, **event_args):
        on = state.store_get("desk_until")
        state.store_set("desk_until", None if on else int(window.Date.now()) + HOUR * 1000)
        self._clock()

    @handle("tick", "tick")
    def tick_tick(self, **event_args):
        self._clock()

    def _clock(self):
        until = state.store_get("desk_until")
        left = int((until - window.Date.now()) / 1000) if until else 0
        self.tick.interval = 1 if until and left > 0 else 0
        self.clock_button.text = "Stop the clock" if until else "Start one hour"
        if until and left <= -HOUR * 6:   # from another day
            state.store_set("desk_until", None)
            self.clock_button.text, until = "Start one hour", None
        px.set_text(self.dom_nodes["clock"], "" if not until else "%d:%02d left" % (left // 60, left % 60) if left > 0 else "The hour is over. Stop here, finished or not.")

    # ---- won and lost
    def _pattern(self):
        p, n = self.d["pattern"], self.dom_nodes
        full = p["n"] >= p["need"]
        self.pat_box.visible = full
        if not full:
            px.set_text(n["pat_text"], "Answer three questions when a deal is won or lost. With %d reviews you see what they have in common. %s" % (p["need"], "You have %d. Fewer would only be a guess." % p["n"] if p["n"] else "You have none yet."))
            return
        px.set_text(n["pat_text"], "%d reviews: %d won, %d lost. %s" % (p["n"], p["won"], p["n"] - p["won"], p["say"]))
        px.set_text(n["pat_few"], "%d deals are few. Take this as a question to look into, not as a rule: one or two more deals can turn it around." % p["n"] if p["n"] < 30 else "Counted from your own answers, so it is only as good as they are.")
        lost = p["n"] - p["won"]
        self.source_panel.items = [{"name": x["name"], "n": x["n"], "won": x["won"], "text": "%d, %d won" % (x["n"], x["won"])} for x in p["sources"]]
        self.lost_panel.items = [{"name": x["name"], "n": x["n"], "won": 0, "text": "%d of %d" % (x["n"], lost)} for x in p["lost_why"]]
        self.won_panel.items = [{"name": x["name"], "n": x["n"], "won": x["n"], "text": "%d of %d" % (x["n"], p["won"])} for x in p["won_why"]]

    # ---- your data
    @handle("carry_box", "change")
    def carry_box_change(self, **event_args):
        r = state.call("save_desk_you", {"carry": "yes" if self.carry_box.checked else "no"}, {"carry": self.d["you"].get("carry") or ""})
        if r:
            self.d["you"] = r["you"]
        self.carry_box.checked = self.d["you"].get("carry") == "yes"

    def _export(self, kind):
        r = state.call("export_desk")
        if r:
            window.DCD.save("dealcraft-desk." + kind, "text/csv" if kind == "csv" else "application/json", r[kind])

    @handle("csv_button", "click")
    def csv_button_click(self, **event_args):
        self._export("csv")

    @handle("json_button", "click")
    def json_button_click(self, **event_args):
        self._export("json")

    @handle("erase_button", "click")
    def erase_button_click(self, **event_args):
        if confirm("Every deal, your walk-in log, the weekly list, your details for proposals and the practice runs with your own numbers are deleted. This can't be undone. Your course progress stays.",
                   title="Delete your whole desk?", buttons=[("Keep it", False), ("Delete it all", True)]) and state.call("erase_desk"):
            state.toast("Your desk is empty.", "ok")
            self._load()
