"""Check Dealcraft's content files against tools/CONTENT_BRIEF.md.

    python -I tools/content_check.py                 every content file that exists
    python -I tools/content_check.py content_llm     one file (program, content_cases or content_library)

Prints the problems, or OK. Exit code 1 if anything is wrong.
"""
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER = os.path.join(os.path.dirname(HERE), "server_code")

PROGRAMS = {
    "content_core": ("core", ["core-toolkit", "core-icp", "core-value", "core-pipeline"]),
    "content_growth": ("grow", ["grow-options", "grow-sizing", "grow-intl", "grow-pricing"]),
    "content_prospecting": ("pro", ["pro-accounts", "pro-outbound", "pro-inbound", "pro-network"]),
    "content_selling": ("sel", ["sel-discovery", "sel-qualify", "sel-committee", "sel-proposal"]),
    "content_negotiation": ("neg", ["neg-prep", "neg-table", "neg-procurement", "neg-contracts"]),
    "content_partners": ("par", ["par-types", "par-channel", "par-alliance", "par-marketplace"]),
    "content_revops": ("ops", ["ops-crm", "ops-metrics", "ops-forecast", "ops-ai"]),
    "content_leadership": ("lead", ["lead-team", "lead-accounts", "lead-corpdev", "lead-ethics"]),
}
LABS = {"core-pipeline": "funnel", "grow-sizing": "tam", "neg-prep": "zopa", "ops-metrics": "unit", "ops-forecast": "forecast"}
CASE_IDS = set("""walmartde targetca uberchina starbuckspepsi nokiams daimler aoltw disneypixar instagram hpautonomy
salesforce dropbox hubspot intelinside shopify siemens airbus ibmdos atlassian theranos biontech aws quibi kodak""".split())
TRACK_IDS = {v[0] for v in PROGRAMS.values()} | {"start"}
BANNED = ["—", "–", "‘", "’", "“", "”"]
BUZZ = ["streamline", "empower", "supercharge", "unlock", "elevate", "seamless", "cutting-edge", "game-changer",
        "game changer", "revolutioni"]
MODULE_KEYS = {"id", "title", "minutes", "fig", "summary", "briefing", "do", "dont", "cases", "cards", "calls",
               "challenge", "sources", "lab"}
CH_KEYS = {"id", "title", "fig", "situation", "ask", "model", "rubric"}

problems = []


def bad(where, msg):
    problems.append("%s: %s" % (where, msg))


def words(s):
    return len(re.findall(r"\S+", s))


def load(name):
    path = os.path.join(SERVER, name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, open(path, encoding="utf-8").read()


def text_rules(where, src):
    for ch in BANNED:
        for ln, line in enumerate(src.splitlines(), 1):
            if ch in line:
                bad(where, "line %d has a banned character %r (no em/en dashes or curly quotes)" % (ln, ch))
                break
    low = src.lower()
    for b in BUZZ:
        if b in low:
            bad(where, "buzzword %r" % b)
    if re.search(r"<[a-z/][^>]*>", src.replace("<=", "").replace("<-", "")):
        if re.search(r"</?(b|i|em|strong|a|br|p|span|div|ul|li)\b", src):
            bad(where, "HTML inside a string")


def check_url(where, url):
    if not (isinstance(url, str) and url.startswith("https://") and " " not in url):
        bad(where, "source url must be https: %r" % (url,))


def check_challenge(where, ch, fig, capstone=False):
    if not isinstance(ch, dict):
        return bad(where, "challenge must be a dict")
    if set(ch) != CH_KEYS:
        bad(where, "challenge keys %s" % sorted(set(ch) ^ CH_KEYS))
    if ch.get("fig") != fig:
        bad(where, "challenge fig should be %r" % fig)
    lo, hi = (90, 150) if capstone else (60, 120)
    w = words(ch.get("situation", ""))
    if not lo - 10 <= w <= hi + 15:
        bad(where, "situation is %d words (want %d to %d)" % (w, lo, hi))
    lo, hi = (160, 260) if capstone else (110, 220)
    w = words(ch.get("model", ""))
    if not lo - 15 <= w <= hi + 25:
        bad(where, "model answer is %d words (want %d to %d)" % (w, lo, hi))
    if len(ch.get("rubric", [])) != 5:
        bad(where, "rubric needs exactly 5 criteria")
    if len(ch.get("title", "")) > 36:
        bad(where, "challenge title too long")


def check_fig(where, spec):
    if not isinstance(spec, dict) or not spec.get("cap") or not isinstance(spec.get("n"), list):
        return bad(where, "fig spec needs cap, n, e")
    if len(spec["cap"]) > 80:
        bad(where, "fig caption over 80 chars")
    ids = set()
    boxes = []
    if not 3 <= len(spec["n"]) <= 8:
        bad(where, "fig wants 4 to 7 nodes")
    for n in spec["n"]:
        if len(n) != 6:
            bad(where, "node %r needs [id, x, y, w, label, kind]" % (n,))
            continue
        nid, x, y, w, label, kind = n
        ids.add(nid)
        if kind not in ("", "b", "a", "g"):
            bad(where, "node %s kind %r" % (nid, kind))
        if x < 4 or x + w > 396 or y < 6 or y > 194:
            bad(where, "node %s is off the 400x225 grid" % nid)
        if len(label) * 6.3 + 10 > w:
            bad(where, "node %s label %r is too long for width %d" % (nid, label, w))
        boxes.append((nid, x, y, w))
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a[1] < b[1] + b[3] + 4 and b[1] < a[1] + a[3] + 4 and a[2] < b[2] + 26 + 4 and b[2] < a[2] + 26 + 4:
                bad(where, "nodes %s and %s overlap" % (a[0], b[0]))
    for e in spec.get("e", []):
        if len(e) < 2 or e[0] not in ids or e[1] not in ids:
            bad(where, "edge %r points at a missing node" % (e,))


def check_program(name):
    tid, mids = PROGRAMS[name]
    mod, src = load(name)
    text_rules(name, src)
    pack = getattr(mod, "PACK", None)
    figs = getattr(mod, "FIGS", None)
    if not isinstance(pack, dict) or not isinstance(figs, dict):
        return bad(name, "needs PACK and FIGS dicts")
    t = pack.get("track", {})
    for k in ("id", "code", "order", "title", "role", "credential", "fig", "blurb", "outcomes"):
        if k not in t:
            bad(name, "track misses %s" % k)
    if t.get("id") != tid or t.get("fig") != tid:
        bad(name, "track id/fig should be %r" % tid)
    if len(t.get("outcomes", [])) != 4:
        bad(name, "track needs 4 outcomes")
    if words(t.get("blurb", "")) > 45:
        bad(name, "blurb over 45 words")
    mods = pack.get("modules", [])
    if [m.get("id") for m in mods] != mids:
        bad(name, "module ids should be %s, got %s" % (mids, [m.get("id") for m in mods]))
    for m in mods:
        w = m.get("id", "?")
        extra = set(m) - MODULE_KEYS
        missing = (MODULE_KEYS - {"lab"}) - set(m)
        if extra or missing:
            bad(w, "keys: extra %s missing %s" % (sorted(extra), sorted(missing)))
        if LABS.get(w) != m.get("lab"):
            bad(w, "lab should be %r" % LABS.get(w))
        if m.get("fig") != w:
            bad(w, "fig should be the module id")
        if len(m.get("title", "")) > 52:
            bad(w, "title too long")
        if not 12 <= m.get("minutes", 0) <= 26:
            bad(w, "minutes 14 to 25")
        if words(m.get("summary", "")) > 50:
            bad(w, "summary over 45 words")
        br = m.get("briefing", [])
        bw = sum(words(p) for p in br)
        if not 4 <= len(br) <= 6 or not 420 <= bw <= 860:
            bad(w, "briefing has %d paragraphs / %d words (want 4 to 6 / 450 to 800)" % (len(br), bw))
        if len(m.get("do", [])) != 4 or len(m.get("dont", [])) != 4:
            bad(w, "do and dont need 4 each")
        for c in m.get("cases", []):
            if c not in CASE_IDS:
                bad(w, "unknown case id %r" % c)
        cards = m.get("cards", [])
        if len(cards) != 6 or any(len(c) != 3 for c in cards):
            bad(w, "exactly 6 cards (q, a, note)")
        for c in cards:
            if len(c) == 3 and words(c[1]) > 40:
                bad(w, "card answer over 35 words: %s" % c[0][:50])
        calls = m.get("calls", [])
        if len(calls) != 3 or any(len(c) != 3 for c in calls):
            bad(w, "exactly 3 calls (statement, is_green, why)")
        else:
            flags = [c[1] for c in calls]
            if not all(isinstance(f, bool) for f in flags) or all(flags) or not any(flags):
                bad(w, "calls need at least one True and one False (real bools)")
        check_challenge(w, m.get("challenge"), w)
        if m.get("challenge", {}).get("id") != "ch-" + w:
            bad(w, "challenge id should be ch-%s" % w)
        srcs = m.get("sources", [])
        if not 2 <= len(srcs) <= 5:
            bad(w, "2 to 4 sources")
        for s in srcs:
            check_url(w, s[1] if len(s) == 2 else None)
        if w not in figs:
            bad(w, "no FIGS entry")
    cap = pack.get("capstone", {})
    check_challenge(name + " capstone", cap, tid, capstone=True)
    if cap.get("id") != "cap-" + tid:
        bad(name, "capstone id should be cap-%s" % tid)
    if tid not in figs:
        bad(name, "no FIGS entry for the track (%s)" % tid)
    for k, spec in figs.items():
        check_fig("%s FIGS[%s]" % (name, k), spec)


def check_cases():
    mod, src = load("content_cases")
    text_rules("content_cases", src)
    ids = [c.get("id") for c in mod.CASES]
    if set(ids) != CASE_IDS:
        bad("content_cases", "ids differ from the list: missing %s extra %s" % (sorted(CASE_IDS - set(ids)), sorted(set(ids) - CASE_IDS)))
    for c in mod.CASES:
        w = c.get("id")
        for k in ("id", "company", "year", "role", "tone", "title", "summary", "story", "lesson", "sources"):
            if k not in c:
                bad(w, "case misses %s" % k)
        if c.get("tone") not in ("exemplary", "cautionary", "mixed"):
            bad(w, "tone")
        if not 2 <= len(c.get("story", [])) <= 4:
            bad(w, "story 2 to 4 paragraphs")
        if not c.get("sources"):
            bad(w, "needs sources")
        for s in c.get("sources", []):
            check_url(w, s[1])


def check_library():
    mod, src = load("content_library")
    text_rules("content_library", src)
    seen = set()
    for r in mod.RESOURCES:
        if len(r) != 8:
            bad("library", "resource needs 8 fields: %r" % (r[:2],))
            continue
        rid, title, by, kind, cost, url, tracks, why = r
        if rid in seen:
            bad(rid, "duplicate id")
        seen.add(rid)
        if kind not in mod.KINDS:
            bad(rid, "kind %r" % kind)
        if cost not in ("free", "paid"):
            bad(rid, "cost")
        check_url(rid, url)
        for t in tracks:
            if t not in TRACK_IDS:
                bad(rid, "track %r" % t)
    if len(seen) < 70:
        bad("library", "only %d resources (want 80+)" % len(seen))
    for t in TRACK_IDS:
        n = sum(1 for r in mod.RESOURCES if t in r[6])
        if n < 6:
            bad("library", "track %s has only %d resources" % (t, n))


def main(args):
    names = args or [n for n in list(PROGRAMS) + ["content_cases", "content_library"]
                     if os.path.exists(os.path.join(SERVER, n + ".py"))]
    for n in names:
        n = n.replace(".py", "")
        try:
            if n in PROGRAMS:
                check_program(n)
            elif n == "content_cases":
                check_cases()
            elif n == "content_library":
                check_library()
            else:
                bad(n, "unknown content file")
        except Exception as e:  # a syntax error or a missing name
            bad(n, "could not load: %r" % e)
    if problems:
        print("\n".join(problems))
        print("%d problem(s)" % len(problems))
        sys.exit(1)
    print("OK (%s)" % ", ".join(names))


if __name__ == "__main__":
    main(sys.argv[1:])
