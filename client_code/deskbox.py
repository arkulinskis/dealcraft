"""Where the Deal Desk's pages keep a deal: in the member's account, or in this browser.

    deskbox.open_deal("draft")   the one deal kept in this browser (no account needed, never sent to us)
    deskbox.open_deal(id)        a deal in the member's account (server_code/Desk.py)
    box = Box: box.deal, box.you, box.carry; box.get(name, tool), box.put({name: value}), box.put_you({name: value})
    deskbox.day_rate()           the day rate worked out on #rate in this browser, as cents, or None

A save sends only what changed, with the value it had before. If another window changed the same field, nothing is overwritten:
the person sees both texts and chooses (Box._choose).
"""
import json

import anvil.server
from anvil import confirm
from anvil.js import window

from . import deskmath as D
from . import px, state

DRAFT, DRAFT_KEY, YOU_KEY, RATE_KEY = "draft", "desk_draft", "desk_you", "desk_rate"
NAMES = {"client": "Client", "contact": "Contact", "work": "The work", "price": "Price", "next": "Next step", "next_on": "Date of the next step", "note": "Notes", "problem": "The problem",
         "outcome": "What will be different", "stage": "Stage", "terms": "Terms", "why_text": "Their words", "again": "Next time"}


def _read(key):
    raw = state.store_get(key)
    try:
        d = json.loads(raw) if raw else {}
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}


def draft():
    return _read(DRAFT_KEY)


def has_draft():
    return any(v for k, v in draft().items() if k not in ("stage", "made", "touched"))


def clear_draft():
    state.store_set(DRAFT_KEY, None)


def day_rate():
    """Cents, from the numbers typed on #rate (or the plain page) in this browser."""
    d = _read(RATE_KEY)
    if not d or not window.get("DCRate"):
        return None
    r = json.loads(window.DCRate.calcJson(json.dumps(d)))
    return int(round(r["round"] * 100)) if r["ok"] else None


def new_id():
    return "d%d%d" % (int(window.Date.now()), int(window.Math.random() * 1000000))


class Box:
    """One deal and the person's own details, wherever they are kept."""

    def __init__(self, deal_id, deal=None, you=None):
        self.id, self.local, self.error = deal_id, deal_id == DRAFT, ""
        self.deal, self.you = deal or {}, you or {}
        if deal is not None:   # the page has it already (a row on the desk, the walk-in log)
            pass
        elif self.local:
            self.deal, self.you = draft(), _read(YOU_KEY)
            self.deal.setdefault("stage", "lead")
        else:
            r = anvil.server.call("get_desk_deal", deal_id)
            if r.get("ok"):
                self.deal, self.you = r["deal"], r["you"]
            else:
                self.error = r.get("error") or "This deal could not be opened."

    @property
    def carry(self):
        return self.you.get("carry") == "yes"

    @property
    def cur(self):
        return self.deal.get("cur") or self.you.get("cur") or "$"

    def get(self, name, tool=None):
        if tool and name in D.SHARED:
            return D.detail(self.deal, name, tool, self.carry)
        return self.deal.get(name) or ""

    def key(self, name, tool=None):
        return D.key_for(name, tool, self.carry) if tool and name in D.SHARED else name

    def put(self, changes):
        """Save fields by their full names. False when nothing was saved (the reason is already on the page)."""
        new, base = {}, {}
        for k, v in changes.items():
            s = D.clean_field(k, v or "")
            if s is None:
                state.toast("%s: this isn't valid." % NAMES.get(k, "That field"), "error")
                return False
            if s != (self.deal.get(k) or ""):
                new[k], base[k] = s, self.deal.get(k) or ""
        if not new:
            return True
        if self.local:
            self.deal.update(new)
            self.deal.setdefault("made", px.today())
            self.deal["touched"] = px.today()
            state.store_set(DRAFT_KEY, json.dumps(self.deal))
            return True
        r = state.call("save_desk_deal", self.id, new, base, px.today())
        if not r:
            return False
        self._take(r["deal"])
        return self._choose(r["conflict"], new) if r["conflict"] else True

    def _take(self, deal):
        """The server's answer. Two fields left right after each other are saved side by side, and the older answer may come last."""
        if (deal.get("n") or 0) >= (self.deal.get("n") or 0):
            self.deal = deal

    def _choose(self, conflict, mine):
        """Somebody (you, in another window) changed the same field: show both, keep one. Nothing is thrown away unseen."""
        for k, theirs in conflict.items():
            if confirm("Saved in another window:\n%s\n\nTyped here:\n%s" % (theirs or "(empty)", mine[k] or "(empty)"), title="%s changed in two windows" % NAMES.get(k, "This field"),
                       buttons=[("Keep the other one", False), ("Keep what I typed here", True)]):
                r = state.call("save_desk_deal", self.id, {k: mine[k]}, {k: theirs}, px.today())
                if not r:
                    return False
                self._take(r["deal"])
        return True

    def put_you(self, changes):
        new, base = {}, {}
        for k, v in changes.items():
            s = D.clean_you(k, v or "")
            if s is None:
                return False
            if s != (self.you.get(k) or ""):
                new[k], base[k] = s, self.you.get(k) or ""
        if not new:
            return True
        if self.local:
            self.you.update(new)
            state.store_set(YOU_KEY, json.dumps(self.you))
            return True
        r = state.call("save_desk_you", new, base)
        if not r:
            return False
        self.you = r["you"]
        if r["conflict"]:   # your own details: the newest typing wins only after a look, so show what is stored
            state.toast("Your details were changed in another window. This page shows the saved ones.", "error")
            return False
        return True


def open_deal(deal_id):
    return Box(deal_id)


def claim_draft():
    """Move the deal from this browser into the account (the person pressed the button). -> the new deal's id or None."""
    d = {k: v for k, v in draft().items() if k in D.FIELDS and v and k not in ("closed_on",)}
    if not (d.get("client") or d.get("work")):
        d["work"] = d.get("title") or d.get("proposal.work") or "The deal from this browser"
    mark = state.store_get("desk_claim") or new_id()   # the same id again after a broken connection adds nothing twice
    state.store_set("desk_claim", mark)
    r = state.call("add_desk_deal", d, mark, px.today())
    if not r:
        return None
    you = {k: v for k, v in _read(YOU_KEY).items() if k in D.YOU and v}
    if you:
        anvil.server.call("save_desk_you", you, {})   # details the account has already are kept: they come back as a conflict
    clear_draft()
    state.store_set("desk_claim", None)
    return r["deal"]["id"]


def bind(box_component, get, put):
    """Fill a text box, and save when it is left or Enter is pressed."""
    box_component.text = get()

    def changed(**event_args):
        v = (box_component.text or "").strip()
        if v != (get() or ""):
            if put(v):
                box_component.text = get()
    box_component.add_event_handler("lost_focus", changed)
    try:
        box_component.add_event_handler("pressed_enter", changed)
    except Exception:   # a TextArea has no pressed_enter
        pass


def limit(component, n, **attrs):
    state.set_control_attr(component, "maxlength", str(n))
    for k, v in attrs.items():
        state.set_control_attr(component, k.replace("_", "-"), v)
