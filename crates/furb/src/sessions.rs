//! sessions: which sessions stand on this machine, and which of them a person means. Each folder has one of its own, and each `furb run`
//! makes one more, so a word that names none goes to the one of the folder, and never in silence past those that run beside it.
use crate::{Here, fault::{Fault, Result}, talk::note};
use furb_log::Log;
use furb_machine::files;
use furb_protocol::MAIN;
use std::{cmp::Reverse, fmt::Write as _, fs, os::unix::net::UnixStream, path::{Path, PathBuf}, time::{SystemTime, UNIX_EPOCH}};

/// The file of a session that names its folder.
const FOLDER: &str = "folder";

struct One {
  name: String,
  folder: Option<PathBuf>,
  runs: bool,
  at: f64,
  /// What a person said there first.
  first: String,
}

#[expect(clippy::disallowed_methods, reason = "the one place where the list of the sessions reads the clock")]
fn ago(at: f64) -> String {
  let gone = SystemTime::now().duration_since(UNIX_EPOCH).map_or(0.0, |since| since.as_secs_f64()) - at;
  let (of, unit) = [(172_800.0, 86400.0, "days"), (3600.0, 3600.0, "h"), (60.0, 60.0, "min")].iter().find(|(from, ..)| gone >= *from).map_or((1.0, "s"), |(_, of, unit)| (*of, unit));
  format!("{:.0} {unit}", gone / of)
}

/// Keep for which folder a session stands, since its name does not say it.
pub(crate) fn keep(here: &Here) -> Result<()> {
  let path = here.site.session.join(FOLDER);
  files::replace(&path, here.site.folder.as_os_str().as_encoded_bytes()).map_err(Fault::at(&path))
}

/// Every session that has a log, those that run first and then the latest.
fn all(home: &Path) -> Vec<One> {
  let mut all: Vec<One> = fs::read_dir(home.join("sessions")).into_iter().flatten().flatten().filter_map(|one| {
    let (at, first) = Log::glance(&one.path().join(MAIN).join("log")).ok()?;
    let folder = fs::read_to_string(one.path().join(FOLDER)).ok().map(PathBuf::from);
    Some(One { name: one.file_name().to_string_lossy().into_owned(), folder, runs: UnixStream::connect(one.path().join("socket")).is_ok(), at, first })
  }).collect();
  all.sort_by_key(|one| (!one.runs, Reverse(one.at.to_bits())));
  all
}

fn told(all: &[&One], home: &Path) -> String {
  let mut told = String::new();
  let wide = all.iter().map(|one| one.name.len()).max().unwrap_or(0);
  for one in all {
    let folder = one.folder.as_ref().map_or_else(|| "a folder that it does not name".to_owned(), |folder| folder.strip_prefix(home).map_or_else(|_| folder.display().to_string(), |rest| format!("~/{}", rest.display())));
    let first: String = one.first.split_whitespace().collect::<Vec<_>>().join(" ").chars().take(80).collect();
    let _written = writeln!(told, "{:wide$}  {}  {:>7} ago  {folder}  {first}", one.name, if one.runs { "runs" } else { "ends" }, ago(one.at));
  }
  told.trim_end().to_owned()
}

/// Each session of this machine as a text.
pub(crate) fn list() -> Result<String> {
  let here = Here::find(Path::new("/"), None)?;
  let all = all(&here.shipped.home);
  Ok(if all.is_empty() { "no session stands here yet: furb begins one in the folder where it runs".to_owned() } else { told(&all.iter().collect::<Vec<_>>(), &here.home) })
}

/// The session that a name means, from any folder: its whole name, how it begins, or the id that `furb run` gave it.
pub(crate) fn named(word: &str) -> Result<Here> {
  let here = Here::find(Path::new("/"), None)?;
  let all = all(&here.shipped.home);
  let begins = |one: &&One| one.name.starts_with(word) || one.name.split_once('-').is_some_and(|(_, once)| once.starts_with(word));
  let mut fits: Vec<&One> = all.iter().filter(|one| !word.is_empty() && begins(one)).collect();
  if let Some(whole) = fits.iter().find(|one| one.name == word) {
    fits = vec![whole];
  }
  match fits.as_slice() {
    [One { name, folder: Some(folder), .. }] => Here::new(folder, name.split_once('-').map(|(_, once)| once)),
    [one] => Err(Fault::Refused(format!("{} does not say for which folder it stands, so an older furb made it", one.name))),
    [] => Err(Fault::Refused(format!("no session has the name {word}. These stand here:\n{}", list()?))),
    _ => Err(Fault::Refused(format!("{word} means more than one session:\n{}", told(&fits, &here.home)))),
  }
}

/// The session of the folder where a person stands. When others run in this folder he hears of them, and none begins beside them unasked.
pub(crate) fn meant() -> Result<Here> {
  let here = Here::find(Path::new("."), None)?;
  let (ours, all) = (here.site.session.file_name().unwrap_or_default().to_string_lossy(), all(&here.shipped.home));
  let beside: Vec<&One> = all.iter().filter(|one| one.runs && one.name != ours && one.name.starts_with(&*ours)).collect();
  let (begun, place, list) = (here.site.session.join(MAIN).exists(), here.site.folder.display(), told(&beside, &here.home));
  match (begun, beside.as_slice()) {
    (true, []) => {}
    (true, _) => note(&format!("this goes to {ours}, the session of {place}. Others run there too, and furb --in <name> reaches one:\n{list}"))?,
    (false, []) => note(&format!("{place} had no session, so {ours} begins"))?,
    (false, [one, ..]) => return Err(Fault::Refused(format!("{place} has no session of its own, and these run there:\n{list}\nReach one with furb --in {} say <text>, or begin one of the folder with furb", one.name))),
  }
  Here::new(Path::new("."), None)
}
