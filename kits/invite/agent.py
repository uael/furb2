"""invite: a person lets somebody in through ssh, as /invite bob github:bob."""

# What follows is in no text that you read at your start. await read("furb://kits/invite/agent.py", span()) shows it.
COMMANDS = {"invite": "Invite a guest. He comes in through ssh, by his name on GitHub or his public key"}
WORDS = {"invite": {"may": ["read", "speak", "command"]}}
async def invite(who, *, may="speak"):
  """Let somebody in from his own machine: his name, then github:<name there> or his public key. may: read, speak or command."""
  name, _, key = who.partition(" ")
  key = await _keys(name, key, False)
  await allow(name, may)
  return await _keys(name, key, True)

def _keys(name, key, lets):
  """Look whether these keys can be his, and give them. With lets, let them in and say how he comes: only once he has the right, since a key that no session wants goes."""
  words = name.removeprefix("@"), key, lets
  def made(got):
    if got[0]: raise Refused(got[1].strip())
    return got[1].strip()
  return call("bash", "python3 -I -", f"{_SCRIPT}\nmain{words!r}", 60, ".", made=made)

_SCRIPT = r'''
import fcntl, glob, json, os, pwd, re, socket, subprocess, sys, tempfile

KIND = r"(ssh-ed25519|ssh-rsa|ecdsa-sha2-nistp(?:256|384|521)|sk-ssh-ed25519@openssh\.com|sk-ecdsa-sha2-nistp256@openssh\.com)"
user, moved = os.path.expanduser("~"), os.environ.get("FURB_HOME")  # FURB_HOME moves all that furb keeps, so a check never touches the logins of the person
home = moved or user + "/.furb"
file = os.path.realpath(home + "/authorized_keys" if moved else user + "/.ssh/authorized_keys")

def held(line):
  """The key of a line, and the guest whose it is when furb wrote it."""
  key = None if line.lstrip().startswith("#") else re.search(rf"(?:^|\s){KIND}\s+(\S+)", line)
  guest = re.search(r" furb:(\S+)$", line) if line.startswith("restrict,command=") else None
  return key and key[2], guest and guest[1]

def opens(name):
  """What a login with the key of a guest runs, whatever he asks for: he gets no shell, and his name comes from his key."""
  words = [(f"{k}=", os.environ[k]) for k in ("FURB_HOME", "FURB_ROOT", "FURB_INTERPRETER") if os.environ.get(k)]
  words = [("env", "")] * bool(words) + words + [("", home + "/furb")]
  for _, word in words:
    if re.search(r"['\"\\\n]", word): sys.exit(f"no login can run {word!r}: a path with quotes or a backslash is lost on its way")
  return " ".join(k + f"'{word}'" * bool(word) for k, word in words) + f" socket {name}"

def wanted(guest):
  """Whether a session lets him in. One that cannot be read keeps him."""
  for path in glob.glob(glob.escape(home) + "/sessions/*/people.json"):
    try:
      with open(path) as said: people = json.load(said)["people"]
    except (OSError, ValueError, KeyError): return True
    if "@" + guest in people: return True
  return False

def github(account):
  if not re.fullmatch("[A-Za-z0-9-]+", account): sys.exit(f"{account!r} is no name of an account of GitHub")
  got = subprocess.run(["curl", "-fsS", "--max-time", "10", f"https://github.com/{account}.keys"], capture_output=True, text=True)
  if got.returncode: sys.exit(f"the keys of {account} at GitHub: {got.stderr.strip()}")
  return got.stdout.strip() or sys.exit(f"GitHub knows no key of {account}: he adds one at https://github.com/settings/keys, or gives you the key itself")

def replace(text):
  os.makedirs(os.path.dirname(file), 0o700, exist_ok=True)
  fd, path = tempfile.mkstemp(dir=os.path.dirname(file), prefix=".furb.")
  with os.fdopen(fd, "w", encoding="utf-8", errors="surrogateescape", newline="") as new:
    new.write(text); new.flush(); os.fsync(fd)
  if os.path.exists(file): os.chmod(path, os.stat(file).st_mode & 0o777)
  os.replace(path, file)

def main(name, given, lets):
  given, keys = given.strip(), {}
  if given.startswith("github:"): given = github(given[7:])
  for line in filter(str.strip, given.split("\n")):
    key = re.match(rf"\s*{KIND}\s+([A-Za-z0-9+/=]{{41,}})(?:\s|$)", line)
    if not key: sys.exit(f"this is no public key: {line[:60]}. One begins with ssh-ed25519 and stands in a file such as ~/.ssh/id_ed25519.pub of his machine. github:<his name there> takes those that GitHub knows")
    keys[key[2]] = f"{key[1]} {key[2]}"
  with open(home + "/keys.lock", "a") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
      with open(file, encoding="utf-8", errors="surrogateescape", newline="") as was: old = was.read()
    except FileNotFoundError: old = ""
    rows, new = old.removesuffix("\n").split("\n") if old else [], []
    for bare, key in keys.items():
      at, guest = next(((n, held(row)[1]) for n, row in enumerate(rows, 1) if held(row)[0] == bare), (0, None))
      if not at: new.append(f'restrict,command="{opens(name)}" {key} furb:{name}')
      elif not guest: sys.exit(f"this key opens your whole account already, at {file}:{at}, so who holds it comes in as you. Take that line out first, or take another key of {name}")
      elif guest != name: sys.exit(f"this key is that of {guest} already, and a key names one person")
    if not keys and all(held(row)[1] != name for row in rows): sys.exit(f"give his public key as well: /invite {name} github:<his name there>, or /invite {name} ssh-ed25519 AAAA...")
    if not lets: return print(*keys.values(), sep="\n")
    stays = {guest: guest == name or wanted(guest) for guest in {held(row)[1] for row in rows} - {None}}
    text = "\n".join([row for row in rows if stays.get(held(row)[1], True)] + new) + "\n"
    if text != old: replace(text)
  host, folder = socket.gethostname(), os.getcwd()
  once = os.environ.get("FURB_BY", "").rpartition("@")[2].partition("-")[2]  # a session beside the first one of its folder
  if (folder + "/").startswith(user + "/"): folder = "~" + folder[len(user):]
  print(f"{name} comes in with:\n    furb {f'--in {once} ' * bool(once)}{pwd.getpwuid(os.getuid()).pw_name}@{host}:{folder}\n{host} is what this machine calls itself: any name or address by which his machine reaches it works too.")
  print("He reads all that was said here. An agent does what it is asked with your files and commands, so let only somebody speak whom you trust with them.")
  try: socket.create_connection(("127.0.0.1", 22), 1).close()
  except OSError: print("This machine takes no ssh yet. On a Mac: System Settings, General, Sharing, Remote Login. On Linux: sudo systemctl enable --now ssh")
'''
