import json

from anvil import *
from anvil.js import window

from ._anvil_designer import PrepTemplate
from ... import state

KEY = "prep_deal"
MAX_TERMS = 6
EXAMPLE: dict = {"walk": "14000", "limit": "12000", "terms": [
    {"name": "Price per loaf", "low": "$3.00", "high": "$3.80", "you": "12000", "them": "12000", "same": False},
    {"name": "Payment", "low": "45 days", "high": "Every week", "you": "4000", "them": "2000", "same": False},
    {"name": "Delivery", "low": "Before 5 am", "high": "Before 9 am", "you": "6000", "them": "8000", "same": False},
    {"name": "Contract", "low": "3 months", "high": "12 months", "you": "7000", "them": "1000", "same": False},
    {"name": "Name on the menu", "low": "No", "high": "Yes", "you": "4000", "them": "500", "same": False}]}
EMPTY: dict = {"name": "", "low": "", "high": "", "you": "", "them": "", "same": False}


def num(text):
    """Dollars from what someone typed ("$4,000", "4k"); 0 if it isn't a number."""
    s = str(text or "").lower().replace("$", "").replace(",", "").replace(" ", "")
    k = 1000 if s.endswith("k") else 1
    try:
        v = float(s[:-1] if k > 1 else s) * k
    except ValueError:
        return 0
    return int(round(v)) if 0 <= v <= 1000000000 else 0


def money(n, sign=False):
    return "%s$%s" % ("-" if n < 0 else "+" if sign and n > 0 else "", "{:,}".format(abs(int(round(n)))))


def _split(text):
    """'$3.80' -> ('$', 3.8, '', 2 decimals); None without exactly one plain number."""
    d = [i for i, c in enumerate(text) if c.isdigit()]
    if not d:
        return None
    a, b = d[0], d[-1] + 1
    body = text[a:b].replace(",", "")
    try:
        return text[:a], float(body), text[b:], len(body.split(".")[1]) if "." in body else 0
    except ValueError:
        return None


def option(t, i, n):
    """The name of step i: numbers are filled in between, other steps are described."""
    if i == 0:
        return t["low"] or "Their end"
    if i == n - 1:
        return t["high"] or "Your end"
    a, b = _split(t["low"]), _split(t["high"])
    if a and b and a[0] == b[0] and a[2] == b[2]:
        dec = max(a[3], b[3])
        v = a[1] + (b[1] - a[1]) * i / (n - 1)
        return a[0] + (("%." + str(dec) + "f") % v if dec else "{:,}".format(int(round(v)))) + a[2]
    return "Halfway" if 2 * i == n - 1 else "%d%% of the way to you" % round(100.0 * i / (n - 1))


class Prep(PrepTemplate):
    """#prep "Your own deal": terms, dollar values and walk-aways -> the zone, the trades, three equal packages.
    Everything is computed in the browser (DC.solve in dc-nd.js) and saved only there (UI.store)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.terms_panel.add_event_handler("x-term", self._term)
        self.terms_panel.add_event_handler("x-remove", self._remove)
        self.data: dict = {}
        self._example, self._aside = False, False
        self._at: list = []
        self._ts: list = []
        self._walks = (0, 0)
        for box in (self.walk_box, self.limit_box):
            state.set_control_attr(box, "inputmode", "numeric")
        saved = state.store_get(KEY)
        try:
            d = json.loads(saved) if saved else None
        except ValueError:
            d = None
        self._load(d or EXAMPLE, example=not d)

    def _load(self, d, example=False):
        self.data = {"walk": d["walk"], "limit": d["limit"], "terms": [dict(EMPTY, **t) for t in d["terms"]]}
        self._example = example
        self.walk_box.text, self.limit_box.text = d["walk"], d["limit"]
        self._rows()
        self._solve()

    def _rows(self):
        self.terms_panel.items = [dict(t, i=i) for i, t in enumerate(self.data["terms"])]
        self.add_button.enabled = len(self.data["terms"]) < MAX_TERMS

    def _save(self):
        if self._aside:   # trying things out in the example: your own plan in this browser is left alone
            return
        self._example = False
        state.store_set(KEY, json.dumps(self.data))

    def _term(self, i, values, **event_args):
        if self.data["terms"][i] != values:
            self.data["terms"][i] = values
            self._save()
            self._solve()

    def _remove(self, i, **event_args):
        self.data["terms"].pop(i)
        self._save()
        self._rows()
        self._solve()

    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        self.data["terms"].append(dict(EMPTY))
        self._save()
        self._rows()
        boxes = self.terms_panel.get_components()
        state.focus(getattr(boxes[-1], "name_box"))

    @handle("clear_button", "click")
    def clear_button_click(self, **event_args):
        if (self._aside or not self._example) and not confirm("Your saved plan in this browser is replaced by an empty one.", title="Start an empty plan?", buttons=[("Keep it", False), ("Start empty", True)]):
            return
        self._aside = False
        self._load({"walk": "", "limit": "", "terms": [dict(EMPTY), dict(EMPTY), dict(EMPTY)]})
        self._save()
        self.dom_nodes["example_note"].hidden = True

    @handle("example_button", "click")
    def example_button_click(self, **event_args):
        if self._aside:
            self._aside = False
            self._load(json.loads(state.store_get(KEY)))
        else:
            self._aside = True
            self._load(EXAMPLE, example=True)

    @handle("print_button", "click")
    def print_button_click(self, **event_args):
        window.print()

    @handle("walk_box", "lost_focus")
    @handle("walk_box", "pressed_enter")
    @handle("limit_box", "lost_focus")
    @handle("limit_box", "pressed_enter")
    def _walks_changed(self, **event_args):
        a, b = (self.walk_box.text or "").strip(), (self.limit_box.text or "").strip()
        if (a, b) != (self.data["walk"], self.data["limit"]):
            self.data["walk"], self.data["limit"] = a, b
            self._save()
            self._solve()

    # ---- the plan
    def _solve(self):
        n = self.dom_nodes
        n["example_note"].hidden = not self._example
        self.example_button.visible = self._aside or not self._example
        self.example_button.text = "Back to my plan" if self._aside else "Show the example"
        n["example_note"].textContent = "This is an example, a bakery and a hotel. %s" % (
            "Try things out: your own plan stays as you left it." if self._aside else "Change it, or start with an empty plan.")
        ts = [t for t in self.data["terms"] if t["name"] and (num(t["you"]) or num(t["them"]))]
        ok = len(ts) >= 2
        self.need_box.visible, self.result_box.visible = not ok, ok
        steps = 5 if len(ts) <= 4 else 4 if len(ts) == 5 else 3
        rows: list = []
        for t in ts:
            k = 2 if str(t["low"]).lower() in ("no", "none") or str(t["high"]).lower() in ("no", "none") else steps
            you, them = num(t["you"]), num(t["them"])
            up = [them * i / (k - 1.0) for i in range(k)]
            rows.append({"name": t["name"], "short": t["name"] if len(t["name"]) <= 13 else t["name"][:12].strip() + "\u2026", "mine": [you * i / (k - 1.0) for i in range(k)], "them": up if t["same"] else up[::-1],
                         "options": [option(t, i, k) for i in range(k)]})
        self._ts = rows
        walk, limit = num(self.data["walk"]), num(self.data["limit"])
        self._walks = (walk, limit)
        a, b = sum(num(t["you"]) for t in ts), sum(num(t["them"]) for t in ts)
        n["walk_note"].textContent = "All terms at your end are worth %s to you. Below this figure your alternative is better." % money(a)
        n["limit_note"].textContent = "All terms at their best end are worth %s to them, if your guesses are right." % money(b)
        if not ok:
            self._at = [0] * len(rows)
            if rows:
                self._draw()
            else:
                self.table.set({"terms": [{"name": x, "mine": [0, 1000, 2000], "at": 1} for x in ("Term 1", "Term 2", "Term 3")], "locked": True})
                n["pkg_sum"].textContent = ""
            return
        js = json.dumps(rows)
        r = json.loads(window.DC.solve(js, walk, limit))
        best = r.get("joint") or r.get("close")
        self._at = list(best["pkg"])
        self._draw()
        if r["zone"]:
            n["r_head"].textContent = "A deal is possible"
            n["r_text"].textContent = "%s of %s packages are at least as good as no deal for both of you. The largest total is %s to share: the one on the table above." % (
                "{:,}".format(r["ok"]), "{:,}".format(r["count"]), money(best["you"] + best["them"]))
            hard = json.loads(window.DC.solve(js, walk, limit * 1.25))
            n["r_robust"].textContent = "If they need 25%% more than you think, %s packages still work." % "{:,}".format(hard["ok"]) if hard["zone"] else \
                "Careful: if they need 25% more than you think, no package works. Find out their alternative early."
        else:
            n["r_head"].textContent = "No package works on these numbers"
            miss = " and ".join(x for x in ("%s below your least" % money(-best["you"]) if best["you"] < 0 else "", "%s below theirs" % money(-best["them"]) if best["them"] < 0 else "") if x)
            n["r_text"].textContent = "The closest one is %s. Look for another term they would value, check your guesses, or plan to walk away." % miss
            n["r_robust"].textContent = ""
        self._trades(r)
        three = r.get("three") or []
        self.three_box.visible = len(three) > 1
        if len(three) > 1:
            n["three_head"].textContent = "%s packages to offer together" % ("Three" if len(three) == 3 else "Two")
            self._packs(three)

    def _trades(self, r):
        out, asks = [], []
        for x in sorted(r["trades"], key=lambda x: (x["them"] + 1.0) / (x["you"] + 1.0), reverse=True):
            t = self._ts[x["t"]]
            you, them = x["you"], x["them"]
            if x["same"]:
                out.append({"who": "both", "head": t["name"], "text": "You may both want \u201c%s\u201d. Say so early; it costs nobody anything." % t["options"][-1]})
            elif them > you * 1.1:
                out.append({"who": "give", "tone": "them", "head": t["name"], "text": "Moving to their end costs you %s and is worth %s to them. Offer it, for something in return." % (money(you), money(them))})
            elif you > them * 1.1:
                out.append({"who": "ask", "tone": "you", "head": t["name"], "text": "Your end is worth %s to you and costs them %s. Ask for this one." % (money(you), money(them))})
            else:
                out.append({"who": "split", "head": t["name"], "text": "Worth about the same to both. Moving it only shifts money, so leave it for last."})
        for x in sorted(r["trades"], key=lambda x: x["them"], reverse=True)[:3]:
            t = self._ts[x["t"]]
            asks.append({"text": "\u201cWhat would it change for you if %s were %s instead of %s?\u201d" % (t["name"].lower(), t["options"][-1], t["options"][0]), "value": "guess: %s" % money(x["them"])})
        self.trades_panel.items, self.asks_panel.items = out, asks

    def _packs(self, three):
        doc = window.document
        box = self.dom_nodes["packs"]
        box.innerHTML = ""

        def cell(tag, text, row):
            c = doc.createElement(tag)
            c.textContent = text
            row.appendChild(c)
            return c
        table = doc.createElement("table")
        head = getattr(table, "createTHead")().insertRow()
        cell("td", "", head)
        for i in range(len(three)):
            cell("th", "ABC"[i], head).setAttribute("scope", "col")
        body = getattr(table, "createTBody")()
        for k, t in enumerate(self._ts):
            row = body.insertRow()
            cell("th", t["name"], row).setAttribute("scope", "row")
            for p in three:
                cell("td", t["options"][p["pkg"][k]], row)
        for label, key in (("You, above your least", "you"), ("Them, above their least (guess)", "them")):
            row = body.insertRow()
            row.className = "sum"
            cell("th", label, row).setAttribute("scope", "row")
            for p in three:
                cell("td", money(p[key], True), row)
        box.appendChild(table)

    def _draw(self):
        ts: list = self._ts
        at = self._at
        self.table.set({"terms": [{"name": t["short"], "mine": t["mine"], "them": t["them"], "at": at[i]} for i, t in enumerate(ts)], "locked": False})
        you = sum(t["mine"][at[i]] for i, t in enumerate(ts)) - self._walks[0]
        them = sum(t["them"][at[i]] for i, t in enumerate(ts)) - self._walks[1]
        s = self.dom_nodes["pkg_sum"]
        s.textContent = "%s. You: %s. Them: %s, if your guesses are right." % (", ".join(t["options"][at[i]] for i, t in enumerate(ts)), money(you, True), money(them, True))

    @handle("table", "pick_option")
    def table_pick_option(self, term, option, **event_args):
        if term < len(self._at):
            self._at[term] = option
            self._draw()
