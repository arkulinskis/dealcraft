from anvil import *
from anvil.js import window

from ._anvil_designer import DealTemplate
from ... import deskbox, deskmath as D, px, router, state

TABS = [("deal", "The deal"), ("proposal", "Proposal"), ("practise", "Practise"), ("follow", "Follow up"), ("contract", "Contract"), ("review", "Review")]
TITLES = {"deal": "Your deal", "proposal": "Proposal builder", "practise": "Say your price, meet the buyer", "follow": "Follow-up drafts", "contract": "Contract red flags", "review": "Win and loss review"}


def _tool(name):
    if name == "proposal":
        from ...Tools.Proposal import Proposal
        return Proposal
    if name == "practise":
        from ...Tools.Practise import Practise
        return Practise
    if name == "follow":
        from ...Tools.Follow import Follow
        return Follow
    if name == "contract":
        from ...Tools.Contract import Contract
        return Contract
    if name == "review":
        from ...Tools.Review import Review
        return Review
    from ...Tools.Facts import Facts
    return Facts


class Deal(DealTemplate):
    """#deal/<id>/<tool>: one real deal and the tools around it. <id> "draft" = the one deal kept in this browser, no account needed.
    What is typed about the deal is used by every tool once the person says so (carry_bar); server: get_desk_deal, save_desk_deal."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        deal_id = args[0] if args else deskbox.DRAFT
        self.tab = args[1] if len(args) > 1 and args[1] in TITLES else "deal"
        if deal_id != deskbox.DRAFT and not state.me():
            self._gone("Sign in first: this deal is kept in an account.")
            return
        self.box = deskbox.open_deal(deal_id)
        if self.box.error:
            self._gone(self.box.error)
            return
        self.gone_box.visible = False
        doc, nav = window.document, self.dom_nodes["tabs"]
        for key, label in TABS:
            a = doc.createElement("a")
            a.textContent = label
            a.setAttribute("href", router.href("deal", deal_id, key))
            if key == self.tab:
                a.className = "on"
                a.setAttribute("aria-current", "page")
            nav.appendChild(a)
        self._head()
        self._show_tool()
        px.title(TITLES[self.tab])

    @handle("", "show")
    def form_show(self, **event_args):
        nav = self.dom_nodes["tabs"]   # on a phone the tabs scroll: bring the open one into sight
        on = nav.querySelector(".on")
        if on:
            nav.scrollLeft = max(0, getattr(on, "offsetLeft") - getattr(nav, "offsetLeft") - 60)

    def _gone(self, why):
        self.gone_box.visible = True
        self.host.visible = self.draft_bar.visible = self.carry_bar.visible = False
        px.set_text(self.dom_nodes["gone_text"], why)
        for k in ("title", "meta", "tabs"):
            self.dom_nodes[k].hidden = True

    def _show_tool(self):
        self.host.clear()
        self.host.add_component(_tool(self.tab)(box=self.box, page=self))

    def refresh(self):
        """A tool changed the deal: the head follows."""
        self._head()

    def _head(self):
        b, n = self.box, self.dom_nodes
        d = b.deal
        px.set_text(n["title"], d.get("client") or d.get("work") or TITLES[self.tab])
        bits = [d["work"]] if d.get("work") and d.get("client") else []
        c = D.cents(d.get("price"))
        bits += [D.money(c, b.cur)] if c else []
        bits += [D.STAGE_NAME.get(d.get("stage"), "")] if not b.local or d.get("client") else []
        w = D.warnings(d, px.today()) if not b.local or d.get("client") else []
        bits += [w[0][1] if w[0][0] in ("none", "nodate", "late") else "%s: %s" % (d["next"], w[0][1].lower())] if w else []
        px.set_text(n["meta"], " \u00b7 ".join(x for x in bits if x))
        n["meta"].hidden = not bits
        me = bool(state.me())
        self.draft_bar.visible = b.local
        self.claim_button.visible, self.join_link.visible = me and deskbox.has_draft(), not me
        px.set_text(n["draft_text"], "This deal is kept in this browser only. We never receive it." + ("" if me else " An account keeps ten of them, on every device."))
        shared = [k for k in D.SHARED if d.get(k)]
        self.carry_bar.visible = b.you.get("carry") not in ("yes", "no") and self.tab in D.TOOLS and bool(shared)
        words = [deskbox.NAMES[k].lower() for k in ("client", "contact", "work", "price", "problem", "outcome") if d.get(k)]
        px.set_text(n["carry_text"], "You already typed: %s. Use that here, and what you type here in the other tools?" % ", ".join(words))

    def _carry(self, value):
        if self.box.put_you({"carry": value}):
            self._head()
            self._show_tool()

    @handle("carry_yes", "click")
    def carry_yes_click(self, **event_args):
        self._carry("yes")

    @handle("carry_no", "click")
    def carry_no_click(self, **event_args):
        self._carry("no")

    @handle("claim_button", "click")
    def claim_button_click(self, **event_args):
        new = deskbox.claim_draft()
        if new:
            state.toast("It's on your desk now, and no longer in this browser.", "ok")
            router.go("deal", new, self.tab)
