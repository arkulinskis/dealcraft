"""Labs: hands-on simulators that run in the browser (theme/assets/px-labs.js). The server lists them and records runs.

A lab run is saved when the learner reaches the lab's goal (the engine decides; score 0-100). The first completed run
of each lab gives LAB_XP. Labs work for visitors too; only members' runs are saved.
"""
import anvil.server
from anvil.tables import app_tables

from . import common as C
from . import Curriculum as K
from . import Learning as L

LAB_XP = 15

LABS = [
    {"id": "funnel", "title": "Pipeline math", "module": "core-pipeline", "fig": "funnel", "minutes": 8,
     "blurb": "A $600,000 quarter, two reps and a $25,000 average deal. Work backwards to the deals, opportunities, meetings and outreach the target really needs.",
     "goal": "Build a plan the team can actually execute, with a realistic win rate and at least 3x pipeline coverage."},
    {"id": "tam", "title": "Market sizer", "module": "grow-sizing", "fig": "tam", "minutes": 8,
     "blurb": "Size the market for scheduling software for dental clinics twice: from a big top-down number, and from the bottom up, clinic by clinic.",
     "goal": "Land a bottom-up SOM in a sensible band, within 2x of the top-down estimate."},
    {"id": "zopa", "title": "Negotiation round", "module": "neg-prep", "fig": "zopa", "minutes": 10,
     "blurb": "You are selling a $120,000 a year service contract. Set your walk-away from your BATNA, choose an anchor and a concession plan, then meet the buyer.",
     "goal": "Close above your walk-away price and keep at least 55% of the bargaining zone, within three tries."},
    {"id": "unit", "title": "Unit economics", "module": "ops-metrics", "fig": "unit", "minutes": 8,
     "blurb": "Spend, new customers, revenue per customer, margin and churn. See what each customer costs to win, what they are worth, and how long payback takes.",
     "goal": "Reach an LTV to CAC ratio of 3 or better with CAC payback in 12 months or less."},
    {"id": "forecast", "title": "Call the quarter", "module": "ops-forecast", "fig": "forecast", "minutes": 10,
     "blurb": "Twelve open deals, each with a stage, a close date, the last activity and whether there is a champion. Put each in commit, best case, pipeline or out.",
     "goal": "Call a commit within 10% of what actually closes."},
]
LAB_BY_ID = {x["id"]: x for x in LABS}


def lab_public(x):
    m = K.MODULES.get(x["module"])
    return dict(x, module_title=m["title"] if m else "", track=m["track"] if m else "",
                track_title=K.TRACK_BY_ID[m["track"]]["title"] if m else "")


@anvil.server.callable
def get_labs():
    me = C.me()
    best = {}
    if me is not None:
        for r in app_tables.lab_runs.search(user=me):
            best[r["lab"]] = max(best.get(r["lab"], 0), int(r["score"] or 0))
    out = []
    for x in LABS:
        d = lab_public(x)
        d["best"] = best.get(x["id"]) if me is not None else None
        out.append(d)
    return {"labs": out, "signed_in": me is not None}


@anvil.server.callable
def get_lab(lab_id):
    x = LAB_BY_ID.get(lab_id)
    if x is None:
        return C.fail("That lab doesn't exist.")
    me = C.me()
    d = lab_public(x)
    d["best"] = None
    if me is not None:
        scores = [int(r["score"] or 0) for r in app_tables.lab_runs.search(user=me, lab=lab_id)]
        d["best"] = max(scores) if scores else None
    others = [lab_public(y) for y in LABS if y["id"] != lab_id]
    return C.ok(lab=d, others=others, signed_in=me is not None)


@anvil.server.callable(require_user=True)
def save_lab_run(lab_id, score, detail=None, client_day=None):
    me = C.require_user()
    if lab_id not in LAB_BY_ID:
        return C.fail("That lab doesn't exist.")
    try:
        score = max(0, min(100, int(score)))
    except (TypeError, ValueError):
        return C.fail("The lab score must be a number.")
    if C.rate_limited("lab", 60, 3600):
        return C.fail("That's a lot of lab runs in one hour. Take a short break.")
    clean: dict = {}
    if isinstance(detail, dict):
        for k, v in list(detail.items())[:12]:
            if isinstance(v, (int, float, bool)):
                clean[str(k)[:40]] = v
            elif isinstance(v, str):
                clean[str(k)[:40]] = v[:200]
    first = len(app_tables.lab_runs.search(user=me, lab=lab_id)) == 0
    app_tables.lab_runs.add_row(user=me, lab=lab_id, score=score, detail=clean, created=C.now(), is_demo=False)
    gained = LAB_XP if first else 2
    L.add_xp(me, gained, L.today(client_day))
    return C.ok(first=first, xp_gained=gained, xp=me["xp"])
