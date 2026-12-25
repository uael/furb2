"""An agent opens a page, works on it by its uids and sees it. The Chrome of the person is another browser, and he hears it when that one waits for him."""
import json

HERE = "## Pages\n1: about:blank\n2: Shop (http://localhost:80/) [selected] isolatedContext=main\n"

def _on(texts, Walk, *more):
  w = Walk(texts, ["browser", *more])
  for name in "browser", *more: w.step("kit", name, texts[name], {"folder": f"/s/sessions/ab12/kits/{name}"})
  w.asked = lambda: next(((n, a[2][0], json.loads(a[2][1])) for n, a in w.open.items() if a[0] == "bash" and "mcp.py call" in a[2][0]), None)
  w.does = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  w.reads = lambda: "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
  w.step("ask", "ask99", "int", "work", [])
  return w

def opens(texts, Walk):
  """A page is opened in a jar of its own, and each step goes to that page and gives it as it is then."""
  w = _on(texts, Walk); w.does("p = await browser('localhost:80')\nprint(p)\nprint(await p.click('1_5', span()))\nprint(await p.run('() => 1') + 1)")
  name, command, said = w.asked()
  if "/s/sessions/ab12/kits/mcp/mcp.py call browser new_page" not in command or "--headless" not in said["servers"][0]["command"]: return f"it runs {command} with {said}"
  if said["given"].get("url") != "http://localhost:80" or said["given"].get("isolatedContext") != w.furb.me.name + "-ab12": return f"it opens {said['given']}"
  w.give(name, [0, HERE]); name, command, said = w.asked()
  if not command.endswith(" click") or said["given"] != {"pageId": 2, "uid": "1_5", "includeSnapshot": True}: return f"a click is {command} with {said['given']}"
  w.give(name, [0, "uid=2_1 heading Done\n"]); name, _, _ = w.asked()
  w.give(name, [0, "Script ran on page and returned:\n```json\n41\n```\n"])
  if not all(one in w.reads() for one in ("Page 2: http://localhost:80/", "heading Done", "42")): return f"the agent reads {w.reads()[-900:]}"
  if "mcp.py" in w.reads(): return "what comes is named by its command"

def again(texts, Walk):
  """A browser that began again counts its pages from 1: each step names the process that gave the number, also of a page that the agent chose from the list, and hears that it is gone."""
  gone, mark = "browser: the server ended and began again, so what this call names is gone\n", "[process ab12]\n"
  for code, want in ("p = await browser('a.b')\nprint(p)\nawait p.fill('1_5', 'x')", "Open it again by browser(url)"), ("print(await browser(mine=True))\nawait (await browser(2, mine=True)).fill('1_5', 'x')", "browser(mine=True) lists them"):
    w = _on(texts, Walk); w.does(code); name, _, said = w.asked()
    if said["process"] != "?": return f"the first call names the process {said['process']}"
    w.give(name, [0, HERE + mark]); name, command, said = w.asked()
    if not command.endswith(" fill") or said["process"] != "ab12": return f"after {code} the step {command} names the process {said['process']}"
    if "[process" in w.reads(): return "the agent reads the name of the process"
    w.give(name, [1, gone])
    if want not in w.reads(): return f"of a page that is gone the agent reads {w.reads()[-600:]}"

def steps(texts, Walk):
  """A key, a wait and a way go to the page in the words of that server, and what opened no page says what came."""
  for code, tool, given in ("press('Enter')", "press_key", {"key": "Enter", "includeSnapshot": True}), ("wait('Sent', 'Failed', seconds=2)", "wait_for", {"text": ["Sent", "Failed"], "timeout": 2000}), ("go('back')", "navigate_page", {"type": "back"}), ("go()", "navigate_page", {"type": "reload"}), ("go('a.b/c')", "navigate_page", {"type": "url", "url": "https://a.b/c"}):
    w = _on(texts, Walk); w.does(f"await Page(4).{code}"); _, command, said = w.asked()
    if not command.endswith(f" {tool}") or said["given"] != {"pageId": 4, **given}: return f"{code} is {command} with {said['given']}"
  w = _on(texts, Walk); w.does("await browser('a.b')"); w.give(w.asked()[0], [0, "## Pages\nnone here\n"])
  if "the browser did not open a.b" not in w.reads() or "none here" not in w.reads(): return f"of a page that did not open the agent reads {w.reads()[-600:]}"

def fails(texts, Walk):
  """What cannot be says what helps: a page that is gone, a machine with no Node, a Chrome of the person that lets nobody in."""
  for code, why, want in ("await Page(4).read()", "No page found", "Open it again by browser(url)"), ("await browser('a.b')", "browser: npx does not start: No such file", "needs Node"), ("await browser('a.b', mine=True)", "Could not find DevToolsActivePort", "chrome://inspect/#remote-debugging"), ("await browser('a.b')", "net::ERR_NAME_NOT_RESOLVED at a.b", "ERR_NAME_NOT_RESOLVED"):
    w = _on(texts, Walk); w.does(code); w.give(w.asked()[0], [1, why + "\n"])
    if want not in w.reads(): return f"after {why} the agent reads {w.reads()[-600:]}"

def his(texts, Walk):
  """The Chrome of the person is asked for by its own word. While it waits for his yes he hears so, once, and a quick one says nothing."""
  for late in 0, 1:
    w = _on(texts, Walk); said_, send = [], w.furb.send
    w.furb.send = lambda kind, *words: said_.append(words) if kind == "say" else send(kind, *words)
    w.does("print(await browser(mine=True))"); name, command, said = w.asked()
    if not command.endswith(" list_pages") or "--autoConnect" not in said["servers"][0]["command"] or "--headless" in said["servers"][0]["command"]: return f"it asks {command} of {said['servers']}"
    if late: w.now += 5; w.step("tick")
    told = sum("Press Allow" in str(one) for one in said_)
    if told != late: return f"after {late * 5} s he hears {told} times that his Chrome waits"
    w.give(name, [0, HERE])
    if "2: Shop" not in w.reads(): return "his pages stand in no turn"

def sees(texts, Walk):
  """A look at the page puts its image into the next turn."""
  w = _on(texts, Walk, "sight"); w.does("await Page(3).look(full=True)"); name, command, said = w.asked()
  if not command.endswith(" take_screenshot") or said["given"] != {"pageId": 3, "fullPage": True}: return f"a look is {command} with {said['given']}"
  w.give(name, [0, "Took a screenshot\n[image/png: /tmp/a.png] and more\n"])
  if not any(a[0] == "bash" and "see.py /tmp/a.png" in a[2][0] for a in w.open.values()): return f"nobody looks at the image: {w.open}"

SCENES = {"a page is opened and worked on": opens, "a browser that began again": again, "a key, a wait and a way": steps, "what cannot be says what helps": fails, "the Chrome of the person": his, "a page is seen": sees}
PLANTS = [
  ("a step names no process", '"process": page.process', '"process": "?"'),
  ("a page from the list names no process", '_SEEN.get(bool(mine), "?")', '"?"'),
  ("the name of the process is read", 'text = text.replace(', 'text.replace('),
  ("a browser that began again says nothing of a way", "|began again", ""),
  ("a server on this machine is asked by https", '("http://" if', '("https://" if'),
  ("a step goes to no page", '{"pageId": self.id, **words}', "words"),
  ("all agents share one jar of cookies", '"isolatedContext": _who()', '"isolatedContext": "one"'),
  ("a value of the page comes as words", "return json.loads(value[1]) if value else out", "return out"),
  ("his Chrome is taken unasked", "_HOW[bool(mine)]", "_HOW[True]"),
  ("he never hears that his Chrome waits", "if mine and not (await", "if False and not (await"),
  ("a page that is gone says nothing of a way", "[Nn]o page found|", ""),
  ("a wait ends after milliseconds", "int(seconds * 1000)", "int(seconds)"),
  ("the way back is an address", '("back", "forward", "reload")', '("forward", "reload")'),
  ("a page that did not open is told by no word", "if not found: raise", "if False: raise"),
  ("the image is seen by nobody", 'await kits["sight"].view_image(path[1])', "path[1]"),
  ("what comes is named by its command", "out.path, value = said,", "value ="),
]
PROGRAMS = ["p = await browser('a.b'); await p.click('1_1')", "await browser(mine=True)"]
WRITES = {"mcp.py call browser": HERE}
