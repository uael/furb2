"""unread: which agent said something to him that he has not looked at yet, and what the tab of his terminal says of this session."""
spoke = state("spoke", seen={}, since=0.0)
heard_ = types.SimpleNamespace(key=None, last={}, tab="")

def to_him(i): return i.sort == "talk" and i.who in agents and i.to in ("", "@people", "@" + me.who)

@once
def not_looked():
  """The agents whose last words to him he has not seen. He sees what the page shows at its end while he looks at this window."""
  if not spoke.since: spoke.since = me.now
  if heard_.key != (key := (len(every), len(items), view.agent, looks_ := me.focused and where.at is None and not view.read)):
    heard_.key, heard_.last = key, {i.who: i.at for i in every if to_him(i)}
    if looks_ and (new := {i.who: i.at for i in items if to_him(i)}).items() - spoke.seen.items(): spoke.seen = {**spoke.seen, **new}
  return {name for name, at in heard_.last.items() if at > spoke.seen.get(name, spoke.since)}

@widget("tab")
def tab_says():
  """The name of this session, with the count of the questions that wait for him before it, as a browser counts what is new."""
  own = next((headed(one) for one in siblings.rows or [] if one["id"] == me.session and one["name"]), "") or me.folder.rstrip("/").rsplit("/", 1)[-1] or "furb"
  asks = sum(me.opened in ("", a.agent) for a in questions())
  return f"({asks}) " * bool(asks) + short(own, 40)

@on("drawn")
def _(*_):
  not_looked()  # also where no list of the agents shows, or what he read there would count as new later
  if (said := show("tab") or "") != heard_.tab and me.title in ("", heard_.tab): title(said); heard_.tab = said
@on("woken")
def _(*_): heard_.tab = me.title = ""  # another terminal can show this window now
