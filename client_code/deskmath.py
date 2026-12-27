"""The Deal Desk's rules and sums, in one place: pure Python without imports from Anvil, so the pages use it in the browser, the
server uses it to clean what it stores, and tools/testing/test_server.py checks it by hand-worked examples.
(No `re` and no type hints on local names: the browser's Python is small.)

    clean_field(name, value)     a value for the stored deal, cut to its limit; None = not a field, or not allowed
    cents(text) / money(c, cur)  "$4,000.50" -> 400050, and back
    proposal(deal, you, carry)   every line of a proposal: three options with tax lines and totals that add up
    warnings(deal, day)          what is wrong with a row on the pipeline, worst first
    hour_plan(deals, day)        the weekly selling hour: five messages, two follow-ups, one ask
    followups(d)                 five polite drafts for no reply after a quote
    pattern(reviews)             counts of why deals were won and lost; nothing before ten reviews
Dates are "YYYY-MM-DD" text. Amounts are whole cents, so nothing is lost in rounding.
"""
import datetime

STAGES = [("lead", "Lead"), ("talk", "Talking"), ("sent", "Proposal sent"), ("neg", "Negotiating"), ("won", "Won"), ("lost", "Lost")]
STAGE_NAME = dict(STAGES)
CLOSED = ("won", "lost")
OPEN_FREE, OPEN_PAID, CLOSED_MAX, WALK_MAX = 10, 30, 300, 400
QUIET_DAYS, PATTERN_FROM = 21, 10

WHY = [("price", "Price or budget"), ("fit", "What I offered fitted, or didn't"), ("trust", "They knew me or someone who did, or didn't"), ("timing", "Timing"),
       ("rival", "Another supplier"), ("nothing", "They decided to do nothing"), ("other", "Something else")]
SOURCE = [("referral", "Someone recommended me"), ("client", "An existing client"), ("cold", "I wrote or called first"), ("walkin", "I walked in"),
          ("inbound", "They found me"), ("event", "An event or a group"), ("other", "Somewhere else")]
ENUMS = {"stage": [k for k, _n in STAGES], "why": [""] + [k for k, _n in WHY], "source": [""] + [k for k, _n in SOURCE], "best": ["", "1", "2", "3"]}

# Details several tools need. With "carry" on they are typed once; without it a tool keeps its own copy as "<tool>.<name>".
SHARED = {"client": 80, "contact": 80, "work": 120, "price": 20, "problem": 1200, "outcome": 1200}
TOOLS = ("proposal", "practise", "follow")
FIELDS = {"stage": 10, "next": 160, "next_on": 10, "sent_on": 10, "note": 2000, "closed_on": 10,
          "title": 120, "measure": 400, "start": 160, "best": 1, "deposit": 6, "days": 4, "valid": 4, "terms": 1500,
          "o1_name": 60, "o2_name": 60, "o3_name": 60, "o1_what": 1000, "o2_what": 1000, "o3_what": 1000, "o1_price": 20, "o2_price": 20, "o3_price": 20,
          "tax1_name": 20, "tax1_rate": 10, "tax2_name": 20, "tax2_rate": 10, "name": 80, "business": 100, "reach": 160, "cur": 4,
          "extra": 80, "extra_cost": 20, "rush_cost": 20, "floor": 20, "c_ok": 400,
          "why": 10, "why_text": 600, "source": 10, "again": 600}
FIELDS.update(SHARED)
FIELDS.update({t + "." + k: n for t in TOOLS for k, n in SHARED.items()})
YOU = {"name": 80, "business": 100, "reach": 160, "cur": 4, "tax1_name": 20, "tax1_rate": 10, "tax2_name": 20, "tax2_rate": 10, "carry": 3, "day_rate": 20,
       "walk_does": 160, "ready": 3}
LONG = ("problem", "outcome", "note", "terms", "o1_what", "o2_what", "o3_what", "why_text", "again", "measure")
WALK = {"places": 3, "owners": 3, "trials": 3, "sold": 3, "learned": 600, "tomorrow": 200}
MAX_CENTS = 100000000000   # one billion


def is_date(s):
    return parse_date(s) is not None


def parse_date(s):
    try:
        y, m, d = [int(x) for x in str(s).split("-")]
        return datetime.date(y, m, d) if 2000 <= y <= 2100 else None
    except (ValueError, TypeError, AttributeError):
        return None


def clean_text(value, limit, multiline=False):
    s = str(value)[:limit * 2].replace("\r\n", "\n").replace("\r", "\n")
    s = "".join(c for c in s if c == "\n" or c == "\t" or ord(c) >= 32)
    if not multiline:
        s = " ".join(s.split())
    return s.strip()[:limit]


def _clean(name, value, limits):
    base = name.split(".")[-1]
    if name not in limits or not isinstance(value, (str, int, float)) or isinstance(value, bool):
        return None
    s = clean_text(value, limits[name], base in LONG)
    if base in ENUMS and limits is FIELDS and s not in ENUMS[base]:
        return None
    if base.endswith("_on") and s and not is_date(s):
        return None
    return s


def clean_field(name, value):
    return _clean(name, value, FIELDS)


def clean_you(name, value):
    s = _clean(name, value, YOU)
    return s if s is None or name not in ("carry", "ready") or s in ("", "yes", "no") else None


def clean_walk(name, value):
    if name not in WALK:
        return None
    if name in ("places", "owners", "trials", "sold"):
        s = clean_text(value, 6)
        if not s:
            return ""
        return str(int(s)) if s.isdigit() and int(s) <= 200 else None
    return clean_text(value, WALK[name], True) if isinstance(value, str) else None


# ------------------------------------------------------------------------------------------- money
def cents(text):
    """Whole cents from what someone typed ("$4,000", "4k", "4.000,50", "1 250.5"), or None if it isn't an amount."""
    s = "".join(c for c in str(text or "")[:40].lower() if c.isdigit() or c in ".,k-")
    k = 1
    if s.endswith("k"):
        s, k = s[:-1], 1000
    if not s or "-" in s or "k" in s or not any(c.isdigit() for c in s):
        return None
    last = max(s.rfind("."), s.rfind(","))
    whole, part = s, ""
    if last >= 0:
        tail = s[last + 1:]
        both = "." in s and "," in s
        # the last mark is a decimal point when both kinds are used, or when one or two digits follow it
        if both or (len(tail) in (1, 2) and s.count(s[last]) == 1):
            whole, part = s[:last], tail
    whole = "".join(c for c in whole if c.isdigit()) or "0"
    if len(part) > 2 or not (part.isdigit() or part == ""):
        return None
    v = (int(whole) * 100 + int((part + "00")[:2])) * k
    return v if v <= MAX_CENTS else None


def money(c, cur="$"):
    """400050 -> "$4,000.50"; whole amounts without cents. A currency written in letters goes behind the number."""
    cur = cur or "$"
    n = abs(int(c))
    s = "{:,}".format(n // 100) + (".%02d" % (n % 100) if n % 100 else "")
    minus = "-" if c < 0 else ""
    return "%s%s %s" % (minus, s, cur) if cur.isalpha() else "%s%s%s" % (minus, cur, s)


def money2(c, cur="$"):
    """Always with cents, for columns that are added up."""
    cur = cur or "$"
    n = abs(int(c))
    s = "%s.%02d" % ("{:,}".format(n // 100), n % 100)
    minus = "-" if c < 0 else ""
    return "%s%s %s" % (minus, s, cur) if cur.isalpha() else "%s%s%s" % (minus, cur, s)


def rate_thousandths(text):
    """A tax rate as thousandths of a percent ("9.975%" -> 9975), or None. From 0 to 100."""
    s = str(text or "")[:20].replace("%", "").replace(",", ".").strip()
    if not s:
        return None
    a, _dot, b = s.partition(".")
    if not (a.isdigit() or a == "") or not (b.isdigit() or b == "") or not (a or b) or len(b) > 3:
        return None
    v = int(a or "0") * 1000 + int((b + "000")[:3])
    return v if v <= 100000 else None


def share(c, thousandths):
    """A percentage of an amount in cents, rounded half up."""
    return (int(c) * thousandths + 50000) // 100000


# ------------------------------------------------------------------------------------------- typed once
def detail(deal, name, tool, carry):
    """What a tool shows for a shared detail: the deal's own when the person lets details carry over, else the tool's copy."""
    own = deal.get("%s.%s" % (tool, name)) or ""
    return (deal.get(name) or own) if carry else own


def key_for(name, tool, carry):
    return name if carry else "%s.%s" % (tool, name)


# ------------------------------------------------------------------------------------------- the proposal
def lines(text):
    return [x.strip().lstrip("-*\u2022 ").strip() for x in str(text or "").split("\n") if x.strip()]


def _int(text, top):
    s = str(text or "").replace("%", "").strip()
    return min(int(s), top) if s.isdigit() and len(s) < 6 else None


def add_up(price, taxes):
    """One option's sum: (tax lines [(label, cents)], total). Each tax is worked out on the price and rounded to the cent."""
    out = [(label, share(price, r)) for label, r in taxes]
    return out, price + sum(x for _l, x in out)


def proposal(deal, you, carry, day):
    def d(name):
        return detail(deal, name, "proposal", carry)

    def both(name):
        return deal.get(name) or you.get(name) or ""
    cur = both("cur") or "$"
    taxes = []
    for i in ("1", "2"):
        r = rate_thousandths(both("tax%s_rate" % i))
        if r:
            pct = ("%d.%03d" % (r // 1000, r % 1000)).rstrip("0").rstrip(".")
            taxes.append(("%s %s%%" % (both("tax%s_name" % i) or "Tax", pct), r))
    deposit = _int(deal.get("deposit"), 100)
    options = []
    for i in (1, 2, 3):
        price = cents(deal.get("o%d_price" % i) or (d("price") if i == 2 else ""))
        what = lines(deal.get("o%d_what" % i))
        name = deal.get("o%d_name" % i) or ""
        if price is None and not what and not name:
            continue
        tl, total = add_up(price or 0, taxes)
        first = share(total, deposit * 1000) if deposit and price else 0
        options.append({"i": i, "name": name or "Option %s" % "ABC"[i - 1], "what": what, "price": price, "taxes": [{"label": a, "cents": b} for a, b in tl], "total": total,
                        "deposit": first, "rest": total - first, "best": deal.get("best") == str(i)})
    start = parse_date(deal.get("sent_on")) or parse_date(day)
    valid = _int(deal.get("valid"), 365)
    until = (start + datetime.timedelta(days=valid)) if start and valid else None
    days = _int(deal.get("days"), 365)
    terms = []
    if deposit:
        terms.append("%d%% when you say yes, the rest when the work is delivered." % deposit if deposit < 100 else "The full amount is paid when you say yes.")
    if days:
        terms.append("Invoices are paid within %d days." % days)
    if deal.get("start"):
        terms.append("Start and dates: %s" % deal["start"])
    terms += lines(deal.get("terms"))
    if until:
        terms.append("This proposal is open until %s." % long_date(until))
    return {"title": deal.get("title") or d("work") or "Proposal", "client": d("client"), "contact": d("contact"), "name": both("name"), "business": both("business"), "reach": both("reach"),
            "date": long_date(start) if start else "", "problem": d("problem"), "outcome": d("outcome"), "measure": deal.get("measure") or "", "options": options, "terms": terms,
            "cur": cur, "taxed": bool(taxes)}


def gaps(p):
    """What a buyer would miss in this proposal, the three most important first."""
    out = []
    if not p["problem"]:
        out.append("Say the problem in their words, before the solution.")
    if not p["outcome"]:
        out.append("Say what will be different for them when the work is done.")
    prices = [o["price"] for o in p["options"] if o["price"]]
    if not prices:
        out.append("Add at least one price.")
    elif len(prices) < 3:
        out.append("With three prices they compare your options with each other. You have %d." % len(prices))
    elif prices != sorted(prices) or len(set(prices)) < 3:
        out.append("The three prices should rise from A to C, or the choice makes no sense.")
    if any(not o["what"] for o in p["options"]):
        out.append("Say what is included in every option.")
    if not any("open until" in t for t in p["terms"]):
        out.append("Say how long the prices are valid.")
    if not p["measure"]:
        out.append("Say how you will both know that it worked.")
    return out[:3]


def as_text(p):
    """The proposal as plain text, for an email."""
    out = [p["title"].upper(), ""]
    who = ", ".join(x for x in (p["contact"], p["client"]) if x)
    by = ", ".join(x for x in (p["name"], p["business"]) if x)
    out += ["For: " + who] if who else []
    out += ["From: " + by] if by else []
    out += [p["reach"]] if p["reach"] else []
    out += [p["date"]] if p["date"] else []
    for head, body in (("THE PROBLEM", p["problem"]), ("WHAT WILL BE DIFFERENT", p["outcome"]), ("HOW WE WILL KNOW", p["measure"])):
        if body:
            out += ["", head, body]
    if p["options"]:
        out += ["", "YOUR OPTIONS"]
    for o in p["options"]:
        out += ["", o["name"] + (" (what I suggest)" if o["best"] else "")]
        out += ["- " + x for x in o["what"]]
        if o["price"] is not None:
            out.append("Price: " + money2(o["price"], p["cur"]))
            for t in o["taxes"]:
                out.append("%s: %s" % (t["label"], money2(t["cents"], p["cur"])))
            if o["taxes"]:
                out.append("Total: " + money2(o["total"], p["cur"]))
            if o["deposit"]:
                out.append("Due when you say yes: %s. Due at the end: %s." % (money2(o["deposit"], p["cur"]), money2(o["rest"], p["cur"])))
    if p["terms"]:
        out += ["", "TERMS"] + ["- " + t for t in p["terms"]]
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------------------------------- dates and the pipeline
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def long_date(d):
    return "%s %d, %d" % (MONTHS[d.month - 1], d.day, d.year)


def days_between(a, b):
    """Days from a to b (texts); None without two dates."""
    x, y = parse_date(a), parse_date(b)
    return (y - x).days if x and y else None


def add_days(day, n):
    d = parse_date(day)
    return (d + datetime.timedelta(days=n)).isoformat() if d else ""


def monday(day):
    d = parse_date(day)
    return (d - datetime.timedelta(days=d.weekday())).isoformat() if d else ""


def _n(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def is_open(deal):
    return (deal.get("stage") or "lead") not in CLOSED


def warnings(deal, day):
    """[(kind, text)]: kind "none" (no next step), "nodate", "late", "today", "quiet", or "ok" with the plain date."""
    if not is_open(deal):
        return []
    out = []
    if not deal.get("next"):
        out.append(("none", "No next step"))
    elif not deal.get("next_on"):
        out.append(("nodate", "The next step has no date"))
    else:
        n = days_between(day, deal["next_on"])
        if n is None:
            out.append(("nodate", "The next step has no date"))
        elif n < 0:
            out.append(("late", "%s late" % _n(-n, "day")))
        else:
            out.append(("today", "Today") if n == 0 else ("ok", "Tomorrow" if n == 1 else "In %d days" % n))
    q = days_between(deal.get("touched") or deal.get("made") or "", day)
    if q is not None and q >= QUIET_DAYS:
        out.append(("quiet", "Quiet for %d days" % q))
    return out


RANK = {"none": 0, "late": 1, "nodate": 2, "today": 3, "ok": 4}


def sort_open(deals, day):
    """Rows without a next step first, then by date."""
    def key(d):
        w = warnings(d, day)
        return (RANK.get(w[0][0], 5) if w else 5, d.get("next_on") or "9999", d.get("client") or "")
    return sorted([d for d in deals if is_open(d)], key=key)


def mid(text):
    """The person's words inside a sentence: "A new website" -> "a new website"; names and short forms stay as typed."""
    first = text.split(" ")[0] if text else ""
    return text[:1].lower() + text[1:] if first in ("A", "An", "The", "Our", "Your", "One", "Two", "Three", "Some", "New") else text


def _who(d):
    return d.get("contact") or d.get("client") or "them"


def hour_plan(deals, day):
    """Eight things for one hour, from the person's own rows. Rules (the page shows them):
    five messages: leads and conversations, the quietest first, then someone new;
    two follow-ups: proposals sent, the longest wait first, then someone from earlier;
    one ask: for a decision (negotiating, then a sent proposal), else a won client for an introduction."""
    live = [d for d in deals if is_open(d)]

    def quiet_first(stages):
        return sorted([d for d in live if (d.get("stage") or "lead") in stages], key=lambda d: d.get("sent_on") or d.get("touched") or d.get("made") or "")
    out = []

    def put(kind, text, deal=None, tab=""):
        k = "%s%d" % (kind[0], len([x for x in out if x["kind"] == kind]) + 1)
        out.append({"k": k, "kind": kind, "text": text[:240], "deal": deal["id"] if deal else "", "tab": tab, "done": False})
    neg, sent, won = quiet_first(("neg",)), quiet_first(("sent",)), [d for d in deals if d.get("stage") == "won"]
    asked = neg[0] if neg else sent[0] if len(sent) > 2 else None
    for d in quiet_first(("lead", "talk"))[:5]:
        put("message", "%s: %s" % (d.get("client") or d.get("work") or "Your lead", d["next"] if d.get("next") else "write to %s and suggest one next step" % _who(d)), d, "deal")
    new = ["Someone new who has the problem you solve: one message about their problem, not about you", "Someone you worked with before: ask what they are busy with now",
           "Someone new: name one thing you noticed about their business", "Someone who liked or answered something of yours: thank them and ask one question",
           "Someone new: ask who deals with this problem in their company"]
    while len([x for x in out if x["kind"] == "message"]) < 5:
        put("message", new[len([x for x in out if x["kind"] == "message"])])
    for d in [x for x in sent if x is not asked][:2]:
        n = days_between(d.get("sent_on") or "", day)
        put("follow-up", "%s: follow up on your proposal%s" % (d.get("client") or d.get("work") or "Your deal", ", sent %s ago" % _n(n, "day") if n and n > 0 else ""), d, "follow")
    old = ["Someone who said \u201cnot now\u201d: ask if now is better", "Someone you met more than a month ago: send one useful thing"]
    while len([x for x in out if x["kind"] == "follow-up"]) < 2:
        put("follow-up", old[len([x for x in out if x["kind"] == "follow-up"])])
    if asked:
        put("ask", "%s: ask %s for a yes, a no, or a date to decide" % (asked.get("client") or asked.get("work") or "Your deal", _who(asked)), asked, "follow")
    elif won:
        d = won[0]
        put("ask", "%s: ask %s who else has the same problem" % (d.get("client") or d.get("work") or "Your client", _who(d)), d, "deal")
    else:
        put("ask", "Ask one happy client or colleague to introduce you to one person")
    return out


# ------------------------------------------------------------------------------------------- no reply after the quote
def followups(d):
    """d = {contact, name, work, price, sent, outcome}: texts, each may be "". Returns five drafts, in the order to send them."""
    who = d.get("contact") or "[their first name]"
    first = who.split(" ")[0] if not who.startswith("[") else who
    me = d.get("name") or "[your name]"
    work = mid(d.get("work") or "[the work]")
    sent = d.get("sent") or "[the date]"
    outcome = (d.get("outcome") or "[what it will change for them]").split("\n")[0].rstrip(".")
    price = d.get("price") or "[your price]"

    def mail(*parts):
        return "Hi %s,\n\n%s\n\n%s" % (first, "\n\n".join(parts), me)
    return [
        {"id": "arrived", "after": 3, "name": "Did it arrive?", "when": "About 3 days after the quote", "why": "Short, easy to answer, no pressure.",
         "subject": "The quote for %s" % work,
         "body": mail("I sent you the quote for %s on %s and want to be sure it arrived." % (work, sent), "Is there anything in it that isn't clear, or that you would like different?")},
        {"id": "useful", "after": 7, "name": "Something useful", "when": "About a week", "why": "Gives before it asks. Only send it when you really have something.",
         "subject": "One thought about %s" % work,
         "body": mail("I kept thinking about what you told me: %s." % outcome, "One thing that could help you whether we work together or not: [one useful idea, link or number].",
                      "If you'd like to talk the quote through, 15 minutes is enough. Would Tuesday or Thursday suit you?")},
        {"id": "smaller", "after": 12, "name": "A smaller first step", "when": "About 12 days", "why": "Changes what they get, not the price of the same work.",
         "subject": "A smaller way to start",
         "body": mail("The quote for %s was %s for everything. If that is a big step to take at once, we could start with one part: [the most useful piece] for [its price]." % (work, price),
                      "You would see how we work together, and you can stop there. Shall I write that version down?")},
        {"id": "decide", "after": 18, "name": "Is it a no, or not now?", "when": "About 18 days", "why": "Makes it easy to say no. A clear no is worth more than silence.",
         "subject": "Yes, no or later?",
         "body": mail("I don't want to keep writing if this has moved down your list, so here is the short version. Which one is it?",
                      "1. Yes, let's talk about the start\n2. Not now, ask me again in [month]\n3. No, we decided something else", "A single number is a fine answer.")},
        {"id": "close", "after": 25, "name": "A friendly close", "when": "About 25 days", "why": "Ends it well and leaves the door open. Then stop writing.",
         "subject": "I'll close the quote for %s" % work,
         "body": mail("I haven't heard back about %s, so I'll take it off my list and you won't get more messages from me about it." % work,
                      "If it comes up again, write to me and I'll check the price and the dates with you. Thank you for considering it, and good luck with the project.")},
    ]


def blanks(text):
    """The [placeholders] still open in a draft."""
    out, i = [], 0
    while True:
        a = text.find("[", i)
        b = text.find("]", a)
        if a < 0 or b < 0:
            return out
        if text[a:b + 1] not in out:
            out.append(text[a:b + 1])
        i = b + 1


# ------------------------------------------------------------------------------------------- won and lost
def reviewed(deal):
    return not is_open(deal) and bool(deal.get("why"))


def pattern(deals):
    """Counts from the reviews. Before PATTERN_FROM reviews only how many there are: fewer would be guessing."""
    rows = [d for d in deals if reviewed(d)]
    out = {"n": len(rows), "need": PATTERN_FROM, "won": len([d for d in rows if d["stage"] == "won"]), "lost_why": [], "won_why": [], "sources": [], "say": ""}
    if len(rows) < PATTERN_FROM:
        return out

    def count(stage):
        got = []
        for k, name in WHY:
            n = len([d for d in rows if d["stage"] == stage and d["why"] == k])
            if n:
                got.append((n, name))
        got.sort(key=lambda x: -x[0])
        return [{"name": name, "n": n} for n, name in got]
    out["lost_why"], out["won_why"] = count("lost"), count("won")
    for k, name in SOURCE:
        mine = [d for d in rows if d.get("source") == k]
        if mine:
            out["sources"].append({"name": name, "n": len(mine), "won": len([d for d in mine if d["stage"] == "won"])})
    out["sources"].sort(key=lambda x: -x["n"])
    top = out["lost_why"]
    lost = len(rows) - out["won"]
    if top and top[0]["n"] >= 3 and (len(top) == 1 or top[0]["n"] > top[1]["n"]):
        out["say"] = "The answer you gave most often for a lost deal is \u201c%s\u201d: %d of %d." % (top[0]["name"], top[0]["n"], lost)
    else:
        out["say"] = "No single reason stands out in the deals you lost."
    return out


def walk_sums(days):
    """The walk-in log added up. days = [{places, owners, trials, sold}] with number texts."""
    out = {"days": len(days)}
    for k in ("places", "owners", "trials", "sold"):   # no generator in the value of a dict comprehension: Skulpt can't compile it
        out[k] = sum([int(d.get(k) or 0) for d in days])
    return out
