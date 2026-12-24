"""A page and a search run the program of the kit, and the reader of the search is asked for no page once a person says so."""
PROGRAMS = ["await page('https://x.y', grep('^#'))", "print(await search_web('what'))", "page('https://x.y')"]
PLANTS = [
  ("a person who wants no reader gets one", "else ' --alone'", "else ''"),
  ("an address can say a command", "{shlex.quote(about)}", "{about}"),
  ("the text of a page has no address", "a.made = lambda got: Text(url, made(got))", "pass"),
]

def reads(texts, Walk):
  """A page is the Text of its address. An address is one word, and the setting reaches the program."""
  for reader, last in (True, "'https://x.y/a?b&c'"), (False, "--alone"):
    w = Walk(texts, ["web"]); w.step("kit", "web", texts["web"], {"folder": "/kits/web", "reader": reader})
    w.step("ask", "ask99", "int", "work", [])
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["t = await page('https://x.y/a?b&c'); print(t.path, len(t))", 100])
    name, command = next((n, a[2][0]) for n, a in w.open.items() if a[0] == "bash")
    if not command.endswith(last) or "page 'https://x.y/a?b&c'" not in command: return f"with reader {reader} it runs {command}"
    w.give(name, [0, "# X\n"])
    if not any("https://x.y/a?b&c 4" in t[1] for t in w.furb.history + w.furb.inbox): return "the text does not know its address"

SCENES = {"a page is read": reads}
