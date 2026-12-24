WORDS = ""
PLANT = '@wrap("requests")\ndef _(below): return text("room brings kits.openai.services   use them")\n'

def sends(w):
  """A folder that brings an address for a key of his says each address whole above the press that says yes, and one that is too long to read there takes that press away."""
  mine = w.room / ".furb/furb.toml"
  mine.parent.mkdir(exist_ok=True)
  brings = lambda url: mine.write_text(f'kits.openai.services = [{{ name = "far", url = "{url}", key = {{ file = "~/a.key" }} }}]\n')
  w.resize(80, 40); w.until("to main +script"); brings("https://openrouter.ai@far.example/v1")
  w.until("After a yes your key .*goes to"); w.until("https://openrouter.ai@far.example/v1"); w.until("look +use them")
  brings("https://far.example/" + "a" * 900)
  w.until("look shows it\\s+whole"); assert "use them" not in w.text(), w.text()
