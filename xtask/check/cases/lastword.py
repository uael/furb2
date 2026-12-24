def lastword(s):
  """What an agent said in the step of its answer came behind the end of the question, where `furb ask` had gone already, and one far behind had its answer some thousand rows too early."""
  import socket
  s.answer(s.ask("many", "for n in range(1200): say(f'row {n}', '@nobody')\nawait bash('true')\nanswer(1)"), most=60)
  link, seen, rest = socket.socket(socket.AF_UNIX), [], b""
  link.connect(str(s.place / "socket")); link.settimeout(20)
  link.sendall((json.dumps({"entries": {"main": 0}}) + "\n" + json.dumps({"key": "far", "to": "main", "ask": "far", "answer_type": "int", "first_programs": ["say('a last word', '@nobody')\nanswer(7)"]}) + "\n").encode())
  s.until("the answer, of which this link read nothing yet", 30, lambda: any(one[-1] == 7 for one in s.said("answer")))
  while not any("answered" in one or "ended" in one for one in seen):
    more = link.recv(1 << 16); law(more, "the link of one who is far behind ends")
    *whole, rest = (rest + more).split(b"\n"); seen += map(json.loads, whole)
  link.close()
  end = next(n for n, one in enumerate(seen) if "answered" in one or "ended" in one)
  words = [one["entry"]["said"][4] for one in seen[:end] if one.get("entry", {}).get("said", [""])[0] == "say"]
  law(seen[end].get("value") == 7 and "row 1199" in words and "a last word" in words, "the end of a question came before the rows that led to it, after", len(words), seen[end])
