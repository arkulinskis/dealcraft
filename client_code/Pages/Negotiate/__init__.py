import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import NegotiateTemplate
from ... import lifetime, px, router, state

PARTS = ["list_part", "brief_part", "play_part", "done_part", "locked_part"]
SIZES = ["nothing", "a little", "something", "a lot"]


_cur: dict = {"cur": "$"}   # the currency of the deal on the page (a person's own deal has its own)


def money(n, sign=False, cur=None):
    cur = cur or _cur["cur"]
    s, minus = "{:,}".format(abs(int(n))), "-" if n < 0 else "+" if sign and n > 0 else ""
    return "%s%s %s" % (minus, s, cur) if cur.isalpha() else "%s%s%s" % (minus, cur, s)


def worth(rough, i):
    """A rough answer about a term in words: what option i is worth to them."""
    s = rough["steps"][i]
    if s < 0:
        return "impossible for them"
    x = s / 3.0 * rough["size"]
    return SIZES[0 if s == 0 else 1 if x < 1.1 else 2 if x < 2.1 else 3]


class Negotiate(NegotiateTemplate):
    """#table: the list of deals. #table/<deal>: briefing, the negotiation, then both sides' cards.
    The rules and every number come from the server (DealTables.py); this page never receives the hidden side before the end.
    Server: get_tables, get_table, start_table, table_move, save_table_note."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.deal_id = args[0] if args else ""
        self.run, self.card, self.pkg, self._busy = {}, {}, {}, False
        self._hand, self._note, self._moved, self.signed_in, self.hands_done = "a", "", set(), False, []
        self.terms_panel.add_event_handler("x-step", self._step)
        self.asks_panel.add_event_handler("x-ask", self._ask)
        state.set_control_attr(self.note_area, "maxlength", "400")
        if self.deal_id:
            self._open()
        else:
            self._list()

    def _show(self, part):
        for p in PARTS:
            getattr(self, p).visible = p == part

    # ---- the list
    def _list(self):
        _cur["cur"] = "$"
        self._show("list_part")
        d = anvil.server.call("get_tables")
        n = self.dom_nodes
        self.rules_panel.items = [{"who": str(i + 1), "text": x} for i, x in enumerate(d["rules"])]
        self.deals_panel.items = [dict(x, signed_in=d["signed_in"]) for x in d["deals"]]
        nxt = next((x for x in d["deals"] if x["open_run"]), None) or \
            next((x for x in d["deals"] if not x["done"] and not x["locked"] and (d["signed_in"] or x["guest"])), d["deals"][0])
        px.set_text(n["first_go"], ("Go on with %s" if nxt["open_run"] else "Play: %s") % nxt["title"])
        n["first_go"].setAttribute("href", "#table/" + nxt["id"])
        rows = d["played"]
        self.played_box.visible = bool(rows)
        if rows:
            clean = sum(1 for r in rows if r["deal"] and r["gain"] >= 0 and not r["left"])
            px.set_text(n["played_text"], "The number to bring down is what was left behind.%s" % (" You signed %s with nothing left on the table." % state.plural(clean, "deal") if clean else ""))
            self.played_panel.items = [{
                "head": "%s, %s hand" % (r["title"], "first" if r["hand"] == "a" else "second"), "tone": "t-good" if r["deal"] and r["gain"] >= 0 and not r["left"] else "",
                "text": ("Signed at %s against your alternative" % money(r["gain"], True, r.get("cur")) if r["deal"] else "Walked away") + (", %s left behind." % money(r["left"], False, r.get("cur")) if r["left"] else ", nothing left behind.") +
                        (" Your question for next time: %s" % r["note"] if r["note"] else ""), "value": px.ago(r["finished"])} for r in rows]
        ex = d["example"]
        at = ex["presets"]["trade"]
        self.list_table.set({"terms": [{"name": t["short"], "mine": t["mine"], "them": t["them"], "at": at[i]} for i, t in enumerate(ex["terms"])],
                             "signed": True, "locked": True})
        px.set_text(n["list_cap"], ex["title"] + ". Teal columns: worth to the bakery. Brass: worth to the hotel. The pieces show a deal both can sign.")

    # ---- one deal
    def _open(self):
        r = anvil.server.call("get_table", self.deal_id)
        n = self.dom_nodes
        if r.get("setup"):   # your own buyer needs your numbers first
            router.replace("deal", state.store_get("own_from") or "draft", "practise")
            router.show()
            return
        if not r.get("ok"):
            self._show("locked_part")
            px.set_text(n["l_title"], "That deal doesn't exist")
            px.set_text(n["l_text"], "It may have been renamed.")
            self.l_join.visible = self.l_offer.visible = False
            return
        self.card, self.signed_in = r["card"], r["signed_in"]
        _cur["cur"], self.unit = self.card.get("cur") or "$", self.card.get("unit") or 1000
        self.hands_done = r.get("hands_done") or []
        self._note = r.get("note") or ""
        px.title(self.card["title"])
        if r["locked"]:
            self._show("locked_part")
            px.set_text(n["l_title"], self.card["title"])
            px.set_text(n["l_text"], "%s %s" % (self.card["setup"], "Create a free account to play it. The first two deals are free for good." if not r["signed_in"] else
                                                "This opponent is part of lifetime access. The first two deals stay free."))
            self.l_join.visible, self.l_offer.visible = not r["signed_in"], r["signed_in"]
            return
        if r["run"]:
            self._draw(r["run"])
        else:
            self._brief("a")

    def _brief(self, hand):
        c, n = self.card, self.dom_nodes
        self._hand = hand
        px.set_text(n["b_title"], c["title"])
        px.set_text(n["b_you"], c["you"])
        px.set_text(n["b_setup"], "%s You will talk to %s (%s)." % (c["setup"], c["who"], c["role"]))
        px.set_text(n["b_alt"], "%s A package worth less than %s to you is worse than walking away." % (c["alternative"], money(c["walk"])))
        n["b_hand"].hidden = hand == "a"
        px.set_text(n["b_hand"], "Second hand: your side is the same, but time has passed on theirs. Ask again before you assume.")
        px.set_text(n["b_module"], "Read first: " + c["module_title"])
        n["b_module"].setAttribute("href", "#module/" + c["module"])
        px.set_text(n["b_note"], "Eight moves, about %d minutes. No clock.%s" % (c["minutes"], "" if self.signed_in else " Your result joins your account if you create one afterwards."))
        px.set_text(n["b_assumed"], c.get("assumed") or "")
        n["b_module"].hidden = bool(c.get("own"))
        mid = [(len(t["options"]) - 1) // 2 for t in c["term_list"]]
        self.brief_table.set({"terms": [{"name": t["short"], "mine": t["mine"], "at": mid[i]} for i, t in enumerate(c["term_list"])], "locked": True})
        self._show("brief_part")

    @handle("start_button", "click")
    def start_button_click(self, **event_args):
        r = state.call("start_table", self.deal_id, self._hand)
        if r:
            self.pkg = {}
            self._draw(r["run"])
            window.scrollTo(0, 0)

    def _draw(self, run, keep=False):
        """Draw the state the server sent. keep = the player's package on the page stays as it is (after a question)."""
        self.run = run
        if run["stage"] == "done":
            self._done()
            return
        theirs = run["offers"][-1]
        ids = [t["id"] for t in run["terms"]]
        if not keep or not self.pkg:
            # your last package if you made one, else everything at your end
            mine = [o for o in run["offers"] if o["by"] == "you"]
            self.pkg = dict(mine[-1]["pkg"]) if mine else {t["id"]: len(t["options"]) - 1 for t in run["terms"]}
        for t in run["terms"]:
            self.pkg.setdefault(t["id"], t["base"])
        self.pkg = {k: self.pkg[k] for k in ids}
        n = self.dom_nodes
        px.set_text(n["p_title"], run["deal"]["title"])
        px.set_text(n["p_moves"], "%s left" % state.plural(run["left"], "move") if run["left"] else "No moves left: sign their offer or walk away")
        self._say(theirs)
        playing = run["stage"] == "play"
        self.offer_box.visible = playing
        self.asks_box.visible = playing
        self.nibble_box.visible = not playing
        self.event_box.visible = bool(run["event"])
        if run["event"]:
            e = run["event"]
            px.set_text(n["ev_line"], "\u201c%s\u201d" % e["line"])
            self.test_button.text = "Ask: " + e["probe"]
            self.test_button.visible = not e["tested"]
            n["ev_reply"].hidden = not e["tested"]
            px.set_text(n["ev_text"], "\u201c%s\u201d" % e["reply"])
            px.set_text(n["ev_kind"], "This limit is real. Their other terms are still open." if e["kind"] == "limit" else "%s. It changes nothing about what they need." % e["name"] if e["kind"] else "")
        if not playing:
            b = run["nibble"]
            px.set_text(n["nb_line"], "\u201c%s\u201d" % b["line"])
            px.set_text(n["nb_cost"], "It would cost you %s." % money(b["cost"]))
            self.nib_trade.text = "Yes, if we also agree on " + b["trade"] if b["trade"] else ""
            self.nib_trade.visible = bool(b["trade"])
        moved = {k for o in run["offers"][-1:] if o["by"] == "them" and len(run["offers"]) > 1 for k in o["pkg"] if o["pkg"][k] != run["offers"][-2]["pkg"][k]}
        self._moved = moved
        titles = {t["id"]: t["name"] for t in run["terms"]}
        known = run["known"]
        self.asks_panel.items = [dict(a, locked=not run["left"], about=self._about(a, titles, known)) for a in run["asks"]]
        self.offer_button.enabled = bool(run["left"])
        px.set_text(n["their_sum"], "Their offer on the table: %s. To you that is %s." % (self._words(theirs["pkg"]), self._above(theirs["mine"])))
        self._package()
        self._show("play_part")

    def _about(self, a, titles, known):
        if not a["asked"]:
            return ""
        if not a["terms"]:
            return "A friendly sentence, and nothing you can use."
        out = []
        for tid in a["terms"]:
            if tid not in titles:
                continue
            k = known[tid]
            t = next(x for x in self.run["terms"] if x["id"] == tid)
            top = max(range(len(k["steps"])), key=lambda i: k["steps"][i])
            out.append("%s: \u201c%s\u201d is worth %s to them" % (titles[tid], t["options"][top], worth(k, top)))
        return ". ".join(out) + "."

    def _words(self, pkg):
        return ", ".join(t["options"][pkg[t["id"]]][:1].lower() + t["options"][pkg[t["id"]]][1:] for t in self.run["terms"])

    def _above(self, x):
        return "%s %s your walk-away" % (money(abs(x)), "above" if x >= 0 else "below")

    def _say(self, o):
        run, n = self.run, self.dom_nodes
        who = run["deal"]["who"]
        px.set_text(n["say_ini"], state.initials(who))
        px.set_text(n["say_who"], "%s, %s" % (who, run["deal"]["role"]))
        if run["stage"] == "nibble":
            px.set_text(n["say_line"], "\u201cWe have a deal.\u201d")
            px.set_text(n["say_moved"], "")
            return
        if len(run["offers"]) == 1:
            px.set_text(n["say_line"], "\u201c%s\u201d" % run["intro"])
            px.set_text(n["say_moved"], "Opening offer: %s." % self._words(o["pkg"]))
            return
        last = run["offers"][-2]
        ch = [t for t in run["terms"] if o["pkg"][t["id"]] != last["pkg"][t["id"]]]
        px.set_text(n["say_line"], "\u201c%s I need %s.\u201d" % ("Close." if len(ch) <= 2 else "That is still far from what I can sign.", ", and ".join("%s: %s" % (t["name"].lower(), t["options"][o["pkg"][t["id"]]][:1].lower() + t["options"][o["pkg"][t["id"]]][1:]) for t in ch)) if ch
                    else "\u201cStill my offer.\u201d")
        px.set_text(n["say_moved"], "They changed %d of %d terms in your last package. The rest they can live with." % (len(ch), len(run["terms"])) if len(ch) < len(run["terms"]) else "They changed every term.")

    def _package(self):
        """Redraw the package: the rows, the table and what it is worth to you."""
        run = self.run
        total = sum(t["mine"][self.pkg[t["id"]]] for t in run["terms"]) - run["deal"]["walk"]
        theirs = run["offers"][-1]["pkg"]
        rows, scene = [], []
        for i, t in enumerate(run["terms"]):
            at, k = self.pkg[t["id"]], run["known"].get(t["id"])
            hint = "To them: %s" % worth(k, at) if k else "They want: %s" % t["options"][theirs[t["id"]]] if t["id"] in self._moved and theirs[t["id"]] != at else ""
            rows.append({"i": i, "name": t["name"], "options": t["options"], "at": at, "value": money(t["mine"][at]), "hint": hint, "hot": t["id"] in self._moved,
                         "locked": run["stage"] != "play" or not run["left"]})
            scene.append({"name": t["short"], "mine": t["mine"], "rough": k, "at": at})
        key = state.focus_key()
        self.terms_panel.items = rows
        state.refocus(self.terms_panel, key)
        self.play_table.set({"terms": scene, "signed": run["stage"] == "nibble", "locked": run["stage"] != "play" or not run["left"]})
        s = self.dom_nodes["sum"]
        px.set_text(s, "Worth %s to you." % self._above(total) if total >= 0 else "Worth %s. Walking away would be better." % self._above(total))
        s.classList.toggle("low", total < 0)

    def _step(self, i, option, **event_args):
        t = self.run["terms"][i]
        if 0 <= option < len(t["options"]):
            self.pkg[t["id"]] = option
            self._package()

    @handle("play_table", "pick_option")
    def play_table_pick_option(self, term, option, **event_args):
        if self.run["stage"] == "play" and self.run["left"]:
            self._step(term, option)

    # ---- moves
    def _move(self, kind, value=None, keep=False):
        if self._busy:
            return
        self._busy = True
        try:
            r = state.call("table_move", self.deal_id, kind, value, self.run["turn"], px.today())
        finally:
            self._busy = False
        if not r:
            return
        if r.get("xp_gained"):
            state.toast("+%d XP" % r["xp_gained"], "ok")
        self._draw(r["run"], keep=keep)
        if r["run"]["stage"] == "done":
            window.scrollTo(0, 0)

    def _ask(self, id, **event_args):
        self._move("ask", id, keep=True)

    @handle("offer_button", "click")
    def offer_button_click(self, **event_args):
        total = sum(t["mine"][self.pkg[t["id"]]] for t in self.run["terms"]) - self.run["deal"]["walk"]
        if total < 0 and not confirm("This package is worth less to you than walking away. Offer it anyway?", title="Below your walk-away",
                                     buttons=[("Change it", False), ("Offer it", True)]):
            return
        self._move("offer", dict(self.pkg))
        self.dom_nodes["say"].scrollIntoView(px.js({"block": "center", "behavior": "smooth"}))

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        self.pkg = {t["id"]: self.run["offers"][-1]["pkg"][t["id"]] for t in self.run["terms"]}
        self._package()

    @handle("accept_button", "click")
    def accept_button_click(self, **event_args):
        x = self.run["offers"][-1]["mine"]
        if x < 0 and not confirm("Their offer is worth %s less to you than walking away. Sign it anyway?" % money(-x), title="Below your walk-away",
                                 buttons=[("Go back", False), ("Sign it", True)]):
            return
        self._move("accept")

    @handle("walk_button", "click")
    def walk_button_click(self, **event_args):
        if confirm("You leave the table and take your alternative. The deal ends here.", title="Walk away?", buttons=[("Stay", False), ("Walk away", True)]):
            self._move("walk")

    @handle("test_button", "click")
    def test_button_click(self, **event_args):
        self._move("test", self.run["event"]["i"], keep=True)

    @handle("nib_trade", "click")
    def nib_trade_click(self, **event_args):
        self._move("nibble", "trade")

    @handle("nib_hold", "click")
    def nib_hold_click(self, **event_args):
        self._move("nibble", "hold")

    @handle("nib_give", "click")
    def nib_give_click(self, **event_args):
        self._move("nibble", "give")

    # ---- both sides' cards
    def _done(self):
        run, n = self.run, self.dom_nodes
        b, who = run["debrief"], run["deal"]["who"]
        if b["deal"]:
            if b["you"] < 0:
                head = "You signed, and walking away would have been better."
                lead = "This deal is worth %s less to you than your alternative. Your walk-away is only useful if you use it." % money(-b["you"])
            elif not b["left"]:
                head = "You signed, and nothing was left on the table."
                lead = "No other package was better for you without costing %s something. How the total was split is another matter: look at the chart." % who
            else:
                head = "You signed. %s was left on the table." % money(b["left"])
                lead = "There was a package worth %s more to you, and worth at least as much to %s. Nobody would have paid for it." % (money(b["left"]), who)
        elif not b["zone_visible"] and b["zone"]:
            head = "Walking away was right for the terms on the table." if not run["unlocked"] else "No deal, though the new term made one possible."
            lead = "With the terms you could see, no package beat both walk-aways. One more term, which nobody had mentioned, would have made a deal possible."
        else:
            head = "No deal this time."
            lead = "A deal was possible: up to %s above your alternative, with %s still better off." % (money(b["better_you"] or 0), who)
        px.set_text(n["d_head"], head)
        px.set_text(n["d_lead"], lead)
        px.set_text(n["d_you"], money(b["you"], True))
        px.set_text(n["d_them_l"], "%s, above their alternative" % who)
        px.set_text(n["d_them"], money(b["them"], True))
        px.set_text(n["d_left"], money(b["left"]))
        px.set_text(n["d_asks"], "%d of %d" % (b["good_asks"], b["all_asks"]))
        last = run["offers"][-1]["pkg"]
        scene, cards, never = [], [], -20 * self.unit
        for c in b["cards"]:
            at = c["got"] if c["got"] is not None else last[c["id"]]
            scene.append({"name": c["short"], "mine": c["mine"], "them": c["them"], "at": at, "better": c["better"]})
            limit = min(c["them"]) <= never
            say = "%s: worth %s to you and %s to them." % (c["options"][at], money(c["mine"][at]), money(c["them"][at]) if c["them"][at] > never else "impossible")
            if c["better"] is not None and c["better"] != at:
                j = c["better"]
                say += " Better: %s, worth %s to you and %s to them." % (c["options"][j], money(c["mine"][j]), money(c["them"][j]))
            if c["together"] and not limit:
                say += " Here you both wanted the same end."
            if c["hidden"] and not run["unlocked"]:
                say += " This term never came up."
            cards.append({"head": c["name"], "text": say, "tone": "t-good" if c["better"] is not None and c["better"] != at else ""})
        self.done_table.set({"terms": scene, "signed": b["deal"], "locked": True})
        px.set_text(n["d_cap"], "Teal: worth to you. Brass: worth to %s. %s" % (who, "The brass rings show the better package." if b["left"] else "All columns are on one scale."))
        self.cards_panel.items = cards
        m = b["missed"]
        self.missed_box.visible = bool(m)
        if m:
            px.set_text(n["ms_q"], "\u201c%s\u201d" % m["q"])
            px.set_text(n["ms_a"], "%s: \u201c%s\u201d" % (who, m["answer"]))
            px.set_text(n["ms_n"], "It is about: %s.%s" % (", ".join(x[:1].lower() + x[1:] for x in m["terms"]), " Moving only that adds %s to the total for both of you." % money(m["gain"]) if m["gain"] else ""))
        self.habits_panel.items = self._habits(b)
        window.DC.dance(n["dance"], window.JSON.stringify(px.js(b)))
        self._path(b, who)
        self.note_box.visible = self.signed_in
        self.note_area.text = self._note
        hand, both = run["hand"], self.signed_in
        self.other_button.visible = both
        self.other_button.text = "Play the second hand" if hand == "a" else "Back to the first hand"
        self.join_link.visible = not self.signed_in
        px.set_text(n["d_module"], "Read: " + run["deal"]["module_title"])
        n["d_module"].setAttribute("href", "#module/" + run["deal"]["module"])
        if run["deal"].get("own"):   # back to the deal these numbers came from
            px.set_text(n["d_module"], "Back to your deal")
            n["d_module"].setAttribute("href", router.href("deal", state.store_get("own_from") or "draft", "practise"))
        self._show("done_part")
        if b["deal"] and not b["left"] and b["you"] >= 0:
            px.confetti()

    def _path(self, b, who):
        out, run = [], self.run
        for o, p in zip(run["offers"], b["path"]):
            words = ", ".join(c["options"][o["pkg"][c["id"]]][:1].lower() + c["options"][o["pkg"][c["id"]]][1:] for c in b["cards"] if not c["hidden"] or run["unlocked"])
            out.append({"who": "You" if p["by"] == "you" else state.initials(who), "tone": p["by"], "text": words, "value": "you %s, them %s" % (money(p["you"], True), money(p["them"], True) if p["them"] > -20 * self.unit else "impossible")})
        self.path_panel.items = out

    def _habits(self, b):
        m, out = b["moves"], []
        if b["good_asks"] == 0:
            out.append({"tone": "t-bad", "head": "You asked nothing useful", "text": "Every offer was a guess about what they need. Two questions first would have made the other six moves worth more."})
        elif b["good_asks"] >= 3:
            out.append({"tone": "t-good", "head": "You asked before you gave", "text": "%d useful questions. That is where the extra money in a deal comes from." % b["good_asks"]})
        if m["gifts"] >= 2:
            out.append({"tone": "t-bad", "head": "You gave %d times without asking for something back" % m["gifts"], "text": "Tie every step to a step on another term: \u201cif you can do 12 months, we can do 30 days.\u201d"})
        elif m["offers"] >= 2 and m["gifts"] == 0:
            out.append({"tone": "t-good", "head": "You traded", "text": "No package gave something away without another term moving your way or standing still."})
        if m["only_first"] >= 2:
            out.append({"tone": "t-bad", "head": "%d times you moved only the %s" % (m["only_first"], m["first_term"][:1].lower() + m["first_term"][1:]), "text": "On that term every dollar you give is a dollar they get. The other terms are where a deal grows."})
        if m["biggest"] >= 5 * self.unit:
            out.append({"tone": "t-bad" if m["biggest"] >= 8 * self.unit else "", "head": "Your biggest single step was worth %s" % money(m["biggest"]), "text": "Big steps say there is more to come. Smaller ones, each smaller than the last, say you are near your limit."})
        for e in b["events"]:
            real = e["kind"] == "limit"
            out.append({"tone": "t-good" if e["tested"] else "", "head": e["name"], "text": "\u201c%s\u201d %s %s" % (
                e["line"], ("You tested it." if e["tested"] else "You didn't test it. You could have asked: \u201c%s\u201d" % e["probe"]), e["lesson"]), "value": "real" if real else "a tactic"})
        x = b["nibble"]
        if x:
            text = {"hold": "You kept the deal as agreed. They signed, because it was already good for them.", "give": "You gave it away. It cost you %s after the deal was done." % money(x["cost"]),
                    "trade": "You traded it for a step on another term. Fair.", "refused": "They didn't take the trade, so the deal stayed as agreed. Asking cost you nothing."}[x["answer"]]
            out.append({"tone": "t-bad" if x["answer"] == "give" else "t-good", "head": "One more thing, after yes", "text": text, "value": "a nibble"})
        return out

    @handle("note_button", "click")
    def note_button_click(self, **event_args):
        r = state.call("save_table_note", self.deal_id, self.note_area.text or "")
        if r:
            self._note = r["note"]
            state.toast("Kept", "ok")

    @handle("other_button", "click")
    def other_button_click(self, **event_args):
        self._brief("b" if self.run["hand"] == "a" else "a")
        window.scrollTo(0, 0)

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        self._brief(self.run["hand"])
        window.scrollTo(0, 0)

    @handle("l_offer", "click")
    def l_offer_click(self, **event_args):
        lifetime.offer("This opponent")
