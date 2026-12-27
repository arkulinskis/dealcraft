"""Your own buyer at the Deal Table: a deal made from a person's own numbers, in the same shape as content_tables.DEALS, so the one
rules engine (DealTables.py) plays it. The buyer asks for 20% off, one thing for free and a faster date, in the words people use.

spec (cleaned by clean_spec) = {work, buyer, extra, cur, price, floor, extra_cost, rush_cost}: texts, and whole dollars.
Everything is worked out in units of a fiftieth of the price (unit = price / 50 dollars), so 20% is always 10 units and the engine's sizes
("a little", "a lot") mean the same for a $900 job and a $90,000 one.

What the person types decides their own side: the price, their lowest price, what the extra and the faster date cost them.
Two things are assumed, and the page says so (ASSUMED): what being paid early, and an introduction, are worth to them.
Two hands, two buyers: "a" needs the date and asks for the discount out of habit; "b" has a real budget limit this quarter.
"""
from . import deskmath as D

STEPS = [("20% off", 0.20), ("15% off", 0.15), ("10% off", 0.10), ("5% off", 0.05), ("Your full price", 0.0)]
ASSUMED = "Two values are assumed: half of the money at the start is worth 4% of the price to you, 30 days 2%, and an introduction to another client 6%. The rest is what you typed."


def clean_spec(raw):
    """What the browser sent -> (spec, None) or (None, why not). Every text and amount is capped."""
    if not isinstance(raw, dict):
        return None, "Type your price first."
    text = {k: D.clean_text(raw.get(k) or "", n) for k, n in (("work", 80), ("buyer", 60), ("extra", 60), ("cur", 4))}
    price = D.cents(raw.get("price"))
    if not price or price < 5000:
        return None, "Type your price first (at least 50)."
    if price > 1000000000:
        return None, "Practise with a price up to 10 million."
    out = dict(text, price=price // 100)
    for k in ("floor", "extra_cost", "rush_cost"):
        c = D.cents(raw.get(k))
        if raw.get(k) and c is None:
            return None, "One of the amounts isn't a number."
        out[k] = min((c or 0) // 100, out["price"])
    if not out["floor"]:
        out["floor"] = int(out["price"] * 0.85)
    return out, None


def build(s):
    p = s["price"]
    unit = p / 50.0
    cur = s["cur"] or "$"
    work = D.mid(s["work"] or "the work")
    extra = D.mid(s["extra"] or "one extra session")
    who = s["buyer"] or "The buyer"
    xc, rc = s["extra_cost"] / unit, s["rush_cost"] / unit

    def money(x):
        return D.money(int(round(x)) * 100, cur)
    top = 50.0
    terms = [
        {"id": "price", "name": "Price", "short": "Price", "options": [("%s (%s)" % (money(p * (1 - off)), n if off else "full price"), top * (1 - off)) for n, off in STEPS]},
        {"id": "extra", "name": extra[:1].upper() + extra[1:], "short": "Extra", "options": [("Extra for free", -xc), ("Extra at half its cost", -xc / 2.0), ("No extra", 0)]},
        {"id": "date", "name": "Finished", "short": "Date", "options": [("Two weeks earlier", -rc), ("One week earlier", -rc / 2.0), ("On the date you quoted", 0)]},
        {"id": "pay", "name": "Payment", "short": "Payment", "options": [("60 days after the invoice", 0), ("30 days after the invoice", 1), ("Half at the start", 2)]},
        {"id": "intro", "name": "An introduction", "short": "Introduction", "hidden": True, "base": 0, "options": [("None", 0), ("They introduce you to another client", 3)]},
    ]
    asks = [
        {"id": "o-date", "q": "What happens on your side if it's ready on the date I quoted?", "terms": ["date"]},
        {"id": "o-off", "q": "What is the 20% based on?", "terms": ["price"]},
        {"id": "o-pay", "q": "How do invoices get paid at your company?", "terms": ["pay"]},
        {"id": "o-extra", "q": "Who would use %s, and for what?" % extra, "terms": ["extra"]},
        {"id": "o-else", "q": "Who else do you know with this problem?", "terms": ["intro"], "opens": True},
        {"id": "o-happy", "q": "Is our price okay for you?", "terms": []},
    ]
    opening = {"price": 0, "extra": 0, "date": 0, "pay": 0}
    a = {
        "intro": "We like it and we want to go ahead. But it has to be 20%% cheaper, with %s included, and we need it two weeks earlier." % extra,
        "limit": 8, "open": opening,
        "them": {"price": [10, 7.5, 5, 2.5, 0], "extra": [3, 2, 0], "date": [12, 9, 0], "pay": [1, 0.8, 0], "intro": [0, -0.5]},
        "answers": {
            "o-date": "Honestly, then we miss the opening. One week earlier would already save us. Two would let me sleep.",
            "o-off": "I ask everybody for 20%. It usually gets me something. A lower price is nice, but nobody here is counting on it.",
            "o-pay": "However you like. I sign it and it's paid the same week.",
            "o-extra": "Two people, maybe. It would be handy. We could also manage without.",
            "o-else": "My sister runs a place with the same trouble. If this goes well I'll introduce you, that costs me nothing.",
            "o-happy": "It's a lot of money. Can you do better?",
        },
        "events": [
            {"at": 1, "kind": "tactic", "name": "The cheaper quote", "line": "Another company offered to do the same for 20% less.",
             "probe": "What exactly is in their quote?", "reply": "I'd have to look. I don't think the first part was in it, now that you ask.",
             "lesson": "A lower quote is often for less work. Ask what is in it before you touch your price."},
            {"at": 4, "kind": "tactic", "name": "More work, some day", "line": "Do us a good price now and there will be a lot more work later.",
             "probe": "Shall we put the later work into this contract, and price it together?", "reply": "Well, nothing is planned yet. Let's do this one first.",
             "lesson": "A discount for work that isn't agreed is only a discount. Offer the lower price on the second order."},
        ],
        "nibble": {"line": "Perfect. And you'll throw in one more round of changes, right?", "cost": 1.5, "worth": 1, "term": "pay"},
    }
    b = {
        "intro": "You're our first choice. My budget is smaller than your quote, though. I need 20%% off, %s for free, and it would have to be done two weeks sooner." % extra,
        "limit": 9, "open": opening,
        "them": {"price": [12, 11, 9, 4, 0], "extra": [2, 1.5, 0], "date": [3, 2.5, 2], "pay": [7, 5, 0], "intro": [0, -0.5]},
        "answers": {
            "o-date": "Nothing much. I say two weeks earlier because things always run late.",
            "o-off": "On what is left for this quarter. About 10% under your quote I can sign it myself. Above that I have to ask.",
            "o-pay": "This quarter is the problem. If the invoice falls into the next one, a lot gets easier. 30 days would do it.",
            "o-extra": "My team, once. I'd rather have it than not.",
            "o-else": "Our other office has the same thing. I can bring you two together, gladly.",
            "o-happy": "The price is fine for what it is. It's my budget that isn't.",
        },
        "events": [
            {"at": 1, "kind": "limit", "name": "A real budget limit", "line": "Above 90% of your quote I can't sign without my director.",
             "probe": "What would your director want to see?", "reply": "That it isn't all in this quarter. Then she signs without reading, I'm fairly sure.",
             "lesson": "This limit was real, and it was about when, not how much. Change the date of the invoice before the price."},
            {"at": 4, "kind": "tactic", "name": "Today only", "line": "If we agree today I can still get it through. Tomorrow I can't promise.",
             "probe": "What changes tomorrow?", "reply": "Nothing, really. I'd just like it off my desk.",
             "lesson": "Ask what happens the day after. If nothing does, the hurry is yours to refuse."},
        ],
        "nibble": {"line": "Good, then we have it. The travel costs are on you, yes?", "cost": 1.5, "worth": 1, "term": "date"},
    }
    return {"id": "own", "own": True, "unit": unit, "cur": cur, "title": "Your own buyer", "free": True, "guest": True, "minutes": 8, "module": "neg-table",
            "you": "You offered %s for %s." % (work, money(p)), "who": who, "role": "a scripted buyer with your numbers",
            "setup": "The price, your lowest price and your costs are the ones you typed. The buyer is a script with fixed rules, not a forecast of what a real person will do.",
            "alternative": "Without this deal you use the time for something else. You said your lowest price is %s, with nothing added to the work." % money(s["floor"]),
            "walk": s["floor"] / unit, "terms": terms, "asks": asks, "hands": {"a": a, "b": b}, "note": ASSUMED}
