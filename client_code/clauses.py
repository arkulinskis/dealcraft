"""Contract red flags: common clauses in plain words, and simple word rules that look for them in a pasted text.
Pure Python, runs in the browser: the pasted contract is never sent or stored. General information, not legal advice.

CLAUSES: id, name, plain (what it says), risk (why it matters to you), ask (what you could ask for), lawyer (True = let a lawyer
read it before you sign), find = rules: a list of word lists. A sentence matches a rule when it holds every item of the list; an item with
"|" is met by any of its words. The page shows the sentence and the words that were found, so a person can judge the rule.
MISSING: things a contract should say; reported when no sentence matches.
"""
MAX = 120000

CLAUSES: list = [
    {"id": "liability", "name": "Liability without a limit", "lawyer": True,
     "plain": "If something goes wrong because of your work, you pay for the damage, however large it is.",
     "risk": "A small job can then cost more than your business earns in years. Many contracts limit it to the fee, or to what your insurance covers.",
     "ask": "A maximum: for example the fee paid under this contract, or the amount your insurance covers.",
     "find": [["unlimited liability"], ["liable|liability|responsible", "all loss|all losses|any loss|all damages|any and all|without limit|unlimited|consequential|indirect"]]},
    {"id": "indemnity", "name": "Indemnity", "lawyer": True,
     "plain": "You promise to pay the other side's costs if somebody makes a claim against them, often their lawyers' bills too.",
     "risk": "It can apply when the problem wasn't your fault, and insurance may not cover it.",
     "ask": "Only for claims caused by your own mistake, with a maximum, and the same promise from them.",
     "find": [["indemnify|indemnifies|indemnification|indemnity|hold harmless"]]},
    {"id": "rights", "name": "They own the work before they pay", "lawyer": True,
     "plain": "Everything you make belongs to them from the moment you make it.",
     "risk": "If they don't pay, they still own it. You may also give away tools and templates that you use for every client.",
     "ask": "The rights move to them when the invoice is paid. What you had before stays yours, and they get permission to use it.",
     "find": [["work made for hire|work for hire|works made for hire"], ["assign|assigns|transfer|transfers|vest|vests|property of|belong|owned by", "intellectual property|copyright|all rights|title and interest|work product|deliverables"]]},
    {"id": "late", "name": "Paid late", "lawyer": False,
     "plain": "The invoice is due 60, 90 or more days after they get it.",
     "risk": "You pay your own costs for months before their money comes in.",
     "ask": "A part before you start and the rest within 14 or 30 days. If they can't change the days, ask for a larger first part.",
     "find": [["net 60|net 75|net 90|net 120|net-60|net-90|net60|net90|sixty days|sixty (60)|ninety days|ninety (90)|60 days|90 days|120 days", "pay|payment|invoice|invoices|payable|paid|net"]]},
    {"id": "whenpaid", "name": "You are paid when they are paid", "lawyer": True,
     "plain": "They pay you only after their own client has paid them.",
     "risk": "You carry the risk of a customer you have never met.",
     "ask": "A fixed date for payment, whatever their client does.",
     "find": [["pay when paid|paid when paid|pay-when-paid|pay if paid"], ["payment|pay|paid", "after receipt of payment from|upon receipt of payment from|once the client has paid|until the client has paid|received payment from its|received payment from the end"]]},
    {"id": "changes", "name": "Changes without an end", "lawyer": False,
     "plain": "You keep changing the work until they are happy.",
     "risk": "Nobody can say when the work is finished, so the price per day falls with each round.",
     "ask": "A number of rounds, for example two, and a price for each one after that.",
     "find": [["unlimited revisions|unlimited changes|unlimited amendments"], ["revisions|changes|amendments|corrections", "until satisfied|until the client is satisfied|as many|sole satisfaction|complete satisfaction|as required by the client"]]},
    {"id": "accept", "name": "They decide alone if it is good", "lawyer": False,
     "plain": "The work counts as finished when they say so, for any reason.",
     "risk": "The last payment can wait for as long as they don't say it.",
     "ask": "A list of what will be checked, and a rule: accepted if there is no written comment within 10 working days.",
     "find": [["sole discretion|absolute discretion|sole and absolute"], ["acceptance|accept|approval|approve", "in its opinion|in its judgment|at its discretion|to its satisfaction"]]},
    {"id": "stop", "name": "They can stop at any time", "lawyer": False,
     "plain": "They can end the contract without a reason.",
     "risk": "You may have said no to other work and bought things for this project.",
     "ask": "Notice, for example 30 days, and payment for everything done and ordered until then. And the same right for you.",
     "find": [["terminate|termination|cancel", "for convenience|without cause|at any time|for any reason|without reason|no reason"]]},
    {"id": "renew", "name": "It renews by itself", "lawyer": False,
     "plain": "If you don't cancel in time, the contract runs for another period.",
     "risk": "You can be held to old prices for another year because of one missed date.",
     "ask": "A renewal only when both sides confirm it, or a reminder in your calendar today.",
     "find": [["automatically renew|renew automatically|renews automatically|automatic renewal|auto-renew|automatically be renewed|automatically extend|tacit renewal"]]},
    {"id": "compete", "name": "You may not work for others", "lawyer": True,
     "plain": "For a time, you may not work for their competitors, or in the same field.",
     "risk": "It can close your best market. Whether such a clause holds depends on the place and on how wide it is.",
     "ask": "Take it out, or name the few companies and a short time. If it stays, it should have a price.",
     "find": [["non-compete|noncompete|non compete|non-competition|restraint of trade"], ["shall not|may not|must not|agrees not to|will not", "compete|competing|competitor|competitors|similar services"]]},
    {"id": "exclusive", "name": "Only for them", "lawyer": True,
     "plain": "You work, or sell, only to this client for the time of the contract.",
     "risk": "You turn away other money, and they don't have to give you a minimum of work.",
     "ask": "A minimum amount each month in return, or only for one product or region.",
     "find": [["exclusive|exclusively|exclusivity", "services|supply|provide|supplier|contractor|consultant|work|sell"]]},
    {"id": "poach", "name": "Hands off their people and clients", "lawyer": True,
     "plain": "You may not hire their staff or work for their clients, often for years afterwards.",
     "risk": "You may already know some of these clients, or meet them somewhere else.",
     "ask": "Only people and clients you met through this work, and no longer than 6 to 12 months.",
     "find": [["non-solicit|nonsolicit|non-solicitation"], ["solicit|entice|hire|employ", "employees|employee|staff|customers|clients", "shall not|may not|must not|agrees not to|will not"]]},
    {"id": "penalty", "name": "A fixed penalty", "lawyer": True,
     "plain": "You pay a set amount for each day of delay, or for a mistake.",
     "risk": "Delays often start on their side: late material, late answers.",
     "ask": "Take it out, or add a maximum and a rule that their delay moves your date by the same number of days.",
     "find": [["liquidated damages|penalty|penalties"], ["per day|each day|for every day", "delay|late|deduct"]]},
    {"id": "setoff", "name": "They may keep money back", "lawyer": False,
     "plain": "They can take amounts off your invoice when they think you owe them something.",
     "risk": "A disagreement about one thing stops the payment for everything.",
     "ask": "They pay the part nobody disputes on time, and write down the reason for the rest.",
     "find": [["set-off|set off|setoff|withhold payment|withhold any|deduct from any"]]},
    {"id": "bestprice", "name": "Nobody may pay less", "lawyer": True,
     "plain": "If another client gets a lower price, they get it too.",
     "risk": "One discount for a small client changes the price for your largest.",
     "ask": "Take it out, or limit it to the same amount, the same work and the same year.",
     "find": [["most favoured|most favored|most-favoured|most-favored|lowest price|no less favourable|no less favorable|best price"]]},
    {"id": "secret", "name": "Secret for ever", "lawyer": False,
     "plain": "You may never speak about the work, not even name the client.",
     "risk": "You can't show it to the next client, and you can't check a promise without an end.",
     "ask": "An end after 2 or 3 years, and permission to name them and show the finished work.",
     "find": [["confidential|confidentiality|non-disclosure", "perpetual|perpetuity|indefinitely|survive|forever|without limitation in time"]]},
    {"id": "court", "name": "A court far away", "lawyer": True,
     "plain": "If you disagree, the law and the court of another place decide.",
     "risk": "It can cost more to go there than the invoice is worth.",
     "ask": "Your own place, the place where the defendant is, or talks with a mediator first.",
     "find": [["governing law|governed by the laws|governed by and construed|exclusive jurisdiction|courts of"]]},
    {"id": "oneside", "name": "They can change the rules", "lawyer": True,
     "plain": "They may change the contract or their policies later, and you have to follow.",
     "risk": "You sign something today that can be different tomorrow.",
     "ask": "Changes only in writing, signed by both.",
     "find": [["reserves the right to change|reserves the right to modify|may amend this agreement|may modify this agreement|may change these terms|as amended from time to time|may update these terms"]]},
]
BY_ID = {c["id"]: c for c in CLAUSES}
MISSING = [
    {"id": "m-price", "name": "An amount or a rate", "find": [["$|\u20ac|\u00a3|usd|cad|eur|gbp|fee of|price of|rate of"]]},
    {"id": "m-when", "name": "When you are paid", "find": [["days|upon receipt|in advance|deposit|monthly", "pay|payment|invoice|invoices|payable|paid"]]},
    {"id": "m-done", "name": "What is in the work, or when it is finished", "find": [["scope|deliverables|acceptance|schedule a|statement of work|specification|specifications"]]},
    {"id": "m-end", "name": "How either side can end it", "find": [["terminate|termination|cancel|cancellation|notice period"]]},
]


def _word_at(text, w):
    """Is the word or phrase in the text, not in the middle of another word?"""
    i = text.find(w)
    while i >= 0:
        before = text[i - 1] if i else " "
        after = text[i + len(w)] if i + len(w) < len(text) else " "
        if (not w[0].isalnum() or not before.isalnum()) and (not w[-1].isalnum() or not after.isalnum()):
            return True
        i = text.find(w, i + 1)
    return False


def _match(low, rule):
    hit = []
    for item in rule:
        got = next((w for w in item.split("|") if _word_at(low, w)), None)
        if got is None:
            return None
        hit.append(got)
    return hit


def sentences(text):
    """The text cut at sentence ends and empty lines. A line break inside a sentence is a space; long pieces are cut at 900 letters."""
    out, cur = [], ""
    t = str(text or "")[:MAX].replace("\r\n", "\n").replace("\r", "\n")
    for block in t.split("\n\n"):
        cur = ""
        words = block.split()
        for w in words:
            cur = w if not cur else cur + " " + w
            if (w[-1] in ".;?!" and len(cur) > 40) or len(cur) > 900:
                out.append(cur)
                cur = ""
        if cur:
            out.append(cur)
    return out


def _first(low, rules):
    """The words of the first rule that this sentence meets, or None. (Loops, not a generator in a generator: Skulpt can't compile those.)"""
    for r in rules:
        hit = _match(low, r)
        if hit:
            return hit
    return None


def scan(text):
    """{"found": [{id, sentence, words}], "missing": [names], "sentences": n}: at most three sentences for each clause."""
    ss = [(s, s.lower().replace("\u2019", "'").replace("\u2011", "-").replace("\u2013", "-")) for s in sentences(text)]
    found = []
    for c in CLAUSES:
        n = 0
        for s, low in ss:
            hit = _first(low, c["find"])
            if hit:
                found.append({"id": c["id"], "sentence": s, "words": hit})
                n += 1
                if n == 3:
                    break
    missing = []
    for m in MISSING:
        for _s, low in ss:
            if _first(low, m["find"]):
                break
        else:
            missing.append(m["name"])
    return {"found": found, "missing": missing, "sentences": len(ss)}


SOURCES = [
    {"text": "United States: without a signed agreement, commissioned work is usually not \u201cwork made for hire\u201d, and only some kinds of work can be.", "name": "US Copyright Office, Circular 30 (August 2024)", "url": "https://www.copyright.gov/circs/circ30.pdf"},
    {"text": "United Kingdom: if no date is agreed, a business payment is late after 30 days. An agreed date must usually be within 60 days, unless a longer one is fair to both.", "name": "GOV.UK, late commercial payments", "url": "https://www.gov.uk/late-commercial-payments-interest-debt-recovery"},
]
CHECKED = "27 December 2026"
