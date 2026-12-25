"""What the numbers of the side and the foot count: each says so, or it reads as something else."""
from hands import Hand, W
import json, re

SIDE, BAR = "crates/furb-client/widgets/side.py", "kits/compact/window.py"

def plain(node): return "".join(re.findall(r'\["((?:[^"\\]|\\.)*)", "', json.dumps(node, ensure_ascii=False)))
def runs(h, agent, program, command, after=1):
  """A command that this program of the agent began and that goes on."""
  h.row += 1; h.line(entry={"agent": agent, "row": h.row, "cause": program, "at": h.now[0], "line": f"{program}:1", "said": ["bash", "room", command, "", 600, "."]}); h.step(far=after)
def replies(h, agent):
  h.row += 1; h.line(entry={"agent": agent, "row": h.row, "cause": "room", "at": h.now[0], "said": ["reply", "room", "opus/high", 0, [], []]}); return f"reply{h.row}"
def ends(h, agent, name): h.row += 1; h.line(entry={"agent": agent, "row": h.row, "cause": "", "at": h.now[0], "said": ["done", name, ["await bash('serve')", 1000, {}], None]})

def own_step(change):
  """While a server of an older program runs on, the time is that of the step in sight, in the foot and in the list, and the server is told apart."""
  h = Hand(change); h.line(agents={"kid": {"model": "opus/high"}}); h.own["me"].known = True
  for agent in "main", "kid": first = replies(h, agent); runs(h, agent, first, "serve"); ends(h, agent, first)
  h.step(["size", 170, 40], far=7200)
  for agent in "main", "kid": replies(h, agent)
  h.step(far=20); foot, card = plain(h.own["show"]("standing")), plain(h.own["show"]("card", "kid", h.own["stands"]("kid")))
  assert re.search(r"Working 2\ds +1 older command since \d\d:\d\d", foot) and re.search(r"2\ds.*thinking", card), (foot, card)

def at_limit(change):
  """An agent that a limit holds says so and until when, in its row however narrow, in the one row for all others and in the foot. It counts as none that works."""
  h = Hand(change); h.own["me"].known = True; names = [f"kid{n}" for n in range(3)]; h.line(agents={name: {"model": "opus/high"} for name in names})
  for agent in "main", *names[:2]:
    name = replies(h, agent)
    if agent != "kid1": h.line(flow=[agent, name, json.dumps({"waits": "limit: The usage limit of this account is reached", "until": h.now[0] + 7200}) + "\n"])
  h.step(far=20); own = h.own; until = own["clock"](h.now[0] + 7180)
  foot, card, rest = plain(own["show"]("standing")), plain(own["show"]("card", "kid0", own["stands"]("kid0"))), plain(own["rest_row"]([(name, own["stands"](name)) for name in names]))
  assert f"Waiting for its limit until {until}" in foot and f"until {until}" in card and "3 more, 1 at a limit, 1 working" in rest, (foot, card, rest)

def says_price(change, kits=("compact",)):
  """The side says what the agent of the page cost, with the word for the list price, in one form at each width. What all cost stands at its right where it has room, and under the pointer always. The form changed with the width, and the name of the first agent was also that of an account."""
  h = Hand(change, kits); own = next(m[3].__globals__ for m in h.furb.made if m[0] == "compact"); own["spent"] = lambda agent="": "$105.70" if agent else "$3,604.47"
  got = {n: [plain([["t", {}, part]]).strip() for part in own["prices"](n)] for n in (44, 40, 36)}
  assert got == {44: ["$105.70 at list price", "all agents $3,604.47"], 40: ["$105.70 at list price", "all $3,604.47"], 36: ["$105.70 at list price", ""]}, got
  tip = "".join(p[0] for p in h.own["sorts"]("tip")["context"](""))
  assert "all agents $3,604.47 at list price" in tip, tip

LAWS = [(own_step, None, {W: [("  those = step_of(agent)[0]\n", "  those = sorted((a for a in going() if a.agent == agent), key=lambda a: a.at)[:1]\n")]}),
  (at_limit, None, {W: [('flow.waits[:5] == "limit"', 'flow.waits[:5] == "never"')]}), (at_limit, None, {SIDE: [('says[0][0] == "limit ": return 2', 'says[0][0] == "limit ": return 1')]}),
  (says_price, ("compact",), {BAR: [('(" at list price" if "$" in mine else "", "faint")', '("", "faint")')]})]
