"""The scenes of the kit bang."""
def runs_line(w):
  """`!` before a command runs it in the folder at once: its words stand in the talk, the foot says so before, the arrow up brings it back, a word of the shell opens no list, and the agent knows what it gave."""
  w.until("to main +script"); w.type("go\r"); w.until("It is here"); w.until("Done")
  w.type("!echo $HO"); w.until("enter run it"); w.rest(0.5); assert "no match" not in w.text() and "@ files" not in w.text(), w.text()
  w.type("\x15!cat a-file.txt; echo gave $((40 + 2))\r"); w.until("(?m)^ +inside of it"); w.until("gave 42"); w.until("(?m)┃ !cat a-file.txt; echo gave"); assert "await bash" not in w.text(), w.text(); w.shown("ran"); w.rest(1)
  w.type("\x1b[A"); w.until("┃ !cat a-file.txt"); w.type("\x03"); w.until("Message main")
  w.type("!echo gave $((40 + 3)) $HO"); w.rest(1); w.type("\r"); w.until("gave 43"); assert "home-made" not in w.text(), w.text()  # a skill fits these letters, and enter runs the line all the same
  w.type("!exit 3\r"); w.until("exit 3")
  w.type("what came?\r"); w.until("It read gave 42")

WINDOWS = {"runs_line": ('''await write("a-file.txt", "inside of it\\n")
say("It is " + "here.")
---
say("It read " + ("gave 42" if any("gave 42" in t for _, t in history) else "nothing"))''', runs_line, {".agents/skills/home-made/SKILL.md": "---\nname: home-made\ndescription: Use when bread is made at home.\n---\nBake it.\n"})}
WINDOW_PLANTS = {"runs_line": ('"command": f"/run', '"say": f"/run')}
