import json

from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import DealTableTemplate


class DealTable(DealTableTemplate):
    """The deal table in 3D: rails, pieces and both sides' columns (DC.table in theme/assets/dc-nd.js).
    set(data) draws it, before or after it is shown; clicks on an option raise pick_option(term, option)."""

    def __init__(self, **properties):
        self._data, self._engine, self._shown = None, None, False
        super().__init__(**properties)
        self._pick = anvil.js.report_exceptions(self._picked)
        self.add_event_handler("show", self._on_show)
        self.add_event_handler("hide", self._on_hide)

    def set(self, data):
        self._data = json.dumps(data)
        if self._engine is not None:
            self._engine.set(self._data)
        elif self._shown:
            self._mount()

    def _mount(self):
        dc = window.get("DC")
        if self._data and self._engine is None and dc:
            self._engine = dc.table(self.dom_nodes["box"], self._data, self._pick)

    def _on_show(self, **event_args):
        self._shown = True
        self._mount()

    def _on_hide(self, **event_args):
        self._shown = False
        if self._engine is not None:
            self._engine.destroy()
            self._engine = None

    def _picked(self, term, option):
        self.raise_event("pick_option", term=int(term), option=int(option))
