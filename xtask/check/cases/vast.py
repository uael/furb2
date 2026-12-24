def vast(s):
  """A write of a table whose lines come again used up what a step may compute: it was undone six times, and then a person was asked."""
  id = s.ask("a", """rows = [f"row {n % 90}" if n % 3 else "" for n in range(9000)]
await write("vast.txt", "\\n".join(rows))
rows[::11] = ["another"] * len(rows[::11])
await write("vast.txt", "\\n".join(rows))
answer((await read("vast.txt")).count("another"))""")
  law(s.answer(id, most=30) == 819, "the table was written with", s.file("vast.txt").count("another"), "changed rows")
