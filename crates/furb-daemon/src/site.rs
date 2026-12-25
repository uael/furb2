//! What all sessions of a person share: his folders, the texts of furb, his kits, and the index of his sessions.

use crate::{core::{Limits, Watched}, kits::{Offers, runs}, settings::{self, Joined}, stand::Stand};
use furb_agent::Interpreter;
use furb_log::Log;
use furb_machine::{Fault, Result, files::{Places, digest}, job::{self, Supervisor}};
use furb_protocol::{Home, May, Setting};
use rusqlite::{Connection, OptionalExtension as _, params};
use serde_json::{Value, json};
use std::{collections::{BTreeMap, BTreeSet}, env, fs, os::unix::fs::{DirEntryExt as _, MetadataExt as _}, path::{Path, PathBuf}, process::Command, sync::{Mutex, MutexGuard, OnceLock, PoisonError, atomic::{AtomicU64, Ordering}}, time::{Duration, SystemTime}};
use trash::Error;
#[cfg(not(target_os = "macos"))]
use trash::delete;
#[cfg(target_os = "macos")]
use trash::{TrashContext, macos::{DeleteMethod, TrashContextExtMacos as _}};

/// Who keeps in the notes what he said yes to: nobody else is named so.
const TRUST: &str = "trust";
/// Who keeps in the notes by which mark the disk knows the folder of each project.
const PLACE: &str = "place";
/// The end of the name of a folder that goes into the trash.
const GONE: &str = ".gone";

/// Without a word of Finder, which would ask a person for his yes.
#[cfg(target_os = "macos")]
fn trash(path: &Path) -> Result<(), Error> {
  let mut way = TrashContext::new();
  way.set_delete_method(DeleteMethod::NsFileManager);
  way.delete(path)
}
#[cfg(not(target_os = "macos"))]
fn trash(path: &Path) -> Result<(), Error> { delete(path) }

/// By what the disk knows a folder, whatever its name is: its number, and its birth, since a number is given again.
fn mark(folder: &Path) -> Option<Value> {
  let is = fs::metadata(folder).ok().filter(fs::Metadata::is_dir)?;
  Some(json!([is.ino(), is.created().ok().and_then(|at| at.duration_since(SystemTime::UNIX_EPOCH).ok()).map_or(0.0, |at| at.as_secs_f64())]))
}

/// What never follows from the log of a session.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct Info {
  pub(crate) id: String,
  pub(crate) name: String,
  pub(crate) model: String,
  pub(crate) project: String,
  pub(crate) folder: PathBuf,
  pub(crate) by: String,
  pub(crate) born: f64,
  pub(crate) ended: bool,
}

impl Info {
  /// The number from which its random numbers come.
  pub(crate) fn chance(&self) -> i64 { i64::from_str_radix(self.id.get(..15).unwrap_or(&self.id), 16).unwrap_or(1) }
}

pub(crate) struct Site {
  pub(crate) home: Home,
  /// The folder of furb itself.
  pub(crate) root: PathBuf,
  /// The program of furb, which supervises each job.
  pub(crate) program: PathBuf,
  pub(crate) interpreter: Interpreter,
  /// What can be made again.
  pub(crate) cache: PathBuf,
  index: Mutex<Index>,
  /// Grows whenever a setting or a text of a kit changed.
  version: AtomicU64,
  /// The time and the size of each file that somebody looked at for a change.
  seen: Mutex<BTreeMap<PathBuf, Option<(SystemTime, u64)>>>,
  /// What the providers offered last: when, by which version of the settings, and what.
  pub(crate) offers: Mutex<Option<(f64, u64, Offers)>>,
  /// Who holds it asks them.
  pub(crate) asking: Mutex<()>,
  path: OnceLock<String>,
  /// Who holds it alone begins, ends or removes the folder of a job.
  pub(crate) jobs: Mutex<()>,
}

impl Site {
  pub(crate) fn new(home: Home, root: PathBuf, program: PathBuf, (interpreter, cache): (&Path, PathBuf)) -> Result<Self> {
    ["sessions", "projects"].iter().try_for_each(|name| fs::create_dir_all(home.0.join(name))).map_err(Fault::at(&home.0))?;
    let index = Mutex::new(Index::open(&home.0.join("index"))?);
    let interpreter = Interpreter::new(interpreter, &cache)?;
    Ok(Self { home, root, program, interpreter, cache, index, version: AtomicU64::new(1), seen: Mutex::default(), offers: Mutex::default(), asking: Mutex::default(), path: OnceLock::new(), jobs: Mutex::default() })
  }

  /// The folder of a session: its log, its jobs, what is temporary.
  pub(crate) fn folder(&self, id: &str) -> PathBuf { self.home.0.join("sessions").join(id) }
  /// What the daemon holds for a project.
  pub(crate) fn private(&self, project: &str) -> PathBuf { self.home.0.join("projects").join(project) }
  #[expect(clippy::unnecessary_wraps, reason = "who asks writes there")]
  pub(crate) fn index(&self) -> Result<MutexGuard<'_, Index>> { Ok(self.index.lock().unwrap_or_else(PoisonError::into_inner)) }

  /// Finds the project of a new session, its model, and its past when it is a copy: that of another one up to the step of a row.
  pub(crate) fn begin(&self, info: &mut Info, copy: Option<(String, Option<i64>)>) -> Result<PathBuf> {
    // One folder has one name, also behind a link.
    info.folder = fs::canonicalize(&info.folder).map_err(Fault::at(&info.folder))?;
    let (id, folder) = self.index()?.project(&info.folder)?;
    info.project = id;
    if info.model.is_empty() {
      let chosen = self.counts(info).model();
      info.model = if chosen.is_empty() { self.offers().first } else { chosen };
    }
    if let Some((of, row)) = copy {
      let log = Log::reads(&self.folder(&of).join("log"))?;
      let row = match row {
        Some(row) => log.entry(row)?.ok_or_else(|| Fault(format!("no row {row}")))?.cause,
        None => log.last()?,
      };
      let own = self.folder(&info.id);
      fs::create_dir_all(&own).map_err(Fault::at(&own))?;
      log.copy(&own.join("log"), log.calls(row)?.last().map_or(row, |call| call.row))?;
    }
    Ok(folder)
  }

  /// Ends all that runs for a session, and puts its files into the trash of the system.
  pub(crate) fn remove(&self, info: &Info) -> Result<()> {
    let own = self.folder(&info.id);
    job::stop_all(&own.join("jobs"), &Supervisor(self.program.clone())).map_err(Fault::at(&own))?;
    // Under this name no start of the daemon takes it for a session, and he knows it in his trash.
    let gone = own.with_file_name(format!("furb {} {}{GONE}", info.name.replace('/', "-"), info.id));
    if own.exists() {
      fs::rename(&own, &gone).map_err(Fault::at(&own))?;
    }
    self.index()?.remove(&info.id)?;
    self.sweep()
  }

  /// Brings each session that was removed into the trash, also when a kill came between.
  pub(crate) fn sweep(&self) -> Result<()> {
    let all = self.home.0.join("sessions");
    for one in fs::read_dir(&all).map_err(Fault::at(&all))? {
      let path = one?.path();
      if let Some(name) = path.file_name().and_then(|name| name.to_str()).and_then(|name| name.strip_suffix(GONE)) {
        self.index()?.remove(name.rsplit(' ').next().unwrap_or(name))?;
        trash(&path).map_err(|why| Fault(format!("{} did not go into the trash: {why}", path.display())))?;
      }
    }
    Ok(())
  }

  /// The kernel and the engine as they stand on the disk now.
  pub(crate) fn texts(&self) -> Result<[String; 2]> {
    let text = |path: &str| fs::read_to_string(self.root.join(path)).map_err(Fault::at(self.root.join(path)));
    Ok([text("crates/furb-agent/interpreter/kernel.py")?, text("crates/furb-agent/text/engine.min.py")?])
  }

  /// The four files of settings, the later one before the one above it. A session that is none yet has but the first.
  pub(crate) fn files(&self, info: &Info) -> Vec<PathBuf> {
    let own = [info.folder.join(".furb/furb.toml"), self.private(&info.project).join("furb.toml"), self.folder(&info.id).join("furb.toml")];
    [self.home.0.join("furb.toml")].into_iter().chain(own.into_iter().filter(|_| !info.id.is_empty())).collect()
  }

  /// What a project brings with it: its file of settings, and the text of each kit in it that this names.
  fn brought(file: &Path) -> Option<String> {
    let mut all = fs::read_to_string(file).ok()?;
    for (folder, _) in named(&settings::joined(&[file.to_owned()])).into_values() {
      let mut names: Vec<PathBuf> = fs::read_dir(folder).into_iter().flatten().filter_map(|one| Some(one.ok()?.path())).collect();
      names.sort();
      all.extend(names.iter().filter_map(|path| fs::read_to_string(path).ok()));
    }
    Some(digest(all.as_bytes()))
  }

  /// Says yes to what a project brings, as it stands now, or takes that back.
  pub(crate) fn trust(&self, info: &Info, yes: bool) -> Result<()> {
    let file = info.folder.join(".furb/furb.toml");
    let brought = Self::brought(&file).filter(|_| yes).map_or(Value::Null, Value::String);
    self.index()?.note(TRUST, &file.to_string_lossy(), &brought)
  }

  /// What counts for a session: the four files joined, and each kit that there is. A line that says nothing counts as not there.
  pub(crate) fn counts(&self, info: &Info) -> Counts {
    let mut files = self.files(info);
    let mut waits = None;
    if let Some(own) = files.get(1).cloned() && let Some(brought) = Self::brought(&own) && self.index().and_then(|index| index.notes(TRUST)).ok().and_then(|all| all.get(&*own.to_string_lossy()).cloned()) != Some(Value::String(brought)) {
      files.remove(1);
      waits = Some((own, 1, "it came with the project, so nothing in it counts until you say yes to it by the setting trust".to_owned()));
    }
    let mut joined = settings::joined(&files);
    let own = [self.root.join("kits"), self.home.0.join("kits")];
    let mut kits: BTreeMap<String, (PathBuf, Value)> = own.iter().filter_map(|all| fs::read_dir(all).ok()).flatten().filter_map(|one| {
      let path = one.ok()?.path();
      path.join("kit.toml").exists().then(|| Some((path.file_name()?.to_str()?.to_owned(), (path.clone(), settings::table(&path.join("kit.toml"))))))?
    }).collect();
    kits.extend(named(&joined));
    let known = settings::known(&kits);
    joined.judge(&known);
    joined.wrong.extend(waits);
    Counts { joined, kits, known }
  }

  /// The line that loads a kit in an agent.
  pub(crate) fn kit(&self, info: &Info, name: &str) -> Result<String> {
    let counts = self.counts(info);
    if !counts.kits.contains_key(name) {
      return Err(Fault(format!("no kit is named {name}. There are {}", counts.kits.keys().cloned().collect::<Vec<_>>().join(", "))));
    }
    counts.load(name)
  }

  /// The line that loads each kit that is on in a session, and the model that the settings name. A kit that cannot be read is left out, and the settings name it.
  pub(crate) fn kits_on(&self, info: &Info, own: &BTreeSet<String>) -> (BTreeMap<String, String>, String) {
    let counts = self.counts(info);
    (counts.kits.keys().filter(|name| counts.on(name, own)).filter_map(|name| Some((name.clone(), counts.load(name).ok()?))).collect(), counts.model())
  }

  /// How many agents may work at once, as the person says it.
  pub(crate) fn limits(&self) -> Limits {
    let joined = self.counts(&Info::default()).joined;
    let models = joined.keys.iter().filter_map(|(key, said)| Some((key.strip_prefix("agents.limits.")?.to_owned(), said.last()?.0.as_u64()?))).collect();
    Limits { most: joined.get("agents.most").and_then(|most| most.as_u64()).unwrap_or(0), models }
  }

  /// Where the paths of an agent lie.
  pub(crate) fn places(&self, info: &Info) -> Places {
    Places { folder: info.folder.clone(), home: env::home_dir().unwrap_or_default(), furb: self.root.clone(), kept: self.home.0.clone(), own: Some(self.folder(&info.id).join("tmp")) }
  }

  /// What each program of furb finds in its environment, on top of that of the daemon.
  pub(crate) fn env(&self, info: &Info) -> Vec<(String, String)> {
    let mut all = vec![("FURB_HOME", self.home.0.display().to_string()), ("FURB", self.program.display().to_string()), ("PATH", self.path().to_owned())];
    if !info.id.is_empty() {
      all.extend([("FURB_SESSION", info.id.clone()), ("FURB_PROJECT", self.private(&info.project).display().to_string()), ("TMPDIR", self.folder(&info.id).join("tmp").display().to_string())]);
    }
    all.into_iter().map(|(name, value)| (name.to_owned(), value)).collect()
  }

  /// The folders of programs as the shell of the person has them, since an app or ssh starts the daemon with fewer. Those of the daemon come behind them.
  pub(crate) fn path(&self) -> &str {
    self.path.get_or_init(|| {
      let shell = env::var("SHELL").unwrap_or_else(|_| "/bin/sh".to_owned());
      let own = env::var("PATH").unwrap_or_default();
      let his = runs(Command::new(shell).args(["-lic", "printf '\\n%s' \"$PATH\""]), "", Duration::from_secs(5)).unwrap_or_default();
      let furb = self.program.parent().map_or_default(|one| one.display().to_string());
      let mut seen = BTreeSet::new();
      his.lines().last().unwrap_or_default().split(':').chain(own.split(':')).chain([furb.as_str()]).filter(|one| !one.is_empty() && seen.insert(*one)).collect::<Vec<_>>().join(":")
    })
  }

  /// A number that grows whenever a setting or a text of a kit changed.
  pub(crate) fn version(&self) -> u64 { self.version.load(Ordering::Relaxed) }

  /// What a face and the sessions need of the settings, the kits and the projects, when any of it is not as at the last look.
  pub(crate) fn watch(&self, infos: &[Info], projects: &BTreeMap<String, PathBuf>) -> Option<Watched> {
    let moved: Vec<(String, PathBuf)> = projects.iter().filter_map(|(id, folder)| Some((id.clone(), self.moved(id, folder).ok()??))).collect();
    let changed = self.changed(infos);
    if changed.is_none() && moved.is_empty() {
      return None;
    }
    let wrong: BTreeSet<String> = infos.iter().chain([&Info::default()]).flat_map(|info| self.counts(info).joined.wrong).map(|(path, line, why)| format!("{}:{line} counts as not there: {why}", path.display())).collect();
    Some(Watched { changed: changed == Some(true), kits: self.kits(infos), limits: self.limits(), wrong: wrong.into_iter().collect(), moved })
  }

  /// Where the folder of a project lies by now, when it has another name beside its old one.
  fn moved(&self, id: &str, folder: &Path) -> Result<Option<PathBuf>> {
    let (was, now) = (self.index()?.notes(PLACE)?.remove(id), mark(folder));
    if was == now {
      return Ok(None);
    }
    let beside = |was: &Value| fs::read_dir(folder.parent()?).ok()?.filter_map(|one| one.ok().filter(|one| was.get(0).and_then(Value::as_u64) == Some(one.ino())).map(|one| one.path())).find(|path| mark(path).as_ref() == Some(was));
    let new = was.as_ref().and_then(beside);
    match (&new, now) {
      (Some(new), _) => self.index()?.moves(id, new)?,
      // It was made anew, as by a clone.
      (None, Some(now)) => self.index()?.note(PLACE, id, &now)?,
      (None, None) => {}
    }
    Ok(new)
  }

  /// Looks at each file that these sessions read from. It says whether one changed since somebody looked at it, and nothing when none did and none is new to it.
  fn changed(&self, infos: &[Info]) -> Option<bool> {
    let mut files: BTreeSet<PathBuf> = infos.iter().chain([&Info::default()]).flat_map(|info| self.files(info)).collect();
    for (folder, _) in infos.iter().chain([&Info::default()]).flat_map(|info| self.counts(info).kits.into_values()) {
      files.extend(["kit.toml", "agent.py", "look.py", "window.py"].map(|name| folder.join(name)));
    }
    // A kit that somebody puts there or takes away changes the time of its folder.
    files.insert(self.home.0.join("kits"));
    let mut seen = self.seen.lock().unwrap_or_else(PoisonError::into_inner);
    let (mut changed, mut new) = (false, false);
    for path in files {
      let is = fs::metadata(&path).ok().and_then(|is| Some((is.modified().ok()?, is.len())));
      match seen.insert(path, is) {
        Some(was) => changed |= was != is,
        None => new = true,
      }
    }
    if changed {
      self.version.fetch_add(1, Ordering::Relaxed);
    }
    (changed || new).then_some(changed)
  }

  /// The kit whose program asks a model: its folder, the name of the program and the settings that it reads.
  pub(crate) fn provider(&self, info: &Info, model: &str) -> Result<(PathBuf, String, Value)> {
    let counts = self.counts(info);
    let fits = counts.kits.iter().filter(|(name, _)| counts.on(name, &BTreeSet::new())).filter_map(|(name, (folder, kit))| {
      let provider = kit.get("provider")?;
      let long = provider.get("models")?.as_array()?.iter().filter_map(Value::as_str).filter(|one| one.strip_suffix('*').map_or(*one == model, |head| model.starts_with(head))).map(str::len).max()?;
      Some((long, folder.clone(), provider.get("program")?.as_str()?.to_owned(), counts.joined.kit(name, kit)))
    });
    fits.max_by_key(|(long, ..)| *long).map(|(_, folder, program, given)| (folder, program, given)).ok_or_else(|| Fault(format!("no kit that is on asks the model {model:?}")))
  }
}

/// What counts for a session.
pub(crate) struct Counts {
  pub(crate) joined: Joined,
  /// Each kit by its name, with its folder and what its `kit.toml` says.
  pub(crate) kits: BTreeMap<String, (PathBuf, Value)>,
  pub(crate) known: Vec<Setting>,
}

impl Counts {
  /// Whether a kit is on, also for a session that took some by itself.
  pub(crate) fn on(&self, name: &str, own: &BTreeSet<String>) -> bool {
    let default = || self.kits.get(name).is_some_and(|(_, kit)| kit.get("default") == Some(&Value::Bool(true)));
    self.joined.get(&format!("kits.{name}.on")).and_then(|on| on.as_bool()).unwrap_or_else(|| own.contains(name) || default())
  }

  fn model(&self) -> String { self.joined.get("model").and_then(|one| one.as_str().map(str::to_owned)).unwrap_or_default() }

  fn load(&self, name: &str) -> Result<String> {
    let (folder, kit) = self.kits.get(name).ok_or_else(|| Fault(format!("no kit is named {name}")))?;
    let code = fs::read_to_string(folder.join("agent.py")).map_err(Fault::at(folder.join("agent.py")))?;
    Ok(format!("load({}, {}, settings={}, folder={})", json!(name), json!(code), settings::python(&self.joined.kit(name, kit)), json!(folder)))
  }
}

/// The kits that settings name by their folder, which counts from the project or the folder of its file.
fn named(joined: &Joined) -> BTreeMap<String, (PathBuf, Value)> {
  joined.keys.iter().filter_map(|(key, said)| {
    let (name, (from, file, _)) = (key.strip_prefix("kits.")?.strip_suffix(".from")?, said.last()?);
    let near = file.parent().map(|near| if near.ends_with(".furb") { near.parent().unwrap_or(near) } else { near })?;
    let folder = near.join(from.as_str()?.strip_prefix("~/").map_or_else(|| from.as_str().map(PathBuf::from), |rest| env::home_dir().map(|home| home.join(rest)))?);
    folder.join("kit.toml").exists().then(|| (name.to_owned(), (folder.clone(), settings::table(&folder.join("kit.toml")))))
  }).collect()
}

/// Which sessions there are, in one file. What a session is stands in its own log.
pub(crate) struct Index(Connection);

impl Index {
  fn open(path: &Path) -> Result<Self> {
    let db = Connection::open(path)?;
    db.execute_batch("pragma journal_mode = wal; pragma synchronous = normal;
      create table if not exists session(id text primary key, name text not null, model text not null, project text not null, folder text not null, by text not null, born real not null, ended integer not null, busy integer not null, stand text) strict;
      create table if not exists project(id text primary key, folder text not null unique) strict;
      create table if not exists person(name text not null, project text not null, may text not null, gone real not null, primary key(name, project)) strict;
      create table if not exists note(who text not null, name text not null, value text not null, primary key(who, name)) strict;")?;
    Ok(Self(db))
  }

  /// The project of a folder: the nearest one at or above it that a repository or an earlier session made one.
  pub(crate) fn project(&self, folder: &Path) -> Result<(String, PathBuf)> {
    let known = |one: &Path| self.0.query_row("select id from project where folder = ?", [one.to_string_lossy()], |r| r.get::<_, String>(0)).optional();
    let top = folder.ancestors().find(|one| one.join(".git").exists() || one.join(".furb").is_dir()).unwrap_or(folder);
    if let Some(id) = known(top)? {
      return Ok((id, top.to_owned()));
    }
    let mark = mark(top);
    if let Some((id, _)) = self.notes(PLACE)?.into_iter().find(|(_, was)| Some(was) == mark.as_ref()) {
      self.moves(&id, top)?;
      return Ok((id, top.to_owned()));
    }
    let id = digest(format!("{}{}", top.display(), furb_machine::now()).as_bytes()).chars().take(12).collect::<String>();
    self.0.execute("insert into project(id, folder) values(?, ?)", params![id, top.to_string_lossy()])?;
    self.note(PLACE, &id, &mark.unwrap_or(Value::Null))?;
    Ok((id, top.to_owned()))
  }

  fn moves(&self, project: &str, to: &Path) -> Result<()> {
    self.0.execute("update or replace project set folder = ? where id = ?", params![to.to_string_lossy(), project])?;
    Ok(())
  }

  pub(crate) fn put(&self, info: &Info) -> Result<()> {
    self.0.execute("insert into session(id, name, model, project, folder, by, born, ended, busy) values(?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, 0) on conflict(id) do update set name = ?2, project = ?4, folder = ?5, ended = ?8",
      params![info.id, info.name, info.model, info.project, info.folder.to_string_lossy(), info.by, info.born, info.ended])?;
    Ok(())
  }

  pub(crate) fn remove(&self, id: &str) -> Result<()> {
    self.0.execute("delete from session where id = ?", [id])?;
    Ok(())
  }

  /// Says before a session does anything that a start of the daemon has to look into its log.
  pub(crate) fn busy(&self, id: &str, busy: bool) -> Result<()> {
    self.0.prepare_cached("update session set busy = ? where id = ?")?.execute(params![busy, id])?;
    Ok(())
  }

  /// Keeps how a session stands as its Python is let go.
  pub(crate) fn rests(&self, info: &Info, stand: &Stand) -> Result<()> {
    self.0.prepare_cached("update session set busy = ?, stand = ? where id = ?")?.execute(params![!stand.rests(), serde_json::to_string(stand)?, info.id])?;
    Ok(())
  }

  /// Each session with how it stood last, and whether only its log knows how it stands now.
  pub(crate) fn all(&self) -> Result<Vec<(Info, Stand, bool)>> {
    let mut look = self.0.prepare("select id, name, model, project, folder, by, born, ended, stand, busy from session order by born")?;
    let rows = look.query_map([], |r| {
      let info = Info { id: r.get(0)?, name: r.get(1)?, model: r.get(2)?, project: r.get(3)?, folder: r.get::<_, String>(4)?.into(), by: r.get(5)?, born: r.get(6)?, ended: r.get(7)? };
      let stand = r.get::<_, Option<String>>(8)?.and_then(|text| serde_json::from_str(&text).ok());
      let busy = r.get(9)? || stand.is_none();
      let stand = stand.unwrap_or_else(|| Stand { name: info.name.clone(), model: info.model.clone(), ..Stand::default() });
      Ok((info, stand, busy))
    })?;
    Ok(rows.collect::<rusqlite::Result<_>>()?)
  }

  /// The folder of each project.
  pub(crate) fn projects(&self) -> Result<BTreeMap<String, PathBuf>> {
    let mut look = self.0.prepare("select id, folder from project")?;
    let rows = look.query_map([], |r| Ok((r.get(0)?, r.get::<_, String>(1)?.into())))?;
    Ok(rows.collect::<rusqlite::Result<_>>()?)
  }

  pub(crate) fn note(&self, who: &str, name: &str, value: &Value) -> Result<()> {
    match value {
      Value::Null => self.0.execute("delete from note where who = ? and name = ?", [who, name])?,
      _ => self.0.execute("insert or replace into note(who, name, value) values(?, ?, ?)", params![who, name, value.to_string()])?,
    };
    Ok(())
  }

  pub(crate) fn notes(&self, who: &str) -> Result<BTreeMap<String, Value>> {
    let mut look = self.0.prepare("select name, value from note where who = ?")?;
    let rows = look.query_map([who], |r| Ok((r.get(0)?, r.get::<_, String>(1)?)))?;
    Ok(rows.filter_map(|row| row.ok().and_then(|(name, value)| Some((name, serde_json::from_str(&value).ok()?)))).collect())
  }

  /// Who has which right in which project. An empty project stands for each one.
  pub(crate) fn people(&self) -> Result<Vec<(String, String, May)>> {
    let mut look = self.0.prepare("select name, project, may from person")?;
    let rows = look.query_map([], |r| Ok((r.get(0)?, r.get(1)?, r.get::<_, String>(2)?)))?;
    Ok(rows.filter_map(|row| row.ok().and_then(|(name, project, may)| Some((name, project, serde_json::from_value(Value::String(may)).ok()?)))).collect())
  }

  pub(crate) fn allow(&self, who: &str, project: &str, may: Option<May>) -> Result<()> {
    self.0.execute("delete from person where name = ? and project = ?", [who, project])?;
    if let Some(may) = may {
      let may = json!(may);
      self.0.execute("insert into person(name, project, may, gone) values(?, ?, ?, 0)", params![who, project, may.as_str().unwrap_or_default()])?;
    }
    Ok(())
  }
}
