def looked(s):
  """A kit shows in the window what its program look.py sees, which finds the logs of the session by $FURB_SESSION, and one that hangs, floods or fails holds up nobody and leaves nothing behind."""
  import concurrent.futures, sys, textwrap
  kit = s.folder / "h/kits/shown"
  kit.mkdir()
  (kit / "kit.toml").write_text('about = "It shows."\ndefault = true\n')
  (kit / "agent.py").write_text('"""shown: it shows."""\n')
  (kit / "look.py").write_text(f"#!{sys.executable}\n" + textwrap.dedent("""
    import json, os, subprocess, sys, time
    said = json.load(sys.stdin)
    with open("ran", "a") as file: file.write(said["do"] + "\\n")
    if said["do"] == "once": time.sleep(0.5)
    if said["do"] in ("hang", "leave"):
      child = subprocess.Popen(["sleep", "300"], stdout=None if said["do"] == "hang" else subprocess.DEVNULL, stderr=None if said["do"] == "hang" else subprocess.DEVNULL)
      with open(said["do"] + ".new", "w") as file: file.write(str(child.pid))
      os.rename(said["do"] + ".new", said["do"])
    if said["do"] == "hang": time.sleep(300)
    if said["do"] == "flood":
      while True: print("x" * 65536)
    if said["do"] == "fail": sys.exit("no such branch")
    print("words" if said["do"] == "words" else json.dumps({"at": os.getcwd(), "logs": os.environ.get("FURB_SESSION", ""), "said": said}))
  """).lstrip())
  # A kit that an agent wrote has no right to run, and each of its programs ended with "Permission denied".
  (kit / "look.py").chmod(0o644); (s.folder / "h/kits/scripted/script.py").chmod(0o644)
  s.again()
  look = lambda do, name="shown", key="k", n=0: {"look": key, "kit": name, "said": {"do": do, "é": [n, None]}}
  sees = lambda *words, **more: s.send(look(*words), **more)[0]
  # All at once, since the one that hangs takes its 10 seconds. Beside it another window waits for twelve that hang, and is still heard.
  other = concurrent.futures.ThreadPoolExecutor().submit(s.send, *[look("hang", key=f"hang{n}", n=n + 1) for n in range(12)], {"key": "word", "to": "main", "say": "x"}, {"look": "bytes", "bytes": "none"}, most=25)
  fails = {"hang": "more than 10 seconds", "fail": "failed: no such branch", "words": "printed no JSON", "flood": "printed more than 1 MB"}
  got = s.send(*[look(do, key=do) for do in (*fails, "back", "leave")], look("back", "scripted", "bare"), look("back", "nobody", "none"), most=25)
  seen = {one["seen"]: one["kit"] for one in got}
  law(got[-1]["seen"] == "hang", "one that hangs holds up the others:", *seen)
  for key, why in {**fails, "bare": "look.py", "none": "nobody"}.items(): law(why in seen[key].get("why", ""), key, "gives", seen[key])
  for do in "back", "leave": law(seen[do] == {"at": str(s.work.resolve()), "logs": str(s.place.resolve()), "said": look(do)["said"]}, do, "gives", seen[do])
  s.dies("hang"); s.dies("leave")
  got = [one.get("seen") or one.get("kept") for one in other.result()]
  law({*got[:6]} == {"hang8", "hang9", "hang10", "hang11", "word", "bytes"}, "a person whose kit hangs is answered in the order", got)
  got = s.send(look("once", key="a"), look("once", key="b"))
  law([one["seen"] for one in got] == ["a", "b"] and (s.work / "ran").read_text().split().count("once") == 1, "two that ask for the same at once give", got, (s.work / "ran").read_text())
  s.allow("bob", "speak")
  got = sees("back", who="bob")
  law("you may " in got.get("why", "") and "kit" not in got, "a guest who may only speak starts a program:", got)
  s.allow("bob", "command")
  law(sees("back", who="bob")["kit"]["said"]["do"] == "back", "who may command sees nothing")
  s.ask("plain")
  replied = s.until("end of a reply", 30, lambda: [said for said in s.said("done", calls=False) if said[1].startswith("reply")])
  law(replied[0][3] is None, "a program with no right to run asks no model:", replied[0])
