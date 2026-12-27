"""/day-rate-calculator: the rate calculator as a plain page that search engines and people without an account can read.
The same sum as #rate in the app (theme/assets/dc-rate.js, loaded here too), the formula in words, and three examples worked out by hand
(tools/testing/test_desk.js checks them against the code). It names no tax rate: everybody types their own.

The look, the address and the route helper come from seo_routes.py, which is generated: this module only adds its page to that module's
sitemap and llms.txt lists while the server runs.
"""
import html
import json

from . import seo_routes as S

PATH = "/day-rate-calculator"
TITLE = "Day rate calculator for freelancers"
DESC = "Work out your day rate from the income you want to keep, your own tax rate, your costs and your unpaid days. Free, no account, with the formula and worked examples."
CHECKED = "27 December 2026"
FIELDS = [("keep", "What you want to keep in a year, after tax", "60000", "decimal"), ("tax", "Your own tax rate, in % (income tax and social contributions together)", "25", "decimal"),
          ("costs", "What your business costs in a year", "10000", "decimal"), ("week", "Days you work in a week", "5", "decimal"),
          ("off", "Days off in a year: holidays, public holidays, sick days", "35", "numeric"),
          ("unpaid", "Days in a week nobody pays for: selling, invoices, learning", "1", "decimal"), ("hours", "Hours in a working day", "8", "decimal"), ("cur", "Currency", "$", "text")]
EXAMPLES = [   # by hand: (who, sums, result)
    ("Five days a week, 35 days off, one unpaid day a week", ["60,000 to keep, 25% tax: 60,000 / 0.75 = 80,000 before tax", "80,000 + 10,000 costs = 90,000 needed", "52 x 5 - 35 = 225 working days, four fifths of them paid: 180", "90,000 / 180"], "500 a day"),
    ("Four days a week, 28 days off, one unpaid day a week, no tax", ["40,500 to keep, 0% tax: 40,500 before tax", "40,500 + 13,500 costs = 54,000 needed", "52 x 4 - 28 = 180 working days, three quarters of them paid: 135", "54,000 / 135"], "400 a day"),
    ("Five days a week, 40 days off, a day and a quarter unpaid", ["90,000 to keep, 40% tax: 90,000 / 0.6 = 150,000 before tax", "150,000 + 30,000 costs = 180,000 needed", "52 x 5 - 40 = 220 working days, three quarters of them paid: 165", "180,000 / 165"], "1,090.91 a day"),
]
FAQ = [
    ("Which tax rate do I type?", "The share of your profit that goes to income tax and social contributions, all together. Take it from last year's tax bill, or ask the tax office or an accountant. It depends on your country, your income and your family, so this page doesn't guess it."),
    ("Why count unpaid days?", "Selling, invoices, learning and repairs take working days that no client pays for. Leave them out and the rate only works in a year without them."),
    ("Is this the price I should ask?", "It is the lowest rate that gives you the income you typed, if you sell all the paid days. What a client pays can be higher, because the work is worth more to them than your costs."),
    ("What happens if I give 20% off?", "You need a quarter more paid days for the same income. In the first example that is 45 more days in a year."),
]
SOURCES = [("IRS, Self-Employed Individuals Tax Center (United States)", "https://www.irs.gov/businesses/small-businesses-self-employed/self-employed-individuals-tax-center"),
           ("Canada Revenue Agency, small businesses and self-employed income", "https://www.canada.ca/en/revenue-agency/services/tax/businesses/small-businesses-self-employed-income.html")]


def page_html(o):
    e = html.escape
    s: dict = S.SEO
    fields = "".join('<label><span>%s</span><input name="%s" value="%s" inputmode="%s" maxlength="20" autocomplete="off" aria-describedby="e-%s"><small id="e-%s" class="er"></small></label>'
                     % (e(label), k, e(v), mode, k, k) for k, label, v, mode in FIELDS)
    examples = "".join("<h3>%s</h3><ul>%s</ul><p><strong>= %s</strong></p>" % (e(who), "".join("<li>%s</li>" % e(x) for x in sums), e(res)) for who, sums, res in EXAMPLES)
    ld = json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "@id": o + PATH + "#page", "url": o + PATH, "name": TITLE, "description": DESC, "inLanguage": "en", "isPartOf": {"@id": o + "/#site"}, "about": {"@id": o + "/#app"}},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}]}).replace("</", "<\\/")
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s | %(name)s</title><meta name="description" content="%(desc)s"><link rel="canonical" href="%(o)s%(path)s">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<meta property="og:type" content="website"><meta property="og:site_name" content="%(name)s"><meta property="og:title" content="%(title)s"><meta property="og:description" content="%(desc)s">
<meta property="og:url" content="%(o)s%(path)s"><meta property="og:image" content="%(o)s/_/theme/og-image.png"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/_/theme/%(icon)s"><script type="application/ld+json">%(ld)s</script>
%(style)s
<style>form{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px 24px;margin:18px 0;align-items:end}label span{display:block;font-weight:600;font-size:15px;margin-bottom:5px}
input{font:inherit;color:inherit;background:transparent;border:1px solid #7f8f92;border-radius:8px;padding:10px 12px;width:100%%}input:focus-visible,a:focus-visible{outline:3px solid #0b6e6e;outline-offset:2px}
input[aria-invalid]{border-color:#b42318;border-width:2px}.er{display:block;min-height:1.4em;font-weight:600}.out{border-top:2px solid var(--line);border-bottom:2px solid var(--line);padding:16px 0}.out b{font-size:40px;line-height:1.1}.out p{margin:6px 0}
code{display:block;white-space:pre-wrap;font:15px/1.7 ui-monospace,Consolas,monospace}</style></head>
<body><header><div class="wrap"><div class="brand"><img src="/_/theme/%(icon)s" alt="" width="52" height="52">%(name)s</div>
<h1>Work out your day rate</h1><p class="lead">What you want to keep, your tax, your costs and the days nobody pays for give one number. No account, and what you type stays in this browser.</p></div></header>
<main><div class="wrap">
<form id="rate" novalidate>%(fields)s</form>
<div class="out" role="status"><p><b data-out="day">500</b> a day, <span data-out="hour">62.50</span> an hour</p><p data-out="sum"></p><p data-out="more"></p></div>
<p><a class="cta" href="/#rate">Use this rate in a proposal</a></p>
<h2>The formula</h2>
<code>before tax = what you keep / (1 - tax rate)
needed     = before tax + costs
paid days  = (52 x days a week - days off) x (days a week - unpaid days a week) / days a week
day rate   = needed / paid days</code>
<h2>Three examples, worked out by hand</h2>%(examples)s
<h2>Questions</h2>%(faq)s
<h2>Finding your own tax rate</h2><p>Self-employed people pay their own social contributions as well as income tax. Start at your tax office. Pages opened on %(checked)s:</p><ul>%(sources)s</ul>
<p>This is a sum, not tax advice.</p>
<h2>About %(name)s</h2><p>%(about)s</p><p><a href="/about">More about %(name)s</a></p>
</div></main>
<footer><div class="wrap">%(name)s is made by <a href="https://arkvital.com">Arkvital</a> in Montreal, Canada.</div></footer>
<script src="/_/theme/dc-rate.js"></script><script>DCRate.page(document.getElementById('rate'));</script>
</body></html>
""" % {"title": e(TITLE), "name": e(s["name"]), "desc": e(DESC), "o": e(o), "path": PATH, "icon": e(s.get("icon", "icon-512.png")), "ld": ld, "style": S._style(), "fields": fields,
       "examples": examples, "faq": "".join("<h3>%s</h3><p>%s</p>" % (e(q), e(a)) for q, a in FAQ), "checked": CHECKED,
       "sources": "".join('<li><a href="%s">%s</a></li>' % (e(u), e(n)) for n, u in SOURCES), "about": e(s["description"])}


_seo: dict = S.SEO
for _list, _entry in (("sitemap_extra", PATH), ("pages", [TITLE, PATH])):
    _rows: list = _seo.setdefault(_list, [])
    if _entry not in _rows:
        _rows.append(_entry)

if S.ROUTE:
    @S.ROUTE(PATH)
    def day_rate_page(**params):
        return S._file(page_html(S.origin()), "text/html; charset=utf-8")
