# Dealcraft: content brief (for the writers)

Dealcraft is a free, deeply researched training + certification site for business development (Nov 2026). Its promise:
graduates can confidently grow a business, find clients and sign deals. Audience, all of them at once: founders and
small-business owners who must sell, new BD reps and SDRs, account executives stepping into partnerships or enterprise
deals, consultants and agency owners, and managers on their way to Head or VP of Business Development. The basics all
fit in ONE module (`core-toolkit`); everything else is as practical, advanced and current as you can make it. Tone:
plain, confident, practical, consistently American English. The look is "corporate teal", but the content is what
matters: specific, sourced, useful on Monday morning.

**Format example:** `C:\Users\arkvi\Documents\CLAUDE\qa-mastery\server_code\content_core.py` is a finished program file
from a sibling app (QA testing). Copy its shape and its density exactly; only the subject differs.

**Range of businesses.** Business development is not only B2B SaaS. Spread the fictional companies in challenges across
kinds of business: software, a manufacturer, a logistics firm, a professional-services or consulting firm, an agency,
a food or consumer-goods brand selling to retailers or distributors, a clinic or medical-device firm, a hotel or
hospitality group, a construction or trades company, a fintech, an education provider. Mix deal sizes (a $4,000
contract to a $4M one) and regions (North America, Europe, Asia, Latin America). Companies and people in challenges are
fictional; give them plain, believable names (no puns).

**Facts must be source-checked.** Use WebSearch / web-fetch to confirm every number, date, name and quote you use.
Prefer primary sources (the original book or author page, the original research report, regulator or court documents,
company filings and press releases, standards bodies, official program docs). Where sources disagree say "about" or
"reported", or leave the detail out. Never invent a statistic or a quote. Vendor research (Gartner, Gong, HubSpot,
LinkedIn) is fine when you name who published it and say what it measured; be careful with famous "stats" that have no
traceable origin (say so, or drop them). If a page can't be read (Reddit, Medium are blocked), don't cite it.

**House style:** NO em dashes or en dashes anywhere (use commas, colons, parentheses, or "to" for ranges:
"20 to 30"). No buzzwords (streamline, empower, supercharge, unlock, elevate, seamless, cutting-edge, game-changer,
revolutionize). No emoji. No HTML or markdown inside strings. ASCII quotes (') are fine; avoid curly quotes.
Money: "$40,000", "$1.2M", "EUR 300,000" (write EUR, GBP, CAD; no currency symbols other than $).

## Program files (one per program): `server_code/content_<name>.py`

Each file is plain Python data, no imports, exporting `PACK` and `FIGS`:

```python
"""Program N, <Title> (track id "xxx"). Facts checked Nov 2026 against the linked sources."""

PACK = {
    "track": {
        "id": "neg", "code": "NEG", "order": 5, "title": "Negotiation and Closing", "role": "Anyone who has to get to signed",
        "credential": "Certificate in Negotiation and Closing", "fig": "neg",
        "blurb": "One or two sentences (<= 40 words): what this program makes you able to do, with a point of view.",
        "outcomes": ["4 outcomes, each <= 16 words, starting with a verb"],
    },
    "modules": [ ...exactly 4 modules, ids as assigned below, in order... ],
    "capstone": {challenge dict, id "cap-<track id>", fig "<track id>"},
}

FIGS = { "<name>": {"cap": "caption <= 70 chars", "n": [[id, x, y, w, "label", kind], ...], "e": [[from, to, dashed], ...]}, ... }
```

### Module dict (exactly these keys)

- `id`: as assigned. `title`: <= 48 chars. `minutes`: 14 to 25. `fig`: the module id (a FIGS key you define).
- `lab`: only where assigned below (a lab id), otherwise leave the key out.
- `summary`: 1 to 2 sentences, <= 45 words.
- `briefing`: 4 to 6 paragraphs, together 450 to 800 words. Dense, specific, current (2024 to 2026 developments where they
  matter), names frameworks, authors, research, laws and numbers with their source. Include at least one worked example
  with numbers somewhere in the module. Last paragraph = the senior take: where practitioners disagree, what most people
  get wrong, and what changes with AI.
- `do`: 4 strings, `dont`: 4 strings (each <= 22 words, a habit; `dont` phrased as the mistake: "Treating ... as ...").
- `cases`: 1 to 3 case ids from the CASE LIST below that illustrate the module (may be empty list).
- `cards`: exactly 6 tuples `(question, answer, note)`: recall flashcards. Answer <= 35 words, note "" or a short source
  hint (<= 12 words). Mix definitions, numbers, "what would you do first", and named-framework recall.
- `calls`: exactly 3 tuples `(statement, is_green, why)`: "Smart move or red flag?" judgement calls. `statement` is a
  realistic thing a founder, rep or BD lead says or does (first person or "The team ..."), <= 35 words. `is_green`
  True = a strong business developer would do this, False = a red flag. `why` <= 30 words. Each module needs at least
  one True and one False. Make them non-obvious (plausible red flags, counter-intuitive good moves).
- `challenge`: `{"id": "ch-<module id>", "title": <= 32 chars, catchy, "fig": "<module id>", "situation": 60 to 120 words
  with concrete numbers and a fictional company, "ask": one sentence, "model": 110 to 220 words, the answer a seasoned
  VP of Business Development would sign (concrete steps, numbers, what to say), "rubric": exactly 5 criteria
  (<= 14 words each, each checkable)}`.
- `sources`: 2 to 4 tuples `(label, url)`, real https URLs you opened, label says who/what/year.

The capstone has the same shape as a challenge but spans the whole program (situation 90 to 150 words, model 160 to 260).

### FIGS (line diagrams drawn in the page headers)

One per module (key = module id) and one per track (key = track id). Nodes on a 400 x 225 grid: `[id, x, y, w, label, kind]`,
every box is 26 px high, x >= 6, x + w <= 394, y between 10 and 190. Label fits: `len(label) * 6.3 + 12 <= w`
(so a 110-wide box holds about 15 characters). kind: `""` plain, `"b"` brand (the good move), `"a"` accent
(the risk, the gate, the signature), `"g"` ghost (context/data). 4 to 7 nodes, 3 to 7 edges `[from, to, 0|1]`
(1 = dashed). Boxes must not overlap (leave >= 10 px between them). Left-to-right or top-down flow reads best.

## Program and module ids (fixed; titles are suggestions you may sharpen)

| file | track id | code | order | title | modules (id: topic) |
|---|---|---|---|---|---|
| content_core.py | core | FND | 1 | Business Development Foundations | core-toolkit: the whole BD toolkit in one sitting (what BD is versus sales, marketing, partnerships and corporate development; growth via new customers, new markets, new offers and partners; the vocabulary: ICP, lead, MQL/SQL, opportunity, pipeline, win rate, cycle length, ACV, CAC, LTV; the BD operating rhythm; the senior critique) · core-icp: ideal customer profile and segmentation (firmographics and technographics, jobs to be done, pains and triggers, beachhead markets from Geoffrey Moore's Crossing the Chasm, buyer personas versus buying groups, using your best customers' data) · core-value: value propositions and positioning buyers repeat (April Dunford's positioning method, Strategyzer's value proposition canvas, quantifying value: cost, revenue, risk; ROI and payback stories; proof: case studies, references) · core-pipeline: the pipeline and its math (stages with exit criteria, conversion rates, pipeline coverage, the sales velocity formula, working backwards from a revenue target to activity) [lab: funnel] |
| content_growth.py | grow | GRW | 2 | Growth Strategy and Market Expansion | grow-options: where to grow (Ansoff matrix, adjacency moves from Chris Zook / Bain "Profit from the Core", McKinsey's three horizons and its critics, land-and-expand versus new logos, choosing with data) · grow-sizing: market sizing (TAM/SAM/SOM, top-down versus bottom-up, Fermi estimates, sanity checks, how investors read a sizing slide) [lab: tam] · grow-intl: international expansion (the Uppsala model, Ghemawat's CAGE distance framework, entry modes from exporting and distributors to JV and subsidiary, employer-of-record services, localization, regulation; Walmart Germany and Target Canada lessons) · grow-pricing: pricing and packaging for growth (value-based pricing, Van Westendorp price sensitivity meter, good-better-best tiers, usage-based pricing, price increases, discount governance and price waterfalls from McKinsey's pricing work) |
| content_prospecting.py | pro | PRO | 3 | Prospecting and Lead Generation | pro-accounts: choosing and researching target accounts (account tiering, trigger events and intent signals, account-based marketing 1:1 / 1:few / 1:many per ITSMA, research in 15 minutes) · pro-outbound: outbound that gets replies (cold email structure and deliverability: Google and Yahoo bulk sender rules from February 2024, SPF/DKIM/DMARC, spam-complaint thresholds; sequences and cadences; cold calling; LinkedIn; the law: CAN-SPAM, CASL, GDPR and PECR basics) · pro-inbound: inbound, content and events (thought leadership research such as the Edelman and LinkedIn B2B thought leadership reports, the LinkedIn B2B Institute's 95-5 rule with Ehrenberg-Bass, webinars, trade shows and their real ROI, lead capture and fast follow-up) · pro-network: referrals, networking and warm introductions (referral programs, asking for introductions, double-opt-in intros, Granovetter's strength of weak ties and the 2022 LinkedIn experiment published in Science, giving before asking) |
| content_selling.py | sel | SEL | 4 | Discovery and Consultative Selling | sel-discovery: discovery that finds real pain (Neil Rackham's SPIN research, question types, active listening, quantifying the cost of the problem, Keenan's Gap Selling, call structure and talk ratios with care about vendor stats) · sel-qualify: qualifying and disqualifying (BANT and why it ages badly, MEDDIC and MEDDPICC and their origin at PTC, champions versus coaches, economic buyers, disqualifying early to protect time) · sel-committee: selling to buying groups (Gartner's research on B2B buying groups and the share of time buyers spend with suppliers, CEB's The Challenger Sale and its critics, multithreading, building consensus, helping the champion sell internally) · sel-proposal: proposals, demos and business cases (tailored demos, mutual action plans, proposal structure, ROI business cases, the "no decision" problem and Dixon and McKenna's The JOLT Effect research) |
| content_negotiation.py | neg | NEG | 5 | Negotiation and Closing | neg-prep: negotiation preparation (BATNA, reservation price, ZOPA, interests versus positions from Fisher and Ury's Getting to Yes, the Harvard Program on Negotiation, preparing a concession plan with tradeables) [lab: zopa] · neg-table: at the table (anchoring research such as Galinsky and Mussweiler 2001, first offers, concession patterns, Chris Voss's tactical empathy and calibrated questions, silence, handling hardball tactics and last-minute nibbles, negotiating by email) · neg-procurement: procurement, RFPs and enterprise buying (what procurement is measured on, RFP go/no-go decisions, security questionnaires and SOC 2 / ISO 27001, vendor onboarding, public-sector tenders and the WTO Government Procurement Agreement, e-auctions) · neg-contracts: contracts and getting to signed (MSA, SOW, order form, NDA; key terms: limitation of liability, indemnities, payment terms, auto-renewal, IP, termination; redlining etiquette; e-signature law: the US ESIGN Act 2000 and EU eIDAS; when to bring in a lawyer; closing plans and why deals slip at signature) |
| content_partners.py | par | PAR | 6 | Partnerships, Channels and Alliances | par-types: the partnership map (referral, reseller and VAR, distributor, technology and integration partners, OEM and white-label, co-marketing, strategic alliance, joint venture; which fits when; what each partner needs to earn) · par-channel: building a channel program (partner recruitment and tiers, margins and referral fees, deal registration, channel conflict, partner enablement, market development funds, ecosystem-led growth and account mapping as popularized by Crossbeam) · par-alliance: strategic alliances and joint ventures (why many alliances underperform, with sourced research; governance, joint business plans, exit clauses; the Starbucks and PepsiCo North American Coffee Partnership; co-development and co-innovation deals) · par-marketplace: cloud marketplaces and platform ecosystems (AWS, Azure and Google Cloud marketplaces, co-sell programs, private offers, committed-spend drawdown, app ecosystems like Shopify's and Salesforce AppExchange, the risk of platform dependence) |
| content_revops.py | ops | OPS | 7 | Revenue Operations and Forecasting | ops-crm: CRM and pipeline hygiene (stage definitions with exit criteria, required fields, deal reviews, data decay, picking a CRM for a 3-person versus 300-person team) · ops-metrics: the numbers that run BD (CAC, LTV, CAC payback, gross and net revenue retention, win rate, sales cycle, the SaaS magic number, Rule of 40, Goodhart's law in sales targets; adapt for non-SaaS businesses) [lab: unit] · ops-forecast: forecasting (forecast categories commit / best case / pipeline, weighted pipeline and its traps, deal slippage, forecast calls, accuracy research from named sources) [lab: forecast] · ops-ai: AI and tools in business development (AI research and drafting assistants, AI SDR agents and their reply-rate reality, conversation intelligence, call-recording consent laws including two-party consent US states, the FCC's 2024 ruling that AI voices in robocalls fall under the TCPA, the EU AI Act transparency duties as of Nov 2026, what stays human) |
| content_leadership.py | lead | LED | 8 | Scaling BD and Strategic Deals | lead-team: building the BD and sales team (founder-led sales first, when to hire the first rep, SDR/AE/AM roles, ramp time, quota capacity, compensation plans and OTE splits, accelerators, hiring for coachability; sources like Pete Kazanjy's Founding Sales and Aaron Ross's Predictable Revenue) · lead-accounts: key account management and expansion (net revenue retention, account plans, QBRs, land and expand, white-space maps, the handoff to customer success, churn signals, strategic account management research from SAMA) · lead-corpdev: corporate development and M&A as growth (build, buy or partner, acqui-hires, M&A success-rate research and its limits, LOI, due diligence, integration, earn-outs; Disney and Pixar versus HP and Autonomy) · lead-ethics: law, ethics and trust in deals (the US FCPA, the UK Bribery Act 2010 and the UK's newer "failure to prevent fraud" offence, gifts and hospitality rules, antitrust: price fixing, bid rigging and no-poach agreements, sanctions screening, conflicts of interest, the Siemens 2008 and Airbus 2020 settlements; trust as a long-term asset) |

Labs exist (do not write them, just reference by id): `funnel` (work backwards from a revenue target to opportunities,
meetings and outreach through stage conversion rates), `tam` (top-down versus bottom-up market sizing),
`zopa` (a negotiation round: BATNAs, reservation prices, anchors and concessions), `unit` (CAC, LTV and payback from
a few inputs), `forecast` (call a quarter from a weighted pipeline with slippage).

## CASE LIST (ids for `cases`; written separately in content_cases.py)

walmartde (Walmart's exit from Germany, 2006), targetca (Target Canada, 2013 to 2015), uberchina (Uber sells its China
business to Didi, 2016), starbuckspepsi (Starbucks and PepsiCo North American Coffee Partnership, 1994 onward, exemplary),
nokiams (Nokia's 2011 Windows Phone alliance with Microsoft and the 2013 sale of its phone business), daimler
(DaimlerChrysler merger 1998 and split 2007), aoltw (AOL and Time Warner merger, 2000), disneypixar (Disney buys Pixar,
2006, exemplary), instagram (Facebook buys Instagram, 2012), hpautonomy (HP buys Autonomy 2011, write-down 2012),
salesforce (Salesforce's early guerrilla BD and AppExchange ecosystem, exemplary), dropbox (Dropbox's referral program,
exemplary), hubspot (HubSpot and inbound marketing, exemplary), intelinside (Intel Inside co-marketing program from 1991,
exemplary), shopify (Shopify's partner and app ecosystem, exemplary), siemens (Siemens bribery settlements, 2008),
airbus (Airbus bribery settlements with France, the UK and the US, 2020), ibmdos (IBM licenses DOS from Microsoft, 1980 to 1981,
non-exclusive terms), atlassian (Atlassian's low-touch, no-traditional-sales-team model, mixed), theranos (Theranos and
the Walgreens partnership, due diligence failure), biontech (Pfizer and BioNTech COVID-19 vaccine partnership, 2020,
exemplary), aws (Amazon Web Services launch in 2006 as an adjacency move, exemplary), quibi (Quibi, 2020), kodak (Kodak
and the digital camera, a growth-strategy failure).

## Check your work

`python -I tools/content_check.py content_<name>` (from the app folder) must print `OK`. Fix everything it reports.

## Case files: `server_code/content_cases.py`

```python
CASES = [
    {"id": "walmartde", "company": "Walmart", "year": "2006", "role": "Market entry", "tone": "cautionary",
     "title": "<= 40 chars", "summary": "<= 40 words",
     "story": ["2 to 4 paragraphs, 60 to 120 words each: what happened, the business development decision behind it, the consequences, with dates and numbers from sources"],
     "lesson": "<= 40 words: the lesson for founders and BD leads",
     "sources": [("label", "https://...")]},   # 1 to 3 real sources
]
CASE_BY_ID = {c["id"]: c for c in CASES}
```
`role` is the BD area the case teaches (a short tag: "Market entry", "Alliance", "M&A", "Due diligence", "Referral growth",
"Channel", "Ecosystem", "Positioning", "Deal terms", "Compliance", "Growth strategy", ...). tone: exemplary | cautionary | mixed.
All 24 ids of the CASE LIST, in any order.

## The Library: `server_code/content_library.py`

```python
KINDS = {"guide": "Article", "paper": "Research", "course": "Course", "book": "Book", "video": "Talk / podcast",
         "tool": "Tool / template", "standard": "Law / standard"}
RESOURCES = [
    # (id, title, by, kind, cost, url, tracks, why)
    ("spin", "SPIN Selling", "Neil Rackham (McGraw-Hill, 1988)", "book", "paid",
     "https://...", ["start", "sel"], "<= 25 words: why it is worth the time"),
]
RES_BY_ID = {r[0]: r for r in RESOURCES}


def public(r):
    return {"id": r[0], "title": r[1], "by": r[2], "kind": r[3], "kind_label": KINDS[r[3]], "cost": r[4], "url": r[5],
            "tracks": [t for t in r[6] if t != "start"], "start": "start" in r[6], "why": r[7]}
```
80 to 100 resources; every program id (core grow pro sel neg par ops lead) in at least 8; about 12 marked "start".
cost: "free" or "paid". Link only official pages (publisher, author, journal, official docs, regulator, the tool's
own site). Open every URL to confirm it works.
