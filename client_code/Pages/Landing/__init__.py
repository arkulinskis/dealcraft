import anvil.server
from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import LandingTemplate
from ... import lifetime, px, router, state

SAMPLE = {"holder": "Priya Raman", "credential": "Certificate in Negotiation and Closing", "code": "DLC-NEG-2026-T4WX9N",
          "track": "neg", "demo": True,
          "modules": ["Preparing: BATNA, walk-away and the zone", "At the table: anchors and concessions",
                      "Procurement, RFPs and enterprise buying", "Contracts and getting to signed"]}
SAMPLE_DAYS_AGO = 12   # fallback only: the real date comes from get_catalog (sample_issued)
SAY = {"give": "The bakery takes the hotel's terms. Selling elsewhere would have been better.",
       "split": "Both meet in the middle on every term. It works, and both leave money behind.",
       "trade": "The bakery gives on price and gets a longer contract and its name on the menu. Both do better than by splitting."}
SHOWN_CASES = ["intelinside", "disneypixar", "walmartde"]


class Landing(LandingTemplate):
    """#landing (Persuade): the front door. The hero is the example deal on the 3D Deal Table, then the
    practice tools, the live deal board (Components/DealBoard), busy vs effective as a table, how learning works, the programs (get_catalog),
    the labs (get_labs), three case files, the sample certificate with a credential lookup, the Honour Roll
    (get_honour_roll) and questions. Static copy lives in the template."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        me = state.me()
        self.guest_cta.visible, self.member_cta.visible = not me, bool(me)
        self.band_guest.visible, self.band_member.visible = not me, bool(me)
        self.sample_cert.cert = dict(SAMPLE, issued=str(window.Date(window.Date.now() - SAMPLE_DAYS_AGO * 86400000).toISOString()))
        state.set_control_attr(self.code_box, "aria-label", "Credential ID")
        self._hero()
        self._price()
        cat = state.call("get_catalog")
        if cat and cat.get("sample_issued"):
            self.sample_cert.cert = dict(SAMPLE, issued=cat["sample_issued"])
        if cat:
            self.programs_panel.items = cat["tracks"]
            n = self.dom_nodes
            n["n_tracks"].textContent = str(len(cat["tracks"]))
            n["n_modules"].textContent = str(cat["totals"]["modules"])
            n["n_cases"].textContent = str(cat["cases"])
            n["n_items"].textContent = str(cat["totals"]["items"])
        self.labs_panel.items = anvil.server.call_s("get_labs")["labs"]
        cases = anvil.server.call_s("get_cases")
        self.cases_panel.items = [c for c in cases["cases"] if c["id"] in SHOWN_CASES]
        honour = anvil.server.call_s("get_honour_roll")["items"][:6]
        self.honour_panel.items = honour
        self.no_honour.visible = not honour
        self.honour_panel.visible = bool(honour)

    def _hero(self):
        """The example deal with both sides open: three ways to make it, or click any option."""
        ex = anvil.server.call_s("get_table_example")
        self._ex, self._at = ex, list(ex["presets"]["trade"])
        for key in ("give", "split", "trade"):
            self.dom_nodes["p_" + key].addEventListener("click", anvil.js.report_exceptions(lambda e, k=key: self._preset(k)))
        self._preset("trade")

    def _preset(self, key):
        self._at = list(self._ex["presets"][key])
        self._deal()

    @handle("hero_table", "pick_option")
    def hero_table_pick_option(self, term, option, **event_args):
        self._at[term] = option
        self._deal()

    def _deal(self):
        ex, at, n = self._ex, self._at, self.dom_nodes
        you = sum(t["mine"][at[i]] for i, t in enumerate(ex["terms"])) - ex["walk"]
        them = sum(t["them"][at[i]] for i, t in enumerate(ex["terms"])) - ex["limit"]
        self.hero_table.set({"terms": [{"name": t["short"], "mine": t["mine"], "them": t["them"], "at": at[i]} for i, t in enumerate(ex["terms"])],
                             "signed": you >= 0 and them >= 0})
        for key, x in (("h_you", you), ("h_them", them)):
            px.set_text(n[key], "%s$%s" % ("-" if x < 0 else "+", "{:,}".format(abs(x))))
        on = next((k for k in ("give", "split", "trade") if list(ex["presets"][k]) == at), None)
        for k in ("give", "split", "trade"):
            n["p_" + k].setAttribute("aria-pressed", "true" if k == on else "false")
        px.set_text(n["h_say"], (SAY[on] if on else "%s." % ", ".join(t["options"][at[i]] for i, t in enumerate(ex["terms"]))) +
                    " Figures are a year, compared with no deal, in an invented example.")

    def _price(self):
        s = lifetime.status()
        px.set_text(self.dom_nodes["faq_price"], "One payment, once, adds the other Deal Table opponents and room for 30 open deals. There is no subscription, and what you earn stays yours either way."
                    if s.get("gate") else "What you earn stays yours.")

    @handle("code_box", "pressed_enter")
    def code_box_pressed_enter(self, **event_args):
        self.verify_button_click()

    @handle("verify_button", "click")
    def verify_button_click(self, **event_args):
        code = (self.code_box.text or "").strip()
        if code:
            router.go("verify", code.upper())
