//! What all sessions of a person share: his folders, the texts of furb, his kits, and the index of his sessions.

use crate::{settings::{self, Joined}, stand::Stand};
use furb_agent::Interpreter;
use furb_log::Log;
use furb_machine::{Fault, Result, files::digest, job::{self, Supervisor}};
use furb_protocol::{Home, May};
use rusqlite::{Connection, OptionalExtension as _, params};
use serde_json::{Value, json};
use std::{collections::{BTreeMap, BTreeSet}, fs, path::{Path, PathBuf}, sync::{Mutex, MutexGuard, PoisonError, atomic::{AtomicU64, Ordering}}, time::SystemTime};
use trash::Error;
#[cfg(not(target_os = "macos"))]
use trash::delete;
#[cfg(target_os = "macos")]
use trash::{TrashContext, macos::{DeleteMethod, TrashContextExtMacos as _}};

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
  /// Who holds it alone begins, ends or removes the folder of a job.
  pub(crate) jobs: Mutex<()>,
}

impl Site {
  pub(crate) fn new(home: Home, root: PathBuf, program: PathBuf, (interpreter, cache): (&Path, PathBuf)) -> Result<Self> {
    ["sessions", "projects"].iter().try_for_each(|name| fs::create_dir_all(home.0.join(name))).map_err(Fault::at(&home.0))?;
    let index = Mutex::new(Index::open(&home.0.join("index"))?);
    let interpreter = Interpreter::new(interpreter, &cache)?;
    Ok(Self { home, root, program, interpreter, cache, index, version: AtomicU64::new(1), seen: Mutex::default(), jobs: Mutex::default() })
  }

  /// The folder of a session: its log, its jobs, what is temporary.
  pub(crate) fn folder(&self, id: &str) -> PathBuf { self.home.0.join("sessions").join(id) }
  /// What the daemon holds for a project.
  pub(crate) fn private(&self, project: &str) -> PathBuf { self.home.0.join("projects").join(project) }
  #[expect(clippy::unnecessary_wraps, reason = "who asks writes there")]
  pub(crate) fn index(&self) -> Result<MutexGuard<'_, Index>> { Ok(self.index.lock().unwrap_or_else(PoisonError::into_inner)) }

  /// Finds the project of a new session, its model, and its past when it is a copy: that of another one up to the step of a row.
  pub(crate) fn begin(&self, info: &mut Info, copy: Option<(String, Option<i64>)>) -> Result<PathBuf> {
    let (id, folder) = self.index()?.project(&info.folder)?;
    info.project = id;
    if info.model.is_empty() {
      info.model = self.settings(info).get("model").and_then(|one| one.as_str().map(str::to_owned)).unwrap_or_else(|| "scripted/echo".to_owned());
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

  /// The settings of a session, joined from the four files.
  pub(crate) fn settings(&self, info: &Info) -> Joined {
    settings::joined(&self.files(info))
  }

  /// The four files of settings, the later one before the one above it. A session that is none yet has but the first.
  pub(crate) fn files(&self, info: &Info) -> Vec<PathBuf> {
    let own = [info.folder.join(".furb/furb.toml"), self.private(&info.project).join("furb.toml"), self.folder(&info.id).join("furb.toml")];
    [self.home.0.join("furb.toml")].into_iter().chain(own.into_iter().filter(|_| !info.id.is_empty())).collect()
  }

  /// Each kit by its name with its folder: those of furb, then those of the person, which count before them.
  pub(crate) fn kits(&self) -> BTreeMap<String, PathBuf> {
    [self.root.join("kits"), self.home.0.join("kits")].iter().filter_map(|all| fs::read_dir(all).ok()).flatten().filter_map(|one| {
      let path = one.ok()?.path();
      path.join("kit.toml").exists().then(|| Some((path.file_name()?.to_str()?.to_owned(), path.clone())))?
    }).collect()
  }

  /// The line that loads a kit in an agent.
  pub(crate) fn kit(&self, info: &Info, name: &str) -> Result<String> {
    let kits = self.kits();
    let folder = kits.get(name).ok_or_else(|| Fault(format!("no kit is named {name}. There are {}", kits.keys().cloned().collect::<Vec<_>>().join(", "))))?;
    Self::load(name, folder, &self.settings(info))
  }

  fn load(name: &str, folder: &Path, joined: &Joined) -> Result<String> {
    let code = fs::read_to_string(folder.join("agent.py")).map_err(Fault::at(folder.join("agent.py")))?;
    let given = settings::python(&joined.kit(name, &settings::table(&folder.join("kit.toml"))));
    Ok(format!("load({}, {}, settings={given}, folder={})", json!(name), json!(code), json!(folder)))
  }

  /// The line that loads each kit that is on in a session. One that cannot be read is left out, and the settings name it.
  pub(crate) fn kits_on(&self, info: &Info, own: &BTreeSet<String>) -> BTreeMap<String, String> {
    let joined = self.settings(info);
    self.kits().into_iter().filter(|(name, folder)| {
      let on = joined.get(&format!("kits.{name}.on")).and_then(|on| on.as_bool());
      folder.join("agent.py").exists() && on.unwrap_or_else(|| own.contains(name) || settings::table(&folder.join("kit.toml")).get("default") == Some(&Value::Bool(true)))
    }).filter_map(|(name, folder)| Some((name.clone(), Self::load(&name, &folder, &joined).ok()?))).collect()
  }

  pub(crate) fn version(&self) -> u64 { self.version.load(Ordering::Relaxed) }

  /// Looks at each file that these sessions read from, and says whether one changed since somebody looked at it.
  pub(crate) fn changed(&self, infos: &[Info]) -> bool {
    let mut files: BTreeSet<PathBuf> = infos.iter().flat_map(|info| self.files(info)).collect();
    for folder in self.kits().into_values() {
      files.extend(["kit.toml", "agent.py", "look.py", "window.py"].map(|name| folder.join(name)));
    }
    // A kit that somebody puts there or takes away changes the time of its folder.
    files.insert(self.home.0.join("kits"));
    let mut seen = self.seen.lock().unwrap_or_else(PoisonError::into_inner);
    let mut changed = false;
    for path in files {
      let is = fs::metadata(&path).ok().and_then(|is| Some((is.modified().ok()?, is.len())));
      changed |= seen.insert(path, is).is_some_and(|was| was != is);
    }
    if changed {
      self.version.fetch_add(1, Ordering::Relaxed);
    }
    changed
  }

  /// The kit whose program asks a model: its folder, the name of the program and the settings that it reads.
  pub(crate) fn provider(&self, info: &Info, model: &str) -> Result<(PathBuf, String, Value)> {
    let joined = self.settings(info);
    let fits = self.kits().into_iter().filter_map(|(name, folder)| {
      let kit = settings::table(&folder.join("kit.toml"));
      let provider = kit.get("provider")?;
      let long = provider.get("models")?.as_array()?.iter().filter_map(Value::as_str).filter(|one| one.strip_suffix('*').map_or(*one == model, |head| model.starts_with(head))).map(str::len).max()?;
      Some((long, folder, provider.get("program")?.as_str()?.to_owned(), joined.kit(&name, &kit)))
    });
    fits.max_by_key(|(long, ..)| *long).map(|(_, folder, program, given)| (folder, program, given)).ok_or_else(|| Fault(format!("no kit asks the model {model:?}")))
  }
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
    let id = digest(format!("{}{}", top.display(), furb_machine::now()).as_bytes()).chars().take(12).collect::<String>();
    self.0.execute("insert into project(id, folder) values(?, ?)", params![id, top.to_string_lossy()])?;
    Ok((id, top.to_owned()))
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

  /// Each session with how it stood last, and whether it was at work.
  pub(crate) fn all(&self) -> Result<Vec<(Info, Stand, bool)>> {
    let mut look = self.0.prepare("select id, name, model, project, folder, by, born, ended, stand, busy from session order by born")?;
    let rows = look.query_map([], |r| {
      let info = Info { id: r.get(0)?, name: r.get(1)?, model: r.get(2)?, project: r.get(3)?, folder: r.get::<_, String>(4)?.into(), by: r.get(5)?, born: r.get(6)?, ended: r.get(7)? };
      let stand = r.get::<_, Option<String>>(8)?.and_then(|text| serde_json::from_str(&text).ok()).unwrap_or_else(|| Stand { name: info.name.clone(), model: info.model.clone(), ..Stand::default() });
      Ok((info, stand, r.get(9)?))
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
