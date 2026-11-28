"""Pitch Clinic (#studio): rule-based margin notes on a cold outreach email or a mutual action plan.

The rules live in client_code/redpen.py (pure Python, shared): the browser marks a draft instantly and "My own" mode
never calls the server. Practice briefs are fictional situations with a weak first draft; members save their rewrite
(save_studio_doc rescores it with the same rules, so a tampered score is ignored) and then see the model answer.
+10 XP the first time a doc earns a B or better.

Table studio_docs: user, kind ("email" | "plan"), brief, title, doc (obj), score, grade, created, updated,
xp_awarded, is_demo. Only the owner can list, open or delete their docs.
"""
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Curriculum as K
from . import redpen

MAX_DOCS = 60
XP_FIRST_B = 10

# Practice briefs: a fictional situation, the first (weak) draft to red-pen, and the model answer (shown only after a
# member saves their version). The weak drafts must grade D and the models A or B (tools/testing/test_server.py checks).
BRIEFS: list = [
    {
        "id": "warehouse", "kind": "email", "module": "pro-outbound", "title": "The new warehouse",
        "situation": "Routewise, a fictional route-planning software firm, sells to food distributors. Last week "
                     "Northfield Fresh, a fictional regional grocery distributor with about 80 trucks serving 140 stores, "
                     "announced a second warehouse in Laval that opens in March. A new site means rebuilding delivery "
                     "routes and store windows at once. Routewise has a similar customer, Belcourt Foods, that cut late "
                     "store deliveries by 14% in the 8 weeks after opening its own new site. A new rep drafted the first "
                     "email to Northfield's head of transport, quickly.",
        "ask": "Rewrite the email so a busy head of transport who has never heard of Routewise reads it to the end and "
               "replies.",
        "start": {
            "subject": "Re: QUICK QUESTION!!!",
            "opener": "Hi, I hope this email finds you well. My name is Kevin and I'm a sales rep at Routewise, the "
                      "industry leading route optimisation platform.",
            "problem": "We help companies leverage AI to optimise everything.",
            "proof": "Lots of happy customers love us.",
            "offer": "Our full platform with an end to end rollout across all your sites.",
            "ask": "Can we book a 30 minute demo this week? Or check our website? Or register for our webinar?",
            "signoff": "Kevin",
        },
        "model": {
            "subject": "Your new Laval warehouse",
            "opener": "Congratulations on the Laval warehouse announced last week. Opening a second site in March "
                      "usually means rebuilding every delivery route at once.",
            "problem": "When stores get new delivery windows, drivers tend to run late for the first few weeks and store "
                       "managers start calling your dispatch team about missed slots.",
            "proof": "Belcourt Foods, a 90-truck grocery distributor in Ontario, cut late store deliveries by 14% in the "
                     "first 8 weeks after their new site opened.",
            "offer": "I can send a one-page route snapshot for the new site, built from your public store list, at no "
                     "cost.",
            "ask": "Would that be useful before the March opening?",
            "signoff": "Maya Chen, Account Executive, Routewise\n410 Rue Saint-Paul, Suite 200, Montreal QC\n"
                       "Not for you? Reply no and I won't write again.",
        },
    },
    {
        "id": "hospital", "kind": "email", "module": "pro-accounts", "title": "The chiller replacement",
        "situation": "Halden Partners, a fictional architecture and engineering consultancy, wants to work with Riverbend "
                     "Health, a fictional group of three hospitals. Riverbend's published 2027 capital plan lists chiller "
                     "replacement at two hospitals, done while both stay open. Last year Halden phased a chiller "
                     "replacement at another hospital across 6 night shutdowns with no operating room cancellations. A "
                     "colleague wrote a first email to Riverbend's director of facilities.",
        "ask": "Rewrite it so the director of facilities sees a firm that understands this project, and has one easy "
               "reason to reply.",
        "start": {
            "subject": "Partnership opportunity for Riverbend Health: innovative engineering solutions for every need",
            "opener": "We are Halden Partners, a world class architecture and engineering firm with 40 years of "
                      "experience. Our team has worked on many projects and we would love to tell you about our services.",
            "problem": "We do mechanical, electrical, structural, architecture, interiors and sustainability.",
            "proof": "We have worked with many hospitals and clients are always happy with our holistic approach.",
            "offer": "We'd like to present our capabilities to your team.",
            "ask": "Do you have time for a one hour presentation next week? I can also send our brochure? Or we could "
                   "meet for coffee?",
            "signoff": "Best regards, Tom Price, Business Development, Halden Partners",
        },
        "model": {
            "subject": "Riverbend's chiller replacement plan",
            "opener": "Your 2027 capital plan lists chiller replacement at St. Anne's and Lakeside, with the work done "
                      "while both hospitals stay open.",
            "problem": "Swapping chillers in a live hospital means keeping operating rooms and pharmacy storage within "
                       "their temperature limits at every cutover, and any slip lands on your facilities team.",
            "proof": "Last year we phased a chiller replacement at Westbrook General across 6 night shutdowns with zero "
                     "operating room cancellations.",
            "offer": "I can share the two-page phasing plan we used there, with the shutdown checklist.",
            "ask": "Would it help your team as you scope the tender?",
            "signoff": "Priya Nair, Principal, Halden Partners Engineering\n1200 Bay Street, Floor 9, Toronto ON\n"
                       "If this isn't useful, reply no and I won't follow up.",
        },
    },
    {
        "id": "packline", "kind": "plan", "module": "sel-committee", "title": "The $180,000 packing line",
        "situation": "Corvane Packaging Systems, a fictional equipment maker, is selling a $180,000 bagging line to Maple "
                     "Hollow Foods, a fictional snack producer. Maple Hollow launches a new product for the back-to-school "
                     "season on 1 August, so the line must be running by 15 July. Dana Ruiz, the plant manager, likes the "
                     "line. Omar Haddad runs procurement and onboards every new supplier. Lise Bergeron, the CFO, approves "
                     "any capital spend over $100,000. Their counsel reviews equipment contracts. The rep's close plan so "
                     "far fits on a sticky note.",
        "ask": "Turn it into a mutual action plan: prove the problem, get to a decision, get to signature, with buyer "
               "owners, buyer reasons and dated proof for every step.",
        "start": {
            "prove": [{"step": "Demo", "owner": "Sam (us)", "why": "", "date": ""}],
            "decide": [{"step": "Send proposal", "owner": "Sam (us)", "why": "Close it this quarter for our forecast",
                        "date": "ASAP"}],
            "sign": [{"step": "Get the contract signed", "owner": "Sam (us)",
                      "why": "Our discount expires at quarter end", "date": "end of quarter"}],
        },
        "model": {
            "prove": [{"step": "Trial run of 2,000 bags of the new snack on Corvane's demo line, against agreed success "
                               "criteria: 60 bags a minute, under 1% seal failures",
                       "owner": "Dana Ruiz (plant manager) + Sam Okafor (us)",
                       "why": "Shows the line hits the speed the launch needs before any money is committed",
                       "date": "Trial 14 April; results signed off by Dana on 18 April"},
                      {"step": "Reference call with a food plant running the same line",
                       "owner": "Marc Tremblay (maintenance supervisor) + Sam Okafor (us)",
                       "why": "Maintenance hears about uptime and spare parts from a peer who runs one",
                       "date": "25 April; call notes shared with Dana"}],
            "decide": [{"step": "Business case review: payback on the line from the new product's margin",
                        "owner": "Lise Bergeron (CFO) + Dana Ruiz (plant manager)",
                        "why": "The CFO approves capital spend over $100,000; this is where the yes happens",
                        "date": "CFO meeting 6 May; signed capex request"}],
            "sign": [{"step": "Procurement review: supplier onboarding, insurance certificate, then the purchase order",
                      "owner": "Omar Haddad (procurement) + Sam Okafor (us)",
                      "why": "Maple Hollow cannot issue a PO to a supplier that isn't onboarded",
                      "date": "Onboarding done 16 May; PO issued 30 May"},
                     {"step": "Legal redlines on the equipment contract and the food safety compliance check",
                      "owner": "Maple Hollow legal counsel + Corvane contracts team",
                      "why": "Their counsel must accept the warranty and liability terms before anyone signs",
                      "date": "Redlines closed 27 May"},
                     {"step": "Install and commissioning slot booked",
                      "owner": "Dana Ruiz (plant manager) + Sam Okafor (us)",
                      "why": "The line must be running by 15 July to make the 1 August back-to-school launch",
                      "date": "Slot confirmed 30 May; installed by 15 July"}],
        },
    },
]
BRIEF_BY_ID = {b["id"]: b for b in BRIEFS}


def brief_public(b, with_model=False):
    m = K.MODULES.get(b["module"])
    out = {"id": b["id"], "kind": b["kind"], "title": b["title"], "situation": b["situation"], "ask": b["ask"],
           "start": b["start"], "module": b["module"], "module_title": m["title"] if m else ""}
    if with_model:
        out["model"] = b["model"]
        out["model_result"] = redpen.grade(b["kind"], b["model"])
    return out


def _doc_public(row, full=False):
    out = {"id": row.get_id(), "kind": row["kind"], "brief": row["brief"], "title": row["title"], "score": int(row["score"] or 0),
           "grade": row["grade"], "updated": C.iso(row["updated"]), "created": C.iso(row["created"])}
    if full:
        out["doc"] = row["doc"]
        b = BRIEF_BY_ID.get(row["brief"])
        out["brief_data"] = brief_public(b, with_model=True) if b else None
    return out


def _own(doc_id, me):
    row = C.row_by_id(app_tables.studio_docs, doc_id)
    if row is None or row["user"] != me:
        return None
    return row


@anvil.server.callable
def get_studio_briefs():
    """Public: the practice briefs (situation, ask, the draft to red-pen), without their model answers."""
    return {"briefs": [brief_public(b) for b in BRIEFS]}


@anvil.server.callable(require_user=True)
def save_studio_doc(doc_id, brief_id, doc, title=None, client_day=None):
    """Save (or update) the member's practice doc for a brief. Rescored here; returns the model answer too."""
    me = C.require_user()
    b = BRIEF_BY_ID.get(brief_id)
    if b is None:
        return C.fail("That practice brief doesn't exist.")
    kind = b["kind"]
    clean = redpen.clean(kind, doc)
    if clean == redpen.clean(kind, b["start"]):
        return C.fail("That's still the company's draft. Rewrite it first, then save.")
    if C.rate_limited("studio_save", 40, 3600):
        return C.fail("That's a lot of saves in one hour. Take a break and come back.")
    result = redpen.grade(kind, clean)
    title = C.text(title, 120) or b["title"]
    row = _own(doc_id, me) if doc_id else None
    if doc_id and row is None:
        return C.fail("That document isn't yours, or it was deleted.")
    if row is None:
        if len(app_tables.studio_docs.search(user=me)) >= MAX_DOCS:
            return C.fail("You have %d saved documents. Delete a few first." % MAX_DOCS)
        row = app_tables.studio_docs.add_row(user=me, kind=kind, brief=brief_id, title=title, doc=clean, score=result["score"],
                                             grade=result["grade"], created=C.now(), updated=C.now(), xp_awarded=False,
                                             is_demo=False)
    else:
        row.update(title=title, doc=clean, score=result["score"], grade=result["grade"], updated=C.now())
    gained = 0
    if redpen.passing(result) and not row["xp_awarded"]:
        from .Learning import add_xp, today
        row["xp_awarded"] = True
        add_xp(me, XP_FIRST_B, today(client_day))
        gained = XP_FIRST_B
    return C.ok(doc=_doc_public(row, full=True), result=result, xp_gained=gained)


@anvil.server.callable(require_user=True)
def list_studio_docs():
    me = C.require_user()
    rows = app_tables.studio_docs.search(tables.order_by("updated", ascending=False), user=me)
    return {"items": [_doc_public(r) for r in rows]}


@anvil.server.callable(require_user=True)
def get_studio_doc(doc_id):
    me = C.require_user()
    row = _own(doc_id, me)
    if row is None:
        return C.fail("That document isn't yours, or it was deleted.")
    return C.ok(doc=_doc_public(row, full=True))


@anvil.server.callable(require_user=True)
def delete_studio_doc(doc_id):
    me = C.require_user()
    row = _own(doc_id, me)
    if row is None:
        return C.fail("That document isn't yours, or it was deleted.")
    row.delete()
    return C.ok()
