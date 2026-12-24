WORDS = """await start_agent("hel" + "per")
await make_kit("lost", window="me.session = 'another'")
say("Here we" + " go.")"""
PLANT = '@wrap("top")\ndef _(below): return ""'

def unlisted(w):
  """The page of an agent has its top row also in a session that the list of sessions lacks, such as one far away or one that was not told yet."""
  w.resize(160, 40); w.until("to main +script"); w.type("Begin\r"); w.until("Here we go"); w.rest(2)
  for _ in range(3):
    w.press(*w.find("helper"))
    try: w.until(r"to helper"); break
    except AssertionError: pass
  w.until(r"\A\s*furb +← +helper"); w.rest(1)
  assert "failed" not in w.text(), w.text()
