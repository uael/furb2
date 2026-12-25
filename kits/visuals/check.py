"""An answer that holds a chart, a table that he sorts, and buttons."""
SAID = """How the rows moved:

```chart
Joined rows for each day
Monday | 41
Tuesday | 17
Wednesday | 4
```

```table
| File | Rows |
|---|---|
| june.log | 9 |
| july.log | 120 |
| august.log | 31 |
```

```buttons
Part them now
Leave them | Leave them as they are
```"""

def visuals(w):
  """A chart stands in the answer, he sorts the table below it by a press on its head, and a press on a row or a button comes back to the agent as his words."""
  w.until("to main +script"); w.type("go\r"); w.until("Monday +▆+ 41"); w.until("Tuesday +▆+ 17"); w.until("Done"); w.rest(0.5)
  text = w.text(); assert "```" not in text and text.index("june.log") < text.index("july.log"), text
  w.press(*w.find("Rows *(?=\n|$)")); w.until("(?s)july.log.*august.log.*june.log"); w.point(9, 9); w.rest(0.3); w.shown("visuals")
  w.press(*w.find("august.log")); w.until(r"august.log +\d\d:\d\d"); w.until("I took it"); w.point(*w.find("Message main")); w.until("Done"); w.rest(0.5)
  w.press(*w.find("Leave them")); w.until("✓ Leave them"); w.until(r"Leave them as they are +\d\d:\d\d")

WINDOWS = {"visuals": (f"me.went = getattr(me, 'went', 0) + 1\nsay({SAID!r} if me.went == 1 else 'I took it.')", visuals)}
WINDOW_PLANTS = {"visuals": ("order_of(rows, *by) if by else rows", "rows")}
