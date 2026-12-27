import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import WalkInTemplate
from ... import deskbox, deskmath as D, px, state

NUMBERS = ["places", "owners", "trials", "sold"]
TEXTS = ["learned", "tomorrow"]


def script(name, does):
    return [
        ("Before you go", "Go between lunch and dinner, when the kitchen is quiet. Take your phone with the thing open on it, one page of paper and a notebook. Look at their website and their door first, and write down one thing you noticed."),
        ("At the door", "\u201cHi, I'm %s. I'm not here to eat, sorry. Is the owner or the manager in, for one minute?\u201d" % name),
        ("If they aren't there", "\u201cNo problem. What is their name, and when is a quiet moment?\u201d Write both down, and come back at exactly that time."),
        ("The first sentence", "\u201cI made something for restaurants: %s. May I ask how you do that now?\u201d" % does),
        ("Then listen", "\u201cAnd what goes wrong most often?\u201d Say nothing until they have finished. Write down their words, not yours."),
        ("Show one thing", "\u201cLook, here it is. Try it yourself.\u201d Hand them the phone. Show only the part that fits what they just told you."),
        ("Ask", "\u201cShall we set it up now, for your place, and you try it for two weeks?\u201d"),
        ("The price", "\u201cAfter that it is [your price] a month. If it doesn't help you, tell me and I switch it off.\u201d Say the number, then say nothing."),
        ("The goodbye", "\u201cWhen may I come by to see how it went?\u201d Agree on a day and a time before you walk out."),
    ]


ANSWERS = [
    ("\u201cWe have no time.\u201d", "\u201cI can see that. One minute now, or ten minutes on Tuesday at three?\u201d"),
    ("\u201cWe have something already.\u201d", "\u201cGood. What would you change about it, if you could?\u201d"),
    ("\u201cSend me an email.\u201d", "\u201cGladly. What has to be in it so that it's worth opening?\u201d Write it the same day."),
    ("\u201cWhat does it cost?\u201d", "Say the price in one sentence. Then wait. They speak next."),
    ("\u201cI have to ask my partner.\u201d", "\u201cOf course. When are you both here? I'll come back for ten minutes.\u201d"),
    ("\u201cNo.\u201d", "\u201cThank you for being clear. What is the main reason?\u201d Thank them again and go. You may want to eat there one day."),
]


class WalkIn(WalkInTemplate):
    """#walkin: what to say when you walk into a restaurant to sell, a private log for the days you do it, and the case the
    app's owner wrote about their own days (admins: #admin, "Walk-in case"), which nobody sees until it is written and switched on."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.me = state.me()
        log = state.call("get_walk_log") if self.me else None
        self.box = deskbox.Box("", {}, log["you"]) if log else deskbox.Box(deskbox.DRAFT)
        self.days = log["days"] if log else []
        deskbox.limit(self.name_box, D.YOU["name"])
        deskbox.limit(self.does_box, D.YOU["walk_does"])
        deskbox.bind(self.name_box, lambda: self.box.you.get("name") or "", self._put("name"))
        deskbox.bind(self.does_box, lambda: self.box.you.get("walk_does") or "", self._put("walk_does"))
        self._script()
        self.answers_panel.items = [{"head": a, "text": b} for a, b in ANSWERS]
        self._case(anvil.server.call_s("get_walkin_case"))
        self.join_link.visible, self.log_box.visible = not self.me, bool(self.me)
        self.days_panel.add_event_handler("x-edit", self._edit)
        self.days_panel.add_event_handler("x-delete", self._delete)
        if self.me:
            state.set_control_attr(self.day_box, "type", "date")
            for k in NUMBERS:
                deskbox.limit(getattr(self, k + "_box"), 3, inputmode="numeric")
            for k in TEXTS:
                deskbox.limit(getattr(self, k + "_box"), D.WALK[k])
            self.day_box.text = px.today()
            self._fill()
        self._log()

    def _put(self, k):
        def put(v):
            ok = self.box.put_you({k: v})
            self._script()
            return ok
        return put

    def _script(self):
        rows = script(self.box.you.get("name") or "[your name]", (self.box.you.get("walk_does") or "[what it does, in one plain sentence]").rstrip("."))
        self.script_panel.items = [{"who": str(i + 1), "head": a, "text": b} for i, (a, b) in enumerate(rows)]

    def _case(self, c):
        self.case_box.visible = bool(c)
        if not c:
            return
        px.set_text(self.dom_nodes["case_title"], c["title"])
        for head, key in (("The start", "setup"), ("Day by day", "days"), ("The result", "result"), ("What I would do differently", "lesson")):
            if c[key]:
                h = window.document.createElement("h3")
                h.textContent = head
                self.dom_nodes["case_body"].appendChild(h)
                for line in D.lines(c[key]):
                    p = window.document.createElement("p")
                    p.textContent = line
                    self.dom_nodes["case_body"].appendChild(p)

    # ---- the log
    def _log(self):
        n = self.dom_nodes
        if not self.me:
            px.set_text(n["log_text"], "Count the places, the conversations and what you learned. After a few days you see which part of the script to change. Only you can read it.")
            return
        s = D.walk_sums(self.days)
        px.set_text(n["log_text"], "%s: %s, %s spoken to, %d will try it, %d paid." % (state.plural(s["days"], "day"), state.plural(s["places"], "place"), state.plural(s["owners"], "owner"), s["trials"], s["sold"])
                    if self.days else "Nothing yet. Write down the first day the same evening, while you still hear their words. Only you can read it.")
        self.days_panel.items = self.days

    def _saved(self, day):
        return next((x for x in self.days if x["day"] == day), {})

    def _fill(self):
        d = self._saved(self.day_box.text)
        for k in NUMBERS + TEXTS:
            getattr(self, k + "_box").text = d.get(k) or ""
        self.save_button.text = "Save the changes" if d else "Save the day"

    @handle("day_box", "change")
    def day_box_change(self, **event_args):
        if self._saved(self.day_box.text) or not any(getattr(self, k + "_box").text for k in NUMBERS + TEXTS):
            self._fill()

    def _edit(self, day, **event_args):
        self.day_box.text = day
        self._fill()
        state.focus(self.places_box)

    def _delete(self, id, day, **event_args):
        if confirm("The numbers and notes of %s are deleted." % state.short_date(day), title="Delete this day?", buttons=[("Keep it", False), ("Delete", True)]) and state.call("delete_walk_day", id):
            self.days = [x for x in self.days if x["id"] != id]
            self._fill()
            self._log()

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        day = self.day_box.text or ""
        old, now = self._saved(day), {k: (getattr(self, k + "_box").text or "").strip() for k in NUMBERS + TEXTS}
        if not any(now.values()) and not old:
            state.toast("Type at least one number.", "error")
            return
        new = {k: v for k, v in now.items() if v != (old.get(k) or "")}
        if not new:
            state.toast("Nothing changed.")
            return
        r = state.call("save_walk_day", day, new, {k: old.get(k) or "" for k in new})
        if not r:
            return
        saved = r["day"]
        for k, theirs in r["conflict"].items():   # the same day was changed in another window: show both, keep one
            if confirm("Saved in another window:\n%s\n\nTyped here:\n%s" % (theirs or "(empty)", new[k] or "(empty)"), title="This day was changed in two windows",
                       buttons=[("Keep the other one", False), ("Keep what I typed here", True)]):
                r2 = state.call("save_walk_day", day, {k: new[k]}, {k: theirs})
                saved = r2["day"] if r2 else saved
        self.days = sorted([x for x in self.days if x["day"] != saved["day"]] + [saved], key=lambda x: x["day"], reverse=True)
        self._fill()
        self._log()
        state.toast("Saved", "ok")
