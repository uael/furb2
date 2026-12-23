"""skills in the window: $ completes each one, with what it is for."""

@complete("$")
def skills(_):
  about, off = {}, {one["key"] for one in me.config["keys"] if one["value"] is False}
  home = next((a.value[1] for a in reversed(acts.values()) if a.kind == "bash" and "FURB_HOME" in a.words[0] and a.value), "~/.furb")
  for path, text in look(files=[top + "/skills/*/SKILL.md" for top in ("furb:kits/*", home + "/kits/*", "~/.agents", ".furb/kits/*", ".claude", ".agents")], most=1500):  # as in mind.py
    *_, kit, _, name, _ = path.split("/")
    found = re.search(r"^ *description: *(.+)", text, re.M)
    if f"kits.{kit}.on" not in off: about[name] = found[1].strip() if found else ""
  return sorted(map(list, about.items()))
