"""/usage and /login: what each account has left, and the sign-in in the same place."""
KNOWN = [["claude", "Claude, by your subscription"], ["codex", "ChatGPT, by your subscription"], ["openrouter", "the models of all makers, by its page"]]
WIDE = 24

class Accounts(Sheet):
  title, empty, doing = "Accounts, in the order in which they serve", "No account yet", None  # doing: the sign-in that runs
  def rows(self):
    if d := self.doing: return [item("doing", ("Sign in at " + d.at, "bold"), below=[text((d.says, "dim")), *[text((d.page, "link", "link " + d.page))] * bool(d.page), ""])]
    made, model = [], view.talk.state.get("model", "") + "/"
    serves = max(((len(m["name"]), m.get("by")) for m in given("models", 10) or [] if model.startswith(m["name"] + "/")), default=(0, ""))[1]
    for a in me.accounts:
      made.append(item("", [(a["name"], "bold"), ("  " + a["of"] * (a["of"] != a["name"]) + "  " + a.get("who", ""), "faint")], ("in use here", "good") if a["name"] == serves else ""))
      does, name = [("enter", "sign in again", lambda a=a: self.begins(a["of"], a["name"]))], f"{a['of']} {a['name']}"
      back = f"back at {clock(a['until'])}" if a.get("until") else ""
      if a.get("why") or not a["limits"]: made.append(item(name, (a.get("why") or "no limit is known", "warn" if a.get("why") else "faint"), (back, "bold"), does))
      for limit, share, until in a["limits"]:
        full, look_ = round(min(share, 1) * WIDE), "bad" if share >= 1 else "warn" if share > 0.8 else "accent"
        if limit == "free reset": made.append(item(f"{name} {limit}", [(f"{limit:<11}", ""), (f"until {clock(until)}", "good")], does=does)); continue
        made.append(item(f"{name} {limit}", [(f"{limit:<11}", ""), ("━" * full, look_), ("━" * (WIDE - full), "line"), (f" {share:>4.0%}", look_)], (f"new at {clock(until)}" if until else "", "faint"), does))
    return [*made, item("", ("Sign in", "bold")), *[item("at " + name, [(f"{name:<11}", ""), (about, "faint")], does=[("enter", "sign in", lambda name=name: self.adds(name))]) for name, about in KNOWN],
      item("at", ("any other service: /login and its name", "faint"))]
  def adds(self, service):
    if any(a["of"] == service and not a.get("why") for a in me.accounts): self.asks("A name for the account beside the one that is there", lambda name: self.begins(service, name.strip()), text="")
    else: self.begins(service)
  def begins(self, service, name=""):
    self.leaves()
    self.doing = d = types.SimpleNamespace(at=f"{service} {name}".strip(), key="", page="", says="Asking for the page")
    send("login", "", then=lambda value, why: self.came(d, value, why), service=service, name=name)
  def came(self, d, value, why):
    if self.doing is not d: return
    self.doing = self.field = None
    seen.clear()
    notice(value or f"not signed in: {why}", "good" if value else "bad", 30)
  def types(self, said):
    if not said.strip(): raise ValueError("nothing is typed, and esc gives the sign-in up")
    self.doing.says, self.doing.page = "One moment", ""
    send("types", "", of=self.doing.key, text=said)
  def leaves(self):
    d, self.doing, self.field = self.doing, None, None
    if d and d.key: send("types", "", of=d.key, text="")
  def ends(self): self.leaves() if self.doing else super().ends()

@draws("account")
def _(below, a):
  """What the side says of an account while no limit of it is known: why it does not answer, or just that."""
  return None if a["limits"] else (short(a["why"], 60), "warn") if a.get("why") else ("limits unknown", "faint") if a["of"] in ("claude", "codex") else None

@on("signs")
def _(x):
  v = one("Accounts")
  if not v.doing: return
  v.doing.key = x["key"]
  if x["open"]: v.doing.page, v.doing.says = x["open"], x["says"]; do("open", x["open"])
  if x["asks"]: v.asks(x["asks"], v.types, text="")
@command
def usage():
  """See what each account has left, which one serves, and when it comes back."""
  show_view(show("usage") or "Accounts")
@command
def login(service: "service" = "", name=""):
  """Sign in with Claude, ChatGPT, OpenRouter, or any service that gives a key."""
  show_view("Accounts")
  if service: one("Accounts").begins(service, name)
completes("service")(lambda word: KNOWN)
completes("account")(lambda word: [[a["name"], a["of"]] for a in me.accounts])
