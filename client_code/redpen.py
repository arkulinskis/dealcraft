"""Red Pen: rule-based margin notes on a cold outreach email or a mutual action plan (Pitch Clinic, #studio).

Pure Python with no imports, so the SAME rules run in the browser (instant notes; "My own" mode never calls the
server) and on the server (Studio.save_studio_doc rescores what it stores). No AI: every note is a rule with a
source. Keep it Skulpt-safe: no re, no comprehension variables named like module-level names.

    blank(kind)                 an empty doc: "email" = {field: text}, "plan" = {"prove"|"decide"|"sign": [card]}
    clean(kind, doc)            the doc trimmed to the known fields and lengths (server and client both use it)
    grade(kind, doc)            {"score": 0-100, "grade": "A".."D", "notes": [note], "majors", "minors"}
                                note = {"id", "level": "major"|"minor"|"good", "field", "field_label", "title", "text",
                                        "source": {"label", "url"}, "module": module id or None}
    to_markdown(kind, title, doc, result, brief=None)   the doc + its notes as Markdown (download, print)
"""

DOC_FIELDS = [
    ("subject", "Subject line", "A few plain words in the buyer's language. No 'Re:' on a first email, no capitals, no hype."),
    ("opener", "Opener: why them, why now", "Start with them, not you: a trigger (a new site, a hire, a report) or a specific thing you noticed."),
    ("problem", "Their likely problem", "The pain in their words, as a fair guess. One problem, not a list of everything you solve."),
    ("proof", "Proof", "One similar customer and one result with a number: '14% fewer missed deliveries in 8 weeks'."),
    ("offer", "The offer", "What you propose, sized small: a short teardown, a sample, a pilot on one site."),
    ("ask", "The ask", "One low-friction question they can answer in a line. Not a 30-minute demo in a first email."),
    ("signoff", "Sign-off", "Your name, role and company, a postal address, and a plain way to say no to more emails."),
]
PLAN_COLS = [("prove", "Prove the problem"), ("decide", "Get to a decision"), ("sign", "Get to signature")]
CARD_FIELDS = [("step", "What happens"), ("owner", "Who owns it"), ("why", "Why it matters to the buyer"),
               ("date", "By when, and the proof it's done")]
MAX_CARDS = 4
FIELD_MAX = 1500
CARD_MAX = 300

SRC = {
    "ftc": {"label": "FTC: CAN-SPAM Act, a compliance guide for business",
            "url": "https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business"},
    "google": {"label": "Google: Email sender guidelines (Gmail Help)", "url": "https://support.google.com/a/answer/81126"},
    "boomerang": {"label": "Boomerang: 7 tips for getting more responses to your emails (with data)",
                  "url": "https://blog.boomerangapp.com/2016/02/7-tips-for-getting-more-responses-to-your-emails-with-data/"},
    "gong": {"label": "Gong (Jason Bay): Does cold email even work any more? Here's what the data says",
             "url": "https://www.gong.io/blog/does-cold-email-even-work-any-more-heres-what-the-data-says"},
    "lavender": {"label": "Lavender: Data says the shorter, the better for your cold email",
                 "url": "https://www.lavender.ai/blog/best-length-cold-email"},
    "spin": {"label": "Huthwaite International: SPIN Selling (Neil Rackham's research)",
             "url": "https://www.huthwaiteinternational.com/spin-selling"},
    "meddicc": {"label": "MEDDICC: Economic Buyer and Paper Process", "url": "https://meddicc.com/meddpicc-sales-methodology-and-process"},
    "map": {"label": "Highspot: Mutual action plan, how sellers keep deals on track",
            "url": "https://www.highspot.com/en-au/blog/mutual-action-plan/"},
    "jolt": {"label": "Dixon and McKenna: The JOLT Effect (customer indecision)", "url": "https://www.jolteffect.com/"},
    "buying": {"label": "Destination CRM: Buyer enablement is the key to B2B sales (Gartner research)",
               "url": "https://www.destinationcrm.com/Articles/CRM-Insights/Insight/Buyer-Enablement-Is-the-Key-to-B2B-Sales-127790.aspx"},
}

BUZZWORDS = ["synergy", "synergies", "world class", "best in class", "leverage", "holistic", "seamless", "seamlessly",
             "empower", "next generation", "cutting edge", "innovative", "game changing", "game changer", "robust",
             "frictionless", "best of breed", "move the needle", "bulletproof", "rock solid", "revolutionary",
             "disruptive", "paradigm", "unlock", "supercharge", "turnkey", "industry leading", "state of the art",
             "end to end solution", "one stop shop", "10x"]
HYPE_SUBJECT = ["free", "urgent", "act now", "guaranteed", "limited time", "last chance", "don t miss", "exclusive offer",
                "open this", "you won", "amazing", "incredible", "secret", "10x", "double your", "triple your"]
FAKE_PREFIX = ["re:", "re :", "fwd:", "fw:", "fwd :", "fw :"]
ME_START = ["i", "i m", "we", "we re", "our", "my", "my name", "us", "allow me", "let me introduce", "i wanted",
            "i am", "we are"]
FILLER_OPEN = ["hope this email finds you well", "hope this finds you well", "hope you are well", "hope you re well",
               "i hope you are doing well", "hope you re doing well", "i know you re busy", "i know you are busy",
               "sorry to bother", "i ll keep this short", "quick intro"]
ME_WORDS = ["i", "we", "our", "ours", "us", "my", "me", "i m", "we re", "we ve", "i ve"]
YOU_WORDS = ["you", "your", "yours", "you re", "you ve", "team", "teams", "their", "they"]
TRIGGER_WORDS = ["announced", "announcement", "opening", "opened", "opens", "new", "hired", "hiring", "appointed", "joined",
                 "launch", "launched", "launching", "expansion", "expanding", "expand", "raised", "acquired", "acquisition",
                 "read", "saw", "noticed", "posted", "report", "annual", "interview", "podcast", "article", "moved",
                 "moving", "warehouse", "site", "plant", "wing", "building", "tender", "rfp", "press", "release",
                 "congratulations", "grant", "funding", "merger", "renovation", "recently", "plan", "tender"]
PUSHY = ["just following up", "just checking in", "just circling back", "circling back", "bumping this", "bump this",
         "did you get my email", "did you see my email", "did you see my last", "per my last email", "as per my last",
         "haven t heard back", "have not heard back", "i haven t heard", "last chance", "act now", "limited time",
         "before it s too late", "only today", "final notice", "don t miss out", "i m sure you ll agree",
         "you won t regret", "touching base"]
DEMO_ASK = ["demo", "30 minute", "30 minutes", "30 min", "30 mins", "45 minute", "45 minutes", "60 minute", "60 minutes",
            "one hour", "an hour", "1 hour", "half hour", "half an hour", "presentation", "walkthrough", "walk through"]
CTA_WORDS = ["call", "meeting", "meet", "demo", "book", "calendar", "calendly", "schedule", "download", "register",
             "webinar", "sign up", "signup", "visit", "website", "chat", "coffee", "lunch", "connect", "forward", "trial"]
BIG_OFFER = ["full platform", "entire platform", "complete platform", "enterprise license", "enterprise licence",
             "company wide", "companywide", "all your sites", "every site", "end to end", "full rollout",
             "full roll out", "transformation", "multi year", "3 year contract", "three year contract",
             "complete overhaul", "replace your"]
SMALL_OFFER = ["pilot", "teardown", "sample", "one site", "one depot", "one route", "one ward", "one line", "one hospital",
               "audit", "review", "short", "page", "map", "benchmark", "two week", "2 week", "one week", "trial",
               "comparison", "checklist", "estimate", "snapshot", "one building", "free", "no cost", "single"]
OPTOUT = ["unsubscribe", "opt out", "opt-out", "not interested", "not the right person", "won t email", "wont email",
          "will not email", "won t write", "will not write", "stop", "reply no", "no more emails", "no further emails",
          "won t follow up", "will not follow up", "say no", "remove you", "take you off"]
ADDRESS_WORDS = ["street", "st", "avenue", "ave", "road", "rd", "boulevard", "blvd", "rue", "suite", "floor", "unit",
                 "lane", "drive", "dr", "way", "place", "square", "po", "box", "iela"]
ROLE_WORDS = ["account", "executive", "manager", "director", "founder", "partner", "lead", "head", "consultant", "engineer",
              "sales", "development", "representative", "rep", "ceo", "coo", "vp", "principal", "associate", "advisor",
              "adviser", "owner", "specialist", "architect", "president", "officer"]
DIGIT_PROOF = ["%", "percent", "per cent"]

SELLER_WORDS = ["us", "we", "our", "me", "ae", "se", "sales", "seller", "vendor", "rep", "account executive",
                "solutions engineer", "sales engineer", "our team", "our side", "supplier"]
BUYER_WORDS = ["buyer", "client", "customer", "plant", "cfo", "ceo", "coo", "cto", "cio", "vp", "director", "manager",
               "procurement", "purchasing", "legal", "counsel", "security", "it", "finance", "controller", "champion",
               "head", "operations", "ops", "maintenance", "quality", "board", "owner", "president", "treasurer",
               "buyer s", "their", "them", "facilities", "superintendent", "supervisor", "officer"]
EB_WORDS = ["cfo", "ceo", "coo", "economic buyer", "budget holder", "budget owner", "president", "owner", "board",
            "finance director", "vp finance", "chief", "signs off", "sign off", "signoff", "approves", "approve",
            "approval", "decision maker", "final decision", "capex", "investment committee", "steering committee",
            "general manager", "managing director", "executive sponsor"]
PAPER_WORDS = ["procurement", "purchasing", "security", "legal", "msa", "redline", "redlines", "vendor onboarding",
               "supplier onboarding", "insurance", "purchase order", "po", "nda", "questionnaire", "counsel", "dpa",
               "risk review", "compliance"]
MONTHS = ["jan", "january", "feb", "february", "mar", "march", "apr", "april", "may", "jun", "june", "jul", "july",
          "aug", "august", "sep", "sept", "september", "oct", "october", "nov", "november", "dec", "december",
          "monday", "tuesday", "wednesday", "thursday", "friday", "week", "q1", "q2", "q3", "q4"]
SELLER_WHY = ["our quarter", "quarter end", "end of quarter", "end of the quarter", "our discount", "discount expires",
              "discount ends", "my quota", "quota", "our target", "commission", "our forecast", "forecast", "for us",
              "we need", "we need it", "our numbers", "our year end", "our fiscal", "my manager", "our manager",
              "our pricing", "price goes up", "our deadline", "our board", "book it", "booked"]
ANCHOR_WORDS = ["go live", "golive", "live by", "launch", "start of production", "production start", "season", "line start",
                "shutdown", "deadline", "audit", "opening", "opens", "harvest", "peak", "holiday", "christmas",
                "budget year", "fiscal year", "inspection", "recall", "event", "running by", "in place by",
                "installed by", "commissioning", "start up", "startup"]
CRITERIA_WORDS = ["success criteria", "criteria", "criterion", "pass", "passes", "baseline", "target", "measured",
                  "measure", "agreed", "trial", "pilot", "test run", "proof", "kpi", "threshold", "acceptance",
                  "signed off results", "results"]
LEVEL_COST = {"major": 16, "minor": 7, "good": 0}


# ------------------------------------------------------------------------------------------- text helpers
def _s(v, limit):
    s = "" if v is None else str(v)
    s = s.replace("\r\n", "\n").strip()
    return s[:limit]


def _norm(text):
    """Lower case, punctuation (incl. hyphens and apostrophes) to spaces, padded: ' don t miss '."""
    out = []
    for ch in (text or "").lower():
        if ch.isalnum() or ch in "%$#":
            out.append(ch)
        else:
            out.append(" ")
    return " " + " ".join("".join(out).split()) + " "


def _words(text):
    return _norm(text).split()


def _has_phrase(norm, phrases):
    found = []
    for ph in phrases:
        if (" " + _norm(ph).strip() + " ") in norm and ph not in found:
            found.append(ph)
    return found


def _count_phrase(norm, phrases):
    n = 0
    for ph in phrases:
        key = " " + _norm(ph).strip() + " "
        start = 0
        while True:
            at = norm.find(key, start)
            if at < 0:
                break
            n += 1
            start = at + len(key) - 1
    return n


def _has_word(words, vocab):
    for w in words:
        if w in vocab:
            return True
    return False


def _has_digit(text):
    for ch in text or "":
        if ch.isdigit():
            return True
    return False


def _sentences(text):
    out = []
    cur = []
    for ch in (text or "").replace("\n", " . "):
        if ch in ".!?":
            s = "".join(cur).strip()
            if s:
                out.append(s)
            cur = []
        else:
            cur.append(ch)
    s = "".join(cur).strip()
    if s:
        out.append(s)
    return out


def _letters_upper(text):
    """True when the text has 4+ letters and every letter is a capital (SHOUTING)."""
    n = 0
    for ch in text or "":
        if ch.isalpha():
            n += 1
            if ch != ch.upper():
                return False
    return n >= 4


# ------------------------------------------------------------------------------------------- docs
def blank(kind):
    if kind == "plan":
        return {"prove": [blank_card()], "decide": [blank_card()], "sign": [blank_card()]}
    out = {}
    for key, _label, _hint in DOC_FIELDS:
        out[key] = ""
    return out


def blank_card():
    return {"step": "", "owner": "", "why": "", "date": ""}


def _card_empty(card):
    for key, _label in CARD_FIELDS:
        if card.get(key):
            return False
    return True


def clean(kind, doc):
    doc = doc if isinstance(doc, dict) else {}
    if kind == "plan":
        out = {}
        for col, _label in PLAN_COLS:
            raw = doc.get(col)
            cards = list(raw) if isinstance(raw, (list, tuple)) else []
            kept = []
            for card in cards[:MAX_CARDS]:
                card = card if isinstance(card, dict) else {}
                c = {}
                for key, _l in CARD_FIELDS:
                    c[key] = _s(card.get(key), CARD_MAX)
                kept.append(c)
            out[col] = kept
        return out
    out = {}
    for key, _label, _hint in DOC_FIELDS:
        out[key] = _s(doc.get(key), FIELD_MAX)
    return out


def _label(kind, field):
    if kind == "plan":
        for col, label in PLAN_COLS:
            if col == field:
                return label
        return "Whole plan"
    for key, label, _hint in DOC_FIELDS:
        if key == field:
            return label
    return "Whole email"


def _note(kind, nid, level, field, title, text, src, module=None):
    return {"id": nid, "level": level, "field": field, "field_label": _label(kind, field), "title": title,
            "text": text, "source": dict(SRC[src]) if src else None, "module": module}


def _join(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _plural(n, word, many=None):
    return "%d %s" % (n, word if n == 1 else (many or word + "s"))


def _quoted(items, n):
    return _join(["'" + x + "'" for x in items[:n]])


# ------------------------------------------------------------------------------------------- rules: cold email
def _email_notes(doc):
    k = "email"
    notes = []
    filled = 0
    for key, _label, _hint in DOC_FIELDS:
        if _words(doc.get(key)):
            filled += 1
    if filled == 0:
        notes.append(_note(k, "email-empty", "major", "", "Nothing to mark yet",
                           "Start with the opener: who they are, what just changed for them, and why that made you write.",
                           "gong", "pro-outbound"))
        return notes

    # subject
    subject = (doc.get("subject") or "").strip()
    sw = _words(subject)
    snorm = _norm(subject)
    low = subject.lower()
    fake = False
    for p in FAKE_PREFIX:
        if low.startswith(p):
            fake = True
    sub_bad = False
    if not sw:
        sub_bad = True
        notes.append(_note(k, "subject-empty", "major", "subject", "No subject line",
                           "A blank subject looks like spam and gives the reader no reason to open. Use a few plain words "
                           "about their world: 'Your new Laval warehouse'.", "gong", "pro-outbound"))
    else:
        if fake:
            sub_bad = True
            notes.append(_note(k, "subject-fake", "major", "subject", "A fake 'Re:' or 'Fwd:'",
                               "Pretending this is a reply to a thread that never happened misleads the reader about what the "
                               "email is. The FTC lists deceptive subject lines as a CAN-SPAM violation, and B2B email is "
                               "not exempt.", "ftc", "pro-outbound"))
        if _letters_upper(subject):
            sub_bad = True
            notes.append(_note(k, "subject-caps", "major", "subject", "Subject in capitals",
                               "Capitals read as shouting and as spam. Write it the way a colleague would.", "google",
                               "pro-outbound"))
        hype = _has_phrase(snorm, HYPE_SUBJECT + BUZZWORDS)
        if hype or "!" in subject:
            sub_bad = True
            notes.append(_note(k, "subject-hype", "minor", "subject", "Clickbait in the subject",
                               "%s. Gong's data found buzzwords and numbers in subject lines cut open rates by up to 17.9%%. "
                               "Name their priority in their words instead." %
                               (("Hype words: " + _quoted(hype, 3)) if hype else "An exclamation mark"), "gong", "pro-outbound"))
        if len(subject) > 60 or len(sw) > 9:
            sub_bad = True
            notes.append(_note(k, "subject-long", "minor", "subject", "Subject line is a sentence",
                               "%s. Keep it to a few words that fit on a phone screen; the detail belongs in the opener." %
                               _plural(len(sw), "word"), "gong", "pro-outbound"))
        if not sub_bad and len(sw) >= 2:
            notes.append(_note(k, "subject-ok", "good", "subject", "A plain, short subject",
                               "It reads like a note from a person, about their world.", "gong"))

    # opener
    opener = doc.get("opener") or ""
    ow = _words(opener)
    onorm = _norm(opener)
    if not ow:
        notes.append(_note(k, "opener-empty", "major", "opener", "No opener",
                           "The first line decides whether they read on. Say why them and why now: the trigger you saw.",
                           "gong", "pro-accounts"))
    else:
        first2 = " " + " ".join(ow[:2]) + " "
        starts_me = ow[0] in ("i", "we", "our", "my", "us") or _has_phrase(first2, ["my name", "allow me", "let me"])
        me_n = _count_phrase(onorm, ME_WORDS)
        you_n = _count_phrase(onorm, YOU_WORDS)
        filler = _has_phrase(onorm, FILLER_OPEN)
        if starts_me or me_n > you_n + 1:
            notes.append(_note(k, "opener-me", "major", "opener", "The opener is about you",
                               "It starts with 'I', 'we' or 'our' (%d mentions of you and yours, %d of them). Open with "
                               "the buyer: what changed for them and why that matters." % (me_n, you_n), "gong",
                               "pro-outbound"))
        if filler:
            notes.append(_note(k, "opener-filler", "minor", "opener", "A filler first line",
                               "%s spends the most-read line of the email on nothing. Start with the trigger." %
                               _quoted(filler, 1).capitalize(), "boomerang", "pro-outbound"))
        trigger = _has_word(ow, TRIGGER_WORDS) or _has_digit(opener)
        if not trigger:
            notes.append(_note(k, "opener-generic", "major", "opener", "No trigger, nothing specific",
                               "This opener could go to a thousand companies. Name what you noticed: a new site, a hire, "
                               "a published plan, a number from their report.", "gong", "pro-accounts"))
        elif not starts_me and not filler and me_n <= you_n + 1:
            notes.append(_note(k, "opener-trigger", "good", "opener", "A concrete trigger",
                               "It shows you looked at them, and why now is a fair time to write.", "gong"))

    # problem
    problem = doc.get("problem") or ""
    pw = _words(problem)
    pnorm = _norm(problem)
    if not pw:
        notes.append(_note(k, "problem-empty", "major", "problem", "No problem named",
                           "Without their problem, the email is a product description. Name the pain they are likely to "
                           "feel, in their words. Rackham's research found that problems, and what they cost, move "
                           "larger sales.", "spin", "sel-discovery"))
    elif len(pw) < 6:
        notes.append(_note(k, "problem-thin", "minor", "problem", "The problem is a label",
                           "Say what goes wrong for them and what it costs: late trucks, overtime, a failed audit.",
                           "spin", "sel-discovery"))
    elif _count_phrase(pnorm, ME_WORDS) > _count_phrase(pnorm, YOU_WORDS):
        notes.append(_note(k, "problem-seller", "minor", "problem", "The problem is told from your side",
                           "It talks about what you do more than about what hurts them. Rewrite it from their desk.",
                           "spin", "core-value"))
    else:
        notes.append(_note(k, "problem-ok", "good", "problem", "A problem in their terms",
                           "It names a pain the reader will recognise, not a feature.", "spin"))

    # proof
    proof = doc.get("proof") or ""
    prw = _words(proof)
    if not prw:
        notes.append(_note(k, "proof-empty", "major", "proof", "No proof",
                           "Why should a stranger believe you? One similar customer and one result is enough. Gong's data "
                           "favours specific, relevant logos or industries close to the prospect's.", "gong", "core-value"))
    elif not _has_digit(proof) and not _has_phrase(_norm(proof), DIGIT_PROOF):
        notes.append(_note(k, "proof-number", "minor", "proof", "Proof without a number",
                           "'Helped many companies' proves nothing. Give the customer type and a measured result: '14% "
                           "fewer late deliveries in 8 weeks'.", "gong", "core-value"))
    else:
        notes.append(_note(k, "proof-ok", "good", "proof", "Proof with a number",
                           "A similar customer and a measured result are easy to believe and easy to check.", "gong"))

    # offer
    offer = doc.get("offer") or ""
    ofw = _words(offer)
    ofnorm = _norm(offer)
    if not ofw:
        notes.append(_note(k, "offer-empty", "minor", "offer", "No offer",
                           "What are you proposing? Something small and useful on its own: a teardown, a sample, a pilot.",
                           "jolt", "core-value"))
    else:
        big = _has_phrase(ofnorm, BIG_OFFER)
        if big:
            notes.append(_note(k, "offer-big", "minor", "offer", "The offer is too big for a first email",
                               "%s asks a stranger for a large decision. Indecision kills deals; make the first step small "
                               "and safe to say yes to." % _quoted(big, 2).capitalize(), "jolt", "core-value"))
        elif _has_phrase(ofnorm, SMALL_OFFER):
            notes.append(_note(k, "offer-small", "good", "offer", "A small first step",
                               "Easy to say yes to, and useful even if they never buy.", "jolt"))

    # ask
    ask = doc.get("ask") or ""
    aw = _words(ask)
    anorm = _norm(ask)
    if not aw:
        notes.append(_note(k, "ask-empty", "major", "ask", "No ask",
                           "End with one question they can answer in a line. Boomerang found emails with one to three "
                           "questions got about 50% more replies than emails with none.", "boomerang", "pro-outbound"))
    else:
        demo = _has_phrase(anorm, DEMO_ASK)
        ctas = _has_phrase(anorm, CTA_WORDS)
        qs = ask.count("?")
        ask_bad = False
        if demo:
            ask_bad = True
            notes.append(_note(k, "ask-demo", "major", "ask", "A big ask in a first email",
                               "%s is a lot to ask of a stranger. Ask for interest first: 'Worth a look?' Gong's data found "
                               "pitching in cold email can cut replies by up to 57%%." % _quoted(demo, 1).capitalize(),
                               "gong", "pro-outbound"))
        if len(ctas) >= 3 or qs >= 3:
            ask_bad = True
            notes.append(_note(k, "ask-multi", "major", "ask", "Several asks at once",
                               "%s. Pick one; a reader who has to choose often chooses nothing." %
                               (("Calls to action: " + _quoted(ctas, 4)) if len(ctas) >= 3 else _plural(qs, "question")),
                               "boomerang", "pro-outbound"))
        if not ask_bad and qs >= 1 and len(aw) <= 25:
            notes.append(_note(k, "ask-question", "good", "ask", "One crisp question",
                               "They can reply in a line, which is the point of a first email.", "boomerang"))
        elif not ask_bad and qs == 0:
            notes.append(_note(k, "ask-noquestion", "minor", "ask", "The ask isn't a question",
                               "A statement ('Let me know') is easy to ignore. Ask one direct question.", "boomerang",
                               "pro-outbound"))

    # sign-off
    signoff = doc.get("signoff") or ""
    sgw = _words(signoff)
    sgnorm = _norm(signoff)
    if not sgw:
        notes.append(_note(k, "signoff-empty", "major", "signoff", "No sign-off",
                           "Who is writing, from which company, and how to say no? CAN-SPAM requires a postal address "
                           "and a clear way to opt out, for business email too.", "ftc", "pro-outbound"))
    else:
        optout = _has_phrase(sgnorm, OPTOUT)
        address = _has_digit(signoff) and _has_word(sgw, ADDRESS_WORDS)
        role = _has_word(sgw, ROLE_WORDS)
        if not optout:
            notes.append(_note(k, "signoff-optout", "major", "signoff", "No way to say no",
                               "Add one plain line: 'Not for you? Reply no and I won't write again.' CAN-SPAM requires "
                               "a clear opt-out, and Google asks senders to make leaving easy.", "ftc", "pro-outbound"))
        if not address:
            notes.append(_note(k, "signoff-address", "minor", "signoff", "No postal address",
                               "CAN-SPAM asks for a valid physical postal address in commercial email.", "ftc",
                               "pro-outbound"))
        if not role:
            notes.append(_note(k, "signoff-role", "minor", "signoff", "Who are you?",
                               "Give your role and company, so the reader can check you are real.", "google",
                               "pro-outbound"))
        if optout and address and role:
            notes.append(_note(k, "signoff-ok", "good", "signoff", "Honest sign-off",
                               "Name, role, company, address and an easy way out: it reads as a person, not a campaign.",
                               "ftc"))

    # whole email
    body = ""
    for key in ("opener", "problem", "proof", "offer", "ask"):
        body += (doc.get(key) or "") + "\n"
    bw = _words(body)
    allnorm = ""
    for key, _label, _hint in DOC_FIELDS:
        allnorm += _norm(doc.get(key) or "")
    if len(bw) > 150:
        notes.append(_note(k, "length-long", "major", "", "Too long for a first email",
                           "%s in the body. Boomerang's data put the reply sweet spot at 50 to 125 words; Gong's at 100 or "
                           "fewer. Cut to one problem, one proof, one ask." % _plural(len(bw), "word"), "boomerang",
                           "pro-outbound"))
    elif len(bw) < 30 and filled >= 4:
        notes.append(_note(k, "length-short", "minor", "", "Too thin to earn a reply",
                           "%s. Short is good, but a stranger needs a reason and one piece of proof." % _plural(len(bw), "word"),
                           "lavender", "pro-outbound"))
    elif len(bw) >= 40:
        notes.append(_note(k, "length-ok", "good", "", "A length people answer",
                           "%s: short enough to read on a phone." % _plural(len(bw), "word"), "boomerang"))
    sents = _sentences(body)
    longest = 0
    total = 0
    for s in sents:
        n = len(_words(s))
        total += n
        if n > longest:
            longest = n
    if sents and (longest > 35 or total / float(len(sents)) > 22):
        notes.append(_note(k, "sentences-long", "minor", "", "Sentences that tire the reader",
                           "The longest has %d words. Boomerang found simple writing, around a third-grade reading level, "
                           "got the most replies. Split it up." % longest, "boomerang", "pro-outbound"))
    pushy = _has_phrase(allnorm, PUSHY)
    if pushy or "!!" in body:
        notes.append(_note(k, "pushy", "major", "", "Pushy or guilt-trip phrases",
                           "%s puts pressure on someone who owes you nothing. Give a new reason to reply, or let it go." %
                           (_quoted(pushy, 3).capitalize() if pushy else "'!!'"), "gong", "pro-outbound"))
    buzz = _has_phrase(allnorm, BUZZWORDS)
    if buzz:
        notes.append(_note(k, "fluff", "minor", "", "Buzzwords", "Words with no content: %s. Say what actually changes "
                           "for them." % _quoted(buzz, 4), "gong", "core-value"))
    return notes


# ------------------------------------------------------------------------------------------- rules: mutual action plan
def _owner_side(owner):
    """'buyer', 'seller', 'both' or '' from an owner line like 'Dana Ruiz (plant manager)' or 'Sam (us)'."""
    w = _words(owner)
    norm = _norm(owner)
    seller = _has_phrase(norm, SELLER_WORDS)
    buyer = _has_word(w, BUYER_WORDS) or _has_phrase(norm, ["buyer s", "their side"])
    if buyer and seller:
        return "both"
    if buyer:
        return "buyer"
    if seller:
        return "seller"
    return ""


def _buyer_names(owner):
    """The buyer-side names on an owner line: the part before '(' of each '+'/'and'/','-joined person."""
    out = []
    text = (owner or "").replace(" and ", "+").replace("&", "+").replace(";", "+").replace(" with ", "+")
    for part in text.split("+"):
        part = part.strip()
        if not part:
            continue
        side = _owner_side(part)
        if side not in ("buyer", "both"):
            continue
        name = part.split("(")[0].split(",")[0].strip().lower()
        if name:
            out.append(" ".join(name.split()))
    return out


def _plan_notes(doc):
    k = "plan"
    notes = []
    cols = {}
    for col, _label in PLAN_COLS:
        kept = []
        for card in doc.get(col) or []:
            if not _card_empty(card):
                kept.append(card)
        cols[col] = kept
    total = len(cols["prove"]) + len(cols["decide"]) + len(cols["sign"])
    if total == 0:
        notes.append(_note(k, "plan-empty", "major", "", "An empty plan",
                           "Start with the date the buyer needs to be live, then work back: what has to be proven, who "
                           "decides, and what it takes to sign.", "map", "sel-proposal"))
        return notes
    if not cols["prove"]:
        notes.append(_note(k, "prove-empty", "minor", "prove", "Nothing to prove",
                           "What will the buyer see that shows the problem is real and your fix works? A trial, a site "
                           "visit, a reference call.", "jolt", "sel-discovery"))
    if not cols["decide"]:
        notes.append(_note(k, "decide-empty", "major", "decide", "No path to a decision",
                           "Who meets, when, to decide yes or no? Without it the plan stops at 'they liked the demo'.",
                           "meddicc", "sel-qualify"))
    if not cols["sign"]:
        notes.append(_note(k, "sign-empty", "major", "sign", "No path to signature",
                           "A yes is not a signature. List the paper steps: procurement, security, legal, the purchase "
                           "order.", "meddicc", "neg-procurement"))

    allnorm = ""
    for col, _label in PLAN_COLS:
        for card in cols[col]:
            for key, _l in CARD_FIELDS:
                allnorm += _norm(card.get(key) or "")

    owners_missing, buyer_cards, dates_missing, why_missing, why_seller = 0, 0, 0, 0, 0
    names = []
    for col, _label in PLAN_COLS:
        for card in cols[col]:
            owner = card.get("owner") or ""
            if len(_words(owner)) == 0:
                owners_missing += 1
            else:
                if _owner_side(owner) in ("buyer", "both"):
                    buyer_cards += 1
                for nm in _buyer_names(owner):
                    if nm not in names:
                        names.append(nm)
            date = card.get("date") or ""
            if not (_has_digit(date) or _has_word(_words(date), MONTHS)):
                dates_missing += 1
            why = card.get("why") or ""
            if len(_words(why)) < 3:
                why_missing += 1
            elif _has_phrase(_norm(why), SELLER_WHY):
                why_seller += 1

    # owners
    if owners_missing:
        notes.append(_note(k, "owner-missing", "major" if owners_missing >= 2 else "minor", "", "Steps nobody owns",
                           "%s %s no owner. A step without a name doesn't happen." %
                           (_plural(owners_missing, "step"), "has" if owners_missing == 1 else "have"), "map", "sel-proposal"))
    if total - owners_missing > 0 and buyer_cards == 0:
        notes.append(_note(k, "owners-seller", "major", "", "Only your side owns steps",
                           "Every owner is on the selling side. A mutual plan has buyer names on the steps only they can "
                           "do: the trial sign-off, the budget meeting, the security review. Write 'Dana Ruiz (plant "
                           "manager)', not just 'us'.", "map", "sel-committee"))
    elif buyer_cards and len(names) <= 1:
        notes.append(_note(k, "single-thread", "major", "", "One contact carries the deal",
                           "Only %s is named on the buyer side. Buying groups have several people, and buyers spend only "
                           "about 17%% of their buying time with suppliers: the rest happens without you. Name the others." %
                           (("'" + names[0].title() + "'") if names else "one person"), "buying", "sel-committee"))
    elif len(names) >= 3:
        notes.append(_note(k, "multithread", "good", "", "Multithreaded",
                           "%s on the buyer side own steps, so the deal survives one person going quiet." %
                           _plural(len(names), "person", "people"), "buying"))

    # economic buyer and paper process
    if not _has_phrase(allnorm, EB_WORDS):
        notes.append(_note(k, "no-eb", "major", "decide", "No economic buyer",
                           "No step reaches the person with the overall buying authority (the CFO, owner or budget holder) "
                           "or a named approval. Until they are in the plan, nobody can say yes.", "meddicc", "sel-qualify"))
    signnorm = ""
    for card in cols["sign"]:
        for key, _l in CARD_FIELDS:
            signnorm += _norm(card.get(key) or "")
    if cols["sign"] and not _has_phrase(signnorm, PAPER_WORDS):
        notes.append(_note(k, "no-paper", "major", "sign", "No paper process",
                           "Get to signature has no procurement, security or legal step. Those reviews take weeks and are "
                           "where quarter-end deals slip. Ask how they go from decision to signature.", "meddicc",
                           "neg-procurement"))
    elif cols["sign"] and _has_phrase(signnorm, ["legal", "contract", "contracts", "msa", "redline", "redlines", "counsel"]) \
            and _has_phrase(signnorm, ["procurement", "purchasing", "security", "purchase order", "po", "vendor onboarding",
                                       "supplier onboarding", "insurance", "questionnaire"]):
        notes.append(_note(k, "paper-ok", "good", "sign", "The paper process is mapped",
                           "Procurement and legal steps are on the plan with owners, not a surprise in the last week.",
                           "meddicc"))

    # dates
    if dates_missing:
        notes.append(_note(k, "date-missing", "major" if dates_missing >= 2 else "minor", "", "Steps with no date",
                           "%s %s no date. Use calendar dates and say what proves each step is done." %
                           (_plural(dates_missing, "step"), "has" if dates_missing == 1 else "have"), "map", "sel-proposal"))
    # why
    if why_seller:
        notes.append(_note(k, "why-seller", "major" if why_seller >= 2 else "minor", "", "Reasons that serve you, not them",
                           "%s give%s your quarter, quota or discount as the reason. The buyer doesn't care. Tie each step "
                           "to their outcome: the line running before peak season, the audit passed." %
                           (_plural(why_seller, "step"), "s" if why_seller == 1 else ""), "jolt", "sel-proposal"))
    if why_missing:
        notes.append(_note(k, "why-missing", "major" if why_missing >= 2 else "minor", "", "Steps with no reason",
                           "%s say%s nothing about why it matters to the buyer. A step with no buyer reason gets skipped." %
                           (_plural(why_missing, "step"), "s" if why_missing == 1 else ""), "map", "sel-proposal"))
    elif not why_seller:
        notes.append(_note(k, "why-ok", "good", "", "Every step has a buyer reason",
                           "Each step says what the buyer gets from it.", "jolt"))

    # anchor and success criteria
    anchor = _has_phrase(allnorm, ANCHOR_WORDS)
    if anchor and _has_digit(allnorm):
        notes.append(_note(k, "anchor", "good", "", "Anchored to a business event",
                           "The plan works back from a dated event on the buyer's side, so the dates mean something to "
                           "them.", "map"))
    else:
        notes.append(_note(k, "no-anchor", "minor", "", "No business event anchors the dates",
                           "Why this date and not next quarter? Name the buyer's event (a go-live, a season, an audit) and "
                           "work back from it.", "map", "sel-proposal"))
    provenorm = ""
    for card in cols["prove"]:
        for key, _l in CARD_FIELDS:
            provenorm += _norm(card.get(key) or "")
    if cols["prove"]:
        if _has_phrase(provenorm, CRITERIA_WORDS):
            notes.append(_note(k, "criteria", "good", "prove", "Success criteria agreed",
                               "The buyer knows in advance what result counts as a pass, which takes the fear of a wrong "
                               "choice off the table.", "jolt"))
        else:
            notes.append(_note(k, "no-criteria", "minor", "prove", "No success criteria",
                               "What result would prove it works? Agree it before the trial, or the trial never ends.",
                               "jolt", "sel-discovery"))
    buzz = _has_phrase(allnorm, BUZZWORDS)
    if buzz:
        notes.append(_note(k, "plan-fluff", "minor", "", "Buzzwords",
                           "Words with no content: %s." % _quoted(buzz, 4), "map"))
    return notes


# ------------------------------------------------------------------------------------------- grade
def grade(kind, doc):
    doc = clean(kind, doc)
    notes = _plan_notes(doc) if kind == "plan" else _email_notes(doc)
    score = 100
    majors, minors = 0, 0
    for n in notes:
        score -= LEVEL_COST[n["level"]]
        if n["level"] == "major":
            majors += 1
        elif n["level"] == "minor":
            minors += 1
    score = max(0, min(100, score))
    if len(notes) == 1 and notes[0]["id"] in ("email-empty", "plan-empty"):
        score = 0  # an empty doc is not a B
    letter = "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 50 else "D"
    order = {"major": 0, "minor": 1, "good": 2}
    notes = sorted(notes, key=lambda n: order[n["level"]])
    return {"score": score, "grade": letter, "notes": notes, "majors": majors, "minors": minors}


def passing(result):
    return result.get("grade") in ("A", "B")


# ------------------------------------------------------------------------------------------- markdown
def to_markdown(kind, title, doc, result, brief=None):
    doc = clean(kind, doc)
    out = ["# " + (title or ("Cold email" if kind == "email" else "Mutual action plan")), ""]
    if brief:
        out += ["> " + brief, ""]
    if kind == "plan":
        for col, label in PLAN_COLS:
            out += ["## " + label, ""]
            cards = []
            for card in doc.get(col) or []:
                if not _card_empty(card):
                    cards.append(card)
            if not cards:
                out += ["(nothing yet)", ""]
            for card in cards:
                out.append("- **" + (card.get("step") or card.get("owner") or "Untitled") + "**")
                for key, label2 in CARD_FIELDS[1:]:
                    if card.get(key):
                        out.append("  - " + label2 + ": " + card[key].replace("\n", " "))
            out.append("")
    else:
        for key, label, _hint in DOC_FIELDS:
            out += ["## " + label, "", doc.get(key) or "(empty)", ""]
    if result:
        out += ["---", "", "## Red pen: %s (%d/100)" % (result["grade"], result["score"]), ""]
        for n in result["notes"]:
            tag = {"major": "MAJOR", "minor": "minor", "good": "good"}[n["level"]]
            line = "- [%s] **%s** (%s): %s" % (tag, n["title"], n["field_label"], n["text"])
            if n.get("source"):
                line += " Source: [%s](%s)" % (n["source"]["label"], n["source"]["url"])
            out.append(line)
        out += ["", "Marked by Dealcraft's Pitch Clinic (rule-based, no AI): https://dealcraft.yourupskill.com/#studio"]
    return "\n".join(out) + "\n"
