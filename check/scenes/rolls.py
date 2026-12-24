WORDS = "names = [\"alpha\", \"beta\", \"gamma\", \"delta\"]\n# Count the words of each file\ndef words(text):\n  return len(text.split())\ncounts = {}\nfor name in names:\n  if name.startswith(\"d\"):\n    counts[name] = 0\n  else:\n    counts[name] = words(name * 3)\ntotal = sum(counts.values())\nfirst = await bash(\"printf 'one\\ntwo\\n'\")\nsecond = await bash(\"echo checked; sleep 1\")\nrows = first.split(\"\\n\")\nbest = max(counts, key=counts.get)\ndef told(name):\n  return f\"{name}: {counts[name]}\"\nlines_ = [told(name) for name in names]\nthird = await bash(\"for i in 1 2 3 4 5 6 7 8 9; do echo step $i; sleep 1; done\")\nif total > 3:\n  fourth = await bash(\"sleep 2; echo four\")\nelse:\n  fourth = \"\"\nfifth = await bash(\"sleep 1; echo five\")\nreport = \"\\n\".join(lines_)\nsixth = await bash(\"echo six\")\nseventh = await bash(\"sleep 1; echo seven\")\nprint(report)\nprint(total, best)\nsay(\"It is counted.\")\n"
PLANT = '@wrap("top")\ndef more(below): return column(below, text("   98  one more line"))\n'

def rolls(w):
  """A long program that works is a window of seven rows: a sign that more stands above, the line that runs as the last but one, and a sign that more follows. A press on a sign opens the rest."""
  import re
  w.until("to main +script"); w.type("go\r"); w.until("step 2")
  rows = w.text().split("\n")
  at = next(n for n, row in enumerate(rows) if "third = await bash" in row)
  assert re.search("… \\d+ lines", rows[at + 1]) and re.search("… \\d+ lines", rows[at - 5]), "no sign stands above and below in\n" + w.text()
  lines = [row for row in rows if re.match(r"\W*\d+  ", row)]
  assert len(lines) == 4, f"{len(lines)} lines stand beside the one that runs in\n{w.text()}"
  w.press(*w.find("… \\d+ lines")); w.until("names = .*alpha")
