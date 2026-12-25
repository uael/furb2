//! sessions: which sessions stand on this machine, and which of them a person means. Each folder has one of its own, and `furb run`
//! and `furb sessions new` make one more, so a word that names none goes to the one of the folder, and never in silence past those that run beside it.
//!
//! `furb sessions --json` prints `{"sessions": [row, ..], "wrong": [[id, why], ..]}`, and a row holds:
//! - `id`, the name of its folder, which never changes, `name`, and in `named` who gave that one: `person`, `model`, or `folder` for that of its folder, which stands until somebody gave one. It is empty while nobody said a word there
//! - `first`, how the first words of a person there begin
//! - `folder`, where it works, and `gone`, whether that is there no more, as after a worktree was removed
//! - `at`, when one of its agents last heard something, in seconds of the epoch
//! - `said`, when one of its agents last said something to a person or answered him, else null, so a client knows whether he read it
//! - `state`, the first of these that is true: `ended`, no daemon holds it, nothing that it began runs on, and nothing of it is lost. `silent`, its daemon
//!   gives no answer in 2 s, or becomes a newer build.
//!   `halted`, an agent cannot go on. `asks`, a question waits for a person. `works`. `paused`. `rests`
//! - `why`, a sentence for `silent`, `halted` and `paused`, else null
//! - `by`, who said the words of `first`: a person as `@ada`, or the agent of another session as `main@7f49a9f82298`
//! - `does`, what the first of its agents at work does: `[agent, kind, line]`, such as `["main", "bash", "cargo test"]`. Null unless it `works`
//! - `size`, the bytes of the logs of all its agents
//! - `texts`, the folder whose texts and kits it runs, when `FURB_ROOT` named another one than that of its program as it began, else null
//! - `asks`, each question that waits for a person, also of one that ended: `[agent, call, first line]`
//! - `talks`, each agent that lives and with which a person speaks, the first one before all others, so two talks in one folder are two: `name`, `born`, its
//!   name that never changes, and `first`, `at`, `said`, `state`, `why` and `does` as above, for that agent alone. There `does` is `[kind, line]`, and `ended` says that the
//!   whole session has: an agent that was put away stands here no more
//! - `project`, the one folder of all worktrees of its repository, and outside of git its own folder
//! - `branch`, the branch of git on which its folder stands, else null
//! - `archived`, when a person put it away, else null. It goes on with its work. His next word there or a first opening of its window brings it back
//!
//! `furb sessions --json --watch` prints that object at once and again after each change but one of `at` or `size`, until its stdin ends. A question that opens
//! and work that ends are told within some two seconds, and that a daemon says nothing any more within a minute.
//!
//! All that a daemon knows of its session it keeps in the file [`Stands`], so the list opens no log, and asks a daemon only whether it still answers.
use crate::{Here, talk::{note, stop_jobs}};
use furb_machine::{Fault, Result, files::{self, Places}, job, now, signer_lives};
use furb_protocol::{ARCHIVED, MAIN, Site, Stands, State, Talk, key, talk};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{cmp::Reverse, collections::{BTreeMap, HashSet}, env, ffi::OsString, fmt::Write as _, fs, io::{self, ErrorKind, Read as _, Write as _}, os::unix::{ffi::OsStringExt as _, fs::MetadataExt as _, net::UnixStream}, panic::resume_unwind, path::{Path, PathBuf}, slice, sync::mpsc::{self, RecvTimeoutError}, thread, time::{Duration, UNIX_EPOCH}};
#[cfg(target_os = "macos")]
use trash::macos::{DeleteMethod, TrashContextExtMacos as _};

/// The file of a session that names its folder.
const FOLDER: &str = "folder";
/// The file of a session that says which folder that is, whatever its name.
const MARK: &str = "mark";
/// The file of a session that stands beside the first one of its folder and stays. Without it that one is of a run, and ends with it, until a person names it again.
pub(crate) const STAYS: &str = "stays";
/// A daemon that says nothing for so long is silent.
const SILENT: Duration = Duration::from_secs(2);
/// Who watches looks this often. After so many looks he asks again each daemon that was silent, and once a minute each one.
const TICK: Duration = Duration::from_secs(1);
const AGAIN: u32 = 5;
const MINUTE: u32 = 60;

/// Who gave a session its name.
#[derive(Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub(crate) enum By {
  Person,
  Model,
}

impl By {
  /// The file of a session with each name that he gave it, one to a line, that of now last.
  fn file(self) -> &'static str { if self == Self::Person { "named.person" } else { "named.model" } }
}

struct One {
  /// The name of its folder below `sessions`, which never changes.
  id: String,
  /// Each name that it had, that of now last, and who gave that one.
  names: Vec<String>,
  by: Option<By>,
  folder: PathBuf,
  /// Whether its daemon lives.
  runs: bool,
  stands: Stands,
}

impl One {
  /// The name that somebody gave it, or else that of its folder. None while nobody said a word there.
  fn name(&self) -> String {
    if let Some(name) = self.names.last() {
      return name.clone();
    }
    if self.stands.first.is_empty() {
      return String::new();
    }
    // One that began with no folder works in its own, whose name is a number.
    let folder = self.folder.file_name().filter(|name| name.to_str() != Some(self.id.as_str()));
    folder.map_or_else(|| "no project".to_owned(), |name| name.to_string_lossy().into_owned())
  }

  /// The `state` of these of its agents by the words that the head of this file explains, with `why` when somebody has to know, and who works.
  fn state<'a>(&self, silent: bool, agents: &'a [Talk]) -> (Value, Option<&'a Talk>) {
    // A command whose daemon was killed goes on, and the next daemon takes it over.
    let lives = |agent: &&Talk| self.runs || agent.works.iter().any(|call| job::runs(call));
    match agents.iter().filter(lives).min_by(|one, other| one.state.cmp(&other.state)) {
      None if !self.runs => (json!({"state": "ended"}), None),
      _ if silent => (json!({"state": "silent", "why": format!("its daemon says nothing for {} s", SILENT.as_secs())}), None),
      first => (json!(first.map_or(&State::Rests, |agent| &agent.state)), first.filter(|agent| agent.state == State::Works)),
    }
  }
}

/// The sessions of this machine, those that run first and then the latest.
struct All {
  rows: Vec<One>,
  /// Each session of which something cannot be read, by its id, and why.
  wrong: Vec<(String, String)>,
}

fn ago(at: f64) -> String {
  let gone = now() - at;
  let (of, unit) = [(172_800.0, 86400.0, "days"), (3600.0, 3600.0, "h"), (60.0, 60.0, "min")].iter().find(|(from, ..)| gone >= *from).map_or((1.0, "s"), |(_, of, unit)| (*of, unit));
  format!("{:.0} {unit}", gone / of)
}

/// Keep for which folder a session stands, since its name does not say it.
pub(crate) fn put(session: &Path, folder: &Path) -> Result<()> {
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
  // One beside the first session bears the name of that one in its own, also once that one was removed.
  let every: Vec<PathBuf> = fs::read_dir(all).into_iter().flatten().flatten().map(|one| one.path()).collect();
  let stands = |one: &Path| place(one).is_some_and(|path| path == folder) && !elsewhere(one, folder);
  match every.iter().find(|one| marked(one)).or_else(|| every.iter().find(|one| stands(one))) {
    Some(one) => one.file_name().unwrap_or_default().to_string_lossy().split('-').next().unwrap_or_default().to_owned(),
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
  put(own, &here.site.folder)
}

/// Lets a session go on once the process that started it is gone.
fn stay(session: &Path) -> Result<()> {
  let stays = session.join(STAYS);
  files::replace(&stays, b"").map_err(Fault::at(&stays))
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
        stay(&session)?;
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
  talk(&mut here.daemon(), None, None, |line| Ok(line.get("entry").is_some()))?;
  Ok(here.site.session.file_name().unwrap_or_default().display().to_string())
}

/// Go on in this folder with a session whose own one is gone, as after a move to another disk.
pub(crate) fn take(word: &str) -> Result<String> {
  let mut here = Here::find(Path::new("."), None)?;
  let all = all(&here.shipped.home);
  let one = one(word, &all, &here.places())?;
  let places = here.places();
  if one.folder.exists() {
    return Err(Fault(format!("the folder of {} still stands: {}", one.id, places.short(&one.folder))));
  }
  if here.site.session.join(MAIN).exists() {
    // The session of a folder that moved takes along those beside it.
    here = here.made()?;
    if place(&here.site.session.with_file_name(&one.id)).as_ref() != Some(&here.site.folder) {
      return Err(Fault(format!("{} has a session of its own already, {}", places.short(&here.site.folder), here.site.session.file_name().unwrap_or_default().display())));
    }
  } else {
    here.site.session.set_file_name(&one.id);
    follow(&here)?;
  }
  Ok(format!("{} goes on in {}", one.id, places.short(&here.site.folder)))
}

/// Each name that somebody gave a session, that of now last, and who gave that one. A name of a person goes before each one of a model.
fn names(session: &Path) -> Result<(Vec<String>, Option<By>)> {
  let (mut names, mut last) = (Vec::new(), None);
  for by in [By::Model, By::Person] {
    let path = session.join(by.file());
    let text = files::there(fs::read_to_string(&path)).map_err(Fault::at(&path))?.unwrap_or_default();
    names.extend(text.lines().map(str::to_owned));
    last = text.lines().next().map(|_| by).or(last);
  }
  Ok((names, last))
}

/// Give a session another name. One line behind the others leaves room for each of several that come at once.
pub(crate) fn rename(session: &Path, name: &str, by: By) -> Result<()> {
  let name = name.trim();
  if name.is_empty() || name.chars().count() > Stands::LONGEST || name.chars().any(char::is_control) {
    return Err(Fault(format!("a name is one line of 1 to {} signs, and not {name:?}", Stands::LONGEST)));
  }
  let (names, last) = names(session)?;
  if last == Some(By::Person) && by == By::Model {
    return Err(Fault(format!("a person named it {}", names.last().map_or("", String::as_str))));
  }
  let path = session.join(by.file());
  let open = fs::OpenOptions::new().append(true).create(true).open(&path);
  open.and_then(|mut file| file.write_all(format!("{name}\n").as_bytes())).map_err(Fault::at(&path))
}

fn all(home: &Path) -> All {
  let (mut rows, mut wrong) = (Vec::new(), Vec::new());
  for at in fs::read_dir(home.join("sessions")).into_iter().flatten().flatten().map(|one| one.path()) {
    let (id, main) = (at.file_name().unwrap_or_default().to_string_lossy().into_owned(), at.join(MAIN));
    if !main.join("log").exists() && !main.is_file() {
      continue; // It is only being made. One whose `main` was deleted has a file there.
    }
    let (names, by) = names(&at).unwrap_or_else(|why| {
      wrong.push((id.clone(), why.0));
      (Vec::new(), None)
    });
    let file = at.join(Stands::FILE);
    // One that began at this moment has said nothing yet.
    let said = files::there(fs::read(&file)).map_err(Fault::at(&file)).and_then(|said| Ok(said.map_or_else(|| Ok(Stands::default()), |said| serde_json::from_slice(&said))?));
    match place(&at).ok_or_else(|| Fault("it names no folder".to_owned())).and_then(|folder| Ok((folder, said?))) {
      Ok((folder, stands)) => rows.push(One { id, names, by, folder, runs: signer_lives(&at.join("lock")), stands }),
      Err(why) => wrong.push((id, why.0)),
    }
  }
  rows.sort_by_key(|one| (!one.runs, Reverse(one.stands.at.to_bits())));
  All { rows, wrong }
}

/// When a person put a session away.
fn archived(session: &Path) -> Option<f64> {
  fs::read_to_string(session.join(ARCHIVED)).ok()?.parse().ok()
}

/// Put a session away, or bring it back. One that stands so already is done.
pub(crate) fn archive(session: &Path, off: bool) -> Result<()> {
  let path = session.join(ARCHIVED);
  let did = if off { files::there(fs::remove_file(&path)).map(drop) } else { files::replace(&path, now().to_string().as_bytes()) };
  did.map_err(Fault::at(&path))
}

/// Put a session into the trash of this system, once all that it began has ended. Its lock is held meanwhile, so no window that is open there starts it again.
pub(crate) fn remove(session: &Path) -> Result<()> {
  let site = Site { session: session.to_owned(), folder: PathBuf::new(), beside: None, stays: true };
  let mut lock = None;
  while lock.is_none() {
    site.end()?;
    lock = site.lock()?;
  }
  stop_jobs(session).map_err(Fault::at(session))?;
  #[cfg_attr(not(target_os = "macos"), expect(unused_mut, reason = "only macOS has more than one way"))]
  let mut bin = trash::TrashContext::new();
  #[cfg(target_os = "macos")] // the Finder, its first way, asks the person for a right
  bin.set_delete_method(DeleteMethod::NsFileManager);
  bin.delete(session).map_err(|why| Fault(format!("{} stays, since the trash does not take it: {why}", session.display())))
}

/// Do `act` with each session that a word means, and tell that it is `done`. One that fails holds up no other. It needs no daemon and starts none.
pub(crate) fn each(words: &[String], json: bool, done: &str, act: impl Fn(&Path) -> Result<()>) -> Result<String> {
  let here = Here::find(Path::new("/"), None)?;
  let (all, mut told, mut failed) = (all(&here.shipped.home), Vec::new(), false);
  for word in words {
    let did = one(word, &all, &here.places()).and_then(|one| act(&here.shipped.home.join("sessions").join(&one.id)).map(|()| &one.id));
    failed |= did.is_err();
    told.push(match did {
      Ok(id) if json => json!({"id": id, "did": true}).to_string(),
      Err(why) if json => json!({"id": word, "why": why.0}).to_string(),
      Ok(id) => format!("{id} {done}"),
      Err(why) => why.0,
    });
  }
  if failed && !json { Err(Fault(told.join("\n"))) } else { Ok(told.join("\n")) }
}

/// The branch of git on which a folder stands, and its project: the one folder of all worktrees of a repository, and outside of git the folder itself.
/// What stands above the home of a person or in it is no repository of his work, as when he keeps his settings in git.
fn in_git(folder: &Path) -> (Option<String>, PathBuf) {
  let home = env::home_dir().and_then(|home| fs::canonicalize(home).ok());
  let Some(root) = folder.ancestors().take_while(|at| Some(*at) != home.as_deref()).find(|at| at.join(".git").exists()) else { return (None, folder.to_owned()) };
  let git = root.join(".git");
  // In a worktree and in a module it is a file that names the place.
  let git = fs::read_to_string(&git).ok().and_then(|text| Some(root.join(text.strip_prefix("gitdir:")?.trim()))).unwrap_or(git);
  let branch = fs::read_to_string(git.join("HEAD")).ok().and_then(|head| head.trim().strip_prefix("ref: refs/heads/").map(str::to_owned));
  // Only a worktree names what it shares. All else is that itself, and it lies in no folder of work when it was put elsewhere.
  let shared = git.join(fs::read_to_string(git.join("commondir")).unwrap_or_default().trim());
  let shared = fs::canonicalize(&shared).unwrap_or(shared);
  (branch, shared.parent().filter(|_| shared.ends_with(".git")).map_or_else(|| shared.clone(), Path::to_owned))
}

fn told(all: &[&One], places: &Places) -> String {
  let mut told = String::new();
  let wide = all.iter().map(|one| one.id.len()).max().unwrap_or(0);
  for one in all {
    let _written = writeln!(told, "{:wide$}  {}  {:>7} ago  {}{}  {}", one.id, if one.runs { "runs" } else { "ends" }, ago(one.stands.at), places.short(&one.folder), one.stands.texts.as_ref().map_or_default(|texts| format!(" with the furb of {}", places.short(texts))), one.names.last().cloned().unwrap_or_else(|| one.stands.first.clone()));
    for talk in one.stands.agents.iter().skip(1).filter(|talk| !talk.first.is_empty()) {
      let _written = writeln!(told, "{:wide$}  with {}  {:>7} ago  {}", "", talk.name, ago(talk.at), talk.first);
    }
  }
  told.trim_end().to_owned()
}

/// Whether the daemon of a session says a word within [`SILENT`].
fn answers(session: &Path) -> bool {
  let ask = || {
    let mut link = UnixStream::connect(session.join("socket"))?;
    link.set_read_timeout(Some(SILENT))?;
    writeln!(link, "{}", json!({"look": "stands", "agents": true}))?;
    link.read_exact(&mut [0])
  };
  ask().is_ok()
}

/// Which of these sessions run and are silent. All are asked at the same time, so they hold up the list once.
#[expect(clippy::disallowed_methods, reason = "this process prints the list and has nothing else to do")]
#[expect(clippy::needless_collect, reason = "each thread begins before the first one is waited for")]
fn silent<'a>(home: &Path, all: impl Iterator<Item = &'a One>) -> HashSet<String> {
  thread::scope(|scope| {
    let asked: Vec<_> = all.filter(|one| one.runs).map(|one| scope.spawn(|| (!answers(&home.join("sessions").join(&one.id))).then(|| one.id.clone()))).collect();
    asked.into_iter().filter_map(|one| one.join().unwrap_or_else(|panic| resume_unwind(panic))).collect()
  })
}

/// Each session as JSON, with how it stands.
fn rows(home: &Path, All { rows, wrong }: &All, silent: &HashSet<String>) -> Value {
  let rows: Vec<Value> = rows.iter().map(|one| {
    let (quiet, agents) = (silent.contains(&one.id), &one.stands.agents);
    let (state, works) = one.state(quiet, agents);
    let does = works.and_then(|one| one.does.as_ref().map(|(kind, line)| (&one.name, kind, line)));
    let talks: Vec<_> = agents.iter().enumerate().filter(|(n, talk)| *n == 0 || !talk.first.is_empty()).map(|(_, talk)| {
      let (state, works) = one.state(quiet, slice::from_ref(talk));
      json!({"name": talk.name, "born": talk.born, "first": talk.first, "at": talk.at, "said": talk.said, "state": state.get("state"), "why": state.get("why"), "does": works.map(|one| &one.does)})
    }).collect();
    let asks: Vec<_> = agents.iter().flat_map(|one| one.asks.iter().map(move |(call, line)| (&one.name, call, line))).collect();
    let named = one.by.map_or(json!("folder"), |by| json!(by));
    let ((branch, project), archived) = (in_git(&one.folder), archived(&home.join("sessions").join(&one.id)));
    json!({"id": one.id, "name": one.name(), "named": named, "first": one.stands.first, "folder": one.folder, "gone": !Here::find(&one.folder, one.id.split_once('-').map(|(_, once)| once)).is_ok_and(|here| here.site.session.ends_with(&one.id)), "project": project, "branch": branch, "archived": archived, "at": one.stands.at, "said": agents.iter().filter_map(|one| one.said).reduce(f64::max), "state": state.get("state"), "why": state.get("why"), "by": one.stands.by, "does": does, "size": one.stands.size, "texts": one.stands.texts, "asks": asks, "talks": talks})
  }).collect();
  json!({"sessions": rows, "wrong": wrong})
}

/// Each session of this machine as a text, or as one object of JSON. What cannot be read of one is told, since a session that is left out seems to be lost.
pub(crate) fn list(json: bool) -> Result<String> {
  let here = Here::find(Path::new("/"), None)?;
  let all = all(&here.shipped.home);
  if json {
    return Ok(rows(&here.shipped.home, &all, &silent(&here.shipped.home, all.rows.iter())).to_string());
  }
  let All { rows, wrong } = all;
  if rows.is_empty() && wrong.is_empty() {
    return Ok("no session stands here yet: furb begins one in the folder where it runs".to_owned());
  }
  let (away, rows): (Vec<_>, Vec<_>) = rows.iter().partition(|one| archived(&here.shipped.home.join("sessions").join(&one.id)).is_some());
  let away = Some(away.len()).filter(|many| *many > 0).map(|many| format!("{many} archived, which furb sessions --json names"));
  let wrong = wrong.iter().map(|(id, why)| format!("{id}  cannot be read whole: {why}"));
  Ok([told(&rows, &here.places())].into_iter().filter(|told| !told.is_empty()).chain(away).chain(wrong).collect::<Vec<_>>().join("\n"))
}

/// Print the list as JSON at once, and again after each change but one of `at` or `size`, until who asked is gone.
#[expect(clippy::disallowed_methods, reason = "one thread waits for the end of stdin, and this process ends with it")]
pub(crate) fn watch() -> Result<()> {
  let home = Here::find(Path::new("/"), None)?.shipped.home;
  let (open, ended) = mpsc::channel::<()>();
  thread::spawn(move || io::copy(&mut io::stdin(), &mut io::sink()).map(|_| drop(open)));
  let (mut quiet, mut told) = (HashSet::new(), None);
  for look in 0_u32.. {
    let all = all(&home);
    if look.is_multiple_of(AGAIN) {
      quiet = silent(&home, all.rows.iter().filter(|one| look.is_multiple_of(MINUTE) || quiet.contains(&one.id)));
    }
    let now = rows(&home, &all, &quiet);
    if let new @ Some(_) = Some(still(&now)).filter(|new| told.as_ref() != Some(new)) {
      if writeln!(io::stdout(), "{now}").is_err() {
        break;
      }
      told = new;
    }
    if ended.recv_timeout(TICK) != Err(RecvTimeoutError::Timeout) {
      break;
    }
  }
  Ok(())
}

/// What a change of the list is judged by. The time and the size of a session move with each event, and its place in the list with that.
fn still(list: &Value) -> (Value, BTreeMap<String, Value>) {
  let rows = list.get("sessions").and_then(Value::as_array).into_iter().flatten().cloned().map(|mut row| {
    if let Some(row) = row.as_object_mut() {
      row.retain(|name, _| name != "at" && name != "size");
      for talk in row.get_mut("talks").and_then(Value::as_array_mut).into_iter().flatten().filter_map(Value::as_object_mut) {
        talk.remove("at");
      }
    }
    (row.get("id").map_or_default(Value::to_string), row)
  });
  (list.get("wrong").cloned().unwrap_or_default(), rows.collect())
}

/// The session that a word means. An id goes before a name, a name of now before an older one of another session, and all before the name of its
/// folder, which the list shows while nobody gave one.
fn one<'a>(word: &str, all: &'a All, places: &Places) -> Result<&'a One> {
  let ways: [&dyn Fn(&One) -> bool; 5] = [
    &|one| one.id == word,
    &|one| !word.is_empty() && (one.id.starts_with(word) || one.id.split_once('-').is_some_and(|(_, once)| once.starts_with(word))),
    &|one| one.names.last().is_some_and(|name| name == word),
    &|one| one.names.iter().any(|name| name == word),
    &|one| one.folder.file_name().is_some_and(|name| name == word),
  ];
  for way in ways {
    match all.rows.iter().filter(|one| way(one)).collect::<Vec<_>>().as_slice() {
      [] => {}
      [one] => return Ok(one),
      fits => return Err(Fault(format!("{word} means more than one session:\n{}", told(fits, places)))),
    }
  }
  Err(Fault(format!("no session has the name {word}. These stand here:\n{}", list(false)?)))
}

/// The session that a name means, from any folder: its id, how that begins, the id that `furb run` gave it, or a name that it has or had.
pub(crate) fn named(word: &str) -> Result<Here> {
  let here = Here::find(Path::new("/"), None)?;
  let all = all(&here.shipped.home);
  let One { id, folder, .. } = one(word, &all, &here.places())?;
  match Here::find(folder, id.split_once('-').map(|(_, once)| once)) {
    Ok(found) if found.site.session.ends_with(id) => {
      let mut here = found.made()?;
      // A run that is over goes on for who names it. A link that is only cut begins none again.
      if !here.site.stays && here.site.lock()?.is_some() {
        stay(&here.site.session)?;
        here.site.stays = true;
      }
      Ok(here)
    }
    // At its path can stand the folder of another session by now, as a new clone after the project moved away.
    Ok(found) => Err(Fault(format!("another project stands at {} now, with the session {}. In the folder of {id}, furb finds it by itself, and after a move to another disk `furb move {id}` goes on with it", here.places().short(folder), found.site.session.file_name().unwrap_or_default().display()))),
    Err(_gone) => Err(Fault(format!("the folder of {id} is gone: {}. When it stands elsewhere, `furb move {id}` there goes on with it", here.places().short(folder)))),
  }
}

/// The session that hears what a person says: the one that he names, else that of the folder where he stands. When others run in this folder he
/// hears of them, and none begins beside them unasked.
pub(crate) fn meant(at: Option<&str>) -> Result<Here> {
  if let Some(word) = at {
    return named(word);
  }
  let here = Here::find(Path::new("."), None)?;
  let (ours, all) = (here.site.session.file_name().unwrap_or_default().to_string_lossy(), all(&here.shipped.home).rows);
  let beside: Vec<&One> = all.iter().filter(|one| one.runs && one.id != ours && one.id.starts_with(&*ours)).collect();
  let (begun, place, list) = (here.site.session.join(MAIN).exists(), here.site.folder.display(), told(&beside, &here.places()));
  match (begun, beside.as_slice()) {
    (true, []) => {}
    (true, _) => note(&format!("this goes to {ours}, the session of {place}. Others run there too, and furb --in <name> reaches one:\n{list}"))?,
    (false, []) => {
      let gone: Vec<&One> = all.iter().filter(|one| one.folder.file_name() == here.site.folder.file_name() && !one.folder.exists()).collect();
      note(&format!("{place} had no session, so {ours} begins"))?;
      if !gone.is_empty() {
        note(&format!("a session of a folder with the same name lost its place. `furb move <session>` in the folder where it stands now goes on with it:\n{}", told(&gone, &here.places())))?;
      }
    }
    (false, [one, ..]) => return Err(Fault(format!("{place} has no session of its own, and these run there:\n{list}\nReach one with furb --in {} say <text>, or begin one of the folder with furb", one.id))),
  }
  Here::new(Path::new("."), None)
}
