"""The whole session as one graph: he sees who asks whom, goes nearer to what runs, reads and stops it there, and opens an agent by its card."""

def graph(w):
  """/graph shows both agents with the request between them. Its signs and the wheel go nearer and farther. + and tab reach the program of the second one, enter shows what it writes, s stops it, p pauses an agent, and a press on a card chooses and opens it."""
  w.resize(160, 34); w.until("to main +script"); w.type("go\r"); w.until(r"rose +echo")
  w.type("/graph\r"); w.until("Graph +2 agents +1 working"); w.until("○ main.*▸ ● rose"); w.until("main asks rose +Water the beds")
  w.press(*w.find("−  middle")); w.until("−  far  +"); w.press(*w.find(r"(?<=far  )\+")); w.until("−  middle  +")
  w.point(60, 12, 64); w.until("−  near  +")  # the wheel
  w.type("--"); w.until("−  far  +"); w.type("++"); w.until("−  near  +"); w.until("› .*echo")
  w.press(*w.find("● rose")); w.point(20, 60); w.until("tab its programs"); w.type("\t"); w.until("s stops it")
  w.type("\r"); w.until("(?m)echo first drop; sleep 66.*\n.* first drop"); w.until("enter folds it")
  w.type("s"); w.until(r"(?s)\A(?!.*asks rose).*Graph +2 agents"); w.until(r"Graph +2 agents +−")
  w.type("p"); w.until("p goes on"); w.type("p"); w.until("p pauses it")
  w.type("\x1b"); w.until("All is wet"); w.until("to main +script")
  w.type("/graph\r"); w.until("[○●·] main"); w.type("\x1b[C"); w.rest(0.3); w.type("\r"); w.until("to rose +script")

def graph_told(w):
  """One that an agent opened leaves the keys to his draft, and its signs take a press all the same."""
  w.until("to main +script"); w.type("go\r"); w.until("−  middle  +"); w.until("Message main")
  w.press(*w.find("−  middle")); w.until("−  far  +"); w.press(*w.find(r"(?<=far  )\+")); w.until("−  middle  +")

WINDOWS = {"graph_told": ('say("/graph", about="/")\nsay("Here it is.")', graph_told), "graph": ("""if me.name == "main":
  await ask(str, "Water the beds", await start_agent("rose"))
  say("All is wet.")
else:
  try: await bash("echo first drop; sleep 66")
  except asyncio.CancelledError: pass
  answer("wet")""", graph)}
WINDOW_PLANTS = {"graph": ('("s", "stops it", lambda: stops_(own.run))', '("s", "stops it", lambda: None)')}
