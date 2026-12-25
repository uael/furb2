import time

WORDS = 'say("heard")'
KIT = """@wrap("foot")
def _(foot): return column(foot, text("DAYS " + ", ".join(clock(me.now - 86400 * n) for n in (0, 2, 20, 500)) + ";"))
"""
PLANT = '@tip("when")\ndef _(at): return clock(float(at))\n'

def hours(w):
  """An hour with no day beside it was read as one of today. So what is older says its weekday, then its day, then its year, and the pointer on an hour tells all of it."""
  w.until("to main +script")
  kit = w.base / "home/kits/days"; kit.mkdir(parents=True)
  (kit / "window.py").write_text(KIT); (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  week, month, long = (time.localtime(time.time() - 86400 * n) for n in (2, 20, 500))
  day = lambda at: f"{at[2]} {time.strftime('%b', at)}" + f" {at[0]}" * (at[0] != time.localtime()[0])
  w.until(rf"DAYS \d\d:\d\d, {time.strftime('%a', week)} \d\d:\d\d, {day(month)}, {day(long)};")
  w.type("go\r"); w.until("(?m)^ +heard"); w.until(r"go +\d\d:\d\d")
  w.point(*w.find(r"\d\d:\d\d")); w.until(r"\d\d:\d\d:\d\d")
