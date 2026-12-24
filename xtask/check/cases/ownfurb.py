def ownfurb(s):
  """No command of an agent found `furb` where the person has none on his PATH, so each one that speaks to another session failed."""
  import kills, socket
  link, his, plain = s.folder / "app", s.folder / "his", "/usr/bin:/bin"
  for n in 1, 2: (s.folder / f"app{n}").mkdir(); kills.clone(s.folder / f"app{n}/furb", n)
  def found(key): return s.answer(s.ask(key, "answer(str(await bash('command -v furb; echo \"$PATH\"', ok=None)).split())"), most=60)
  s.end(); link.symlink_to("app1")
  s.program, s.env["PATH"] = str(link / "furb"), plain
  s.begin_again()
  own = [s.program, f"{plain}:{link}"]
  law((got := found("a")) == own, "a command finds", got, "and not", own)
  new = s.folder / "app.new"; new.symlink_to("app2"); new.replace(link)
  with socket.socket(socket.AF_UNIX) as window:  # with nobody there a session looks for a newer build once a minute
    window.connect(str(s.place / "socket")); window.sendall(b'{"who": "eve"}\n{"entries": {}, "last": 1}\n')
    s.until("newer build at work", 60, lambda: s.note()["good"] == kills.build(link / "furb") and s.note()["opened"])
  law((got := found("b")) == own, "after a newer build a command finds", got, "and not", own)
  s.end(); his.mkdir(); (his / "furb").write_text("#!/bin/sh\n"); (his / "furb").chmod(0o755)
  s.env["PATH"] = f"{his}:{plain}:{link}"
  s.begin_again()
  law((got := found("c")) == [str(his / "furb"), s.env["PATH"]], "beside the furb of the person a command finds", got)
