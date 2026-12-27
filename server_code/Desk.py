"""The Deal Desk: a member's real deals, the weekly selling hour, the walk-in log and the write-up of the user's own case.

Table desk_items, one row per thing, private to its member:
  user, kind ("deal" | "walk"), key (deal: an id the browser made up, so a double click adds one row; walk: the day),
  open (deal still open), data (the fields in deskmath.FIELDS / WALK, as text), created, updated, is_demo
users.desk (simple object): {"you": details for proposals, "hour": this week's list, "seq": counts writes}

Two windows: a save sends only the fields that changed and what each one was before (base). A field that was changed somewhere
else in the meantime isn't overwritten: it comes back in `conflict` and the page lets the person choose. Everything runs in
@tables.in_transaction, and whatever counts rows writes the member's user row first, so two saves in the same second queue up.
The app never sends a message to anybody, and nobody else (admins included) has a page that shows these rows.
"""
import csv
import io
import json

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Learning as L
from . import Lifetime
from . import deskmath as D

CASE_KEY = "walkin_case"
CASE_FIELDS = {"title": 120, "setup": 2000, "days": 12000, "result": 2000, "lesson": 2000}
GONE = "This deal no longer exists. It may have been deleted in another window."


def _lock(me):
    """The member's own row, read again and written, so everything that counts rows happens one after the other."""
    u = app_tables.users.get_by_id(me.get_id())
    if u is None:   # the account was deleted in this second
        raise anvil.server.PermissionDenied("Please sign in again.")
    d = dict(u["desk"] or {})
    d["seq"] = int(d.get("seq") or 0) + 1
    u["desk"] = d
    return u, d


def _own(me, item_id, kind):
    row = C.row_by_id(app_tables.desk_items, item_id)
    return row if row is not None and row["kind"] == kind and row["user"] == me else None


def _deal(row):
    d = dict(row["data"] or {})
    d["id"] = row.get_id()
    return d


def _rows(me, kind):
    return list(app_tables.desk_items.search(tables.order_by("created", ascending=False), user=me, kind=kind))


def _limit(me):
    return D.OPEN_PAID if Lifetime.unlocked(me) else D.OPEN_FREE


def _full(me, n):
    if n >= D.OPEN_PAID:
        return "That's %d open deals. Close one first: mark it won or lost." % n
    return "Your desk holds %d open deals. Close one first (won or lost), or get room for %d with lifetime access." % (n, D.OPEN_PAID)


def _changes(changes, clean, top=40):
    """The fields a browser sent -> ({name: clean value}, error)."""
    if not isinstance(changes, dict) or not changes or len(changes) > top:
        return None, "Nothing to save."
    out = {}
    for k, v in changes.items():
        s = clean(k, v) if isinstance(k, str) else None
        if s is None:
            return None, "One of the fields isn't valid. Check dates and choices."
        out[k] = s
    return out, None


def _merge(cur, new, base):
    """Put the new values in where nobody else changed them. -> (merged, {field: what is stored now})"""
    out, conflict = dict(cur), {}
    base = base if isinstance(base, dict) else {}
    for k, v in new.items():
        now = cur.get(k) or ""
        if now != v and now != str(base.get(k) or "")[:2000]:
            conflict[k] = now
        else:
            out[k] = v
    return out, conflict


def _you(u):
    return dict((u["desk"] or {}).get("you") or {})


def _hour(d, day):
    h = d.get("hour")
    return h if h and h.get("week") == D.monday(day.isoformat()) else None


# ------------------------------------------------------------------------------------------- reading
@anvil.server.callable(require_user=True)
def get_desk(client_day=None):
    me = C.require_user()
    day = L.today(client_day)
    deals = [_deal(r) for r in _rows(me, "deal")]
    return C.ok(deals=[{k: v for k, v in d.items() if k in ("id", "client", "contact", "work", "price", "stage", "next", "next_on", "sent_on", "touched", "made", "why", "source", "closed_on", "cur", "n")} for d in deals],
                you=_you(me), hour=_hour(me["desk"] or {}, day), pattern=D.pattern(deals), limit=_limit(me), day=day.isoformat())


@anvil.server.callable(require_user=True)
def get_desk_deal(deal_id):
    me = C.require_user()
    row = _own(me, deal_id, "deal")
    if row is None:
        return C.fail(GONE)
    return C.ok(deal=_deal(row), you=_you(me))


def brief(me):
    """For Home: how many deals are open, without a next step, and due. L.today is close enough for a count."""
    rows = [_deal(r) for r in app_tables.desk_items.search(user=me, kind="deal", open=True)]
    day = L.today().isoformat()
    first = [D.warnings(d, day)[0][0] for d in rows]
    return {"open": len(rows), "none": first.count("none"), "due": first.count("late") + first.count("today")}


# ------------------------------------------------------------------------------------------- deals
@anvil.server.callable(require_user=True)
def add_desk_deal(values, cid, client_day=None):
    """A new deal. cid = an id from the browser: the same one twice gives the same deal."""
    me = C.require_user()
    new, err = _changes(values, D.clean_field, 90)
    cid = C.text(cid if isinstance(cid, str) else "", 40)
    if err or not cid:
        return C.fail(err or "Reload the page and try again.")
    if not (new.get("client") or new.get("work")):
        return C.fail("Give the deal a name: the client, or what it is about.")
    if C.rate_limited("desk_add", 120, 3600):
        return C.fail("That's a lot of new deals in one hour. Please try again later.")
    return _add(me, new, cid, L.today(client_day).isoformat(), _limit(me))


@tables.in_transaction
def _add(me, new, cid, day, limit):
    u, _d = _lock(me)
    old = app_tables.desk_items.search(user=u, kind="deal", key=cid)
    if len(old):
        return C.ok(deal=_deal(old[0]))
    new.setdefault("stage", "lead")
    opened = D.is_open(new)
    n = len(app_tables.desk_items.search(user=u, kind="deal", open=opened))
    if opened and n >= limit:
        return C.fail(_full(u, n))
    if not opened and n >= D.CLOSED_MAX:
        return C.fail("Your desk keeps %d closed deals. Download and delete some first." % D.CLOSED_MAX)
    new.update(made=day, touched=day)
    if not opened and not new.get("closed_on"):
        new["closed_on"] = day
    row = app_tables.desk_items.add_row(user=u, kind="deal", key=cid, open=opened, data=new, created=C.now(), updated=C.now(), is_demo=False)
    return C.ok(deal=_deal(row))


@anvil.server.callable(require_user=True)
def save_desk_deal(deal_id, changes, base=None, client_day=None):
    """Save the fields that changed. Fields somebody (another window) changed since `base` come back in conflict, unsaved."""
    me = C.require_user()
    new, err = _changes(changes, D.clean_field)
    if err:
        return C.fail(err)
    return _save(me, deal_id, new, base, L.today(client_day).isoformat(), _limit(me))


@tables.in_transaction
def _save(me, deal_id, new, base, day, limit):
    row = _own(me, deal_id, "deal")
    if row is None:
        return C.fail(GONE)
    cur = dict(row["data"] or {})
    data, conflict = _merge(cur, new, base)
    was, opened = row["open"], D.is_open(data)
    if was != opened:
        u, _d = _lock(me)
        n = len(app_tables.desk_items.search(user=u, kind="deal", open=opened))
        if opened and n >= limit:
            return C.fail(_full(u, n))
        if not opened and n >= D.CLOSED_MAX:
            return C.fail("Your desk keeps %d closed deals. Download and delete some first." % D.CLOSED_MAX)
        data["closed_on"] = "" if opened else day
    if data != cur:
        data["touched"], data["n"] = day, int(cur.get("n") or 0) + 1   # n: a browser with several saves under way keeps the newest answer
        row.update(data=data, open=opened, updated=C.now())
    return C.ok(deal=dict(data, id=row.get_id()), conflict=conflict)


@anvil.server.callable(require_user=True)
def delete_desk_deal(deal_id):
    me = C.require_user()
    return _delete(me, deal_id, "deal")


@tables.in_transaction
def _delete(me, item_id, kind):
    row = _own(me, item_id, kind)
    if row is not None:
        row.delete()
    return C.ok()


@anvil.server.callable(require_user=True)
def save_desk_you(changes, base=None):
    """Your own details for proposals (name, business, tax lines, day rate) and whether details carry over between the tools."""
    me = C.require_user()
    new, err = _changes(changes, D.clean_you)
    if err:
        return C.fail(err)
    return _save_you(me, new, base)


@tables.in_transaction
def _save_you(me, new, base):
    u, d = _lock(me)
    you, conflict = _merge(dict(d.get("you") or {}), new, base)
    d["you"] = you
    u["desk"] = d
    return C.ok(you=you, conflict=conflict)


# ------------------------------------------------------------------------------------------- the weekly selling hour
@anvil.server.callable(require_user=True)
def plan_desk_hour(client_day=None):
    """Make this week's list from the pipeline. What is ticked already stays; the rest is filled again."""
    me = C.require_user()
    return _plan_hour(me, L.today(client_day))


@tables.in_transaction
def _plan_hour(me, day):
    u, d = _lock(me)
    new = D.hour_plan([_deal(r) for r in _rows(u, "deal")], day.isoformat())
    old = _hour(d, day)
    done = {x["k"]: x for x in (old or {}).get("items", []) if x["done"]}
    kept = {(x["kind"], x["deal"]) for x in done.values() if x["deal"]}
    items = []
    for x in new:
        if x["k"] in done:
            items.append(done[x["k"]])
        elif (x["kind"], x["deal"]) in kept:   # this one is ticked further up or down already
            items.append(dict(x, text="One more: someone you haven't written to this month", deal="", tab=""))
        else:
            items.append(x)
    d["hour"] = {"week": D.monday(day.isoformat()), "items": items}
    u["desk"] = d
    return C.ok(hour=d["hour"])


@anvil.server.callable(require_user=True)
def tick_desk_hour(k, done, week, client_day=None):
    """Tick one line. A tick on a deal's line also notes today as the day you were last in touch."""
    me = C.require_user()
    return _tick(me, str(k)[:4], bool(done), str(week)[:10], L.today(client_day))


@tables.in_transaction
def _tick(me, k, done, week, day):
    u, d = _lock(me)
    h = d.get("hour")
    if not h or h["week"] != week:
        return C.fail("This list belongs to another week. Reload the page.")
    items = [dict(x) for x in h["items"]]
    x = next((i for i in items if i["k"] == k), None)
    if x is None:
        return C.fail("That line no longer exists. Reload the page.")
    x["done"] = done
    d["hour"] = {"week": week, "items": items}
    u["desk"] = d
    if done and x["deal"]:
        row = _own(u, x["deal"], "deal")
        if row is not None:
            row.update(data=dict(row["data"], touched=day.isoformat()), updated=C.now())
    return C.ok(hour=d["hour"])


# ------------------------------------------------------------------------------------------- the walk-in log
def _walk(row):
    d = dict(row["data"] or {})
    d.update(id=row.get_id(), day=row["key"])
    return d


@anvil.server.callable(require_user=True)
def get_walk_log():
    me = C.require_user()
    days = sorted([_walk(r) for r in _rows(me, "walk")], key=lambda d: d["day"], reverse=True)
    return C.ok(days=days, sums=D.walk_sums(days), you=_you(me))


@anvil.server.callable(require_user=True)
def save_walk_day(day, changes, base=None):
    """One day of the log. The day is the key, so two windows writing the same day meet in one row."""
    me = C.require_user()
    new, err = _changes(changes, D.clean_walk)
    if err:
        return C.fail("Numbers go from 0 to 200. " + err)
    if not isinstance(day, str) or not D.is_date(day):
        return C.fail("Choose a day first.")
    return _save_walk(me, D.parse_date(day).isoformat(), new, base)


@tables.in_transaction
def _save_walk(me, day, new, base):
    u, _d = _lock(me)
    rows = app_tables.desk_items.search(user=u, kind="walk", key=day)
    if len(rows):
        row = rows[0]
        data, conflict = _merge(dict(row["data"] or {}), new, base)
        row.update(data=data, updated=C.now())
        return C.ok(day=_walk(row), conflict=conflict)
    if len(app_tables.desk_items.search(user=u, kind="walk")) >= D.WALK_MAX:
        return C.fail("The log holds %d days. Download it and delete some first." % D.WALK_MAX)
    row = app_tables.desk_items.add_row(user=u, kind="walk", key=day, open=False, data=new, created=C.now(), updated=C.now(), is_demo=False)
    return C.ok(day=_walk(row), conflict={})


@anvil.server.callable(require_user=True)
def delete_walk_day(item_id):
    return _delete(C.require_user(), item_id, "walk")


# ------------------------------------------------------------------------------------------- your data
def _cell(v):
    """A spreadsheet runs a cell that starts with = + - or @ as a formula: a quote in front keeps it text."""
    s = str(v if v is not None else "")
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t") else s


@anvil.server.callable(require_user=True)
def export_desk():
    """Everything on the desk: a table for a spreadsheet and the complete record as JSON (always free)."""
    me = C.require_user()
    deals = [_deal(r) for r in _rows(me, "deal")]
    cols = ["client", "contact", "work", "price", "stage", "next", "next_on", "sent_on", "made", "touched", "closed_on", "why", "why_text", "source", "again", "note"]
    f = io.StringIO()
    w = csv.writer(f)
    w.writerow(cols)
    for d in deals:
        w.writerow([_cell(d.get(c)) for c in cols])
    own = [{"started": C.iso(r["started"]), "outcome": r["outcome"], "numbers": (r["state"] or {}).get("own"), "note": r["note"] or ""} for r in app_tables.deal_runs.search(user=me, deal="own")]
    full = {"exported": C.iso(C.now()), "you": _you(me), "deals": deals, "walk_in_log": [_walk(r) for r in _rows(me, "walk")],
            "selling_hour": (me["desk"] or {}).get("hour"), "practice_against_your_own_buyer": own}
    return C.ok(csv=f.getvalue(), json=json.dumps(full, indent=1, ensure_ascii=False))


@anvil.server.callable(require_user=True)
def erase_desk():
    """Delete every deal, the walk-in log, the weekly list, your details and the practice runs made from your numbers."""
    return _erase(C.require_user())


@tables.in_transaction
def _erase(me):
    u, d = _lock(me)
    n = 0
    for r in app_tables.desk_items.search(user=u):
        r.delete()
        n += 1
    for r in app_tables.deal_runs.search(user=u, deal="own"):
        r.delete()
    u["desk"] = {"seq": d["seq"]}
    return C.ok(deleted=n)


# ------------------------------------------------------------------------------------------- the user's own case, written by an admin
def _case():
    c = C.get_setting(CASE_KEY) or {}
    return {k: str(c.get(k) or "") for k in CASE_FIELDS}, bool(c.get("shown"))


def case_ready(c):
    return bool(c["title"] and c["setup"] and c["days"])


@anvil.server.callable
def get_walkin_case():
    """The live case for everybody: only when an admin has written it and switched it on. Else None."""
    c, shown = _case()
    return c if shown and case_ready(c) else None


@anvil.server.callable(require_user=True)
def get_walkin_draft():
    C.require_admin()
    c, shown = _case()
    return C.ok(case=c, shown=shown)


@anvil.server.callable(require_user=True)
def save_walkin_case(case, shown):
    C.require_admin()
    if not isinstance(case, dict):
        return C.fail("Nothing to save.")
    c = {k: D.clean_text(case.get(k) or "", n, k != "title") for k, n in CASE_FIELDS.items()}
    if shown and not case_ready(c):
        return C.fail("A title, the start and at least one day are needed before it can be shown.")
    C.set_setting(CASE_KEY, dict(c, shown=bool(shown)))
    return C.ok(case=c, shown=bool(shown))
