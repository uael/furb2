"""What `/clear` set aside: one quiet line across the page with its hour stands for it. A press opens it as it stood, and another one brings it back to the agent."""

@widget("anew")
def set_by(i):
  own = f"{i.agent} {i.back}"
  what = f"{many(i.many, 'message')} set aside" if i.many else "what was said since is set aside"
  line = text((what, "dim"), ("   restore  ", "faint", f"unclear {own}"), rest=("─", "line"), right=(f"  {clock(i.at)}", "faint"), lead=("▾ " if state("anew").get(own) else "▸ ", "faint"), cut=True, on=f"anew {own}")
  return column("" if i is not items[0] else None, line)

@click("anew")
def _(own): agent, back_ = own.split(" "); unfold(agent, int(back_))
@click("unclear")
def _(own): agent, back_ = own.split(" "); send(command=f"/clear back {back_}", to=agent)
@tip("anew")
def _(own): return [("click to hide it" if state("anew").get(own) else "click to read it", ""), ("   the agent does not know it", "faint")]
@tip("unclear")
def _(own): return [(f"/clear back {own.split(' ')[1]}", ""), ("   the agent knows it again, and what was said since is set aside", "faint")]
