import json

from anvil import *
from anvil.js import window

from ._anvil_designer import PractiseTemplate
from ... import deskbox, deskmath as D, px, router, state

FIELDS = ["extra", "extra_cost", "floor"]


def sec(x):
    return "%.1f s" % x


class Practise(PractiseTemplate):
    """Say your price and hold the silence (measured in the browser, DCD.voice), then meet a scripted buyer at the Deal Table (#table/own)."""

    def __init__(self, box, page, **properties):
        super().__init__(**properties)
        self.box, self.page = box, page
        self._mode, self._run, self._t0, self._takes = "", "", 0, []
        deskbox.limit(self.price_box, 20)
        deskbox.bind(self.price_box, lambda: box.get("price", "practise"), self._put_price)
        for k in FIELDS:
            deskbox.limit(getattr(self, k + "_box"), D.FIELDS[k])
            deskbox.bind(getattr(self, k + "_box"), self._get(k), self._put(k))
        deskbox.limit(self.rush_box, 20)
        deskbox.bind(self.rush_box, self._get("rush_cost"), self._put("rush_cost"))
        self.goal_box.items = [("3 seconds", 3), ("5 seconds", 5), ("8 seconds", 8)]
        self.goal_box.selected_value = 5
        self.run_box.visible = self.takes_box.visible = False
        self.dom_nodes["mic_error"].hidden = True
        self._line()

    def _get(self, k):
        return lambda: self.box.get(k)

    def _put(self, k):
        def put(v):
            if k != "extra" and v and D.cents(v) is None:
                state.toast("Type an amount, such as 400.", "error")
                return False
            return self.box.put({k: v})
        return put

    def _put_price(self, v):
        if v and D.cents(v) is None:
            state.toast("Type an amount, such as 6,000.", "error")
            return False
        ok = self.box.put({self.box.key("price", "practise"): v})
        self._line()
        self.page.refresh()
        return ok

    def _line(self):
        c = D.cents(self.box.get("price", "practise"))
        px.set_text(self.dom_nodes["line"], "\u201cThe price is %s.\u201d" % (D.money(c, self.box.cur) if c else "[your price]"))

    # ---- the silence
    @handle("mic_button", "click")
    def mic_button_click(self, **event_args):
        err = window.DCD.voice.open()
        self.dom_nodes["mic_error"].hidden = not err
        if err:
            px.set_text(self.dom_nodes["mic_error"], "%s You can practise without it." % err)
            return
        self._ready("mic")

    @handle("nomic_button", "click")
    def nomic_button_click(self, **event_args):
        self._ready("hand")

    def _ready(self, mode):
        self._mode, self._run = mode, ""
        self.choose_box.visible, self.run_box.visible = False, True
        self.off_button.text = "Turn the microphone off" if mode == "mic" else "Use the microphone instead"
        self.dom_nodes["meter"].hidden = mode != "mic"
        self._words()

    def _words(self):
        mic, on = self._mode == "mic", self._run == "on"
        self.go_button.text = "Stop" if on else ("Start" if mic else "I have said the price")
        px.set_text(self.dom_nodes["run_text"], ("Say the sentence, then nothing. Press Stop when you give up." if mic else "Hold it. Press Stop when you start talking again.") if on else
                    "Press Start, wait a moment, then say the sentence." if mic else "Say the sentence out loud, and press the button right after the number.")

    @handle("go_button", "click")
    def go_button_click(self, **event_args):
        if self._run != "on":
            self._run, self._t0 = "on", window.Date.now()
            if self._mode == "mic":
                self._t0 = window.Date.now()
                window.DCD.voice.start(self.dom_nodes["meter"])
            self.tick.interval = 0.1
            self._words()
            return
        self.tick.interval = 0
        self._run = ""
        held = (window.Date.now() - self._t0) / 1000.0
        if self._mode == "mic":
            m = json.loads(window.DCD.voice.stop())
            if not m["heard"]:
                px.set_text(self.dom_nodes["clock"], "0.0 s")
                self._words()
                px.set_text(self.dom_nodes["run_text"], "No voice was heard. Speak louder, or come closer to the microphone.")
                return
        else:
            m = {"heard": True, "silence": held, "speech": None, "gaps": None, "again": False, "play": False}
        self._takes.append(m)
        px.set_text(self.dom_nodes["clock"], sec(m["silence"]))
        self._words()
        self._show_takes()

    @handle("tick", "tick")
    def tick_tick(self, **event_args):
        t = (window.Date.now() - self._t0) / 1000.0
        px.set_text(self.dom_nodes["clock"], sec(t))
        if self._mode == "mic" and t > 58:
            self.go_button_click()

    def _show_takes(self):
        goal = self.goal_box.selected_value
        first = next((t["speech"] for t in self._takes if t["speech"]), None)
        rows = []
        for i, t in enumerate(self._takes):
            held = t["silence"] >= goal
            text = "You held the silence for %s%s." % (sec(t["silence"]), ", then you spoke again" if t["again"] else "")
            if t["speech"]:
                text += " The sentence took %s" % sec(t["speech"])
                d = t["speech"] - first
                text += ", %s %s than your first take" % (sec(abs(d)), "slower" if d > 0 else "faster") if i and abs(d) >= 0.15 else ""
                text += ". No gap inside it." if not t["gaps"] else ". %s inside it, the longest %s." % (state.plural(t["gaps"], "gap"), sec(t["longest"]))
            rows.append({"who": str(i + 1), "text": text, "value": "held" if held else "%s to go" % sec(goal - t["silence"]), "tone": "you" if held else "them"})
        self.takes_box.visible = True
        self.takes_panel.items = rows[::-1][:12]
        self.listen_row.visible = bool(self._takes and self._takes[-1].get("play"))

    @handle("goal_box", "change")
    def goal_box_change(self, **event_args):
        if self._takes:
            self._show_takes()

    @handle("listen_button", "click")
    def listen_button_click(self, **event_args):
        window.DCD.voice.play(self.dom_nodes["audio"])

    @handle("forget_button", "click")
    def forget_button_click(self, **event_args):
        self.dom_nodes["audio"].removeAttribute("src")
        window.DCD.voice.forget()
        self.listen_row.visible = False
        state.toast("The recording is gone.", "ok")

    def _stop_all(self):
        self.tick.interval = 0
        self._run = ""
        if window.get("DCD"):
            window.DCD.voice.close()

    @handle("off_button", "click")
    def off_button_click(self, **event_args):
        self._stop_all()
        self.listen_row.visible = False
        self.choose_box.visible, self.run_box.visible = True, False

    @handle("", "hide")
    def form_hide(self, **event_args):
        self._stop_all()   # leaving the page ends the microphone and throws the sound away

    # ---- the buyer
    @handle("meet_button", "click")
    def meet_button_click(self, **event_args):
        b = self.box
        r = state.call("start_table", "own", "a", {"work": b.get("work", "practise"), "buyer": b.get("contact", "practise"), "price": b.get("price", "practise"), "cur": b.cur,
                                                   "extra": b.get("extra"), "extra_cost": b.get("extra_cost"), "rush_cost": b.get("rush_cost"), "floor": b.get("floor")})
        if r:
            state.store_set("own_from", b.id)
            router.go("table", "own")

    @handle("plan_button", "click")
    def plan_button_click(self, **event_args):
        c = D.cents(self.box.get("price", "practise"))
        if c:
            old = state.store_get("prep_deal")
            if old and not confirm("The planner already holds a plan in this browser. Replace it with this price?", title="Start a new plan?", buttons=[("Open my plan", False), ("Start with this price", True)]):
                router.go("prep")
                return
            low = c * 80 // 100
            gap = str((c - low) // 100)
            floor = D.cents(self.box.get("floor"))
            terms = [{"name": "Price", "low": D.money(low, self.box.cur), "high": D.money(c, self.box.cur), "you": gap, "them": gap, "same": False}]
            terms += [{"name": self.box.get("extra") or "An extra", "low": "Included", "high": "Not included", "you": str((D.cents(self.box.get("extra_cost")) or 0) // 100 or ""), "them": "", "same": False},
                      {"name": "Finished", "low": "Two weeks earlier", "high": "As quoted", "you": str((D.cents(self.box.get("rush_cost")) or 0) // 100 or ""), "them": "", "same": False}]
            state.store_set("prep_deal", json.dumps({"walk": str(max(0, (floor or low) - low) // 100), "limit": "", "terms": terms}))
        router.go("prep")
