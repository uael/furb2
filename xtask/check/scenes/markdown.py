WORDS = "say(" + repr("FIRST " + "of many words " * 8 + "LAST\n\nIt changed ~~in two steps~~ in one.\n\n- [x] the clock\n- [ ] the voice[^1]\n\n" + "\n\n".join(f"> [!{kind}]\n> It is so." for kind in ("NOTE", "TIP", "IMPORTANT", "WARNING", "CAUTION")) + "\n\n| Part | Lines |\n|---|---:|\n| the clock | 7 |\n\n<details><summary>More on it</summary>\n\nWhat was **hidden**.\n\n</details>\n\n| Way | What it costs |\n|---|---|\n| wayone | " + "each start reads the whole log once more " * 3 + "|\n| waytwo | nothing |\n\n[^1]: It is a program of its own.\n\n\n") + ")"
PLANT = '@wrap("top")\ndef raw(below): return column(below, text("~~in two~~"))\n'

def markdown(w):
  """All that GitHub draws of Markdown is drawn here too: no sign of its source stays, and words use the width of the page."""
  w.resize(200, 56); w.until("to main +script"); w.type("go\r"); w.until("in two steps in one"); w.until("☐ the voice"); w.until("✓ the clock"); w.until("(?m)┃? Warning *$|Warning\\b"); w.until("of its own")
  left = [sign for sign in ("~~", "[x]", "[ ]", "[^1]", "[!", "---", "details>", "summary>") if sign in w.text()]
  assert not left, f"{left} stands there raw in {w.text()}"
  assert w.find("the clock {6}7"), "the 7 does not stand below the end of its head"
  w.until("(?s)wayone.*?─{30}.*?waytwo")  # a row whose cells wrap is told from the next one
  assert "hidden" not in w.text(); w.press(*w.find("More on it")); w.until("▾ More on it"); w.until("What was hidden"); w.press(*w.find("More on it")); w.until("▸ More on it")
  assert w.find("LAST")[1] == w.find("FIRST")[1], "a line of 130 columns was parted on a page of 150"
