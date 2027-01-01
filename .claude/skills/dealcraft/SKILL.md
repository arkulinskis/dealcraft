---
name: dealcraft
description: Context, workflow and recipes for Dealcraft (folder dealcraft), the user's Anvil app built as native Anvil Forms (Python + HTML templates, a layout, custom components, RepeatingPanels). Dealcraft is a free, deeply researched business development training and certification site (8 programs, drills, smart-move-or-red-flag calls, labs, case files, the Deal Sense Check, the Pitch Clinic, Deal Day, exams, verifiable certificates). Load this before any feature request, bug fix, restyle, content change or deploy for this app.
---

# Dealcraft: working on the app

**What it is:** free training + certification in business development: finding clients, growing into new markets,
partnerships and signing deals. The user's brief (2026-11-28): "a learning app to understand everything there is in
the world of business development. Graduating this program allows the user to confidently navigate expanding their
business, finding clients, and signing deals. Design is corporate teal. Be creative, assume things, and go deep in
research." Audience: founders and small-business owners, new BD reps, AEs moving into bigger deals or partnerships,
consultants and agency owners, managers stepping up to Head/VP of BD. Foundations module 1 (`core-toolkit`) holds every
basic; the other 31 modules are advanced and current. Core loop per module: read a sourced briefing -> drill (recall
cards + "Smart move or red flag?" judgement calls, Leitner boxes) -> challenge with a rubric -> module complete; a
program's final exam issues a `DLC-...` certificate; Foundations + 4 specialist certificates = Certified Dealmaker
(track id "fellow", code CDM). Around it: 5 in-browser labs, the Library, 24 case files, the Deal Sense Check, the
Pitch Clinic, Deal Day, study plans. The engine was ported from QA Mastery (qamastery, itself from Product Expert);
content, look, hero, labs, clinic rules, cases, Library and Deal Day are new.

**Where it lives:**
- Folder `C:\Users\arkvi\Documents\CLAUDE\dealcraft\` = the git clone of **github.com/arkulinskis/dealcraft**,
  branch `master`. "git" layout: the folder *is* the Anvil app. Anvil pulls master; pushing is the deploy. Live:
  https://dealcraft.yourupskill.com (Anvil editor https://anvil.works/build/apps/XR7JLECE66HGSQAP).
- Made from `C:\Users\arkvi\Documents\CLAUDE\APP_MAKER\template-forms` (native Anvil Forms, Nov 2026).
- **README.md** lists every feature. Keep it up to date.

**What the user wants:** "Boardroom Teal" (from "corporate teal", 2026-11-28): cool mist page #F2F6F6 (not cream),
deep teal ink #0D2326, teal #0B6E6E (actions, focus, progress), brass #B8741A as the one accent (the signature, a closed
deal, the seal; as text #8A5410); dark #08181A with teal #3FC1B5 and brass #E8A54B. Schibsted Grotesk headings, Hanken
Grotesk body, JetBrains Mono only for numbers, codes and money. 10px radius, soft shadows, thin-line diagrams (PX.fig).
The landing's one authored moment is the live deal board (Components/DealBoard, PX.dealboard): eight fictional deals
slide Prospect -> Meeting -> Proposal -> Signed (FLIP transforms), five get a brass "Signed" stamp and the total counts
to $650k; each card links to the module that teaches the move that won it. App icon: teal tile, white three-bar funnel,
brass dot (also the seal's mark, PX.seal). Loader preset "fill". Free for now. Facts must be source-checked (same rule
as Marguru, AI Expert, QA Mastery). Claude assumes details and builds; Claude deploys. Mobile-first (390 px). Light and dark.

## Workflow for any change

1. `git pull --ff-only` (Anvil commits "Edited ..." when the user changes something in the IDE; read those commits).
2. Edit: a page's template and Python side by side (`client_code/Pages/X/form_template.html` + `__init__.py`).
3. `python tools/check.py` (no -I) -> **ALL CHECKS PASSED**: Anvil's validator (`anvil validate`, type-checks every
   template and Python file against Anvil's API), JS syntax, asset hashes (`tools/assets.py`), server tests.
   Needs the Anvil CLI once: `npm install -g @anvil-works/anvil-cli`.
4. `python -I tools/ui_test.py` (Docker Desktop running) -> **ALL UI TESTS PASSED**: the folder runs as-is in the
   open-source Anvil App Server (container `dealcraft-dev`) and headless Chrome walks tools/ui/flow.js, phone.js
   (true 390 px, no sideways scroll), admin.js and a11y.js (axe-core WCAG 2.2 AA on every page, light + dark, plus
   keyboard checks). Client edits show on reload; server edits need `--restart`. `--only a11y.js` runs one script.
   `--shots DIR` = screenshots of every page, desktop + phone, light + dark, guest + member: Read them.
5. Commit only your files as arkulinskis with the Co-Authored-By line; `git push origin master`.
   New tables/columns: tell the user to accept the **Schema Mismatch** alert ("The schema of the source code is correct").

## Architecture

```
anvil.yaml                 startup: module `startup`; db_schema; services; head_html (fonts, Prepsto, theme assets with ?v=)
client_code/
  startup.py               get_me, Privacy & Terms kit, router.start()
  router.py                PAGES (who may open each page), NAV (main menu), _form (page -> Form), go/href/replace
  state.py                 me(), call() (expected {"ok": False} -> toast + None), toast(), store, set_attr, dates
  auth.py                  sign in / up / reset / Continue with Google / sign out
  legal.py                 Privacy & Terms (installed from APP_MAKER/legal-kit; don't edit here)
  Layouts/Shell            header + account menu + footer + phone tab bar; slot "content"; refresh(page)
  Pages/                   Landing, Auth, Home (EXAMPLE), Profile, Admin (overview, feedback, users, demo data)
  Components/              custom components (Initials = the example); wrap any JS engine here
  Items/                   RepeatingPanel item templates: NavLink, ItemCard (EXAMPLE), FeedbackRow, UserRow
  Dialogs/                 dialog Forms for alert(): AddItem (EXAMPLE)
server_code/               common.py (C.*), Accounts, Admin, DemoData, Feedback, ExampleItems (EXAMPLE), SchemaCheck
theme/assets/              app.css (tokens + pages + the role layer), icons.css (generated), app-kit.js, theme.css
                           (loading spinner), icon.svg + PNGs (tools/make_icons.py)
tools/                     check.py, assets.py, build_icons.py, make_icons.py, ui_test.py + ui/, live/drive.mjs, testing/
```

## How things are done here

- **Page** = `client_code/Pages/X/` with `<anvil-form layout="Dealcraft.Layouts.Shell"><anvil-block slot="content">`
  and `class X(XTemplate)` taking `args=()` (the URL parts after `#x/`). Register it in router.py: `PAGES`, `_form`,
  and `NAV` if it belongs in the menu (max 4). Add its address to tools/ui/phone.js and its journey to flow.js.
- **The layout is reused between pages** (open_form keeps the Shell when the layout matches): anything in the Shell
  that depends on the user or the page goes in `Shell.refresh(page)`.
- **Navigation** = plain `<a href="#page">`; in code `router.go("page", arg)`; build links with `router.href`.
- **Static copy** = plain HTML in the template. **Text that changes** = a `Label` (role for the look).
- **Actions** = Anvil `Button` + `@handle("name", "click")`, roles `["btn", "btn-primary", "ic-plus"]`. Button roles
  are aliases of `.ui-btn` in app.css: `btn-primary`, `btn-ghost`, `btn-danger` + `btn-solid`, `btn-sm`, `btn-lg`,
  `btn-icon`, `btn-block`. Icons: role `ic-<name>` on Buttons/Links, `<i class="ic ic-<name>">` in HTML
  (names in app-kit.js `UI.ICONS`; add one there and run tools/build_icons.py).
- **Inputs** = TextBox / TextArea / DropDown / CheckBox (styled by app.css through `.ui input`, `.ui textarea`).
  Read `.text` / `.selected_value` / `.checked`; `pressed_enter` for Enter.
- **Plain HTML that changes** = `anvil:name="x"`, then `self.x.visible`, `self.x.classes["on"] = ...`,
  `self.x.style[...]`; attributes with `state.set_attr(self.x, "href", ...)`. Native clicks:
  `anvil:on-dom:click="self.x_click"` + `def x_click(self, event)`.
- **Lists** = `RepeatingPanel` + an `Items/` Form; never build repeated HTML strings. Bind fields in the item template
  (`bind:text="self.item['title']"`). Grid/flex CSS goes on the panel's items container: `.anvil-role-<role> > div`.
  Item -> page: `self.parent.raise_event("x-something", ...)` + `panel.add_event_handler("x-something", ...)`.
  Role `contents` lets a panel's items join the surrounding grid.
- **Dialogs** = a Form in `Dialogs/`, `alert(Form(...), buttons=[], role="app-dialog")`; it closes itself with
  `self.raise_event("x-close-alert", value=...)`. Yes/no: `confirm(text, title=..., buttons=[("Cancel", False), ("Delete", True)])`.
- **Toasts** = `state.toast(msg, "ok" | "error")` (Anvil Notification with roles).
- **Server calls** = `state.call("fn", ...)` for normal flows (expected `{"ok": False, "error"}` -> toast, returns None);
  a page that shows a friendly state instead (not found, private) calls `anvil.server.call` and checks `ok` itself.
  Server functions: `@anvil.server.callable(require_user=True)`, `C.require_user()` / `C.require_admin()`, ownership
  checks, return plain dicts (`C.ok(...)` / `C.fail("...")`), never other people's emails. Tables are `client: none`.
- **JavaScript** only for engines Python is too slow for (canvas, SVG drawing, WebGL, audio, maps, PDF): put it in
  `theme/assets/<name>.js`, load it in head_html (then `python tools/assets.py`), wrap it in one Python module
  (`from anvil.js import window`) and/or a `Components/` custom component. Little Hero Books is the worked example.

- **Accessibility (WCAG 2.2 AA, the legal bar; 2026-11-04)**: tools/ui/a11y.js runs axe-core on every page (light +
  dark, guest + member) and fails on serious problems; add new pages to its PUBLIC/MEMBER lists. The rules:
  - Text colours reach 4.5:1 on every surface: check new tokens (`--c-faint`, `--c-accent` used as text, status
    colours on their `-soft` fills). Text on good/bad/warn fills is `var(--c-on-status)` (white light, ink dark).
  - Every field has a name: wrap it in `<label class="ui-field"><span>Caption</span>...</label>`, or
    `state.set_control_attr(box, "aria-label", "...")` when the caption isn't a label (set it AFTER `.items` on a
    DropDown: Anvil rebuilds the select). Name/email/phone/password get `autocomplete` (set_control_attr).
  - The page's title Label is a heading: `state.heading(label, 1)` (one per page; Labels render as divs).
  - Toggle buttons say they're on: `.ui-seg` buttons get aria-pressed from the "on" class automatically (app-kit.js);
    elsewhere `state.set_control_attr(btn, "aria-pressed", ...)`. Never `role="tablist"` without real tabs.
  - Messages that appear are read out: roles msg-error/msg-note get role alert/status automatically; other changing
    Labels: `state.live(label)`. Hidden text just for screen readers: Label role `sr`.
  - When a click redraws a RepeatingPanel, keep the keyboard's place: give the item's button a `data-key` and call
    `state.refocus(panel, key)` after the event (PlanPlate's Items/Chip). Buttons have no `.focus()`: `state.focus(btn)`.
  - Images: content images get real alt text (photos: their caption); decorative ones `alt=""`; a Button icon image
    is set to alt="" automatically. Hidden anti-spam fields: `tabindex=-1`, `autocomplete=off`.

- **Design kit (2026-11-05)**: `APP_MAKER/design/README.md` is the bar for every visual change (craft floor, the
  "AI-made" tells, motion rules, worst-case data). app.css carries its CSS between `design-kit:start/end` (easing and
  duration tokens, browser surfaces, text wrapping, press feedback, gentle reduced motion): every transition uses
  `--ease-*` / `--dur-*`, no `ease-in`, no `transition: all`, no eyebrow labels, no gradient text. Checks:
  `python -I APP_MAKER/tools/design_check.py dealcraft` (source; check.py prints its summary) and tools/ui/design.js
  (rendered, desktop + phone, inside ui_test.py; add new pages to its PUBLIC/MEMBER). Deliberate exceptions:
  `design-ok: <rule>` comment on the line.

## App recipes

- **Content** lives in server_code/content_<program>.py: `PACK = {"track", "modules" (4), "capstone"}` and `FIGS`
  (one diagram per module id and per track id). Module shape: id, title, minutes, fig (= module id), lab (optional),
  summary, briefing[], do[4], dont[4], cases[], cards[(q, a, note)] (6), calls[(statement, is_green, why)] (exactly 3,
  at least one of each; True = a strong business developer would do this), challenge{id, title, fig, situation, ask,
  model, rubric[5]}, sources[]. Program ids and files: core (content_core), grow (content_growth), pro
  (content_prospecting), sel (content_selling), neg (content_negotiation), par (content_partners), ops (content_revops),
  lead (content_leadership). The brief for writers is tools/CONTENT_BRIEF.md; `python -I tools/content_check.py` checks
  every file (counts, word ranges, ids, case ids, labs, figure geometry, no em/en dashes or curly quotes, no buzzwords).
  After a FIGS change: `python -I tools/build_figs.py` (writes theme/assets/bd-figs.js = window.BD_FIGS, which px-kit.js
  merges into its FIGS) and `python tools/assets.py`. Card ids `<module>:c<n>` / `<module>:a<n>`: append, never reorder.
- **Range:** challenges spread across kinds of business (software, manufacturing, logistics, clinics, hotels, bakeries,
  consultancies, construction) and deal sizes ($4,000 to millions). Keep it that way: the user's audience includes
  small-business owners. Legal content (CAN-SPAM, CASL, GDPR, ESIGN, eIDAS, FCPA, UK Bribery Act and failure to prevent
  fraud, FCC/TCPA on AI voices, EU AI Act) is "as of November 2026": re-check before reusing.
- **Case files**: content_cases.py (role = BD area tag; tone exemplary/cautionary/mixed). Keep claims modest and
  sourced; say "reported" where sources differ.
- **Library**: content_library.py tuples (id, title, by, kind, cost, url, tracks incl. "start", why) + `RES_BY_ID`.
  Plan.WARMUP points at library ids. Link originals only.
- **Labs**: Labs.LABS (server list) + theme/assets/px-labs.js (`PX.lab(el, id, onDone)`, root classes .lab-fun,
  .lab-tam, .lab-zopa, .lab-unit, .lab-fc; sliders `input[data-k=...]`, results `[data-r=...]`, `.lab-verdict.ok` on
  pass). Pure maths in `PX.labTest` (test in Node: `global.window={}; require('./theme/assets/px-labs.js')`). Every
  start fails; passing settings: funnel 8% / 60% / 30% / 80 touches (coverage 4.2x; above 80 touches a week replies
  drop); tam 200k clinics, 40%, 5%, $3,000, top-down 0.5%; zopa walk-away $100k, anchor $150k, $10k first step, 4
  steps, 50% shrink; unit $40k, 25 new, $250, 75%, 2% churn; forecast = commit only Proposal-or-later deals with a
  champion and activity in 14 days (quarters come from 8 fixed seeds, FC.quarters, so a sound call can pass). A new
  lab: add both, a module `lab` field, the name in Pages/Module (lab_text), the flow/a11y/design/phone entries and the
  --shots list.
- **Diagrams**: `PX.fig(name)`: content FIGS (module and program ids) + generic ones in px-kit.js (director, judgement,
  strategy, influence, metrics, casefile, library, studio, riskplan and the five lab names). TRACK_FIG in
  client_code/px.py maps programs to their own ids.
- **Plans**: Plan.py (BACKGROUNDS new/founder/sales/consult/lead, GOALS clients/deals/expand/lead, ORDER per goal,
  WARMUP per background); stored on users.plan. Founders start with Prospecting after Foundations.
- **Certified Dealmaker rule**: Curriculum.FELLOW_NEED (4) + Exams.maybe_fellow. Ranks: Learning.RANKS (Prospector ->
  VP Business Development).
- **Deal Sense Check** (#check): server_code/Check.py (ITEM_IDS = 16 call items, one smart move and one red flag per
  program; BANDS), Pages/Check, Components/Radar, table `checks`. Answers are recorded server-side before the verdict
  shows; changing ITEM_IDS changes what old codes mean: append, don't reorder.
- **The Deal Table** (#table, Pages/Negotiate): engine server_code/DealTables.py (five fixed rules in its header, nothing random),
  deals server_code/content_tables.py, table deal_runs, 3D + offers chart theme/assets/dc-nd.js, styles dc-nd.css (dcn-*).
  public() is all the browser may see during play: never add hidden values to it (test_server.py checks for leaks). New deal =
  one dict in DEALS: options run from their end to the learner's, values in thousands, one hidden term, two useless questions, and
  a hand a and b. First two deals are free; the others need Lifetime.unlocked(user, was_free=True). LAST DEAL of a guest joins the account.
- **Your own deal** (#prep, Pages/Prep): DC.solve in dc-nd.js; nothing is sent to the server, the page says so: keep it true.
- **The Deal Desk** (#desk, #deal/<id|draft>/<deal|proposal|practise|follow|contract|review>; Pages/Desk, Pages/Deal, Tools/*):
  `deskbox.Box` is the deal a tool works on: "draft" = one deal in this browser (nothing sent), else a row of `desk_items`. Shared details
  (deskmath.SHARED) carry over between tools only after the person said yes (`you.carry`); without it a tool keeps "<tool>.<field>".
  Saves send changed fields with the value before (`base`); a field changed in another window comes back in `conflict` and is never
  overwritten. New field: add it to deskmath.FIELDS with a limit. Sums: `deskmath.add_up/proposal` (whole cents, tax rounded per line);
  the paper, Word and text all show that result. Follow-ups are copy only: the app never sends anything.
- **Promises to keep true**: a pasted contract is not saved or sent (Tools/Contract); the trainer's sound stays in memory (DCD.voice in
  dc-desk.js) and claims only silence, sentence length and gaps, no emotions; the pattern appears from ten reviews; tax rates are always typed.
- **Your own buyer** (#table/own): content_own.py turns price, floor and two costs into a deal in the shape of content_tables, unit = price / 50.
- **Day rate**: DCRate.calc in dc-rate.js serves #rate and /day-rate-calculator (RatePage.py). Hand examples in tools/testing/test_desk.js.
- **Law rows** (Tools/Follow LAW, clauses.SOURCES) were read on 27 December 2026: open the sources again before changing them.
- **Answers after writing:** get_challenge / get_exam never send the model answer or criteria; reveal_challenge / reveal_exam do, once an
  answer is written. Names are only ever typed ones (C.typed_name), never made from an email address.
- **Pitch Clinic** (#studio): rules in client_code/redpen.py (pure Python, no re: Skulpt-safe; the server imports it
  too, and test_server.py copies it into the mock app). Kinds: "email" (DOC_FIELDS subject, opener, problem, proof,
  offer, ask, signoff: a cold outreach email) and "plan" (a mutual action plan: PLAN_COLS prove / decide / sign with
  Items/RiskCard cards: step, owner, why, date). Studio.BRIEFS = practice briefs (warehouse and hospital emails,
  packline plan) whose `start` drafts must grade D and models A or B (tested). "My own" (#studio/own/email,
  #studio/own/plan) never calls the server. An empty doc scores 0.
- **Deal Day** (#loop): server_code/Loops.py (ROUNDS discovery / proposal / negotiation / exec; LOOPS midmarket,
  enterprise, partner with fictional buyer-side personas and pools of module challenges; VERDICTS Signed, Verbal yes,
  Stalled, Lost to no decision).
- **Feedback**: Prepsto link `dcxwbk2` (made 2026-11-28 as claude@claude.com, arkulinskis@gmail.com invited), in
  anvil.yaml, state.py, Shell and Library; listed in APP_MAKER/prepsto-links.json.

## Recipes

- **Lifetime ($39) paid feature:** client handler starts with `if not lifetime.gate("<feature>"): return` (`from ... import lifetime`); the server function checks `if not Lifetime.unlocked(me): return C.fail(Lifetime.LOCKED_MESSAGE)` (`from . import Lifetime`); add it to `PAID` in `server_code/lifetime_config.py`. Gate off (no `stripe_secret_key`) = everything free, so show prices or locks only when `lifetime.gate_on()`.
- **New table or column:** `db_schema` in anvil.yaml (same shape as the existing tables, `client: none`), then add it
  to server tests. Deploy, then the Schema Mismatch step. Personal data -> the legal kit (below).
- **New server function:** in a server module + tests in tools/testing/test_server.py (happy path, bad input,
  someone not allowed; public ones in `PUBLIC`).
- **Demo content:** DemoData.py (`is_demo=True`, `DEMO_TABLES`, children first).
- **Restyle:** tokens at the top of app.css (light and dark blocks), fonts in head_html, the spinner in theme.css
  (`python -I APP_MAKER/tools/loaders.py apply dealcraft <preset>`), `LEGAL_THEME` in startup.py.
- **Icon:** edit theme/assets/icon.svg, `python -I tools/make_icons.py`, then `python tools/assets.py`.

## Gotchas

- The local App Server (1.18) lags hosted Anvil: no `HtmlComponent.attrs` (use state.set_attr), `Notification(role=)`
  raises (state.toast falls back), notifications are `.anvil-alert[data-notify]`, components are wrapped in
  `<anvil-dropzone>` (app.css: `display: contents`). app.css styles both. Test on hosted Anvil too for big changes.
- Anvil's alert() without `large=True` is a 300 px modal: our role `app-dialog` widens it.
- Headless Chrome: Anvil's service worker breaks reused profiles (drive.mjs bypasses it); phone width needs device
  emulation (`MOBILE=390,844`), windows can't go below ~500 px.
- `require_secure_passwords` rejects leaked passwords: tests use random ones.
- Heredocs in the Bash tool mangle quotes: write files with the Write tool.
- A script's `el.focus()` doesn't always match `:focus-visible`, so tests check focus rings through the CSS rules,
  not computed styles. Never put `outline: none` on `input:focus` without `:not([type=checkbox]):not([type=radio])`.
- Never write Anvil's theme-colour token pattern (percent, `color:`, name, percent) in theme.css.

## Privacy & Terms (legal kit)

From `C:/Users/arkvi/Documents/CLAUDE/APP_MAKER/legal-kit`: change `apps/dealcraft.json`, then there
`python -I build.py dealcraft && python -I install.py dealcraft` (writes theme/assets/legal-kit.js,
client_code/legal.py, server_code/legal_server.py and the head_html tag), then `python tools/assets.py` and deploy.
Sign-up keeps the tick box (`legal.consent_field()` in Pages/Auth). Feedback = Prepsto only ("Submit feedback").
- Client and server modules share ONE Python package: a server module can't have the same name as a client
  package or module (server `Items.py` + client `Items/` = "Cannot resolve imported module"). The template's example
  server module is `ExampleItems.py` for that reason.

## Recorded lessons
`#audio` (Pages/Audio) and the bar on lesson pages (Components/RecordingBar) play the course read aloud, from the private Cloudflare bucket `yourupskill-voice`.
The paywall (server_code/Recordings.py) is ALWAYS up, also before a Stripe key exists: only the free sample plays without a purchase. App Secret `voice_key`.
Shared files: edit them in APP_MAKER/new-dawn/kit/voice and run `voice_rollout.py apply`, not here. `recordings_data.py` is generated. After changing course text: course-voice/run.py, media/voice/voice_r2.py upload, `voice_rollout.py data`.
Test: `python tools/testing/test_recordings.py`.

## First principles
`#principles` (Pages/Principles) and the strip on lesson pages (Components/PrincipleStrip): the few principles of this field, the rule sold in place of each, a sorting drill, and which principle every lesson trains.
Texts: APP_MAKER/principles/content/dealcraft.json, never `content_principles.py` (generated). Shared files: APP_MAKER/principles/kit. Every text there is also recorded, so after a change follow the steps at the top of APP_MAKER/principles/rollout.py.
A new lesson needs a line under `pages`. Test: `python tools/testing/test_principles.py`.
