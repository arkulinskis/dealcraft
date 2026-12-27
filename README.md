# Dealcraft

**Dealcraft** is a free, deeply researched training and certification site for business development: finding
clients, growing into new markets, building partnerships and signing deals. It is for founders and small-business
owners who have to sell, new BD reps, account executives moving into bigger deals, consultants and agency owners, and
managers stepping up to Head of BD. Every basic is packed into one module; the other 31 go deep. It teaches through
short sourced briefings, spaced-repetition drills, "Smart move or red flag?" judgement calls, written deal scenarios
with rubrics, in-browser labs, 24 real case files and self-assessed final exams with verifiable certificates. Look:
"Boardroom Teal". Built on [Anvil](https://anvil.works) as native Anvil Forms (Python + HTML templates, a layout,
custom components, RepeatingPanels).

- **App repo:** github.com/arkulinskis/dealcraft (branch `master`). Anvil pulls `master`.
- **Live:** https://dealcraft.yourupskill.com (Anvil editor: https://anvil.works/build/apps/XR7JLECE66HGSQAP)
- **Siblings:** QA Mastery (qamastery), Product Expert, AI Expert. The learning engine (Learning/Exams/Credentials,
  Check, Studio, Loops, Plan, Drill/Rubric components, the labs frame) was ported from QA Mastery; content, look, hero,
  labs, clinic rules, Deal Day, cases and Library are new.

## What it does

**For everyone (no account needed):**
- **Landing page** (`#landing`): the hero is a live deal board: eight fictional deals (a $4,000 bakery account to a
  $1.1M construction contract) slide Prospect, Meeting, Proposal, Signed; five get a brass "Signed" stamp and the
  quarter counts to $650k. Each card links to the module that teaches the move that won it. Then a Watch section (the pitch video https://youtu.be/UXXuJFEhLfw and the how-to https://youtu.be/rRUgepAvXV4: local covers `yt-cover.jpg` + `yt-cover-howto.jpg`, youtube-nocookie loads only on press, legal-kit provider `youtube_play`), then the three practice
  tools, "busy vs effective", how learning works, the 8 programs, the 5 labs, 3 case files, a sample certificate with
  a credential lookup, the Honour Roll and an FAQ for each audience.
- **Programs** (`#tracks`, `#tracks/<id>`): 8 programs x 4 modules + a capstone each:
  1. *Business Development Foundations* (core): the whole BD toolkit in one sitting; ideal customer profile and
     segmentation; value propositions buyers repeat; the pipeline and its math.
  2. *Growth Strategy and Market Expansion* (grow): where to grow; market sizing investors believe; international
     expansion without a disaster; pricing and packaging for growth.
  3. *Prospecting and Lead Generation* (pro): choosing and researching target accounts; outbound that gets replies,
     legally; inbound, content and events; referrals and warm introductions.
  4. *Discovery and Consultative Selling* (sel): discovery that finds real pain; qualifying and disqualifying; selling
     to buying groups; demos, proposals and the no-decision problem.
  5. *Negotiation and Closing* (neg): BATNA, ZOPA and tradeables; anchors, concessions and tactics; procurement, RFPs
     and enterprise buying; contracts and getting to signed.
  6. *Partnerships, Channels and Alliances* (par): the partnership map; building a channel program; strategic
     alliances and joint ventures; cloud marketplaces and platform ecosystems.
  7. *Revenue Operations and Forecasting* (ops): CRM hygiene; the numbers that run BD; forecasting a quarter you can
     defend; AI in BD, its limits and the law.
  8. *Scaling BD and Strategic Deals* (lead): building the team; key accounts; build, buy or partner (M&A); law, ethics
     and trust in deals.
  Foundations + any four specialist certificates earns the **Certified Dealmaker** credential (code CDM).
- **Module briefings** (`#module/<id>`): briefing, Do / Avoid, case files, sources, further reading, and the lab where
  there is one.
- **Labs** (`#labs`, `#labs/<id>`), all in the browser (theme/assets/px-labs.js): *Pipeline math* (funnel: work a
  $600,000 quarter back to activity; early conversion beats more touches), *Market sizer* (tam: top-down vs bottom-up
  for dental-clinic software), *Negotiation round* (zopa: walk-away, anchor and shrinking concessions against a
  hidden buyer ceiling), *Unit economics* (unit: CAC, LTV, payback), *Call the quarter* (forecast: categorise twelve
  deals, see what slips).
- **Case files** (`#cases`): 24 sourced cases: Walmart in Germany, Target Canada, Uber China, Starbucks and PepsiCo,
  Nokia and Microsoft, DaimlerChrysler, AOL Time Warner, Disney and Pixar, Facebook and Instagram, HP and Autonomy,
  Salesforce, Dropbox's referrals, HubSpot, Intel Inside, Shopify's ecosystem, Siemens, Airbus, IBM and DOS,
  Atlassian, Theranos and Walgreens, Pfizer and BioNTech, AWS, Quibi, Kodak.
- **The Library** (`#library`): 100 books, research, free guides, courses, talks, tools and laws, filtered by program.
- **Deal Sense Check** (`#check`): 16 smart-move-or-red-flag calls, scored on the server, a radar by program and a
  shareable result link.
- **The Deal Table** (`#table`): six invented deals, two hands each, five or six terms at once against someone with fixed, hidden
  interests and a limit. Eight moves, then both sides' cards. Rules and arithmetic in `server_code/DealTables.py`, the deals in
  `server_code/content_tables.py`, the 3D table in `theme/assets/dc-nd.js` (three.js through `nd-stage.js`).
- **Your own deal** (`#prep`): the same arithmetic on your real terms, computed and saved only in the browser.
- **The Deal Desk** (`#desk`, `#deal/<id>/<tool>`): a person's real deals, typed once and used in a proposal builder (print, Word, text),
  a price trainer with the microphone (measured in the browser), your own scripted buyer at the Deal Table (`#table/own`), follow-up drafts,
  a contract check that never leaves the browser, and win and loss reviews. Ten open deals free, 30 with lifetime access. One deal works
  without an account and stays in the browser. Rules and sums in `client_code/deskmath.py`, server in `server_code/Desk.py`.
- **Day rate** (`#rate`, and the public page `/day-rate-calculator` from `server_code/RatePage.py`): one sum, in `theme/assets/dc-rate.js`.
- **Walk into a restaurant and sell** (`#walkin`): a script, a private day-by-day log, and the owner's own case (Admin, "Walk-in case"), hidden until it is written and switched on.
- **Pitch Clinic** (`#studio`): rule-based, sourced margin notes on a cold email (subject, opener, problem, proof,
  offer, ask, sign-off) or a mutual action plan (prove, decide, sign). Three practice briefs; "My own" stays on the device.
- **Verify** (`#verify/<code>`) and **certificates** (`#certificate/<code>`), codes `DLC-<PROGRAM>-<YEAR>-<6>`.

**For members:** dashboard with streak, rank (Prospector to VP Business Development), due reviews and the next step;
spaced-repetition review; challenges with model answers and rubrics; final exams; credentials (LinkedIn, copy link,
Honour Roll opt-in); a week-by-week study plan from background, goal and hours; **Deal Day** (`#loop`): one deal in
four timed rounds (discovery, proposal review, negotiation, executive sign-off) with buyer-side personas, three deal
formats and a verdict from Signed to Lost to no decision.

**For admins:** overview, users, feedback, credentials (revoke), demo data, status report.

Feedback: Prepsto link `dcxwbk2` ("Submit feedback" in the footer).

## Setting it up in Anvil (once)

1. Anvil editor: **Create app → Clone from GitHub**, paste `https://github.com/arkulinskis/dealcraft`.
2. Check the **Users** service (email + password, Continue with Google, sign-up on).
3. Accept the **Schema Mismatch** alert with **"The schema of the source code is correct"**.
4. **App Secrets**: create `admin_emails` = your email (never written in the code). Run it, sign in with **Continue with
   Google** using that email (it becomes the admin), then **Publish**.
5. Admin status report (users, rows, errors): `/_/api/admin/status` while signed in as an admin.
6. Lifetime access ($39 once, four more Deal Table opponents and 30 open deals; optional): everything stays free until you add the App Secret `stripe_secret_key`.

<!-- libraries:start -->
## Libraries and outside services

What this project uses besides its own code. Generated by `APP_MAKER/tools/libraries.py`; to change it, edit `APP_MAKER/libraries/catalog.py` and re-run the script.

| Name | How it gets in | Used here for |
|---|---|---|
| [YouTube embeds](https://developers.google.com/youtube/player_parameters) | Outside web service | Plays a YouTube video inside the page (the privacy-friendlier youtube-nocookie address). |
| [Stripe Payment Links](https://stripe.com/payments/payment-links) | Outside web service | A ready-made Stripe checkout page for one product or price, shared as a link. |
| [Google Fonts](https://fonts.google.com) | Loaded from a CDN | Hanken Grotesk, JetBrains Mono, Schibsted Grotesk |

**Built into the browser:** localStorage, Clipboard.

**Anvil platform:** Anvil, Anvil Data Tables, Anvil JS bridge (anvil.js), Anvil Secrets, Anvil Users, Anvil Google service, Anvil HTTP, Anvil Media.

**Build and test tools (not shipped):** axe-core, Node.js, Headless Chrome (DevTools Protocol), PyYAML.

<!-- libraries:end -->

## Working on it

See `.claude/skills/dealcraft/SKILL.md`. In short:

```
python tools/check.py                    # Anvil's validator, JS syntax, asset hashes, server tests -> ALL CHECKS PASSED
python -I tools/content_check.py         # the content files against tools/CONTENT_BRIEF.md
python -I tools/build_figs.py            # module diagrams -> theme/assets/bd-figs.js (then python tools/assets.py)
python -I tools/ui_test.py               # the real app in the Anvil App Server (Docker) driven by headless Chrome
python -I tools/ui_test.py --shots DIR   # + screenshots of every page (desktop/phone, light/dark, guest/member)
git push origin master                   # deploy
```

## Project layout

```
client_code/    startup.py, router.py, state.py, px.py, redpen.py, auth.py, legal.py; Layouts/Shell, Pages/*, Components/*, Items/*, Dialogs/*
server_code/    content_*.py (programs, cases, Library), Curriculum, Learning, Exams, Credentials, Check, Studio, Loops, Plan, Labs,
                DemoData, Accounts, Admin, Feedback, SchemaCheck, legal_server
theme/assets/   app.css, px-kit.js (diagrams, deal board, seal, certificate, radar), px-labs.js, bd-figs.js (generated),
                app-kit.js, theme.css (spinner), icon.svg + PNG icons
tools/          check.py, content_check.py, CONTENT_BRIEF.md, build_figs.py, assets.py, ui_test.py + ui/, live/drive.mjs, testing/
```
