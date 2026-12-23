"""skills in the window: $ completes each one, with what it is for."""

@complete("$")
def skills(_):
  about, off = {}, {one["key"] for one in me.config["keys"] if one["value"] is False}
  held = next((text for path, text in look(files=["~/.claude/plugins/installed_plugins.json"]) if path.endswith("installed_plugins.json")), "{}")
  tops = {one[0]["installPath"]: name.partition("@")[0] for name, one in (json.loads(held).get("plugins") or {}).items() if one}  # one that is off is no skill of the agent, which then passes over its name
  for path, text in look(files=[top + "/skills/*/SKILL.md" for top in (*tops, "furb://kits/*", "$FURB_HOME/kits/*", "~/.claude", "~/.agents", "*/.claude", "*/.agents", ".furb/kits/*", ".claude", ".agents")], most=1500):  # as in agent.py
    if not path.endswith("/SKILL.md"): continue
    top, _, name, _ = path.rsplit("/", 3)
    found = re.search(r"^ *description: *(.+)", text, re.M)
    if f"kits.{top.rpartition('/')[2]}.on" not in off: about[f"{tops[top]}:{name}" if top in tops else name] = found[1].strip() if found else ""
  return sorted(map(list, about.items()))
