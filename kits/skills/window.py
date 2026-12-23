"""skills in the window: $ completes each one, with what it is for."""

@complete("$")
def skills(_):
  about, off = {}, {one["key"] for one in me.config["keys"] if one["value"] is False}
  for path, text in look(files=[top + "/skills/*/SKILL.md" for top in ("furb:kits/*", "$FURB_HOME/kits/*", "~/.agents", ".furb/kits/*", ".claude", ".agents")], most=1500):  # as in agent.py
    *_, kit, _, name, _ = path.split("/")
    found = re.search(r"^ *description: *(.+)", text, re.M)
    if f"kits.{kit}.on" not in off: about[name] = found[1].strip() if found else ""
  return sorted(map(list, about.items()))
