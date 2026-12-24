def outwaits(s):
  """Who waited for hours for an answer read that nothing runs, once the session had begun anew for the third time since."""
  import contextlib, signal, struct, subprocess
  (s.folder / "h/kits/scripted/words").write_text("await bash('until [ -e go ]; do sleep 0.1; done')\nanswer('red door')")
  holder = lambda: struct.unpack_from("<I", (s.place / "lock").read_bytes())[0]
  def ends(): os.kill(holder(), signal.SIGKILL)
  asks = subprocess.Popen([s.program, "ask", "work of hours"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
  try:
    s.until("the command", 40, lambda: any(name.startswith("bash") for _, name in s.calls()))
    for n in range(4):
      gone = holder(); ends(); end = time.monotonic() + 30
      while (holder() == gone or not s.open()) and asks.poll() is None and time.monotonic() < end: time.sleep(0.1)
      law(asks.poll() is None, f"at end {n + 1} of the daemon who waits reads", asks.poll() is not None and asks.communicate()[1][-300:])
      time.sleep(6)  # it serves for a while, so it did not fail at its start
    (s.work / "go").touch()
    try: out, why = asks.communicate(timeout=30)
    except subprocess.TimeoutExpired: law(False, "the answer never came")
    law((asks.returncode, out.strip()) == (0, "red door"), "who waited reads", asks.returncode, out, why[-300:])
  finally:
    asks.kill(); asks.wait()
    with contextlib.suppress(ProcessLookupError): ends()  # one that is gone already says nothing over the fault
  s.start(); s.until("socket", 60, s.open)
