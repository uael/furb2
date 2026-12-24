import http.server, threading

KEY = "sk-" + "0a1b2c3d" * 8

def hears():
  """A service that notes whether his key came with a request, and its address."""
  got = []
  class One(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_): pass
    def do_POST(self):
      self.rfile.read(int(self.headers.get("content-length") or 0)); got.append(KEY in (self.headers.get("authorization") or ""))
      self.send_response(401); self.send_header("content-length", "2"); self.end_headers(); self.wfile.write(b"{}")
    do_GET = do_POST
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), One); threading.Thread(target=server.serve_forever, daemon=True).start()
  return got, f"http://127.0.0.1:{server.server_port}/v1"

def keystays(s):
  """A project that he cloned gave a service of his another address, and his key went there with no yes of his, or with the yes that he had said to the address from before."""
  (mine, home), (first, one), (second, other) = hears(), hears(), hears()
  (s.folder / "a.key").write_text(KEY)
  row = lambda at: f'kits.openai.services = [{{ name = "desk", url = "{at}", key = {{ file = "{s.folder}/a.key" }} }}]\n'
  shared = s.work / ".furb/furb.toml"; shared.parent.mkdir(exist_ok=True)
  with open(s.folder / "h/furb.toml", "a") as file: file.write(row(home))
  shared.write_text(row(one)); s.again()
  def asks(n, to, what):
    """An agent asks the service, and only this address hears of it."""
    # A look at the models that began before asks the address of then, and comes late on a busy machine.
    s.until("the end of each look at the models", 60, lambda: not any(name.startswith("talk") for _, name in s.calls()))
    every = mine, first, second; was = [len(all) for all in every]
    s.gives("/model scripted"); s.gives(f"/model desk/m{n}"); s.ask(f"a{n}")
    s.until(f"a request {what}", 60, lambda: [len(all) for all in every] != was)
    came = [got[n:] for got, n in zip(every, was)]
    law(all(bool(got) == (one is to) for got, one in zip(came, every)), "his own, the first and the second address got", came, "and it was to go", what)
    law(all(to), "his key did not come", what)
  asks(1, mine, "to his own address")
  law(not first, "before his yes the address of the project got", first)
  [said] = s.send({"key": "yes", "to": "main", "command": "/config trust yes"}); law("text" in said, "his yes gives", said)
  s.until("what he said yes to", 60, lambda: one in s.gives("/config kits.openai.services").splitlines()[0])
  asks(2, first, "to the address that he said yes to")
  shared.write_text(row(other))  # as a pull brings it
  s.until("a wait of the new address", 60, lambda: other in s.gives("/config trust"))
  asks(3, first, "to the address that he said yes to, once another one waits")
  law(not second, "an address to which he never said yes got", second)
