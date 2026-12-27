from anvil import *

from ._anvil_designer import ContractTemplate
from ... import clauses, deskbox, px, state


class Contract(ContractTemplate):
    """Contract red flags: eighteen clauses in plain words, and word rules (clauses.py) that look for them in a pasted text.
    The text never leaves this form: it is not saved, not even in the browser, and no server call carries it."""

    def __init__(self, box, page, **properties):
        super().__init__(**properties)
        self.box, self.page, self._found = box, page, {}
        deskbox.limit(self.text_box, clauses.MAX)
        px.set_text(self.dom_nodes["c_text"], "Common in contracts written by the other side. Tick what is settled for this deal: the ticks are saved with it, the contract isn't.")
        self.clause_panel.add_event_handler("x-ok", self._ok)
        self.source_panel.items = [{"text": s["text"], "url": s["url"], "source": s["name"] + ", read on " + clauses.CHECKED, "link": True} for s in clauses.SOURCES]
        self._rows()

    def _ticks(self):
        return [x for x in (self.box.get("c_ok") or "").split(",") if x in clauses.BY_ID]

    def _rows(self):
        ok = self._ticks()
        rows = [dict(c, found=c["id"] in self._found, ok=c["id"] in ok) for c in clauses.CLAUSES]
        self.clause_panel.items = sorted(rows, key=lambda r: not r["found"])

    def _ok(self, id, on, **event_args):
        t = [x for x in self._ticks() if x != id] + ([id] if on else [])
        self.box.put({"c_ok": ",".join(t)})

    @handle("scan_button", "click")
    def scan_button_click(self, **event_args):
        text, n = self.text_box.text or "", self.dom_nodes
        if len(text.strip()) < 40:
            state.toast("Paste the text of the contract first.", "error")
            return
        r = clauses.scan(text)
        self._found = {f["id"]: 1 for f in r["found"]}
        k = len(self._found)
        px.set_text(n["r_head"], "%s to look at" % state.plural(k, "clause") if k else "None of the words were found")
        px.set_text(n["r_text"], ("It read %s. " % state.plural(r["sentences"], "sentence")) + ("Read these in the contract yourself." if k else "That doesn't mean the contract is safe. The clause can be there in other words.") +
                    (" No words found for: %s. Check that the contract says it." % "; ".join(x[:1].lower() + x[1:] for x in r["missing"]) if r["missing"] else ""))
        rows = []
        for f in r["found"]:
            c = clauses.BY_ID[f["id"]]
            s = f["sentence"]
            rows.append({"head": c["name"] + (": ask a lawyer" if c["lawyer"] else ""), "text": "\u201c%s\u201d" % (s if len(s) < 420 else s[:420] + "\u2026"),
                         "value": "found: " + ", ".join(f["words"]), "tone": "t-bad" if c["lawyer"] else ""})
        self.found_panel.items = rows
        self._rows()

    @handle("clear_button", "click")
    def clear_button_click(self, **event_args):
        self.text_box.text, self._found, self.found_panel.items = "", {}, []
        px.set_text(self.dom_nodes["r_head"], "What it finds")
        px.set_text(self.dom_nodes["r_text"], "Nothing yet. You can also read the clauses below without pasting anything.")
        self._rows()
