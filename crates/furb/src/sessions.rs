//! sessions: which sessions stand on this machine, and which of them a person means. Each folder has one of its own, and `furb run`
//! and `furb sessions new` make one more, so a word that names none goes to the one of the folder, and never in silence past those that run beside it.
use crate::{Here, talk::note};
use furb_log::Log;
use furb_machine::{Fault, Result, files::{self, Places}, now};
use furb_protocol::{MAIN, Site, key, talk};
use std::{cmp::Reverse, env, ffi::OsString, fmt::Write as _, fs, io::ErrorKind, os::unix::{ffi::OsStringExt as _, fs::MetadataExt as _, net::UnixStream}, path::{Path, PathBuf}, time::UNIX_EPOCH};

/// The file of a session that names its folder.
const FOLDER: &str = "folder";
/// The file of a session that says which folder that is, whatever its name.
const MARK: &str = "mark";
/// The file of a session that stands beside the first one of its folder and stays. Without it that one is of a run, and ends with it.
const STAYS: &str = "stays";

struct One {
  name: String,
  folder: Option<PathBuf>,
  runs: bool,
  at: f64,
  /// What a person said there first.
  first: String,
}

fn ago(at: f64) -> String {
  let gone = now() - at;
  let (of, unit) = [(172_800.0, 86400.0, "days"), (3600.0, 3600.0, "h"), (60.0, 60.0, "min")].iter().find(|(from, ..)| gone >= *from).map_or((1.0, "s"), |(_, of, unit)| (*of, unit));
  format!("{:.0} {unit}", gone / of)
}

/// Keep for which folder a session stands, since its name does not say it.
pub(crate) fn keep(here: &Here) -> Result<()> {
  put(&here.site.session, &here.site.folder)
}

fn put(session: &Path, folder: &Path) -> Result<()> {
  // The path comes last: until it stands, the next start finds that this folder moved and does all of it again.
  for (file, bytes) in [(MARK, mark(folder).unwrap_or_default().as_bytes()), (FOLDER, folder.as_os_str().as_encoded_bytes())] {
    let path = session.join(file);
    files::replace(&path, bytes).map_err(Fault::at(&path))?;
  }
  Ok(())
}

/// What a folder keeps when it gets another name or place on its disk, and no copy of it has. A system that tells no birth gives none, since
/// the number of a folder alone goes to another one once it is gone.
fn mark(folder: &Path) -> Option<String> {
  let about = fs::metadata(folder).ok()?;
  let born = about.created().ok()?.duration_since(UNIX_EPOCH).ok()?;
  Some(format!("{} {}", about.ino(), born.as_nanos()))
}

/// The path of the folder of a session, as it was when a daemon last began there.
fn place(session: &Path) -> Option<PathBuf> {
  fs::read(session.join(FOLDER)).ok().map(|path| OsString::from_vec(path).into())
}

/// Whether the folder that a session had at this path stands at another one now, so its project comes back for its talk. macOS alone finds a
/// folder by its number. Elsewhere, and for one in the trash, the new folder takes the session: most often it is the same project cloned anew.
fn elsewhere(session: &Path, folder: &Path) -> bool {
  let (Ok(was), Ok(about)) = (fs::read_to_string(session.join(MARK)), fs::metadata(folder)) else { return false };
  let at = PathBuf::from(format!("/.vol/{}/{}", about.dev(), was.split(' ').next().unwrap_or_default()));
  let trash = env::home_dir().and_then(|home| mark(&home.join(".Trash")));
  mark(&at) == Some(was) && (trash.is_none() || mark(&at.join("..")) != trash)
}

/// The name of the session of a folder. It is `name`, which its path gives, unless the folder had another path when its session began.
pub(crate) fn of(all: &Path, folder: &Path, name: String) -> String {
  let (own, mark) = (all.join(&name), mark(folder));
  let marked = |one: &Path| mark.is_some() && fs::read_to_string(one.join(MARK)).ok() == mark;
  if marked(&own) {
    return name;
  }
  let main: Vec<PathBuf> = fs::read_dir(all).into_iter().flatten().flatten().filter(|one| !one.file_name().as_encoded_bytes().contains(&b'-')).map(|one| one.path()).collect();
  let stands = |one: &Path| place(one).is_some_and(|path| path == folder) && !elsewhere(one, folder);
  match main.iter().find(|one| marked(one)).or_else(|| main.iter().find(|one| stands(one))) {
    Some(one) => one.file_name().unwrap_or_default().to_string_lossy().into_owned(),
    // The folder that had this path took its session along, so this one gets a name of its own.
    None if place(&own).is_some() => crate::named(format!("{} {}", folder.display(), mark.unwrap_or_default()).as_bytes()),
    None => name,
  }
}

/// Let a session go on in the folder of `here` when it began in another path. Its daemon still works at that one, so it ends. What
/// `furb run` left of that folder goes along.
pub(crate) fn follow(here: &Here) -> Result<()> {
  let own = &here.site.session;
  let Some(old) = place(own).filter(|old| *old != here.site.folder) else { return Ok(()) };
  let mark = fs::read_to_string(own.join(MARK)).ok();
  for one in fs::read_dir(own.parent().unwrap_or(own)).map_err(Fault::at(own))?.flatten().map(|one| one.path()) {
    if one != *own && place(&one).as_ref() == Some(&old) && fs::read_to_string(one.join(MARK)).ok() == mark {
      if one.join(STAYS).exists() {
        Site { session: one.clone(), folder: old.clone(), beside: None, stays: true }.end()?;
      }
      put(&one, &here.site.folder)?;
    }
  }
  here.site.end()?;
  keep(here)
}

/// Whether the daemon of a session goes on when the process that started it is gone.
pub(crate) fn stays(session: &Path, beside: Option<&str>) -> bool {
  beside.is_none() || session.join(STAYS).exists()
}

/// Begin one more session in a folder, or with none in `files` of its own, and give its name once it stands.
pub(crate) fn begin(folder: Option<&Path>) -> Result<String> {
  let (key, first) = (key(), Here::find(folder.unwrap_or(Path::new("/")), None)?.site.session);
  let all = first.parent().unwrap_or(&first);
  fs::create_dir_all(all).map_err(Fault::at(all))?;
  let here = match folder {
    // Of two that begin at once in a new folder, one alone makes the first session.
    Some(folder) => match fs::create_dir(&first) {
      Ok(()) => Here::new(folder, None)?,
      Err(why) if why.kind() == ErrorKind::AlreadyExists => {
        let id = key.get(..8).unwrap_or(&key);
        let session = Here::find(folder, Some(id))?.site.session;
        crate::private(&session)?;
        let stays = session.join(STAYS);
        files::replace(&stays, b"").map_err(Fault::at(&stays))?;
        Here::new(folder, Some(id))?
      }
      Err(why) => return Err(Fault::at(&first)(why)),
    },
    None => {
      let session = all.join(crate::named(key.as_bytes()));
      let own = session.join("files");
      crate::private(&session)?;
      let own = fs::create_dir(&own).and_then(|()| fs::canonicalize(&own)).map_err(Fault::at(&own))?;
      put(&session, &own)?;
      Here::new(&own, None)?
    }
  };
  // A name leads to a session that has a log, so its first row comes before the name is told.
  talk(&here.site, &mut here.daemon(), None, |line| Ok(line.get("entry").is_some()))?;
  Ok(here.site.session.file_name().unwrap_or_default().display().to_string())
}

/// Go on in this folder with a session whose own one is gone, as after a move to another disk.
pub(crate) fn take(word: &str) -> Result<String> {
  let mut here = Here::find(Path::new("."), None)?;
  let all = all(&here.shipped.home);
  let one = one(word, &all, &here.places())?;
  let places = here.places();
  if let Some(old) = one.folder.as_ref().filter(|old| old.exists()) {
    return Err(Fault(format!("the folder of {} still stands: {}", one.name, places.short(old))));
  }
  if here.site.session.join(MAIN).exists() {
    // The session of a folder that moved takes along those beside it.
    here = here.made()?;
    if place(&here.site.session.with_file_name(&one.name)).as_ref() == Some(&here.site.folder) {
      return Ok(format!("{} goes on in {}", one.name, places.short(&here.site.folder)));
    }
    return Err(Fault(format!("{} has a session of its own already, {}", places.short(&here.site.folder), here.site.session.file_name().unwrap_or_default().display())));
  }
  here.site.session.set_file_name(&one.name);
  follow(&here)?;
  Ok(format!("{} goes on in {}", one.name, places.short(&here.site.folder)))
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

fn told(all: &[&One], places: &Places) -> String {
  let mut told = String::new();
  let wide = all.iter().map(|one| one.name.len()).max().unwrap_or(0);
  for one in all {
    let folder = one.folder.as_ref().map_or_else(|| "a folder that it does not name".to_owned(), |folder| places.short(folder));
    let first: String = one.first.split_whitespace().collect::<Vec<_>>().join(" ").chars().take(80).collect();
    let _written = writeln!(told, "{:wide$}  {}  {:>7} ago  {folder}  {first}", one.name, if one.runs { "runs" } else { "ends" }, ago(one.at));
  }
  told.trim_end().to_owned()
}

/// Each session of this machine as a text.
pub(crate) fn list() -> Result<String> {
  let here = Here::find(Path::new("/"), None)?;
  let all = all(&here.shipped.home);
  Ok(if all.is_empty() { "no session stands here yet: furb begins one in the folder where it runs".to_owned() } else { told(&all.iter().collect::<Vec<_>>(), &here.places()) })
}

fn one<'a>(word: &str, all: &'a [One], places: &Places) -> Result<&'a One> {
  let begins = |one: &&One| one.name.starts_with(word) || one.name.split_once('-').is_some_and(|(_, once)| once.starts_with(word));
  let mut fits: Vec<&One> = all.iter().filter(|one| !word.is_empty() && begins(one)).collect();
  if let Some(whole) = fits.iter().find(|one| one.name == word) {
    fits = vec![whole];
  }
  match fits.as_slice() {
    [one] => Ok(one),
    [] => Err(Fault(format!("no session has the name {word}. These stand here:\n{}", list()?))),
    _ => Err(Fault(format!("{word} means more than one session:\n{}", told(&fits, places)))),
  }
}

/// The session that a name means, from any folder: its whole name, how it begins, or the id that `furb run` gave it.
pub(crate) fn named(word: &str) -> Result<Here> {
  let here = Here::find(Path::new("/"), None)?;
  let all = all(&here.shipped.home);
  let One { name, folder, .. } = one(word, &all, &here.places())?;
  match folder {
    Some(folder) if folder.exists() => Here::new(folder, name.split_once('-').map(|(_, once)| once)),
    Some(folder) => Err(Fault(format!("the folder of {name} is gone: {}. When it stands elsewhere, `furb move {name}` there goes on with it", here.places().short(folder)))),
    None => Err(Fault(format!("{name} does not say for which folder it stands, so an older furb made it"))),
  }
}

/// The session of the folder where a person stands. When others run in this folder he hears of them, and none begins beside them unasked.
pub(crate) fn meant() -> Result<Here> {
  let here = Here::find(Path::new("."), None)?;
  let (ours, all) = (here.site.session.file_name().unwrap_or_default().to_string_lossy(), all(&here.shipped.home));
  let beside: Vec<&One> = all.iter().filter(|one| one.runs && one.name != ours && one.name.starts_with(&*ours)).collect();
  let (begun, place, list) = (here.site.session.join(MAIN).exists(), here.site.folder.display(), told(&beside, &here.places()));
  match (begun, beside.as_slice()) {
    (true, []) => {}
    (true, _) => note(&format!("this goes to {ours}, the session of {place}. Others run there too, and furb --in <name> reaches one:\n{list}"))?,
    (false, []) => {
      let lost: Vec<&One> = all.iter().filter(|one| one.folder.as_ref().is_some_and(|old| old.file_name() == here.site.folder.file_name() && !old.exists())).collect();
      note(&format!("{place} had no session, so {ours} begins"))?;
      if !lost.is_empty() {
        note(&format!("a session of a folder with the same name lost its place. `furb move <session>` in the folder where it stands now goes on with it:\n{}", told(&lost, &here.places())))?;
      }
    }
    (false, [one, ..]) => return Err(Fault(format!("{place} has no session of its own, and these run there:\n{list}\nReach one with furb --in {} say <text>, or begin one of the folder with furb", one.name))),
  }
  Here::new(Path::new("."), None)
}
