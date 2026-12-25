"""transcript in the window: /export copies the whole talk of this view as Markdown, with who said what and each program."""

def told_as(i):
  """One thing of the talk as Markdown, or nothing for what is no part of it."""
  at = time.strftime("%Y-%m-%d %H:%M", time.localtime(i.at + me.offset))
  if i.sort == "talk": return f"## {(i.who or me.who).lstrip('@')}{' to ' + i.to.lstrip('@') if i.to else ''}, {at}\n\n{plain(i.text).strip()}"
  if i.sort == "program" and i.call.value:
    code = str(i.call.value[0]).strip("\n")
    fence = "`" * max(3, 1 + max(map(len, re.findall("`+", code)), default=0))
    return f"## {i.agent} ran, {at}\n\n{fence}python\n{code}\n{fence}"
  if i.sort == "ask":
    answered = f"\n\nAnswer: {i.call.value}" if i.call.end is not None and not i.call.error else ""
    return f"## {i.agent} asked, {at}\n\n{plain(str(i.call.words[2])).strip()}{answered}"

@command
async def export():
  """Copy the whole talk as Markdown, with who said what and each program."""
  since = me.now
  if behind(): notice("reading the whole talk")
  while behind() and me.linked and me.now - since < 30: more(); await asyncio.sleep(0.05)
  said = [one for i in items if (one := told_as(i))]
  if not said: return notice("nothing was said here yet", "warn")
  many_ = sum(i.sort == "talk" for i in items)
  copy("\n\n".join(said) + "\n")
  notices[:] = [n for n in notices if not n[0].startswith(("copied", "reading"))]
  notice(f"copied {many(many_, 'message')} as Markdown" + (", without the oldest ones, which did not come in time" if behind() else ""), "warn" if behind() else "")
known_as("export", "transcript", "save")
