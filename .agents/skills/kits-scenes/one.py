"""one.py WORD..: each law of check/engine.py whose sentence holds one of these words, as it stands and then with its planted fault, with no walk.

uv run -q --no-project -p 3.14 python -B .agents/skills/kits-scenes/one.py 'open ask'      from the top of the tree that it shall read"""
import sys
sys.path.insert(0, "check")
import engine

those = [one for one in engine.LAWS if any(word in one[0] for word in sys.argv[1:])]
if not those: sys.exit(__doc__ + "\n\n" + "\n".join(one[0] for one in engine.LAWS))
for text, scene, old, new in those:
  scene()
  right = engine.TEXTS[:]
  if old not in "".join(right): sys.exit(f"{text}: its planted fault has no place any more: {old}")
  engine.TEXTS[:] = [t.replace(old, new) for t in right]
  try: scene(); seen = "BLIND"
  except Exception as why: seen = f"holds, and its fault shows as {type(why).__name__}: {str(why)[:300]}"
  engine.TEXTS[:] = right
  print(f"{text}: {seen}")
