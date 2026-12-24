def orphaned(s):
  """The first session of a folder was removed and the project got another name. The second one could then never be opened again, though `furb move` said that it goes on."""
  import subprocess
  one, two = s.folder / "o1", s.folder / "o2"; one.mkdir()
  def furb(at, *words):
    got = subprocess.run([s.program, *words], cwd=at, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    return got.returncode, got.stdout.strip(), got.stderr[-400:]
  try:
    (_, first, _), (_, second, why) = furb(one, "sessions", "new", "."), furb(one, "sessions", "new", ".")
    law(second.startswith(f"{first}-"), "a second session has the name", second, why)
    law(furb(one, "--in", second, "say", "/run kept = 41")[0] == 0, "it takes no word")
    subprocess.run(["pkill", "-KILL", "-f", f"serve {one.resolve()}"]); time.sleep(1)
    (s.folder / "h/sessions" / first).rename(s.folder / "gone")  # as the trash takes it
    one.rename(two)
    got = furb(two, "move", second); law(got[0] == 0 and "goes on in" in got[1], "to go on ends with", got)
    for words in ["say", "/run kept"], ["log"]:
      got = furb(s.folder, "--in", second, *words); law(got[0] == 0 and "41" in got[1], words[0], "gives there", got)
    got = furb(two, "say", "/run kept"); law(got[0] == 1 and "no session of its own" in got[2] and "41" not in got[1], "the folder itself has the talk of its second session", got)
  finally:
    for room in one, two: subprocess.run(["pkill", "-KILL", "-f", f"serve {room.resolve()}"])
