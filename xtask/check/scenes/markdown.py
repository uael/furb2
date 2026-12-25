QUOTE = "> Said **before**:\n> - one\n>   - two\n>\n> ```rust\n> fn one() {}\n> // two[1]\n> ```\n>\n> > The inner one.\n\n"
CODE = "```python\ndef add():\n    return " + " + ".join(f"part_{n}" for n in range(20)) + "\nTHIRD = 3\n```\n\n"
WORDS = "say(" + repr("FIRST " + "of many words " * 8 + "LAST\n\nIt changed ~~in two steps~~ in one.\n\n- [x] the clock\n- [ ] the voice[^1]\n\n" + "__Strong__ and _leaning_ words, `x` __init__.py and /__pycache__/ and __main__.py, all.\n\n**`add()`** and [`sum.py`](https://a.b/sum) and [the plan][1] and \\*this\\* in __init__.py, so https://a.b/pull/41.\n\n[1]: https://a.b/plan\n\n" + QUOTE + CODE + "\n\n".join(f"> [!{kind}]\n> It is so." for kind in ("NOTE", "TIP", "IMPORTANT", "WARNING", "CAUTION")) + "\n\n| Part | Lines |\n|---|---:|\n| the clock | 7 |\n\n<details><summary>More on it</summary>\n\nWhat was **hidden**.\n\n</details>\n\n| Way | What it costs |\n|---|---|\n| wayone | " + "each start reads the whole log once more " * 3 + "|\n| waytwo | nothing |\n\n[^1]: It is a program of its own.\n\n\n") + ")"
PLANT = '@wrap("top")\ndef raw(below): return column(below, text("~~in two~~"))\n'

def markdown(w):
  """All that GitHub draws of Markdown is drawn here too: no sign of its source stays, also inside of a quote, and words use the width of the page. A block of code names its language and numbers its lines, and a line that is too long goes on below its own indent."""
  w.resize(200, 90); w.until("to main +script"); w.type("go\r"); w.until("in two steps in one"); w.until("☐ the voice"); w.until("✓ the clock"); w.until("(?m)┃? Warning *$|Warning\\b"); w.until("of its own"); w.until("Done")
  said = "\n".join(row[:150] for row in w.text()[:w.text().index("of its own")].split("\n"))
  left = [sign for sign in ("~~", "[x]", "[ ]", "[^1]", "[!", "---", "details>", "summary>", "`", "**", "\\*", "a.b/plan", "[the", "- one", ">") if sign in said]
  assert not left, f"{left} stands there raw in {said}"
  for seen in (r"Strong and leaning words, x __init__\.py and /__pycache__/ and __main__\.py, all\.", r"add\(\) and sum\.py and the plan and \*this\* in __init__\.py, so https://a\.b/pull/41\.", "▎ • one", "▎   • two", r"▎ +1  fn one\(\) \{\} +rust", r"▎ +2  // two\[1\] ", "▎ ▎ The inner one", r" 1  def add\(\): +python", " 3  THIRD = 3"): w.find(seen)
  assert w.find("Said before")[1] - w.find("the plan")[1] == 2, "the line of an address leaves a hole"
  assert w.find("the clock {6}7"), "the 7 does not stand below the end of its head"
  (x, y), at = w.find("https://a\\.b/pull/41"), len("https://a.b/pull/41")
  inks = w.inks(y); assert inks[x - 1] == inks[x + at - 2] != inks[x + at - 1], "the stop of the sentence is part of the link"
  w.until("(?s)wayone.*?─{30}.*?waytwo")  # a row whose cells wrap is told from the next one
  assert "hidden" not in w.text(); w.press(*w.find("More on it")); w.until("▾ More on it"); w.until("What was hidden"); w.press(*w.find("More on it")); w.until("▸ More on it")
  assert w.find("LAST")[1] == w.find("FIRST")[1], "a line of 130 columns was parted on a page of 150"
  x, y = w.find("THIRD = 3"); w.drag(w.find(r"def add\(\)"), (x + 8, y)); w.rest(0.5); taken = w.copied() or ""
  assert taken.startswith("def add():\n    return part_0") and taken.endswith("\nTHIRD = 3"), f"a copy of the block says {taken!r}"
  w.resize(100, 90); w.rest(1); x, y = w.find("return part_0"); more = w.text().split("\n")[y]
  assert "part_" in more and len(more) - len(more.lstrip()) + 1 == x, f"the line that is too long goes on elsewhere than at column {x}: {more!r}"
