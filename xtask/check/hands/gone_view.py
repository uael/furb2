from hands import Hand

DOORS = "crates/furb-client/widgets/window.py"

def gone_view(change):
  """A view of an older version whose name stands for a mere function now does not come back: it would draw nothing and take each key, also after each restart."""
  h, kit = Hand(change), {}
  exec("def settle(name, *x): pass\ndef panel(name, *x): pass\npanel.lasts = True", kit)
  h.own["panels"].those = [["old", "settle", True, False], ["old", "panel", True, False]]
  assert [d.__name__ for d in h.own["stood"]({"old": kit})] == ["panel"], h.own["panels"].those

LAWS = [(gone_view, None, {DOORS: [('getattr(d, "lasts", False)', 'getattr(d, "lasts", True)')]})]
