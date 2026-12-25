WORDS = """if "looked" not in globals(): looked, asks["room"].unread = 1, True
elif looked == 1: looked, said_ = 2, await bash("echo hello")"""
PLANT = '@wrap("program")\ndef _(below, i): return below and column(*below[2][1:])'

def airs(w):
  """Between his message and the first row of what an agent did stands an empty row, also when a program that shows nothing came before that row."""
  w.resize(100, 34); w.until("to main +script"); w.type("go\r"); w.until("Ran echo hello"); w.rest(0.5)
  rows = w.text().split("\n"); at = next(n for n, row in enumerate(rows) if "Ran echo hello" in row)
  assert not rows[at - 1][:60].strip() and "┃" in rows[at - 2][:4], "no empty row, or more than one:\n" + w.text()
