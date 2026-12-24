def caught(s):
  """A program that caught a fault of furb or of a kit hid it from its agent and from who repairs furb."""
  kit = s.folder / "h/kits/breaks"; kit.mkdir()
  (kit / "kit.toml").write_text('about = "It breaks."\ndefault = true\n')
  (kit / "agent.py").write_text('"""breaks: a verb with a fault."""\ndef divided(): return 1 / 0\ndef refused(): raise Refused("not so")\n')
  s.gives("/reload")  # an open session takes a new kit by that alone, and not by a restart
  got = s.answer(s.ask("a", """for n in range(3):
  try: divided()
  except Exception: pass
  try: refused()
  except Exception: pass
  try: [][1]
  except IndexError: pass
def told(): return [text for who, text in history + inbox if who == "furb"]
answer(told())"""))
  law(len(got) == 1 and "ZeroDivisionError" in got[0] and 'File "breaks", line 2, in divided' in got[0], "of a fault of a kit, a refusal and a fault of its own the agent reads", got)

