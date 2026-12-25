def unkitted(s):
  """An agent that asked for a kit as the daemon was killed was told that it has the kit, and had none of its verbs."""
  import sqlite3
  s.rest(); s.ask("a", "await kit('guard')\nawait asyncio.Event().wait()")
  [(row,)] = s.until("the end of the call", 20, lambda: s.rows("select row from entry as asked where kind = 'kit' and cause > 0 and exists (select 1 from entry where key = 'done kit' || asked.row)"))
  law(s.rows(f"select 1 from entry where kind = 'kit' and cause = 0 and row > {row}"), "no kit came, so this proves nothing")
  s.end()
  db = sqlite3.connect(s.place / "main/log")
  with db:  # as a kill leaves it right after the step that asked
    db.execute("delete from call where row > ?", (row,))
    db.execute("insert or ignore into call(name, row) select kind || row, row from entry as it where cause > 0 and row <= ? and exists (select 1 from entry where row > ? and key = 'done ' || it.kind || it.row)", (row, row))
    db.execute("delete from log where row > ?", (row,))
  db.close(); (s.place / "main/pages").unlink(missing_ok=True)
  s.begin_again()
  law(s.answer(s.ask("b", "answer('read_only' in globals())")) is True, "after the kill it has no verb of the kit:", s.rows(f"select row, kind, substr(said, 1, 80) from entry where row > {row}"))
