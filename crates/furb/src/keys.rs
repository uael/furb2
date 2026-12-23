//! keys: how a person gets in from his own machine. ssh knows him by his key, and the line of that key in `authorized_keys` runs nothing but
//! `furb door <name>`. So the name of a guest comes from his login, he gets no shell, and no port of furb stands open.
use crate::{fault::{Fault, Result}, shipped::Shipped};
use furb_log::Log;
use furb_machine::files::{self, Answer, Places};
use std::{collections::BTreeSet, env, fs, io, net::{Ipv4Addr, SocketAddr, TcpStream}, os::unix::fs::{DirBuilderExt as _, PermissionsExt as _, symlink}, path::{Path, PathBuf}, process::{Command, id}, time::Duration};

/// What the comment of a line of furb begins with. The name of the person follows.
const MARK: &str = "furb:";
const KINDS: [&str; 7] = ["ssh-ed25519", "ssh-rsa", "ecdsa-sha2-nistp256", "ecdsa-sha2-nistp384", "ecdsa-sha2-nistp521", "sk-ssh-ed25519@openssh.com", "sk-ecdsa-sha2-nistp256@openssh.com"];

/// Where the keys of this account stand, and what one of a guest opens.
#[derive(Clone, Debug)]
pub(crate) struct Keys {
  file: PathBuf,
  home: PathBuf,
  owner: String,
  folder: String,
}

/// A line of the file that holds a key: the key itself, and the guest whose it is when furb wrote it.
struct Held<'a> {
  key: &'a str,
  guest: Option<&'a str>,
}

/// The name of the account that this process runs as. The system gives it, and no variable that a client can set.
#[expect(clippy::disallowed_methods, reason = "it ends at once, and it runs once before the session begins")]
pub(crate) fn account() -> Result<String> {
  let done = Command::new("id").arg("-un").output().map_err(Fault::at(Path::new("id")))?;
  let name = String::from_utf8_lossy(&done.stdout).trim().to_owned();
  if name.is_empty() { Err(Fault::Refused("this account has no name: id -un gives none".to_owned())) } else { Ok(name) }
}

/// Keep a link to this program beside the sessions, so a login that has no PATH of a person finds the furb that ran last.
pub(crate) fn link(home: &Path) -> io::Result<()> {
  let (link, program) = (home.join("furb"), fs::canonicalize(env::current_exe()?)?);
  if fs::read_link(&link).is_ok_and(|now| now == program) {
    return Ok(());
  }
  let new = home.join(format!(".furb.{}.new", id()));
  symlink(&program, &new)?;
  fs::rename(&new, &link)
}

fn held(line: &str) -> Option<Held<'_>> {
  if line.trim_start().starts_with('#') {
    return None;
  }
  let words: Vec<&str> = line.split_whitespace().collect();
  let key = words.windows(2).find_map(|pair| if let [kind, key] = pair && KINDS.contains(kind) { Some(*key) } else { None })?;
  let guest = words.last().and_then(|word| word.strip_prefix(MARK)).filter(|_| line.starts_with("restrict,command="));
  Some(Held { key, guest })
}

/// The keys that a text holds, each as its kind and the key itself. A comment of it goes.
fn parsed(text: &str) -> Answer<Vec<String>> {
  let keys = text.lines().filter(|line| !line.trim().is_empty()).map(|line| {
    let mut words = line.split_whitespace();
    match (words.next(), words.next()) {
      (Some(kind), Some(key)) if KINDS.contains(&kind) && key.len() > 40 && key.chars().all(|sign| sign.is_ascii_alphanumeric() || "+/=".contains(sign)) => Ok(format!("{kind} {key}")),
      _ => Err(format!("this is no public key: {line:.60}. One begins with ssh-ed25519 and stands in a file such as ~/.ssh/id_ed25519.pub of his machine. github:<his name there> takes those that GitHub knows")),
    }
  });
  keys.collect()
}

/// The keys that GitHub knows of an account, which anybody may read.
#[expect(clippy::disallowed_methods, reason = "this thread may block, and curl has a limit of its own")]
fn github(name: &str) -> Answer<String> {
  if name.is_empty() || !name.chars().all(|sign| sign.is_ascii_alphanumeric() || sign == '-') {
    return Err(format!("{name:?} is no name of an account of GitHub"));
  }
  let from = format!("https://github.com/{name}.keys");
  let done = Command::new("curl").args(["-fsS", "--max-time", "10", &from]).output().map_err(|why| format!("curl: {why}"))?;
  if !done.status.success() {
    return Err(format!("{from}: {}", String::from_utf8_lossy(&done.stderr).trim()));
  }
  let keys = String::from_utf8_lossy(&done.stdout).into_owned();
  if keys.trim().is_empty() { Err(format!("GitHub knows no key of {name}: he adds one at https://github.com/settings/keys, or gives you the key itself")) } else { Ok(keys) }
}

/// A word as a shell takes it whole, inside the quotes of the file of keys.
fn quoted(word: &str) -> Answer<String> {
  if word.contains(['\'', '"', '\\', '\n']) { Err(format!("no login can run {word:?}: a path with quotes or a backslash is lost on its way")) } else { Ok(format!("'{word}'")) }
}

impl Keys {
  pub(crate) fn new(shipped: &Shipped, places: &Places, owner: &str) -> Self {
    // FURB_HOME moves all that furb keeps, so a check never touches the logins of the person.
    let file = if env::var_os("FURB_HOME").is_some() { shipped.home.join("authorized_keys") } else { places.home.join(".ssh/authorized_keys") };
    let folder = places.folder.strip_prefix(&places.home).map_or_else(|_| places.folder.display().to_string(), |rest| format!("~/{}", rest.display()));
    Self { file, home: shipped.home.clone(), owner: owner.trim_start_matches('@').to_owned(), folder }
  }

  /// What a login of a guest runs, whatever he asks for.
  fn opens(&self, name: &str) -> Answer<String> {
    let mut words = Vec::new();
    for one in ["FURB_HOME", "FURB_ROOT", "FURB_GUEST"] {
      if let Ok(value) = env::var(one) {
        words.push(format!("{one}={}", quoted(&value)?));
      }
    }
    if !words.is_empty() {
      words.insert(0, "env".to_owned());
    }
    words.push(quoted(&self.home.join("furb").display().to_string())?);
    Ok(format!("{} door {name}", words.join(" ")))
  }

  /// Change the file of keys, one daemon at a time.
  fn change<T>(&self, change: impl FnOnce(&str) -> Answer<(Option<String>, T)>) -> Answer<T> {
    let fault = |why: io::Error| format!("{}: {why}", self.file.display());
    let lock = fs::OpenOptions::new().create(true).truncate(false).write(true).open(self.home.join("keys.lock")).map_err(fault)?;
    lock.lock().map_err(fault)?;
    let old = match fs::read_to_string(&self.file) {
      Err(why) if why.kind() == io::ErrorKind::NotFound => None,
      got => Some(got.map_err(fault)?),
    };
    let (new, got) = change(old.as_deref().unwrap_or_default())?;
    if let Some(new) = new {
      if let Some(folder) = self.file.parent().filter(|folder| !folder.exists()) {
        fs::DirBuilder::new().recursive(true).mode(0o700).create(folder).map_err(fault)?;
      }
      files::replace(&self.file, new.as_bytes()).map_err(fault)?;
      if old.is_none() {
        fs::set_permissions(&self.file, fs::Permissions::from_mode(0o600)).map_err(fault)?;
      }
    }
    Ok(got)
  }

  /// Let the keys of a guest in, and say how he comes. With no key, he must have one here already.
  pub(crate) fn admit(&self, name: &str, given: &str) -> Answer<String> {
    let given = given.trim();
    let keys = parsed(&given.strip_prefix("github:").map_or_else(|| Ok(given.to_owned()), github)?)?;
    let opens = self.opens(name)?;
    self.change(|old| {
      let mut new = Vec::new();
      for key in &keys {
        let bare = key.split(' ').next_back().unwrap_or_default();
        match old.lines().enumerate().find_map(|(at, line)| held(line).filter(|held| held.key == bare).map(|held| (at + 1, held.guest))) {
          None => new.push(format!("restrict,command=\"{opens}\" {key} {MARK}{name}")),
          Some((_, Some(guest))) if guest == name => {}
          Some((_, Some(guest))) => return Err(format!("this key is that of {guest} already, and a key names one person")),
          Some((line, None)) => return Err(format!("this key opens your whole account already, at {}:{line}, so who holds it comes in as you. Take that line out first, or take another key of {name}", self.file.display())),
        }
      }
      if keys.is_empty() && !old.lines().any(|line| held(line).is_some_and(|held| held.guest == Some(name))) {
        return Err(format!("give his public key as well: /invite {name} github:<his name there>, or /invite {name} ssh-ed25519 AAAA..."));
      }
      let end = if old.is_empty() || old.ends_with('\n') { "" } else { "\n" };
      Ok(((!new.is_empty()).then(|| format!("{old}{end}{}\n", new.join("\n"))), ()))
    })?;
    Ok(self.way(name))
  }

  #[expect(clippy::disallowed_methods, reason = "this thread may block, and hostname ends at once")]
  fn way(&self, name: &str) -> String {
    let host = Command::new("hostname").output().map_or_default(|done| String::from_utf8_lossy(&done.stdout).trim().to_owned());
    let open = TcpStream::connect_timeout(&SocketAddr::from((Ipv4Addr::LOCALHOST, 22)), Duration::from_secs(1)).is_ok();
    let shut = if open { "" } else { "\nThis machine takes no ssh yet. On a Mac: System Settings, General, Sharing, Remote Login. On Linux: sudo systemctl enable --now ssh" };
    format!("{name} comes in with:\n    furb {}@{host}:{}\n{host} is what this machine calls itself: any name or address by which his machine reaches it works too. He reads all that was said here{shut}", self.owner, self.folder)
  }

  /// Take away each key of a guest whom no session invites any more. A session that cannot be read keeps its guests.
  pub(crate) fn sweep(&self) -> Answer<()> {
    self.change(|old| {
      let guests: BTreeSet<&str> = old.lines().filter_map(|line| held(line)?.guest).collect();
      let logs: Vec<PathBuf> = fs::read_dir(self.home.join("sessions")).into_iter().flatten().flatten().map(|one| one.path().join("log")).filter(|path| path.exists()).collect();
      let gone: Vec<&str> = guests.into_iter().filter(|guest| logs.iter().all(|log| matches!(Log::right(log, &format!("@{guest}")), Ok(None)))).collect();
      let stays = |line: &&str| held(line).and_then(|held| held.guest).is_none_or(|guest| !gone.contains(&guest));
      Ok(((!gone.is_empty()).then(|| old.lines().filter(stays).flat_map(|line| [line, "\n"]).collect()), ()))
    })
  }
}

#[cfg(test)]
mod tests {
  use super::*;

  const KEY: &str = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJ5vJ0x9yYxW8k3o2l1m4n7p6q5r8s9t0u1v2w3x4y5z";

  #[test]
  fn a_key_that_opens_the_account_or_that_names_another_is_refused() {
    let home = env::temp_dir().join(format!("furb-keys-{}", id()));
    fs::create_dir_all(&home).unwrap();
    let keys = Keys { file: home.join("ssh/authorized_keys"), home: home.clone(), owner: "ada".to_owned(), folder: "~/x".to_owned() };
    assert!(keys.admit("bob", "").unwrap_err().contains("give his public key"));
    assert!(keys.admit("bob", "no key").unwrap_err().contains("no public key"));
    assert!(keys.admit("bob", &format!("{KEY} bob@home")).unwrap().contains("furb ada@"));
    let text = fs::read_to_string(&keys.file).unwrap();
    assert!(text.starts_with("restrict,command=\"") && text.ends_with(&format!(" door bob\" {KEY} furb:bob\n")), "{text}");
    assert!(keys.admit("bob", "").is_ok() && keys.admit("bob", KEY).is_ok());
    assert_eq!(fs::read_to_string(&keys.file).unwrap(), text);
    assert!(keys.admit("eve", KEY).unwrap_err().contains("that of bob"));
    files::replace(&keys.file, format!("# mine\n{KEY} laptop").as_bytes()).unwrap();
    assert!(keys.admit("bob", KEY).unwrap_err().contains("whole account"));
    keys.sweep().unwrap();
    assert_eq!(fs::read_to_string(&keys.file).unwrap(), format!("# mine\n{KEY} laptop"));
    fs::remove_dir_all(home).unwrap();
  }
}
