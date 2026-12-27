import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import HomeTemplate
from ... import px, state


def _greeting():
    h = window.Date().getHours()
    return "Good morning" if h < 12 else "Good afternoon" if h < 18 else "Good evening"


class Home(HomeTemplate):
    """#home (Operate): the member's dashboard from get_dashboard: rank, XP and streak; today's review with the week
    strip; this week's plan (or an invitation to make one); examinations ready; continue where you left off; programs;
    credentials; case of the day; Honour Roll."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        code, claimed = state.store_get("check_code"), state.store_get("check_claimed")
        if code and code != claimed:  # a readiness check taken before signing in joins the account
            state.call_quiet("claim_check", code)
            state.store_set("check_claimed", code)
        d = state.call("get_dashboard", px.today())
        if d:
            self._draw(d)

    def _draw(self, d):
        me, n = d["me"], self.dom_nodes
        r = me["rank"]
        first = ((state.me() or {}).get("name") or "").split(" ")[0]
        px.set_text(n["greeting"], "%s, %s" % (_greeting(), first) if first else _greeting())
        bits = [me["title"]] if me.get("title") else []
        bits += ["%d of %d drills learned" % (d["learned"], d["total_items"]),
                 "%d of %d modules complete" % (d["modules_done"], d["modules_total"]),
                 state.plural(len(d["credentials"]), "credential")]
        px.set_text(n["sub"], " · ".join(bits))
        px.set_text(n["rank"], r["rank"])
        px.set_text(n["xp"], "%d XP" % me["xp"])
        into = 100 if not r["next_at"] else int(round(100.0 * (me["xp"] - r["floor"]) / (r["next_at"] - r["floor"])))
        self.rank_bar.pct = into
        px.set_text(n["next_rank"], "%d XP to %s" % (r["next_at"] - me["xp"], r["next"]) if r["next"] else "The highest rank")
        px.set_text(n["streak"], state.plural(me["streak"], "day"))
        self._now(d)
        # today's review
        due = d["due"]
        px.set_text(n["due"], due)
        px.set_text(n["due_title"], "Drills due for review today" if due else "You're up to date")
        px.set_text(n["due_text"], "A few minutes of recall keeps it for months." if due
                    else "New drills come due as your memory needs them. Keep going with a module.")
        self.week_panel.items = d["week"]
        self.review_link.visible, self.programs_link.visible = bool(due), not due
        self._plan(d.get("plan"))
        tracks = {t["id"]: t for t in d["tracks"]}
        self.exams_panel.items = [tracks[i] for i in d["ready_exam"] if i in tracks]
        self.exams_panel.visible = bool(d["ready_exam"])
        # continue / up next
        nx = d.get("next")
        self.next_card.visible, self.all_done.visible = bool(nx), not nx
        if nx:
            st = nx["status"]
            n["next_img"].innerHTML = px.fig(nx.get("fig"))
            px.set_text(n["next_title"], nx["title"])
            px.set_text(n["next_where"], "%s · %s · Module %d" % ("Continue" if st["pct"] else "Up next", nx["track"], nx["n"]))
            px.set_text(n["next_summary"], nx["summary"])
            self._step(n["st_read"], st["read"], "Briefing")
            self._step(n["st_drill"], st["learned"] == st["total"], "Drills %d/%d" % (st["learned"], st["total"]))
            self._step(n["st_ch"], st["challenge_passed"], "Challenge")
            go = n["next_go"]
            go.setAttribute("href", "#module/" + nx["id"])
            go.innerHTML = '<i class="ic ic-arrow"></i>' + ("Continue" if st["pct"] else "Begin")
        self.tracks_panel.items = d["tracks"]
        self.creds_panel.items = d["credentials"]
        self.no_creds.visible = not d["credentials"]
        self.creds_panel.visible = bool(d["credentials"])
        c = d["case"]
        self.case_tone.text, self.case_tone.role = px.tone_badge(c["tone"])
        px.set_text(n["case_where"], "%s · %s" % (c["company"], c["year"]))
        px.set_text(n["case_title"], c["title"])
        px.set_text(n["case_summary"], c["summary"])
        n["case_link"].setAttribute("href", "#cases/" + c["id"])
        self._practice(d.get("check"), d.get("loop"), d["desk"])
        self.honour_panel.items = [dict(h, compact=True) for h in d["honour"]]
        self.no_honour.visible = not d["honour"]
        self.honour_panel.visible = bool(d["honour"])

    def _now(self, d):
        """The one next step, beside the member's last deal in 3D (or the example table before the first deal)."""
        n, t, nx = self.dom_nodes, d["table"], d.get("next")
        last, two = t["last"], ("#table", "The Deal Table")
        k = d["desk"]
        if k["due"] or k["none"]:
            text = [state.plural(k["due"], "next step") + " due"] if k["due"] else []
            text += [state.plural(k["none"], "deal") + " without a next step"] if k["none"] else []
            go = ("Your desk first", " and ".join(text) + ".", "#desk", "Open your desk")
        elif t["open"]:
            o = t["open"]
            go = ("You're still at the table with %s" % o["who"], "%s. %s left." % (o["title"], state.plural(o["left"], "move")), "#table/" + o["id"], "Go on")
        elif d["due"]:
            go = ("%s to review" % state.plural(d["due"], "drill"), "A few minutes of recall now keeps them for months.", "#study/review", "Start review")
        elif nx:
            go = (nx["title"], nx["summary"], "#module/" + nx["id"], "Continue" if nx["status"]["pct"] else "Begin")
        else:
            go = ("Choose your next program", "Every program you started is complete.", "#tracks", "Browse programs")
        px.set_text(n["now_title"], go[0])
        px.set_text(n["now_text"], go[1])
        n["now_go"].setAttribute("href", go[2])
        px.set_text(n["now_go"], go[3])
        n["now_note"].hidden = not (last and last["note"])
        if last:
            two = ("#table/" + last["id"], "Look back at your last deal") if not t["open"] else two
            px.set_text(n["now_note"], "Your first question next time: %s" % last["note"] if last["note"] else "")
            px.set_text(n["scene_cap"], "%s: %s" % (last["title"], "you walked away." if not last["deal"] else "you signed at %s$%s against your alternative%s." % (
                "-" if last["you"] < 0 else "+", "{:,}".format(abs(last["you"])), ", nothing left on the table" if not last["left"] else ", with ${:,} left on the table".format(last["left"]))))
            self.deal_scene.set({"terms": [{"name": c["short"], "mine": c["mine"], "them": c["them"], "at": c["got"] if c["got"] is not None else 0, "better": c["better"]} for c in last["cards"]],
                                 "signed": last["deal"], "locked": True})
        else:
            two = ("#table/roastery", "Play your first deal")
            ex = anvil.server.call_s("get_table_example")
            at = ex["presets"]["trade"]
            self.deal_scene.set({"terms": [{"name": x["short"], "mine": x["mine"], "them": x["them"], "at": at[i]} for i, x in enumerate(ex["terms"])], "signed": True, "locked": True})
            px.set_text(n["scene_cap"], "An example deal. Your own last deal takes its place once you have played one.")
        n["now_two"].setAttribute("href", two[0])
        px.set_text(n["now_two"], two[1])
        n["table_val"].hidden = not t["played"]
        px.set_text(n["table_val"], "%d/%d" % (t["played"], t["hands"]))

    def _practice(self, c, lp, k):
        n = self.dom_nodes
        n["check_val"].hidden = not c
        n["desk_val"].hidden = not k["open"]
        if k["open"]:
            px.set_text(n["desk_sub"], "%s without a next step, %d due" % (state.plural(k["none"], "deal"), k["due"]))
            px.set_text(n["desk_val"], "%d open" % k["open"])
        if c:
            n["check_link"].setAttribute("href", "#check/" + c["code"])
            weak = (" · gaps: " + ", ".join(c["weak"])) if c.get("weak") else ""
            px.set_text(n["check_sub"], "%s · %s%s" % (c["band"], px.date(c["created"], "short"), weak))
            px.set_text(n["check_val"], "%d/%d" % (c["score"], c["of"]))
        n["loop_val"].hidden = not lp
        if lp:
            n["loop_link"].setAttribute("href", "#loop/" + lp["id"])
            px.set_text(n["loop_sub"], "%s · %s · average %d%%" % (lp["title"], px.date(lp["finished"], "short"), lp["score"]))
            px.set_text(n["loop_val"], lp["verdict"])

    def _plan(self, p):
        self.plan_card.visible, self.noplan_card.visible = bool(p), not p
        if not p:
            return
        w = p.get("week")
        if w:
            meta = "Week %d of %d · %s" % (w["n"], p["total_weeks"], p["goal_label"])
            if p.get("behind"):
                meta += " · %s behind" % state.plural(p["behind"], "week")
            self.plan_panel.items = w["steps"]
        else:
            meta = "Every step done. Time to aim for the next credential."
            self.plan_panel.items = []
        px.set_text(self.dom_nodes["plan_meta"], meta)

    def _step(self, node, ok, label):
        node.className = "ui-badge good" if ok else "ui-badge"
        node.innerHTML = '<i class="ic ic-%s"></i>' % ("check" if ok else "clock")
        node.appendChild(window.document.createTextNode(label))
