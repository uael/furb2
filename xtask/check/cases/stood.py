import sqlite3
from breaks import checkpoint

def stood(s):
  """An agent read each text of a kit since its birth whenever it woke, 12 MB after a day of landings, and held the whole session for seconds."""
  heard = lambda: s.rows("select count(*) from entry where kind in ('furb', 'kit') and cause = 0")[0][0]
  def tells(key, what, *agents):
    s.rest(); s.again()
    for agent in agents:
      got = s.answer(s.ask(key, "answer(tale())", to=agent), agent, most=60)
      law(got == what, agent, "runs the kit that says", got, "and was given", what)
  s.answer(s.ask("a", "await make_kit('tale', 'def tale():\\n  return 7')\nanswer(1)"), most=60)
  s.rest(); checkpoint(s); s.rest(); s.end()
  # What the landings of a day leave, as the log holds it: the same kit with other words again and again. They stand before the saved memory, so no step of them is played.
  with (s.place / "main/pages").open("rb") as pages: saved = int(pages.read(200).split(b"\n")[1].split()[0])
  with sqlite3.connect(s.place / "main/log") as log:
    row, given = log.execute("select row, said from entry where kind = 'kit' and cause = 0 and said like '%return 7%'").fetchone()
    olds = [old for old, in log.execute("select row from log where cause = 0 and kind = 'done' and row < ? limit 40", (min(row, saved),))]
    law(len(olds) > 32, "the case needs 33 rows to change, and before", row, "and the memory of", saved, "stand", len(olds))
    log.executemany("update log set kind = 'kit', long = null, said = ? where row = ?", [(given.replace("return 7", f"return {old * 100}"), old) for old in olds])
  log.close(); s.begin_again()
  tells("b", 7, "main")
  law(s.rows("select 1 from sqlite_master where name = 'stood'") and s.rows("select row from stood"), "a wake after 40 changes keeps no texts, so the next one reads all of them again")
  told = heard()
  tells("c", 7, "main")
  law(heard() == told, "with the texts that were kept the agent was given", heard() - told, "texts again")
  s.answer(s.ask("d", "await make_kit('tale', 'def tale():\\n  return 77')\nanswer(await fork('twin'))"), most=60)
  tells("e", 77, "main", "twin")
