//! far: the other end of a window on another machine. ssh starts `furb socket` there, which joins the login to the socket of a session.
use crate::{Here, fault::{Fault, Result}};
use furb_log::Log;
use furb_protocol::{Daemon, person};
use serde_json::{Value, json};
use std::{env, fs, io::{self, BufRead as _, BufReader, Write as _}, net::Shutdown, os::unix::{fs::symlink, net::UnixStream}, path::{Path, PathBuf}, process::id, thread};

/// Join a login to the socket of a session: `furb socket`, or `furb socket <name>` for the key of an interpreter. The first line names the folder, and
/// what follows goes through as it stands. The session hears the name of an interpreter from here before it hears a byte of him.
pub(crate) fn socket(interpreter: Option<&str>) -> Result<()> {
  let mut from = BufReader::new(io::stdin());
  let got = open(interpreter, &mut from);
  let told = match &got {
    Ok((_, folder)) => json!({"opened": folder}),
    Err(why) => json!({"refused": "", "why": why.to_string()}),
  };
  writeln!(io::stdout(), "{told}").and_then(|()| io::stdout().flush()).map_err(|why| Fault::File("the link".to_owned(), why))?;
  let (stream, _) = got?;
  pump(from, stream).map_err(|why| Fault::File("the link".to_owned(), why))
}

fn open(interpreter: Option<&str>, from: &mut impl io::BufRead) -> Result<(BufReader<UnixStream>, String)> {
  let mut first = String::new();
  from.read_line(&mut first).map_err(|why| Fault::File("the link".to_owned(), why))?;
  let asked: Value = serde_json::from_str(&first)?;
  let folder = asked.get("open").and_then(Value::as_str).unwrap_or("~").to_owned();
  let home = env::var_os("HOME").map_or_default(PathBuf::from);
  let path = if folder == "~" { home } else { folder.strip_prefix("~/").map_or_else(|| home.join(&folder), |rest| home.join(rest)) };
  let shut = |name: &str| Fault::Refused(format!("nobody invited {name} to {folder}"));
  if let Some(name) = interpreter {
    // An interpreter learns nothing of a folder that he was not invited to, not even whether it is there, and no daemon starts for him.
    let Ok(here) = Here::find(&path, None, None) else { return Err(shut(name)) };
    if !matches!(Log::right(&here.site.session.join("log"), &person(name).map_err(Fault::Refused)?), Ok(Some(_))) {
      return Err(shut(name));
    }
  }
  let here = Here::new(&path, None, None)?;
  let mut stream = here.site.join(&mut Daemon::default())?;
  let fault = |why| Fault::File("the session".to_owned(), why);
  let mut lines = BufReader::new(stream.try_clone().map_err(fault)?);
  if let Some(name) = interpreter {
    writeln!(stream, "{}", json!({"login": name})).map_err(fault)?;
    let mut line = String::new();
    lines.read_line(&mut line).map_err(fault)?;
    let said: Value = serde_json::from_str(&line).unwrap_or(Value::Null);
    // A daemon that does not know the word would take the interpreter for the owner.
    if said.get("you").and_then(Value::as_str).map(|you| you.trim_start_matches('@')) != Some(name) {
      return Err(Fault::Refused(said.get("why").and_then(Value::as_str).map_or_else(|| "the session runs on an older furb, which takes no interpreter".to_owned(), str::to_owned)));
    }
  }
  Ok((lines, folder))
}

/// Carry each side to the other until the session ends. It ends when the login does, and when a window says nothing for long.
#[expect(clippy::disallowed_methods, reason = "one thread for each way, and this process ends with the session")]
fn pump(mut from: BufReader<io::Stdin>, mut session: BufReader<UnixStream>) -> io::Result<()> {
  let mut to = session.get_ref().try_clone()?;
  thread::spawn(move || io::copy(&mut from, &mut to).and_then(|_| to.shutdown(Shutdown::Write)));
  io::copy(&mut session, &mut io::stdout()).map(|_| ())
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
