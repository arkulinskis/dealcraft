"""Server tests against the strict mock of Anvil (tools/testing/mock).

    python tools/testing/test_server.py          -> prints ALL OK, or the first failure

call(name, ...) runs a server function the way the browser does: by name, with require_user enforced,
and the reply must be JSON (a datetime or a row in a reply fails here, like it would break the page).
Add tests for every new server function: the happy path, bad input, and someone who isn't allowed.
"""
import datetime as dt
import importlib
import json
import os
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_tmp = pathlib.Path(tempfile.mkdtemp())
shutil.copytree(PROJECT / "server_code", _tmp / "app")
for _name in ("redpen.py", "deskmath.py", "clauses.py"):  # client modules the server or a test imports (one package in Anvil)
    shutil.copy(PROJECT / "client_code" / _name, _tmp / "app" / _name)
(_tmp / "app" / "__init__.py").write_text("")
os.environ["ANVIL_APP_YAML"] = str(PROJECT / "anvil.yaml")  # the mock's tables follow the app's own schema
sys.path[:0] = [str(HERE / "mock"), str(_tmp)]
import anvil.server  # noqa: E402
import anvil.users  # noqa: E402
import anvil.secrets  # noqa: E402
anvil.secrets.SECRETS["admin_emails"] = "admin@example.com"  # the App Secret, faked
from anvil.tables import app_tables as T  # noqa: E402

M = {p.stem: importlib.import_module("app." + p.stem) for p in sorted((PROJECT / "server_code").glob("*.py"))}
now = dt.datetime.now(dt.timezone.utc)


def call(name, *args):
    r = anvil.server.call(name, *args)
    json.dumps(r)  # strict: must be JSON-able
    return r


def as_user(row):
    anvil.users.CURRENT[0] = row
    anvil.server.session.use(row.get_id() if row is not None else None)


def denied(name, *args):
    try:
        call(name, *args)
    except anvil.server.PermissionDenied:
        return True
    return False


def ok(r, msg=""):
    assert isinstance(r, dict) and r.get("ok"), (msg, r)
    return r


def bad(r, msg=""):
    assert isinstance(r, dict) and r.get("ok") is False and r.get("error"), (msg, r)
    return r


def person(email, name=None, **kw):
    return T.users.add_row(email=email, enabled=True, signed_up=now, display_name=name, **kw)


# ---------------------------------------------------------------------------------- accounts
admin = person("admin@example.com", "The Admin")
ana = person("ana@example.com", "Ana")
bob = person("bob@example.com")

as_user(None)
assert call("get_me") is None
assert denied("update_profile", "X")
as_user(admin)
assert call("get_me")["is_admin"] is True, "ADMIN_EMAILS become admins on first sign-in"
as_user(ana)
me = call("get_me")
assert me["name"] == "Ana" and me["is_admin"] is False
assert ana["last_seen"] is not None
as_user(bob)
assert call("get_me")["name"] == "", "a name is never made up from the email address"
bad(call("update_profile", " x "))
assert ok(call("update_profile", "  Bob   Stone "))["me"]["name"] == "Bob Stone"

# ---------------------------------------------------------------------------------- feedback
as_user(None)
bad(call("submit_feedback", "bug", "hi"))
ok(call("submit_feedback", "bug", "The button is broken", "guest@example.com", {"page": "#home", "evil": "x" * 9999}))
fb = T.feedback.search()[0]
assert fb["name"] == "Guest" and fb["email"] == "guest@example.com" and "evil" not in fb["context"] and fb["status"] == "new"
for i in range(4):
    ok(call("submit_feedback", "idea", "Idea number %d" % i))
bad(call("submit_feedback", "idea", "One too many this hour"), "rate limit")
as_user(ana)
ok(call("submit_feedback", "nonsense-kind", "Signed-in feedback"))
assert T.feedback.get(message="Signed-in feedback")["kind"] == "other"
assert denied("list_feedback")
as_user(admin)
lst = call("list_feedback")
assert lst["counts"]["new"] == 6 and len(lst["items"]) == 6
fid = lst["items"][0]["id"]
ok(call("set_feedback_status", fid, "done", "Fixed it"))
assert call("list_feedback", "done")["items"][0]["note"] == "Fixed it"
bad(call("set_feedback_status", fid, "weird"))
bad(call("set_feedback_status", "nope", "done"))
ok(call("delete_feedback", fid))
assert len(call("list_feedback")["items"]) == 5

# ---------------------------------------------------------------------------------- admin
as_user(ana)
for fn, args in [("admin_overview", ()), ("list_users", ()), ("set_admin", (bob.get_id(), True)), ("demo_load", ()), ("demo_remove", ())]:
    assert denied(fn, *args), fn
as_user(admin)
ov = call("admin_overview")
assert ov["users"] == 3 and ov["admins"] == 1 and ov["feedback_new"] == 5 and ov["learners"] == 0
assert len(call("list_users")["users"]) == 3 and len(call("list_users", "bob")["users"]) == 1
ok(call("set_admin", bob.get_id(), True))
assert bob["is_admin"] is True
bad(call("set_admin", admin.get_id(), False), "can't remove your own admin")
ok(call("set_enabled", bob.get_id(), False))
assert bob["enabled"] is False
bad(call("set_enabled", admin.get_id(), False))
ok(call("set_enabled", bob.get_id(), True))
ok(call("set_admin", bob.get_id(), False))
assert bob["is_admin"] is False

# ---------------------------------------------------------------------------------- demo data
K = M["Curriculum"]
as_user(None)
hon = call("get_honour_roll")
assert M["DemoData"].state() == "loaded", "demo loads on first visit"
assert len(hon["items"]) == 5 and all(i["demo"] for i in hon["items"])
as_user(admin)
ok(call("demo_remove"))
assert M["DemoData"].state() == "removed" and not T.users.search(is_demo=True) and not T.credentials.search()
as_user(None)
call("get_honour_roll")
assert M["DemoData"].state() == "removed", "removed demo data doesn't come back by itself"
as_user(admin)
ok(call("demo_load"))
n_creds = len(T.credentials.search())
ok(call("demo_load"))
assert len(T.credentials.search()) == n_creds, "reloading replaces the demo instead of doubling it"
assert call("get_credential", M["DemoData"].FELLOW_CODE)["title"] == "Certified Dealmaker"

# ---------------------------------------------------------------------------------- curriculum (public)
assert len(K.TRACKS) == 8 and len(K.MODULES) == 32
for mid, m in K.MODULES.items():
    assert len(m["cards"]) >= 5 and len(m["calls"]) == 3 and len(m["challenge"]["rubric"]) >= 4, mid
    assert all(c in M["content_cases"].CASE_BY_ID for c in m["cases"]), mid
    assert m["fig"] and m["challenge"]["fig"] and len(m["sources"]) >= 2, mid
    assert not m.get("lab") or m["lab"] in M["Labs"].LAB_BY_ID, mid
for t in K.TRACKS:
    assert len(t["capstone"]["rubric"]) >= 4 and t["fig"]
assert len(set(K.CHALLENGES)) == 32 + 8
assert len(K.ITEMS) == 32 * 9
FIRST_LIB = M["content_library"].RESOURCES[0][0]
# Deal Sense Check: 16 statements, one smart move and one red flag per program
CK = M["Check"]
assert len(CK.ITEM_IDS) == 16 and len(set(CK.ITEM_IDS)) == 16
for t in K.TRACKS:
    mine_items = [K.ITEMS[i] for i in CK.ITEM_IDS if K.ITEMS[i]["track"] == t["id"]]
    assert len(mine_items) == 2 and {bool(i["sound"]) for i in mine_items} == {True, False}, t["id"]
# Pitch Clinic: the weak drafts grade D, the model answers A or B, every note has a source
RP, SB = importlib.import_module("app.redpen"), M["Studio"]
assert {b["kind"] for b in SB.BRIEFS} == {"email", "plan"} and len(SB.BRIEF_BY_ID) == len(SB.BRIEFS)
for b in SB.BRIEFS:
    assert b["module"] in K.MODULES, b["id"]
    weak, model = RP.grade(b["kind"], b["start"]), RP.grade(b["kind"], b["model"])
    assert weak["grade"] == "D" and weak["majors"] >= 3, b["id"]
    assert model["grade"] in ("A", "B") and RP.passing(model) and not RP.passing(weak), b["id"]
    for n in weak["notes"] + model["notes"]:
        assert n["source"]["url"].startswith("https://") and n["field_label"], (b["id"], n["id"])
        assert n["module"] is None or n["module"] in K.MODULES, (b["id"], n["module"])
for kind, empty in (("email", "email-empty"), ("plan", "plan-empty")):
    for doc in ({}, None, "junk", RP.blank(kind)):
        r = RP.grade(kind, doc)
        assert r["notes"][0]["id"] == empty and r["grade"] == "D" and r["score"] == 0, (kind, doc)
big = RP.clean("email", {k: "word " * 2000 for k, _l, _h in RP.DOC_FIELDS})
assert set(big) == {k for k, _l, _h in RP.DOC_FIELDS} and all(len(v) <= RP.FIELD_MAX for v in big.values())
assert RP.grade("email", big)["grade"] == "D"
bigp = RP.clean("plan", {"prove": [{"step": "x" * 999, "owner": 7, "evil": "y"}] * 9, "sign": "nope", "extra": [1]})
assert set(bigp) == {"prove", "decide", "sign"} and len(bigp["prove"]) == RP.MAX_CARDS and bigp["sign"] == []
assert len(bigp["prove"][0]["step"]) == RP.CARD_MAX and bigp["prove"][0]["owner"] == "7" and "evil" not in bigp["prove"][0]
wm = SB.BRIEF_BY_ID["warehouse"]["model"]
assert any(n["id"] == "subject-fake" for n in RP.grade("email", dict(wm, subject="Re: your warehouse"))["notes"])
assert any(n["id"] == "ask-demo" for n in RP.grade("email", dict(wm, ask="Can we book a 30 minute demo?"))["notes"])
assert any(n["id"] == "signoff-optout" for n in RP.grade("email", dict(wm, signoff="Maya Chen, Account Executive"))["notes"])
md = RP.to_markdown("plan", "Plan", SB.BRIEF_BY_ID["packline"]["model"], RP.grade("plan", SB.BRIEF_BY_ID["packline"]["model"]), "ask")
assert "## Get to signature" in md and "Red pen: A" in md and "Pitch Clinic" in md
# Interview Day: every pooled challenge exists
for f in M["Loops"].LOOPS.values():
    for _persona, pool in f["rounds"].values():
        assert pool and all(c in K.CHALLENGES for c in pool), pool
# Labs point at real modules that name them
for lab in M["Labs"].LABS:
    assert K.MODULES[lab["module"]].get("lab") == lab["id"], lab["id"]
as_user(None)
cat = call("get_catalog")
assert len(cat["tracks"]) == 8 and "status" not in cat["tracks"][0] and cat["totals"]["items"] == len(K.ITEMS)
tr = ok(call("get_track", "neg"))["track"]
assert tr["code"] == "NEG" and len(tr["modules"]) == 4 and "status" not in tr
bad(call("get_track", "nope"))
mod = ok(call("get_module", "neg-prep"))["module"]
assert mod["briefing"] and mod["sources"] and mod["next"]["id"] == "neg-table" and mod["lab"] == "zopa" and mod["reading"] and "status" not in mod
bad(call("get_module", "nope"))
cs = call("get_cases")["cases"]
assert len(cs) >= 20 and any(c["modules"] for c in cs)
assert all(c["sources"] for c in M["content_cases"].CASES)
case = ok(call("get_case", "dropbox"))["case"]
assert case["story"] and case["sources"] and case["next"]
bad(call("get_case", "nope"))
for fn, args in [("get_dashboard", ()), ("get_study", ("review",)), ("rate_item", ("core-toolkit:c1", True)), ("mark_read", ("core-toolkit",)),
                 ("get_challenge", ("ch-core-toolkit",)), ("submit_challenge", ("ch-core-toolkit", "x" * 50, [True])), ("get_exam", ("core",)),
                 ("submit_exam", ("x", {}, "y", [], True)), ("my_credentials", ()), ("admin_credentials", ()), ("admin_set_revoked", ("x", True)),
                 ("toggle_bookmark", (FIRST_LIB,)), ("save_lab_run", ("zopa", 100)), ("get_plan", ()), ("save_plan", ("founder", 5, "clients")),
                 ("restart_plan", ()), ("reveal_challenge", ("ch-core-toolkit", "x" * 50)), ("reveal_exam", ("x", "y" * 90)), ("save_table_note", ("roastery", "x"))]:
    assert denied(fn, *args), fn
nf = call("get_credential", "DLC-NOPE-0000-AAAAAA")
assert nf["found"] is False

# ---------------------------------------------------------------------------------- learning
as_user(ana)
today = dt.date.today().isoformat()
d = call("get_dashboard", today)
assert d["due"] == 0 and d["next"]["id"] == "core-toolkit" and d["me"]["rank"]["rank"] == "Prospector" and len(d["tracks"]) == 8
assert len(d["honour"]) >= 1 and d["case"]["id"]
st = ok(call("get_study", "core-toolkit", today))
assert len(st["items"]) == len(K.module_items("core-toolkit")) and all(i["box"] is None for i in st["items"])
assert any(i["kind"] == "advice" and "sound" in i for i in st["items"])
bad(call("get_study", "nope"))
bad(call("rate_item", "nope:c1", True))
r1 = ok(call("rate_item", "core-toolkit:c1", True, today))
assert r1["box"] == 1 and r1["due"] > today and not r1["module_completed"]
r2 = ok(call("rate_item", "core-toolkit:c2", False, today))
assert r2["box"] == 0 and r2["due"] == today
assert ok(call("get_study", "review", today))["items"][0]["id"] == "core-toolkit:c2", "a missed card is due today"
ok(call("rate_item", "core-toolkit:c1", False, today))
assert T.card_state.get(user=ana, item="core-toolkit:c1")["lapses"] == 1
bad(call("mark_read", "nope"))
assert ok(call("mark_read", "core-toolkit", today))["first"] is True
assert ok(call("mark_read", "core-toolkit", today))["first"] is False
ch = ok(call("get_challenge", "ch-core-toolkit"))
assert ch["challenge"]["criteria"] >= 4 and "rubric" not in ch["challenge"] and ch["best"] == 0 and ch["module"]["id"] == "core-toolkit"
bad(call("get_challenge", "cap-core"), "capstones are only in exams")
bad(call("submit_challenge", "ch-core-toolkit", "too short", [True]))
low = ok(call("submit_challenge", "ch-core-toolkit", "I would delegate the pricing test and slow down the acquisition.", [True, False, False, False, False], today))
assert low["score"] == 20 and not low["passed"]
assert "model" not in ch["challenge"], "no answers before you write"
bad(call("reveal_challenge", "ch-core-toolkit", "short"))
rv = ok(call("reveal_challenge", "ch-core-toolkit", "I would delegate the pricing test and slow down the acquisition."))
assert rv["model"] and len(rv["rubric"]) >= 4
hi = ok(call("submit_challenge", "ch-core-toolkit", "Pricing test delegated this week; acquisition gets diligence and a board date; commissions wait.", [True, True, True, True, "yes"], today))
assert hi["score"] == 100 and hi["passed"] and not hi["module_completed"], "cards are not all learned yet"
for item in K.module_items("core-toolkit"):
    last = ok(call("rate_item", item, True, today))
assert last["module_completed"] and last["module_title"]
assert T.module_progress.get(user=ana, module="core-toolkit")["completed_at"] is not None
assert ana["xp"] > 0 and ana["streak"] == 1
assert call("get_me")["xp"] == ana["xp"]
d = call("get_dashboard", today)
assert d["modules_done"] == 1 and d["next"]["id"] == "core-icp"
assert ok(call("get_module", "core-toolkit"))["module"]["status"]["complete"]
assert ok(call("get_track", "core"))["track"]["status"]["modules_done"] == 1
assert call("get_dashboard", "1999-01-01")["me"]["xp"] == ana["xp"], "a silly client date falls back to UTC"
as_user(bob)
assert call("get_dashboard", today)["modules_done"] == 0, "progress is per person"

# ---------------------------------------------------------------------------------- exams + credentials
as_user(ana)
locked = ok(call("get_exam", "core"))
assert locked["state"] == "locked" and len(locked["missing"]) == 3
bad(call("get_exam", "nope"))
# complete every Foundations module the quick way (read + challenge + learn all)
for mid in K.TRACK_BY_ID["core"]["modules"]:
    ok(call("mark_read", mid, today))
    ok(call("submit_challenge", K.MODULES[mid]["challenge"]["id"], "A considered answer that covers the main points well.", [True] * 6, today))
    for item in K.module_items(mid):
        ok(call("rate_item", item, True, today))
ex = ok(call("get_exam", "core"))
assert ex["state"] == "ready" and len(ex["items"]) == K.EXAM_ITEMS and "model" not in ex["capstone"] and "rubric" not in ex["capstone"]
assert ok(call("get_exam", "core"))["exam_id"] == ex["exam_id"], "an open exam is reused"
ratings = {i["id"]: True for i in ex["items"]}
as_user(bob)
bad(call("submit_exam", ex["exam_id"], ratings, "x" * 100, [True] * 5, True), "someone else's exam")
as_user(ana)
bad(call("submit_exam", ex["exam_id"], ratings, "x" * 100, [True] * 5, False), "honour code")
bad(call("submit_exam", ex["exam_id"], {}, "x" * 100, [True] * 5, True), "every item rated")
bad(call("submit_exam", ex["exam_id"], ratings, "short", [True] * 5, True), "scenario answer")
half = dict(ratings)
for k in list(half)[:4]:
    half[k] = False
res = ok(call("submit_exam", ex["exam_id"], half, "My plan for the first ninety days covers safety, guidance, the product line and the team." * 2, [True] * 5, True, today))
assert not res["passed"] and res["drill"] == 67 and res["code"] is None
bad(call("submit_exam", ex["exam_id"], ratings, "x" * 100, [True] * 5, True), "already submitted")
assert ok(call("get_exam", "core"))["state"] == "cooldown"
assert T.card_state.get(user=ana, item=list(half)[0])["box"] == 0, "missed exam items go back to box 0"
for r in T.exams.search(user=ana):  # pretend the cooldown has passed
    r["finished"] = r["finished"] - dt.timedelta(hours=1)
ex2 = ok(call("get_exam", "core"))
assert ex2["state"] == "ready" and ex2["exam_id"] != ex["exam_id"]
res = ok(call("submit_exam", ex2["exam_id"], {i["id"]: True for i in ex2["items"]}, "A complete answer to the capstone scenario with priorities and order." * 2, [True] * 5, True, today))
assert res["passed"] and res["code"].startswith("DLC-FND-") and res["fellow"] is None
assert ok(call("get_exam", "core"))["state"] == "certified"
mine = call("my_credentials")
assert len(mine["items"]) == 1 and mine["fellow"]["core"] and not mine["fellow"]["have"]
pub = call("get_credential", res["code"].lower())
assert pub["found"] and pub["holder"] == "Ana" and pub["status"] == "valid" and pub["mine"] and pub["modules"]
assert "email" not in pub
as_user(None)
assert call("get_credential", res["code"])["mine"] is False
# Certified Dealmaker: Foundations + four specialist certificates
for track in ("pro", "sel", "neg"):
    Ex = M["Exams"]
    Ex.issue(ana, track, 90)
assert Ex.maybe_fellow(ana) is None, "three specialist certificates are not enough"
Ex.issue(ana, "ops", 90)
assert Ex.maybe_fellow(ana) is not None and K.user_credentials(ana).get("fellow")
assert Ex.maybe_fellow(ana) is None, "only one fellowship"
# honour roll is opt-in
as_user(ana)
assert all(i["name"] != "Ana" for i in call("get_honour_roll")["items"])
me2 = ok(call("update_profile", "Ana Lima", "Backend engineer", True))["me"]
assert me2["title"] == "Backend engineer" and me2["honour_roll"]
assert any(i["name"] == "Ana Lima" for i in call("get_honour_roll")["items"]), "a holder that equals the start of the email shows the typed name"
LRN = M["Learning"]
assert LRN.holder_name({"user": ana, "holder": "Ana Souza"}) == "Ana Souza", "any other holder name is kept as issued"
# admin: list and revoke
as_user(ana)
assert denied("admin_credentials")
as_user(admin)
lst = call("admin_credentials", "ana")
assert lst["total"] >= 5 and lst["items"][0]["email"] == "ana@example.com"
ok(call("admin_set_revoked", res["code"], True))
assert call("get_credential", res["code"])["status"] == "revoked"
bad(call("admin_set_revoked", "nope", True))
ok(call("admin_set_revoked", res["code"], False))
ov = call("admin_overview")
assert ov["credentials"] >= 5 and ov["attempts"] >= 6 and ov["exams"] == 2 and ov["modules_done"] == 4


# ---------------------------------------------------------------------------------- library, labs, plans
LIB = M["content_library"]
assert len(LIB.RESOURCES) >= 60 and len(LIB.RES_BY_ID) == len(LIB.RESOURCES), "resource ids are unique"
assert all(r[3] in LIB.KINDS and r[4] in ("free", "paid") and r[5].startswith("https://") for r in LIB.RESOURCES)
valid_tracks = {t["id"] for t in K.TRACKS} | {"start"}
assert all(set(r[6]) <= valid_tracks for r in LIB.RESOURCES)
for t in K.TRACKS:
    assert any(t["id"] in r[6] for r in LIB.RESOURCES), "every program has reading: " + t["id"]
as_user(None)
lib = call("get_library")
assert lib["items"] and lib["saved"] == [] and not lib["signed_in"] and len(lib["tracks"]) == 8
as_user(ana)
assert ok(call("toggle_bookmark", FIRST_LIB))["saved"] is True
assert call("get_library")["saved"] == [FIRST_LIB]
assert ok(call("toggle_bookmark", FIRST_LIB))["saved"] is False
bad(call("toggle_bookmark", "nope"))
as_user(bob)
assert call("get_library")["saved"] == [], "reading lists are per person"

as_user(None)
labs = call("get_labs")
assert len(labs["labs"]) == 5 and all(x["best"] is None and x["module_title"] for x in labs["labs"])
assert ok(call("get_lab", "zopa"))["lab"]["track"] == "neg"
bad(call("get_lab", "nope"))
as_user(ana)
xp0 = ana["xp"]
r = ok(call("save_lab_run", "zopa", 100, {"seq": True, "k": 60, "junk": {"nested": 1}}, today))
assert r["first"] and r["xp_gained"] == M["Labs"].LAB_XP and ana["xp"] == xp0 + M["Labs"].LAB_XP
assert T.lab_runs.search(user=ana)[0]["detail"] == {"seq": True, "k": 60}, "only simple values are kept"
assert ok(call("save_lab_run", "zopa", "250"))["first"] is False
assert max(x["score"] for x in T.lab_runs.search(user=ana)) == 100, "scores are capped at 100"
bad(call("save_lab_run", "nope", 100))
bad(call("save_lab_run", "unit", "lots"))
assert ok(call("get_lab", "zopa"))["lab"]["best"] == 100

as_user(bob)
pl = call("get_plan")
assert pl["plan"] is None and pl["schedule"] is None and len(pl["options"]["backgrounds"]) == 5
bad(call("save_plan", "astronaut", 5, "clients"))
bad(call("save_plan", "founder", 7, "clients"))
bad(call("save_plan", "founder", 5, "fame"))
pl = ok(call("save_plan", "founder", 5, "clients", today))
sch = pl["schedule"]
assert pl["plan"]["goal"] == "clients" and sch["total_steps"] == 32 + 8 and sch["done_steps"] == 0 and sch["weeks"][0]["current"]
assert sch["weeks"][0]["steps"][0]["id"] == "core-toolkit" and sch["next"]["id"] == "core-toolkit"
assert all(w["minutes"] <= 5 * 60 or len(w["steps"]) == 1 for w in sch["weeks"]), "weeks fit the hours"
assert sch["warmup"], "warm-up resources for the background"
slow = ok(call("save_plan", "founder", 3, "clients", today))["schedule"]
assert slow["total_weeks"] > sch["total_weeks"], "fewer hours = more weeks"
lead = ok(call("save_plan", "lead", 5, "lead", today))["schedule"]
order = [s["track_id"] for w in lead["weeks"] for s in w["steps"]]
assert order.index("lead") < order.index("pro"), "stepping up to lead starts with the leadership program"
assert call("get_dashboard", today)["plan"]["week"]["n"] == 1
ok(call("restart_plan", today))
as_user(ana)
assert call("get_dashboard", today)["plan"] is None, "plans are per person"
bad(call("restart_plan", today), "no plan yet")
ok(call("save_plan", "sales", 8, "deals", today))
done_plan = call("get_plan")["schedule"]
assert done_plan["done_steps"] >= 5, "progress already made counts (4 modules + the Foundations exam)"

# ---------------------------------------------------------------------------------- the Deal Table
DT = M["DealTables"]
# by hand, the open example (thousands): trade = price $3.20, 14 days, before 7, 12 months, on the menu
#   bakery 3+3+4+7+4 = 21, minus its walk-away 14 = 7; hotel 9+1.5+7.5+1-0.5 = 18.5, minus 12 = 6.5
ex_t = call("get_table_example")
at = ex_t["presets"]["trade"]
assert sum(t["mine"][at[i]] for i, t in enumerate(ex_t["terms"])) - ex_t["walk"] == 7000
assert sum(t["them"][at[i]] for i, t in enumerate(ex_t["terms"])) - ex_t["limit"] == 6500
as_user(None)
anvil.server.session.use("guest-table")
lt = call("get_tables")
assert len(lt["deals"]) == 6 and [x["id"] for x in lt["deals"] if x["guest"]] == ["roastery"] and lt["rules"]
assert ok(call("get_table", "roastery"))["run"] is None and ok(call("get_table", "agency"))["locked"]
bad(call("get_table", "nope")); bad(call("start_table", "agency", "a")); bad(call("start_table", "roastery", "b"))
run = ok(call("start_table", "roastery", "a"))["run"]
d0 = DT.DEAL_BY_ID["roastery"]


def hidden_leaks(r):
    text = json.dumps(r)
    return [a["id"] for a in d0["asks"] if a["id"] not in [x["id"] for x in r["asks"] if x["asked"]] and d0["hands"]["a"]["answers"][a["id"]] in text]


assert not hidden_leaks(run) and "demand" not in json.dumps(run) and "debrief" not in run and not any(t["hidden"] for t in run["terms"])
r = ok(call("table_move", "roastery", "ask", d0["asks"][0]["id"], 0))["run"]
assert r["turn"] == 1 and r["asks"][0]["answer"] and not hidden_leaks(r)
assert ok(call("table_move", "roastery", "ask", d0["asks"][1]["id"], 0))["stale"], "an old page changes nothing"
bad(call("table_move", "roastery", "offer", {"price": 99}, 1)); bad(call("table_move", "roastery", "offer", "x", 1)); bad(call("table_move", "roastery", "steal"))
top = {t["id"]: len(t["options"]) - 1 for t in r["terms"]}
r = ok(call("table_move", "roastery", "offer", top, 1))["run"]
assert r["turn"] == 2 and len(r["offers"]) == 3 and r["offers"][-1]["by"] == "them"
r = ok(call("table_move", "roastery", "accept", None, 2))["run"]
if r["stage"] == "nibble":
    r = ok(call("table_move", "roastery", "nibble", "hold"))["run"]
b = r["debrief"]
assert r["stage"] == "done" and b["deal"] and len(b["cards"]) == 6
pk = b["result_pkg"]
assert b["you"] == sum(c["mine"][pk[c["id"]]] for c in b["cards"]) - b["walk"] and b["them"] == sum(c["them"][pk[c["id"]]] for c in b["cards"]) - b["limit"]
# the played deal joins the account
sid = anvil.server.session
cai = person("cai@example.com")
anvil.users.CURRENT[0] = cai
got = call("get_tables")
assert len(T.deal_runs.search(user=cai)) == 1 and got["deals"][0]["done"]["a"]["gain"] == b["you"] and cai["xp"] > 0
call("get_tables")
assert len(T.deal_runs.search(user=cai)) == 1, "claimed once"
ok(call("save_table_note", "roastery", "What does a late delivery cost you?"))
pl_ = call("get_tables")["played"]
assert len(pl_) == 1 and pl_[0]["left"] == b["left"] and pl_[0]["note"].startswith("What does")
dash = call("get_dashboard", today)["table"]
assert dash["played"] == 1 and dash["last"]["note"].startswith("What does")
r = ok(call("start_table", "roastery", "b"))["run"]
r = ok(call("table_move", "roastery", "walk", None, 0))["run"]
assert r["debrief"]["you"] == 0 and not r["debrief"]["deal"]
as_user(bob)
assert not call("get_tables")["deals"][0]["done"], "deals are per person"
assert denied("save_table_note", "roastery", "x") is False
for did in DT.DEAL_BY_ID:   # every hand can be played to the end by a careful player, and nobody signs below their walk-away
    for hand in ("a", "b"):
        st_ = DT.new_state(did, hand)
        for _n in range(DT.TURNS):
            DT.play_offer(st_, dict(st_["offers"][-1]["pkg"]))
            if st_["stage"] != "play":
                break
        assert all(DT.surplus(DT.DEAL_BY_ID[did], hand, o["pkg"])[1] >= -1e-6 for o in st_["offers"] if o["by"] == "them"), (did, hand)

# ---------------------------------------------------------------------------------- Pitch Clinic (studio docs)
as_user(None)
sb = call("get_studio_briefs")["briefs"]
assert [x["id"] for x in sb] == [b["id"] for b in SB.BRIEFS] and all("model" not in x and x["module_title"] for x in sb)
for fn, args in [("save_studio_doc", (None, "warehouse", {})), ("list_studio_docs", ()), ("get_studio_doc", ("x",)),
                 ("delete_studio_doc", ("x",))]:
    assert denied(fn, *args), fn
as_user(bob)
assert call("list_studio_docs")["items"] == []
bad(call("save_studio_doc", None, "nope", {}), "unknown brief")
bad(call("save_studio_doc", None, "warehouse", SB.BRIEF_BY_ID["warehouse"]["start"]), "the untouched draft")
xp0 = bob["xp"] or 0
weak = dict(SB.BRIEF_BY_ID["warehouse"]["start"], subject="Hello")
r = ok(call("save_studio_doc", None, "warehouse", weak, "My try", today))
assert r["result"]["grade"] in ("C", "D") and r["xp_gained"] == 0 and r["doc"]["brief_data"]["model"]
did = r["doc"]["id"]
r = ok(call("save_studio_doc", did, "warehouse", dict(SB.BRIEF_BY_ID["warehouse"]["model"], evil="x" * 9999), "x" * 500, today))
assert r["doc"]["id"] == did and r["result"]["grade"] in ("A", "B") and r["xp_gained"] == SB.XP_FIRST_B
assert len(r["doc"]["title"]) <= 120 and "evil" not in T.studio_docs.get_by_id(did)["doc"]
assert bob["xp"] == xp0 + SB.XP_FIRST_B
assert ok(call("save_studio_doc", did, "warehouse", SB.BRIEF_BY_ID["warehouse"]["model"], None, today))["xp_gained"] == 0, "XP once"
pid = ok(call("save_studio_doc", None, "packline", SB.BRIEF_BY_ID["packline"]["model"], "Plan", today))["doc"]["id"]
assert T.studio_docs.get_by_id(pid)["kind"] == "plan"
lst = call("list_studio_docs")["items"]
assert len(lst) == 2 and {x["id"] for x in lst} == {did, pid} and "doc" not in lst[0]
assert ok(call("get_studio_doc", did))["doc"]["doc"]["subject"] == SB.BRIEF_BY_ID["warehouse"]["model"]["subject"]
bad(call("get_studio_doc", "nope"))
as_user(ana)
assert call("list_studio_docs")["items"] == [], "docs are per person"
bad(call("get_studio_doc", did), "someone else's doc")
bad(call("delete_studio_doc", did), "someone else's doc")
bad(call("save_studio_doc", did, "warehouse", SB.BRIEF_BY_ID["warehouse"]["model"]), "someone else's doc")
as_user(bob)
ok(call("delete_studio_doc", did))
bad(call("get_studio_doc", did))
assert len(call("list_studio_docs")["items"]) == 1

# ---------------------------------------------------------------------------------- the Deal Desk
import app.deskmath as D  # noqa: E402
_hour = D.hour_plan([{"id": "n1", "stage": "neg", "client": "", "work": "A new menu"}], "2026-12-27")   # the only deal, without a client name
assert len(_hour) == 8 and [x["text"] for x in _hour if x["kind"] == "ask"][0].startswith("A new menu: "), _hour
import app.clauses as CL  # noqa: E402

# sums worked out by hand: 5% and 9.975% of 1,234.56 are 61.728 and 123.14736, each rounded to the cent
assert D.add_up(123456, [("a", 5000), ("b", 9975)]) == ([("a", 6173), ("b", 12315)], 123456 + 6173 + 12315)
assert [D.cents(x) for x in ("$4,000", "4k", "4.000,50", "1 250.5", "-5", "abc", "", "12,5")] == [400000, 400000, 400050, 125050, None, None, None, 1250]
assert D.money(400050) == "$4,000.50" and D.money(400000, "EUR") == "4,000 EUR" and D.rate_thousandths("9.975%") == 9975 and D.rate_thousandths("100.1") is None
pr = D.proposal({"o1_name": "A", "o1_what": "one", "o1_price": "4,000", "o2_what": "- two\n\n- three", "o3_price": "9000", "o3_what": "x", "price": "6,000", "deposit": "50", "valid": "30", "days": "14", "client": "C"},
                {"tax1_name": "GST", "tax1_rate": "5", "tax2_name": "QST", "tax2_rate": "9.975"}, True, "2027-01-10")
o = pr["options"][1]
assert (o["price"], [t["cents"] for t in o["taxes"]], o["total"], o["deposit"], o["rest"]) == (600000, [30000, 59850], 689850, 344925, 344925), o
assert o["what"] == ["two", "three"] and pr["terms"][-1] == "This proposal is open until February 9, 2027." and "Total: $6,898.50" in D.as_text(pr)
assert all(x["deposit"] + x["rest"] == x["total"] == x["price"] + sum(t["cents"] for t in x["taxes"]) for x in pr["options"])
assert D.proposal({"client": "C"}, {}, False, "2027-01-10")["client"] == "", "without consent nothing carries over"
rv = [{"stage": "lost", "why": "price", "source": "cold"}] * 6 + [{"stage": "won", "why": "trust", "source": "referral"}] * 3
assert D.pattern(rv)["lost_why"] == [] and D.pattern(rv)["n"] == 9, "nine reviews are too few"
pt = D.pattern(rv + [{"stage": "won", "why": "fit", "source": "cold"}, {"stage": "won"}])
assert pt["n"] == 10 and pt["won"] == 4 and pt["lost_why"] == [{"name": "Price or budget", "n": 6}] and pt["sources"][0] == {"name": "I wrote or called first", "n": 7, "won": 1}
assert len(D.followups({})) == 5 and "[their first name]" in D.blanks(D.followups({})[0]["body"]) and D.blanks(D.followups({"contact": "Ana Ruiz", "name": "Sam", "work": "a site", "sent": "May 2"})[0]["body"]) == []
sc = CL.scan("The Supplier shall indemnify the Client. The invoice is due 90 days after receipt. The sky is blue.")
assert {"indemnity", "late"} <= {f["id"] for f in sc["found"]} and all("sky" not in f["sentence"] for f in sc["found"]), sc
assert CL.scan("Hello there. Nothing to see in this text.")["found"] == []

DAY = dt.date.today().isoformat()
DESK = [("get_desk",), ("get_desk_deal", "x"), ("add_desk_deal", {"client": "x"}, "c1"), ("save_desk_deal", "x", {"client": "y"}), ("delete_desk_deal", "x"), ("save_desk_you", {"name": "x"}), ("plan_desk_hour",),
        ("tick_desk_hour", "m1", True, DAY), ("get_walk_log",), ("save_walk_day", DAY, {"places": "1"}), ("delete_walk_day", "x"), ("export_desk",), ("erase_desk",), ("get_walkin_draft",), ("save_walkin_case", {}, True)]
as_user(None)
assert all(denied(*c) for c in DESK), [c[0] for c in DESK if not denied(*c)]
as_user(ana)
assert denied("get_walkin_draft") and denied("save_walkin_case", {}, True), "the case is for admins"
one = ok(call("add_desk_deal", {"client": "Larch", "price": "6,000"}, "cid1", DAY))["deal"]
assert ok(call("add_desk_deal", {"client": "Larch", "price": "6,000"}, "cid1", DAY))["deal"]["id"] == one["id"] and len(call("get_desk")["deals"]) == 1, "the same click twice"
bad(call("add_desk_deal", {"price": "5"}, "cid2")); bad(call("add_desk_deal", {"client": "x", "hack": "1"}, "cid3")); bad(call("add_desk_deal", {"client": "x"}, None)); bad(call("add_desk_deal", "x", "cid4"))
bad(call("save_desk_deal", one["id"], {"stage": "king"})); bad(call("save_desk_deal", one["id"], {"next_on": "2027-02-30"})); bad(call("save_desk_deal", one["id"], {}))
s = ok(call("save_desk_deal", one["id"], {"client": "x" * 81, "note": "n" * 2001}, {"client": "Larch"}))["deal"]
assert len(s["client"]) == 80 and len(s["note"]) == 2000, "capped"
# two windows: different fields both stay, the same field comes back as a conflict and isn't overwritten
ok(call("save_desk_deal", one["id"], {"next": "Call"}, {"next": ""}))
r = ok(call("save_desk_deal", one["id"], {"next": "Write", "contact": "Marta"}, {"next": "", "contact": ""}))
assert r["conflict"] == {"next": "Call"} and r["deal"]["next"] == "Call" and r["deal"]["contact"] == "Marta"
assert ok(call("save_desk_deal", one["id"], {"next": "Write"}, {"next": "Call"}))["deal"]["next"] == "Write"
as_user(bob)
for c in (("get_desk_deal", one["id"]), ("save_desk_deal", one["id"], {"client": "mine"})):
    bad(call(*c), "someone else's deal")
call("delete_desk_deal", one["id"]); call("delete_walk_day", one["id"])
assert call("get_desk")["deals"] == []
as_user(ana)
assert ok(call("get_desk_deal", one["id"]))["deal"]["contact"] == "Marta", "another member can't delete it"
_gate = M["Lifetime"].unlocked
M["Lifetime"].unlocked = lambda u: False   # as when the payment gate is on and nobody has paid
for i in range(9):
    ok(call("add_desk_deal", {"client": "D%d" % i}, "n%d" % i))
bad(call("add_desk_deal", {"client": "eleven"}, "n10"), "ten open deals"); assert call("get_desk")["limit"] == 10
lost = ok(call("save_desk_deal", one["id"], {"stage": "lost"}, {"stage": "lead"}))["deal"]
assert lost["closed_on"] == DAY or lost["closed_on"]
ok(call("add_desk_deal", {"client": "ten again"}, "n11")); bad(call("save_desk_deal", one["id"], {"stage": "lead"}, {"stage": "lost"}), "no room to reopen")
M["Lifetime"].unlocked = _gate
h = ok(call("plan_desk_hour"))["hour"]
assert [x["kind"] for x in h["items"]] == ["message"] * 5 + ["follow-up"] * 2 + ["ask"]
h2 = ok(call("tick_desk_hour", h["items"][0]["k"], True, h["week"]))["hour"]
assert h2["items"][0]["done"] and ok(call("plan_desk_hour"))["hour"]["items"][0]["done"], "a tick stays when the list is filled again"
bad(call("tick_desk_hour", "zz", True, h["week"])); bad(call("tick_desk_hour", "m1", True, "2020-01-06"))
ok(call("save_walk_day", DAY, {"places": "4", "learned": "x" * 601})); bad(call("save_walk_day", DAY, {"places": "201"})); bad(call("save_walk_day", "nope", {"places": "1"}))
r = ok(call("save_walk_day", DAY, {"places": "9", "owners": "2"}, {"places": "3"}))
assert r["conflict"] == {"places": "4"} and r["day"]["owners"] == "2" and len(r["day"]["learned"]) == 600
assert call("get_walk_log")["sums"] == {"places": 4, "owners": 2, "trials": 0, "sold": 0, "days": 1}
ok(call("save_desk_you", {"name": "=cmd", "carry": "yes"})); bad(call("save_desk_you", {"carry": "maybe"})); bad(call("save_desk_you", {"is_admin": "1"}))
ok(call("save_desk_deal", lost["id"], {"why_text": "=1+1"}))
ex = ok(call("export_desk"))
assert "'=1+1" in ex["csv"] and len(json.loads(ex["json"])["deals"]) == 11
# your own buyer: both hands can be played from the person's numbers, in their currency
bad(call("start_table", "own", "a", {"price": "0"})); bad(call("start_table", "own", "a", {"price": "10,000,001"}))
assert call("get_table", "own").get("setup"), "no numbers yet"
run = ok(call("start_table", "own", "a", {"work": "w" * 90, "price": "900", "cur": "EUR", "extra": "A training", "extra_cost": "40", "rush_cost": "60"}))["run"]
assert run["deal"]["cur"] == "EUR" and run["deal"]["walk"] == 765 and "720 EUR (20% off)" in run["terms"][0]["options"], run["terms"][0]
run = ok(call("table_move", "own", "walk", None, run["turn"]))["run"]
assert run["stage"] == "done" and ok(call("start_table", "own", "b"))["run"]["hand"] == "b"
as_user(bob)
assert call("get_table", "own").get("setup"), "own numbers are per person"
as_user(None)
assert call("get_walkin_case") is None
as_user(admin)
ok(call("save_walkin_case", {"title": "T", "setup": "S", "days": "d" * 12001}, False)); assert call("get_walkin_case") is None, "hidden until shown"
bad(call("save_walkin_case", {"title": "T"}, True)); assert len(call("get_walkin_draft")["case"]["days"]) == 12000
ok(call("save_walkin_case", {"title": "T", "setup": "S", "days": "D"}, True)); as_user(None); assert call("get_walkin_case")["title"] == "T"
as_user(admin); ok(call("save_walkin_case", {"title": "", "setup": "", "days": ""}, False))
as_user(ana)
assert call("get_dashboard")["desk"]["open"] == 10
ok(call("erase_desk")); assert call("get_desk")["deals"] == [] and call("get_walk_log")["days"] == [] and call("get_desk")["you"] == {} and call("get_table", "own").get("setup")

# ---------------------------------------------------------------------------------- Privacy & Terms
if "legal_server" in M:
    as_user(ana)
    st = call("legal_state")
    assert st["signedIn"] and st["accepted_version"] is None
    ok(call("legal_accept", st["version"], "signup"))
    assert ana["legal_source"] == "signup" and call("legal_state")["accepted_version"] == st["version"]

# ---------------------------------------------------------------------------------- every callable is covered by a permission check
# A callable that changes data without require_user / a C.require_* check is a security hole. List the public ones here.
PUBLIC = {"get_table_example", "get_tables", "get_table", "start_table", "table_move", "log_client_error", "session_ping", "get_me", "submit_feedback", "legal_state", "legal_accept", "get_catalog", "get_track", "get_module", "get_cases",
          "get_case", "get_honour_roll", "get_credential", "get_library", "get_labs", "get_lab",
          "get_check", "reveal_check", "save_check", "get_check_result", "get_studio_briefs",
          "lifetime_status", "lifetime_confirm", "subscription_status", "subscription_confirm", "items_status", "items_checkout", "items_confirm", "get_walkin_case", "recordings_page", "recordings_all", "recording_link", "principle_for", "principles_all",}
for name, (f, need) in sorted(anvil.server.CALLABLES.items()):
    if name in PUBLIC:
        continue
    assert need, "%s is callable by anyone: add require_user=True (or list it in PUBLIC in test_server.py)" % name

print("ALL OK (%d server functions)" % len(anvil.server.CALLABLES))
