from anvil import *
from anvil.js import window

from ._anvil_designer import FollowTemplate
from ... import deskbox, deskmath as D, px, state

LAW = [
    {"head": "Canada", "text": "Canada's anti-spam law asks for consent. When somebody made an inquiry, consent can be implied for up to 6 months; after a purchase, up to 2 years. Every message names you, gives an address and a way to stop, and a stop counts within 10 business days.",
     "url": "https://ised-isde.canada.ca/site/canada-anti-spam-legislation/en/getting-consent-send-email", "source": "Government of Canada, getting consent to send email"},
    {"head": "United States", "text": "CAN-SPAM covers business-to-business email too. The sender and the subject must be true, there is a postal address and a way to opt out, and an opt-out is honored within 10 business days.",
     "url": "https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business", "source": "FTC, CAN-SPAM Act: a compliance guide for business"},
    {"head": "European Union", "text": "Marketing by email to a person needs their consent first. You may write to your own customers about similar things you sell, if they can object each time. For companies as receivers each member state sets its own rule, and data protection law applies as well.",
     "url": "https://ec.europa.eu/justice/article-29/documentation/opinion-recommendation/files/2004/wp90_en.pdf", "source": "EU data protection working party, opinion 5/2004 on article 13 of directive 2002/58"},
]


class Follow(FollowTemplate):
    """Five polite drafts for no reply after a quote (deskmath.followups). Copy only: the app sends nothing."""

    def __init__(self, box, page, **properties):
        super().__init__(**properties)
        self.box, self.page = box, page
        d = D.parse_date(box.get("sent_on"))
        c = D.cents(box.get("price", "follow") or (box.deal.get("o2_price") if box.carry else ""))
        self.drafts = D.followups({"contact": box.get("contact", "follow"), "name": box.deal.get("name") or box.you.get("name"), "work": box.get("work", "follow"),
                                   "price": D.money(c, box.cur) if c else "", "outcome": box.get("outcome", "follow"), "sent": "%s %d" % (D.MONTHS[d.month - 1], d.day) if d else ""})
        self.days = D.days_between(box.get("sent_on"), px.today()) if d else None
        now = 0
        if self.days is not None and self.days >= 0:
            now = max([0] + [i for i, x in enumerate(self.drafts) if x["after"] <= self.days])
            px.set_text(self.dom_nodes["lead"], "You sent it %s. The marked draft fits now." % ("today" if not self.days else "yesterday" if self.days == 1 else "%d days ago" % self.days))
        else:
            px.set_text(self.dom_nodes["lead"], "Five drafts, from a short check to a friendly close. Type the date you sent the proposal on \u201cThe deal\u201d and the right one is marked.")
        self.fits = now if self.days is not None else -1
        self.list_panel.add_event_handler("x-pick", self._pick)
        self.body_box.add_event_handler("change", self._blanks)
        self.law_panel.items = [dict(x, link=True) for x in LAW]
        self._pick(now)

    def _pick(self, i, **event_args):
        self.at = i
        key = state.focus_key()
        self.list_panel.items = [{"i": k, "name": x["name"], "when": x["when"] + (", fits now" if k == self.fits else ""), "on": k == i} for k, x in enumerate(self.drafts)]
        state.refocus(self.list_panel, key)
        x = self.drafts[i]
        px.set_text(self.dom_nodes["why"], x["why"])
        self.subject_box.text, self.body_box.text = x["subject"], x["body"]
        self._blanks()

    def _blanks(self, **event_args):
        b = D.blanks((self.subject_box.text or "") + "\n" + (self.body_box.text or ""))
        px.set_text(self.dom_nodes["open"], "Still to fill in: %s" % ", ".join(b) if b else "")

    @handle("subject_box", "change")
    def subject_box_change(self, **event_args):
        self._blanks()

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        b = D.blanks(self.body_box.text or "")
        if window.DCD.copy(self.body_box.text or ""):
            state.toast("Copied. Fill in the brackets before you send it." if b else "Copied.", None if b else "ok")
        else:
            state.toast("The browser didn't allow it. Select the text and copy it by hand.", "error")

    @handle("sent_button", "click")
    def sent_button_click(self, **event_args):
        day, i = px.today(), self.at
        if i + 1 < len(self.drafts):
            nxt = self.drafts[i + 1]
            changes = {"next": "Follow up: %s" % nxt["name"][:1].lower() + nxt["name"][1:], "next_on": D.add_days(day, max(3, nxt["after"] - self.drafts[i]["after"]))}
            say = "Next step noted for %s." % state.short_date(changes["next_on"])
        else:
            changes = {"next": "Close it: mark it lost unless they write", "next_on": D.add_days(day, 7)}
            say = "That was the last one. In a week, close the deal."
        if self.box.put(changes):
            self.page.refresh()
            state.toast(say, "ok")
