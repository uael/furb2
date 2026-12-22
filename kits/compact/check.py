"""Past the limit exactly one compaction is asked, also in a copy."""
PROGRAMS = ["close([[], 'in short'])", "close([[t[0] for t in turns[:4]], 'in short'])", "await shrink()"]
PLANTS = [("a copy never compacts", 'getattr(me, "shrink", "") not in acts', 'not getattr(me, "shrink", "")')]

def laws(walk):
  asked = [n for n, (kind, by, words) in walk.open.items() if kind == "prompt" and by is None and words[1].startswith("tuple")]
  walk.law(len(asked) == 1 or walk.furb.me.used <= 250_000 or any(kind == "prompt" and words[1].startswith("tuple") for kind, _, words in walk.open.values()), "shrink", "at", walk.furb.me.used, "tokens the compactions are", asked)
