"""The Deal Table (#table): a negotiation over five or six terms at once against someone with fixed, hidden interests.

The other side follows five rules, and the page tells the player what they are (RULES). Nothing is random:
  1. Each side adds up what every term is worth to it. Neither side signs below its own walk-away.
  2. They start by demanding what their opening package is worth to them (the "demand").
  3. After each of your offers the demand falls a little (TIME). If your offer gives them more than your best offer so far, it
     falls by half of that as well (RECIPROCITY). If you repeat yourself or take something back, only the little step happens.
     It never falls below a small share of the first demand (FLOOR), so waiting alone does not win.
  4. An offer worth at least the demand is accepted. Otherwise they answer with your package, moved one step at a time on
     the term where that step helps them most, until it reaches the demand. So what they move first is what matters to them.
  5. Asking or offering uses one of TURNS moves. Asking whether something is a real limit is free.

The hidden side stays on the server until the deal is over: public() leaves out their values, the demand and what an
event really was. Afterwards debrief() lays both sides' cards on the table; "left on the table" is found by going through every
possible package (a few thousand): the best one for you that is worth at least as much to them as the deal you made.

A guest plays the one open deal; its state lives in the server session and joins the account after sign-up (claim_table).
Members: table deal_runs (user, deal, hand, state, started, finished, outcome, gain, left, note, is_demo).
Money is kept in thousands inside this module and leaves it as whole dollars.
"""
import itertools

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Curriculum as K
from . import Learning as L
from . import Lifetime
from .content_tables import DEALS, DEAL_BY_ID, EXAMPLE

TURNS, TIME, RECIPROCITY, FLOOR = 8, 0.06, 0.5, 0.08
XP_DEAL = 30
SESSION_KEY = "deal_table"
EPS = 1e-6
RULES = [
    "Each side adds up what every term is worth to it, and signs nothing below its own walk-away.",
    "They come down when you give them something. If you repeat yourself or take something back, they hardly move.",
    "When they answer, they first move the term that matters most to them. Watch what they change.",
    "You have %d moves. A question or an offer costs one. Asking if something is a real limit is free." % TURNS,
    "Nothing is random, and pressure never changes their limits. A tactic is only a sentence.",
]


# ------------------------------------------------------------------------------------------- arithmetic
def _dollars(x):
    return int(round(x * 1000))


def _base(t):
    return t.get("base", 0)


def terms_of(deal, unlocked):
    return [t for t in deal["terms"] if unlocked or not t.get("hidden")]


def mine(deal, pkg):
    return sum(t["options"][pkg.get(t["id"], _base(t))][1] for t in deal["terms"])


def theirs(deal, hand, pkg):
    them = deal["hands"][hand]["them"]
    return sum(them[t["id"]][pkg.get(t["id"], _base(t))] for t in deal["terms"])


def packages(deal, hand, unlocked=True):
    """Every possible package as (package, surplus for you, surplus for them): what it is worth above each walk-away."""
    ts = terms_of(deal, unlocked)
    h = deal["hands"][hand]
    rows = [[(i, o[1], h["them"][t["id"]][i]) for i, o in enumerate(t["options"])] for t in ts]
    rest = [t for t in deal["terms"] if t not in ts]
    m0 = sum(t["options"][_base(t)][1] for t in rest) - deal["walk"]
    t0 = sum(h["them"][t["id"]][_base(t)] for t in rest) - h["limit"]
    ids = [t["id"] for t in ts]
    for combo in itertools.product(*rows):
        m, th = m0, t0
        for _i, a, b in combo:
            m += a
            th += b
        yield {k: c[0] for k, c in zip(ids, combo)}, m, th


def best_for_me(deal, hand, at_least, unlocked=True):
    """The package that is worth most to you among those worth at least `at_least` (surplus) to them. Ties: more for them."""
    top: tuple = ()
    for p, m, th in packages(deal, hand, unlocked):
        if th >= at_least - EPS and (not top or m > top[1] + EPS or (abs(m - top[1]) < EPS and th > top[2])):
            top = (p, m, th)
    return top


def surplus(deal, hand, pkg):
    return mine(deal, pkg) - deal["walk"], theirs(deal, hand, pkg) - deal["hands"][hand]["limit"]


def counter(deal, hand, pkg, demand, unlocked):
    """Rule 4: your package, moved one step at a time where the step helps them most, until it is worth the demand to them."""
    them = deal["hands"][hand]["them"]
    p = dict(pkg)
    worth = surplus(deal, hand, p)[1]
    while worth < demand - EPS:
        best = None
        for t in terms_of(deal, unlocked):
            v, i = them[t["id"]], p[t["id"]]
            for j in (i - 1, i + 1):
                if 0 <= j < len(v) and v[j] > v[i] + EPS and (best is None or v[j] - v[i] > best[0] + EPS):
                    best = (v[j] - v[i], t["id"], j)
        if best is None:
            break
        p[best[1]] = best[2]
        worth += best[0]
    return p


# ------------------------------------------------------------------------------------------- one deal, as a plain dict
def new_state(deal_id, hand):
    d = DEAL_BY_ID[deal_id]
    h = d["hands"][hand]
    opening = {t["id"]: h["open"].get(t["id"], _base(t)) for t in d["terms"]}
    demand = surplus(d, hand, opening)[1]
    return {"deal": deal_id, "hand": hand, "stage": "play", "turn": 0, "demand": demand, "first": demand, "best": None, "unlocked": False,
            "asked": [], "tested": [], "offers": [{"by": "them", "pkg": opening, "turn": 0}], "result": None, "nibble": None}


def _spent(st):
    return TURNS - st["turn"]


def _event(st):
    """The latest thing they said that may be a tactic, if one came up at this point or earlier."""
    evs = DEAL_BY_ID[st["deal"]]["hands"][st["hand"]].get("events") or []
    seen = [i for i, e in enumerate(evs) if e["at"] <= st["turn"]]
    return (seen[-1], evs[seen[-1]]) if seen else (None, None)


def play_ask(st, ask_id):
    d = DEAL_BY_ID[st["deal"]]
    a = next((x for x in d["asks"] if x["id"] == ask_id), None)
    if a is None:
        return "That question isn't part of this deal."
    if st["stage"] != "play":
        return "The talking is over."
    if ask_id in st["asked"]:
        return "You already asked that."
    if _spent(st) <= 0:
        return "You have no moves left. Accept their last offer or walk away."
    st["asked"] = st["asked"] + [ask_id]
    st["turn"] += 1
    if a.get("opens"):
        st["unlocked"] = True
    return None


def clean_package(d, st, pkg):
    """A package from the browser -> a valid one, or None. A term that isn't on the table yet keeps its base option."""
    if not isinstance(pkg, dict):
        return None
    out = {}
    for t in d["terms"]:
        if t.get("hidden") and not st["unlocked"]:
            out[t["id"]] = _base(t)
            continue
        i = pkg.get(t["id"])
        if isinstance(i, bool) or not isinstance(i, (int, float)) or i != int(i) or not 0 <= i < len(t["options"]):
            return None
        out[t["id"]] = int(i)
    return out


def play_offer(st, pkg):
    d, hand = DEAL_BY_ID[st["deal"]], st["hand"]
    if st["stage"] != "play":
        return "The talking is over."
    if _spent(st) <= 0:
        return "You have no moves left. Accept their last offer or walk away."
    p = clean_package(d, st, pkg)
    if p is None:
        return "That package isn't complete. Reload the page and try again."
    worth = surplus(d, hand, p)[1]
    st["turn"] += 1
    fall = TIME * st["first"]
    if st["best"] is not None and worth > st["best"]:
        fall += RECIPROCITY * (worth - st["best"])
    st["best"] = worth if st["best"] is None else max(st["best"], worth)
    st["demand"] = max(FLOOR * st["first"], st["demand"] - fall)
    offers = st["offers"] + [{"by": "you", "pkg": p, "turn": st["turn"]}]
    if worth >= st["demand"] - EPS:
        st["offers"] = offers
        _agree(st, p, "accepted")
        return None
    st["offers"] = offers + [{"by": "them", "pkg": counter(d, hand, p, st["demand"], st["unlocked"]), "turn": st["turn"]}]
    return None


def _agree(st, pkg, how):
    st["how"] = how
    st["result"] = {"deal": True, "pkg": pkg, "extra_me": 0, "extra_them": 0}
    st["stage"] = "nibble" if DEAL_BY_ID[st["deal"]]["hands"][st["hand"]].get("nibble") else "done"


def play_accept(st):
    if st["stage"] != "play":
        return "The talking is over."
    _agree(st, dict(st["offers"][-1]["pkg"]), "you accepted")
    return None


def play_walk(st):
    if st["stage"] != "play":
        return "The talking is over."
    st["result"] = {"deal": False, "pkg": None, "extra_me": 0, "extra_them": 0}
    st["how"], st["stage"] = "walked", "done"
    return None


def trade_step(st):
    """The step you ask for in return for the extra: one option your way on the nibble's term, or None at the end of its rail."""
    d = DEAL_BY_ID[st["deal"]]
    n = d["hands"][st["hand"]].get("nibble")
    t = next(x for x in d["terms"] if x["id"] == n["term"])
    i = st["result"]["pkg"][t["id"]]
    return (t, i + 1) if i + 1 < len(t["options"]) else (t, None)


def play_nibble(st, choice):
    """They ask for one more thing after yes. give: they get it. hold: the deal stays as agreed (it was already good enough
    for them, so they sign). trade: they get it for one step your way, if that still beats their walk-away."""
    if st["stage"] != "nibble":
        return "There is nothing left to answer."
    if choice not in ("give", "hold", "trade"):
        return "Choose one of the three answers."
    d, hand = DEAL_BY_ID[st["deal"]], st["hand"]
    n, r = d["hands"][hand]["nibble"], dict(st["result"])
    out = choice
    if choice == "give":
        r["extra_me"], r["extra_them"] = -n["cost"], n["worth"]
    elif choice == "trade":
        t, i = trade_step(st)
        if i is None:
            return "That term is already at your end. Hold the deal, or give it."
        p = dict(r["pkg"], **{t["id"]: i})
        if surplus(d, hand, p)[1] + n["worth"] >= -EPS:
            r.update(pkg=p, extra_me=-n["cost"], extra_them=n["worth"])
        else:
            out = "refused"
    st["result"], st["nibble"], st["stage"] = r, out, "done"
    return None


# ------------------------------------------------------------------------------------------- what the page may see
def deal_card(d):
    return {"id": d["id"], "title": d["title"], "who": d["who"], "role": d["role"], "minutes": d["minutes"], "setup": d["setup"], "you": d["you"],
            "free": d["free"], "guest": d["guest"], "terms": len(d["terms"]) - 1}


def _term_public(t):
    return {"id": t["id"], "name": t["name"], "short": t["short"], "hidden": bool(t.get("hidden")), "base": _base(t),
            "options": [o[0] for o in t["options"]], "mine": [_dollars(o[1]) for o in t["options"]]}


def rough(values):
    """What an answer tells you about a term: the order and a rough size (0 to 3) of each option, never the dollars."""
    lo, span = min(values), max(values) - min(values)
    size = 3 if span >= 9 else 2 if span >= 5 else 1
    return {"size": size, "steps": [round(3.0 * max(0.0, (v - lo)) / span) if span else 0 for v in values]}


def _rough_known(values):
    # an option far below the rest is a real limit: show the others on their own scale
    real = [v for v in values if v > -20]
    r = rough(real)
    it = iter(r["steps"])
    return {"size": r["size"], "steps": [next(it) if v > -20 else -1 for v in values]}


def public(st):
    d, hand = DEAL_BY_ID[st["deal"]], st["hand"]
    h = d["hands"][hand]
    module = K.MODULES.get(d["module"])
    asks = [{"id": a["id"], "q": a["q"], "asked": a["id"] in st["asked"], "answer": h["answers"][a["id"]] if a["id"] in st["asked"] else "",
             "terms": a["terms"] if a["id"] in st["asked"] else [], "useful": bool(a["terms"]) if a["id"] in st["asked"] else None} for a in d["asks"]]
    known = {}
    for a in d["asks"]:
        if a["id"] in st["asked"]:
            for tid in a["terms"]:
                known[tid] = _rough_known(h["them"][tid])
    out = {"deal": dict(deal_card(d), alternative=d["alternative"], walk=_dollars(d["walk"]), module=d["module"], module_title=module["title"] if module else ""),
           "hand": hand, "intro": h["intro"], "stage": st["stage"], "turn": st["turn"], "turns": TURNS, "left": _spent(st), "unlocked": st["unlocked"],
           "terms": [_term_public(t) for t in terms_of(d, st["unlocked"])], "asks": asks, "known": known, "how": st.get("how"),
           "offers": [{"by": o["by"], "turn": o["turn"], "pkg": o["pkg"], "mine": _dollars(mine(d, o["pkg"]) - d["walk"])} for o in st["offers"]],
           "event": None, "nibble": None}
    i, e = _event(st)
    if e is not None and st["stage"] == "play":
        tested = i in st["tested"]
        out["event"] = {"i": i, "line": e["line"], "probe": e["probe"], "tested": tested, "reply": e["reply"] if tested else "",
                        "kind": e["kind"] if tested else "", "name": e["name"] if tested else ""}
    if st["stage"] == "nibble":
        n = h["nibble"]
        t, j = trade_step(st)
        out["nibble"] = {"line": n["line"], "cost": _dollars(n["cost"]),
                         "trade": ("%s: %s" % (t["name"], t["options"][j][0])) if j is not None else ""}
    if st["stage"] == "done":
        out["debrief"] = debrief(st)
    return out


def _moves(st):
    """What your own offers looked like, counted: price only, gifts without a return, the biggest single step."""
    d = DEAL_BY_ID[st["deal"]]
    seq = [o["pkg"] for o in st["offers"] if o["by"] == "you"]
    first = d["terms"][0]["id"]
    gifts, only_first, big = 0, 0, 0.0
    for a, b in zip(seq, seq[1:]):
        ch = [t for t in d["terms"] if a[t["id"]] != b[t["id"]]]
        diff = [t["options"][b[t["id"]]][1] - t["options"][a[t["id"]]][1] for t in ch]
        if ch and all(x <= EPS for x in diff) and sum(diff) < 0:
            gifts += 1
        if [t["id"] for t in ch] == [first]:
            only_first += 1
        big = max(big, -sum(diff))
    return {"offers": len(seq), "gifts": gifts, "only_first": only_first, "biggest": _dollars(big), "first_term": d["terms"][0]["name"]}


def debrief(st):
    d, hand = DEAL_BY_ID[st["deal"]], st["hand"]
    h, r = d["hands"][hand], st["result"]
    you, they = 0.0, 0.0
    if r["deal"]:
        you, they = surplus(d, hand, r["pkg"])
        you, they = you + r["extra_me"], they + r["extra_them"]
    every = list(packages(d, hand))
    good = [x for x in every if x[1] >= -EPS and x[2] >= -EPS]
    visible = any(m >= -EPS and th >= -EPS for _p, m, th in packages(d, hand, False))
    joint = max([m + th for _p, m, th in good] or [0.0])
    # the best package for you that is worth at least as much to them (no deal = their walk-away, 0)
    top = best_for_me(d, hand, max(0.0, they))
    left = max(0.0, top[1] - max(0.0, you)) if top and top[1] > 0 else 0.0
    if left < 0.05:
        left, top = 0.0, None
    # which question would have found it: put only its terms where the better package has them, and see what that adds
    missed = None
    most = 0.05
    if top:
        for a in d["asks"]:
            if a["id"] in st["asked"] or not a["terms"]:
                continue
            gain = 0.0
            if r["deal"]:
                moved = dict(r["pkg"], **{tid: top[0][tid] for tid in a["terms"]})
                m, th = surplus(d, hand, moved)
                gain = (m + th) - (surplus(d, hand, r["pkg"])[0] + surplus(d, hand, r["pkg"])[1])
            else:
                # no deal: how much smaller the best deal gets if these terms stay where their last package had them
                last = st["offers"][-1]["pkg"]
                stuck = [m + th for p, m, th in good if all(p[tid] == last[tid] for tid in a["terms"])]
                gain = joint - max(stuck or [0.0])
            if gain > most:
                most = gain
                missed = {"id": a["id"], "q": a["q"], "answer": h["answers"][a["id"]], "gain": gain,
                          "terms": [t["name"] for t in d["terms"] if t["id"] in a["terms"]]}
        if missed:
            missed["gain"] = _dollars(most) if r["deal"] else 0
    cards = []
    for t in d["terms"]:
        v = h["them"][t["id"]]
        cards.append({"id": t["id"], "name": t["name"], "short": t["short"], "hidden": bool(t.get("hidden")), "options": [o[0] for o in t["options"]],
                      "mine": [_dollars(o[1]) for o in t["options"]], "them": [_dollars(x) for x in v],
                      "got": r["pkg"][t["id"]] if r["deal"] else None, "better": top[0][t["id"]] if top else None,
                      "together": len(v) > 1 and v[-1] > v[0] and t["options"][-1][1] > t["options"][0][1]})
    # the outer edge: for each value to them, the best you could have had (drawn as the line in the chart)
    edge, best = [], None
    for p, m, th in sorted(every, key=lambda x: (-x[2], -x[1])):
        if m >= -EPS and th >= -EPS and (best is None or m > best + EPS):
            edge.append([_dollars(th), _dollars(m)])
            best = m
    path = [{"by": o["by"], "turn": o["turn"], "you": _dollars(surplus(d, hand, o["pkg"])[0]), "them": _dollars(surplus(d, hand, o["pkg"])[1])} for o in st["offers"]]
    events = [{"name": e["name"], "kind": e["kind"], "line": e["line"], "lesson": e["lesson"], "probe": e["probe"], "tested": i in st["tested"]}
              for i, e in enumerate(h.get("events") or []) if e["at"] <= st["turn"]]
    n = h.get("nibble")
    return {"deal": r["deal"], "you": _dollars(you), "them": _dollars(they), "joint": _dollars(you + they), "joint_best": _dollars(joint), "left": _dollars(left),
            "zone": bool(good), "zone_visible": visible, "cards": cards, "missed": missed, "edge": edge, "path": path, "events": events, "moves": _moves(st),
            "walk": _dollars(d["walk"]), "limit": _dollars(h["limit"]), "better_you": _dollars(top[1]) if top else None,
            "good_asks": sum(1 for a in d["asks"] if a["terms"] and a["id"] in st["asked"]), "all_asks": sum(1 for a in d["asks"] if a["terms"]),
            "nibble": {"line": n["line"], "answer": st["nibble"], "cost": _dollars(n["cost"])} if n and st["nibble"] else None,
            "result_pkg": r["pkg"]}


# ------------------------------------------------------------------------------------------- where a deal is kept
def _runs(me, deal_id=None):
    q = {"user": me} if deal_id is None else {"user": me, "deal": deal_id}
    return list(app_tables.deal_runs.search(tables.order_by("started", ascending=False), **q))


def _sess():
    return anvil.server.session.get(SESSION_KEY)


def _keep(st):
    getattr(anvil.server, "session")[SESSION_KEY] = st


def _finish_row(row, st, day):
    """Write a finished deal's result once, and give the XP for the first finish of each hand."""
    me, b = row["user"], debrief(st)
    first = not any(r["finished"] and r["hand"] == st["hand"] for r in _runs(me, st["deal"]))
    row.update(finished=C.now(), outcome="deal" if b["deal"] else "walked", gain=b["you"], left=b["left"])
    gained = XP_DEAL if first else 5
    L.add_xp(me, gained, day)
    return gained


def _allowed(me, d):
    """None if this person may play the deal, else the reason."""
    if me is None:
        return None if d["guest"] else "Please sign in to play this deal (it's free)."
    if d["free"] or Lifetime.unlocked(me, was_free=True):
        return None
    return Lifetime.LOCKED_MESSAGE


def _current(me, d):
    """(row or None, state or None): the newest run of this deal."""
    if me is None:
        st = _sess()
        return None, st if st and st["deal"] == d["id"] else None
    rows = _runs(me, d["id"])
    return (rows[0], dict(rows[0]["state"])) if rows else (None, None)


def _claim(me):
    """A deal played before signing up joins the account, once."""
    st = _sess()
    if me is None or not st:
        return
    _keep(None)
    if st["deal"] not in DEAL_BY_ID or (st["stage"] == "play" and st["turn"] == 0) or _runs(me, st["deal"]):
        return
    row = app_tables.deal_runs.add_row(user=me, deal=st["deal"], hand=st["hand"], state=st, started=C.now(), finished=None, outcome=None,
                                       gain=None, left=None, note="", is_demo=False)
    if st["stage"] == "done":
        _finish_row(row, st, L.today())


def example():
    """The bakery and the hotel: both columns open, for the landing page and the list."""
    return {"title": EXAMPLE["title"], "walk": _dollars(EXAMPLE["walk"]), "limit": _dollars(EXAMPLE["limit"]), "presets": EXAMPLE["presets"],
            "terms": [{"id": t["id"], "name": t["name"], "short": t["short"], "options": [o[0] for o in t["options"]], "mine": [_dollars(o[1]) for o in t["options"]],
                       "them": [_dollars(x) for x in t["them"]]} for t in EXAMPLE["terms"]]}


@anvil.server.callable
def get_table_example():
    return example()


@anvil.server.callable
def get_tables():
    """The list: every deal, what this person has played and whether it is open to them."""
    me = C.me()
    _claim(me)
    rows = _runs(me) if me is not None else []
    out = []
    for d in DEALS:
        x = deal_card(d)
        done = {}
        for r in rows:
            if r["deal"] == d["id"] and r["finished"]:
                old = done.get(r["hand"])
                if old is None or (r["left"] or 0) < old["left"] or r["outcome"] == "deal" and old["outcome"] != "deal":
                    done[r["hand"]] = {"gain": int(r["gain"] or 0), "left": int(r["left"] or 0), "outcome": r["outcome"]}
        x["done"] = done
        x["open_run"] = any(r["deal"] == d["id"] and not r["finished"] for r in rows)
        x["locked"] = bool(me is not None and _allowed(me, d))
        out.append(x)
    played = [{"id": r["deal"], "title": DEAL_BY_ID[r["deal"]]["title"], "hand": r["hand"], "deal": r["outcome"] == "deal", "gain": int(r["gain"] or 0),
               "left": int(r["left"] or 0), "note": r["note"] or "", "finished": C.iso(r["finished"])} for r in rows if r["finished"] and r["deal"] in DEAL_BY_ID][:8]
    return {"deals": out, "signed_in": me is not None, "rules": RULES, "example": example(), "played": played}


@anvil.server.callable
def get_table(deal_id):
    """One deal: the newest run if there is one, else the briefing."""
    d = DEAL_BY_ID.get(deal_id)
    if d is None:
        return C.fail("That deal doesn't exist.")
    me = C.me()
    _claim(me)
    why = _allowed(me, d)
    row, st = _current(me, d)
    if why and st is None:
        return C.ok(locked=True, why=why, card=deal_card(d), signed_in=me is not None, run=None, rules=RULES)
    module = K.MODULES.get(d["module"])
    hands = sorted({r["hand"] for r in _runs(me, deal_id) if r["finished"]}) if me is not None else []
    return C.ok(locked=False, card=dict(deal_card(d), alternative=d["alternative"], walk=_dollars(d["walk"]), module=d["module"], module_title=module["title"] if module else "",
                                        term_list=[_term_public(t) for t in terms_of(d, False)]),
                signed_in=me is not None, run=public(st) if st else None, note=(row["note"] or "") if row is not None else "", hands_done=hands, rules=RULES)


@anvil.server.callable
def start_table(deal_id, hand="a"):
    """Sit down at the table. Hand b (the same deal with other interests) opens once hand a is finished."""
    d = DEAL_BY_ID.get(deal_id)
    if d is None or hand not in ("a", "b"):
        return C.fail("That deal doesn't exist.")
    me = C.me()
    why = _allowed(me, d)
    if why:
        return C.fail(why)
    if C.rate_limited("table_start", 40, 3600):
        return C.fail("That's a lot of deals in one hour. Take a break and come back.")
    if hand == "b":
        if me is None:
            return C.fail("Create a free account to play the second hand.")
        if not any(r["finished"] for r in _runs(me, deal_id)):
            return C.fail("Finish the first hand of this deal first.")
    st = new_state(deal_id, hand)
    if me is None:
        _keep(st)
    else:
        for r in _runs(me, deal_id):
            if not r["finished"]:
                r.delete()
        app_tables.deal_runs.add_row(user=me, deal=deal_id, hand=hand, state=st, started=C.now(), finished=None, outcome=None, gain=None, left=None, note="", is_demo=False)
    return C.ok(run=public(st))


@anvil.server.callable
def table_move(deal_id, kind, value=None, turn=None, client_day=None):
    """One move: ask (question id), offer (package), test (event number), accept, walk, nibble (give | hold | trade).
    turn = the turn the page showed; a second click or a second tab with an older page changes nothing and gets the current state."""
    d = DEAL_BY_ID.get(deal_id)
    if d is None:
        return C.fail("That deal doesn't exist.")
    me = C.me()
    return _move(me, d, deal_id, kind, value, turn, client_day)


@tables.in_transaction
def _move(me, d, deal_id, kind, value, turn, client_day):
    """The move itself, tried again when someone else writes at the same moment."""
    row, st = _current(me, d)
    if st is None:
        return C.fail("This deal hasn't started, or it was opened somewhere else. Reload the page.")
    if row is not None and row["finished"]:
        return C.ok(run=public(st), xp_gained=0)
    if turn is not None and turn != st["turn"] and kind in ("ask", "offer", "accept"):
        return C.ok(run=public(st), xp_gained=0, stale=True)
    if kind == "ask":
        err = play_ask(st, value)
    elif kind == "offer":
        err = play_offer(st, value)
    elif kind == "accept":
        err = play_accept(st)
    elif kind == "walk":
        err = play_walk(st)
    elif kind == "nibble":
        err = play_nibble(st, value)
    elif kind == "test":
        i, e = _event(st)
        err = None if e is not None and i == value else "That moment has passed."
        if not err and i not in st["tested"]:
            st["tested"] = st["tested"] + [i]
    else:
        err = "Unknown move."
    if err:
        return C.fail(err)
    gained = 0
    if row is None:
        _keep(st)
    else:
        row["state"] = st
        if st["stage"] == "done":
            gained = _finish_row(row, st, L.today(client_day))
    return C.ok(run=public(st), xp_gained=gained)


@anvil.server.callable(require_user=True)
def save_table_note(deal_id, note):
    """The one sentence you want to open with next time (only you can read it)."""
    me = C.require_user()
    rows = [r for r in _runs(me, deal_id) if r["finished"]]
    if not rows:
        return C.fail("Finish the deal first.")
    rows[0]["note"] = C.text(note, 400, multiline=True)
    return C.ok(note=rows[0]["note"])


def latest(me):
    """For Home: the last finished deal with its cards, and how many hands are played."""
    _claim(me)
    rows = [r for r in _runs(me) if r["deal"] in DEAL_BY_ID]
    done = [r for r in rows if r["finished"]]
    open_run = next((r for r in rows if not r["finished"]), None)
    out = {"played": len({(r["deal"], r["hand"]) for r in done}), "hands": 2 * len(DEALS), "last": None, "open": None}
    if open_run is not None:
        d = DEAL_BY_ID[open_run["deal"]]
        out["open"] = {"id": d["id"], "title": d["title"], "who": d["who"], "left": _spent(dict(open_run["state"]))}
    if done:
        st = dict(done[0]["state"])
        d, b = DEAL_BY_ID[st["deal"]], debrief(st)
        out["last"] = {"id": d["id"], "title": d["title"], "who": d["who"], "deal": b["deal"], "you": b["you"], "left": b["left"], "cards": b["cards"],
                       "note": done[0]["note"] or "", "finished": C.iso(done[0]["finished"])}
    return out
