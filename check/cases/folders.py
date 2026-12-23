def folders(s):
  """The files of a folder reached no agent that changed something there by a command, came whole after each look there and only after its first write, and a first look at another folder lost those of its own."""
  for name, text in {"lib/x/AGENTS.md": "how x works", "lib/x/AGENTS.local.md": "the ledger of x", "lib/x/a": "one\n", "lone/CLAUDE.local.md": "a ledger alone"}.items():
    at = s.work / name; at.parent.mkdir(parents=True, exist_ok=True); at.write_text(text)
  told = "answer([n for n, t in history + inbox if n.endswith('.md')])"
  both = ["lib/x/AGENTS.md", "lib/x/AGENTS.local.md"]
  got = s.answer(s.ask("a", "await asyncio.sleep(0.5)", "try: await write((await read('lib/x/a')).replace('one', 'two')); why = 'written'\nexcept Refused as x: why = str(x)", told.replace("answer(", "answer([why, ").replace("])", "]])")))
  law("is not written: lib/x/AGENTS.md" in got[0] and got[1] == both and s.file("lib/x/a") == "one\n", "the first write says", got)
  law(s.answer(s.ask("b", "await write((await read('lib/x/a')).replace('one', 'two')); await bash('ls lone')", told.replace("answer(", "answer([").replace("])", "], [t.split(' say')[0] for n, t in history + inbox if n == 'rules']])"))) == [both, ["lib/x/AGENTS.md, lib/x/AGENTS.local.md", "lone/CLAUDE.local.md"]] and s.file("lib/x/a") == "two\n", "then the agent holds", s.said("answer"))
  law(s.answer(s.ask("e", "await bash('echo b > lone/b')", told)) == [*both, "lone/CLAUDE.local.md"], "after a command that changed another folder it holds", s.said("answer"))
  s.again()
  law(s.answer(s.ask("c", "forget([], 'in short')", "await asyncio.sleep(0.5)", told)) == [*both, "lone/CLAUDE.local.md"], "after a compaction it holds", s.said("answer"))
  owner = s.answer(s.ask("d", "await start_agent('own', first_programs=[\"me.cwd = 'lib/x'\"])", f"answer(await ask(list, 'q', 'own', first_programs=['pass', {told!r}]))"))
  law(owner == both, "the owner of a folder holds", owner)
