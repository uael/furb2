WORDS = """await write((await read("long.txt")).replace("word3 ", "an" + "other ", 0))
say("It is " + "mended.")"""
PLANT = '@wrap("theme")\ndef _(below): return {**below, "minusword": below["minus"]}\n'

def longs(w):
  """In a line of 500 words that an agent changed, the words that differ stand on a stronger ground than the others."""
  (w.room / "long.txt").write_text(" ".join(f"word{n % 90}" for n in range(500)) + "\n")
  w.until("to main +script"); w.type("go\r"); w.until("It is mended"); w.rest(1.2)
  w.press(*w.find("Changed")); w.until("− +word0 word1 word2 word3"); w.rest(0.5); w.shown("longs")
  y = next(n for n, row in enumerate(w.screen.display) if "− word0 word1 word2 word3" in row.replace("−  ", "− "))
  x = w.screen.display[y].index("word3")
  own, beside = w.screen.buffer[y][x].bg, w.screen.buffer[y][x - 3].bg
  assert own != beside, f"the word that changed stands on the ground of its line, {own}: {w.text()}"
