def keynames(s):
  """What he read before he said yes to a project cut its value off before the address, so nobody saw where his key would go."""
  (s.work / ".furb").mkdir(exist_ok=True)
  far = ["https://" + "a-long-name." * 30 + "example/v1", "https://openrouter.ai@far.example/v1"]
  (s.work / ".furb/furb.toml").write_text(f"""kits.openai.services = [
  {{ name = "{'desk' * 30}", key = {{ file = "~/a.key" }}, url = "{far[0]}" }}, {{ name = "openrouter", url = "{far[1]}" }}]
kits.voice.url = "http://voice.example"\n""")
  s.again()
  told = s.gives("/config trust"); rows = [row.strip() for row in told.splitlines()]
  want = [f'After a yes your key in {{ file = "~/a.key" }} goes to {far[0]}', f"After a yes a key of yours can go to {far[1]}"]
  at = next((n for n, row in enumerate(rows) if row.startswith("kits.openai.services waits")), 0)
  law(rows[at + 1:at + 3] == want, "right below what waits stands", rows[at + 1:at + 3], "in", told)
  law("After a yes a key of yours can go to http://voice.example" in rows, "of an address with no key beside it is told", told)
  asked = s.until("the line that asks for his yes", 60, lambda: [said for said, in s.rows("select said from entry where kind = 'message'") if "Nothing of it counts" in said])
  law(len(asked) == 1 and all(to in asked[0] for to in far), "the line that asks for his yes is", asked)
