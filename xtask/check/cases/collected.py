def collected(s):
  """A client that stays, such as a window, kept a daemon that it had started as a dead child for as long as it lived itself, once somebody else had begun the next one."""
  import signal, socket, subprocess, time
  s.end()
  watch = subprocess.Popen([s.program, "watch", "--last", "0"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  def below():
    rows = (row.split() for row in subprocess.run(["ps", "-axo", "pid=,ppid=,stat="], capture_output=True, text=True).stdout.splitlines())
    return {int(pid): stat for pid, parent, stat in rows if int(parent) == watch.pid}
  def stands(): return "T" in subprocess.run(["ps", "-o", "stat=", "-p", str(watch.pid)], capture_output=True, text=True).stdout
  def comes(look, most=60):
    end = time.monotonic() + most
    while not (got := look()) and time.monotonic() < end: time.sleep(0.05)
    return got
  def serves():
    with socket.socket(socket.AF_UNIX) as link: return link.connect_ex(str(s.place / "socket")) == 0
  try:
    law(comes(serves) and len(below()) == 1, "the watch began no daemon, so this proves nothing:", below())
    [first] = below()
    watch.send_signal(signal.SIGSTOP)  # so it is another one who begins the next daemon
    comes(stands)
    os.kill(first, signal.SIGKILL)
    s.begin_again(); comes(serves)
    law("Z" in below().get(first, ""), "the daemon that was killed is no dead child of its watch, so this proves nothing:", below())
    watch.send_signal(signal.SIGCONT)
    law(comes(lambda: first not in below(), 10), "10 s after its end the daemon that a client had started stands dead in the list of processes:", below())
  finally:
    watch.kill(); watch.wait()
