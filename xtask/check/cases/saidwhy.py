def saidwhy(s):
  """The word that a text of furb had failed went to that same text, which failed on it too. So the agent never read why, and after seven of them it asked a person what now."""
  bad = s.ask("bad", """await kit("improve"); held, n = furb.source, 4
await replace_code(held.replace("  match [kind, *words]:", f"  if 'late{n}' + 'fault' in str(words): raise ValueError('late')\\n  match [kind, *words]:"))
await bash(f"echo late{n}fault")
answer(furb.source == held)""")
  law(s.answer(bad, most=60) is True, "the text that failed is still there")
  told = lambda: s.rows("select row from entry where kind = 'message' and said like '%The newest text of furb failed%'")
  s.until("a word that the text failed", 20, told)
  undone = s.rows("select substr(said, 1, 300) from entry where kind = 'undone'")
  law(len(told()) == 1 and not undone, "the agent lost the word of it:", undone)
