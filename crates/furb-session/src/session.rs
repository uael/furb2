//! session: one thread owns a session whole. Its loop takes one thing that ended at a time, keeps it in the log, and starts what follows.
//! All that waits or computes is a future of that loop, so no lock and no queue between threads stands on the way of a step.
use crate::{
  call::{self, Call},
  Fault, Result, look, people::{People, account, spoken}, pool::Pool,
};
use compio::{net::{UnixListener, UnixStream}, runtime::spawn_blocking, time::sleep};
use furb_agent::{Interpreter, Said, Sandbox, Start, Stopped};
use furb_config::{Config, Known, Run, Shipped, Texts, Wish, near, renewal};
use furb_log::{Event, Log, Open, PAGE, Pages, Past, STOP, Saved, Step, kind};
use furb_machine::{files::{self, Basis, Change, Got, Outcome, Places, Wanted}, job::{self, How, Output, Supervisor, Spec}};
use furb_protocol::{Asked, Look, MAIN, Refused, Stage};
use futures_util::{FutureExt as _, select_biased};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json, value::RawValue};
use std::{borrow::Cow, collections::{BTreeMap, BTreeSet, VecDeque}, env, fs, hash::{DefaultHasher, Hasher as _}, io, future::pending, mem, path::{Path, PathBuf}, pin::pin, rc::Rc, sync::Arc, time::{Duration, SystemTime, UNIX_EPOCH}};

/// After so many events the pages of a sandbox are saved, so a start plays at most so many again.
const EVERY: u32 = 32;
/// How often the files of the settings are looked at while somebody looks on or work runs, in seconds.
const LOOK: f64 = 0.5;

/// What stands for the model of an agent that has ended, so who saw that agent hears it once.
const GONE: &str = "null";

mod back;
mod client;
#[cfg(test)]
mod counts;
mod agents;
mod people;
mod disk;
mod stream;

use client::{Client, News, One, line, said};
use disk::Disk;

type Name = (String, String);

/// What the loop waits for.
pub(crate) enum Task {
  Open { agent: String, from: Snapshot },
  Step { sandbox: Box<Sandbox>, step: Step },
  Lay { call: Name, folder: PathBuf, made: Made, reply: bool },
  Job { call: Name, folder: PathBuf, reply: bool },
  Read { call: Name, places: Arc<Places>, path: String, cwd: String },
  Files { call: Name, places: Arc<Places>, wanted: Wanted },
  Plan { call: Name, real: PathBuf, new: call::Write, basis: Basis, was: Option<(PathBuf, Option<String>, String)> },
  Make { call: Name, change: Change },
  Set { call: Name, config: Arc<Config>, shipped: Shipped, places: Arc<Places>, wish: Wish },
  Cost { call: Name, told: String, config: Arc<Config>, places: Arc<Places>, model: String },
  Accept(Rc<UnixListener>),
  Receive { client: u64, stream: Rc<UnixStream>, rest: Vec<u8> },
  Send { client: u64, stream: Rc<UnixStream>, bytes: Vec<u8>, last: bool },
  Look { client: u64, key: String, places: Arc<Places>, config: Arc<Config>, look: Look },
}

/// What a sandbox opens from: its saved pages over the snapshot that its texts gave, and the events since.
pub(crate) struct Snapshot {
  base: PathBuf,
  texts: String,
  interpreter: Rc<Interpreter>,
  pages: Pages,
  size: usize,
  /// When the next timer in these pages is due.
  clock: Option<f64>,
  chance: i64,
  past: Vec<Past>,
}

/// A sandbox at its last event.
pub(crate) struct Opened {
  sandbox: Box<Sandbox>,
  prints: Vec<u64>,
  clock: Option<f64>,
}

/// The folder of a job that does not stand yet.
pub(crate) struct Made {
  spec: Spec,
  files: Vec<(&'static str, Vec<u8>)>,
}

/// What ended.
pub(crate) enum Done {
  Opened { agent: String, got: Result<Opened> },
  Stepped { sandbox: Box<Sandbox>, step: Step, said: Result<(), Stopped> },
  Laid { call: Name, got: Outcome<()>, reply: bool },
  Ended { call: Name, got: Outcome<Got> },
  Planned { call: Name, change: Change },
  Came { socket: Rc<UnixListener>, stream: Option<UnixStream> },
  Heard { client: u64, lines: Option<(usize, Vec<u8>)> },
  Sent { client: u64, well: bool, bytes: Vec<u8> },
  Looked { client: u64, key: String, got: Outcome<(&'static str, Value)> },
}

/// An agent in memory. Its sandbox is away while it opens and while it steps.
struct Life {
  sandbox: Option<Box<Sandbox>>,
  queue: VecDeque<(Event, u8)>,
  stepping: u8,
  row: i64,
  at: f64,
  clock: Option<f64>,
  prints: Vec<u64>,
  since: u32,
  sent: Vec<Box<RawValue>>,
  texts: Texts,
  /// Why no more event enters it, until a person acts. It has no sandbox then, and none is on its way.
  halted: Option<String>,
  /// The row to which a person takes it back from there, with his words.
  freed: Option<(i64, Event)>,
}

impl Life {
  /// Whether it is on its way to a moment of its past: the next thing that it hears is where it stands.
  fn lands(&self) -> bool {
    self.queue.front().is_some_and(|(event, _)| kind(&event.said) == "back")
  }
}

pub(crate) struct Session {
  log: Log,
  interpreter: Rc<Interpreter>,
  shipped: Shipped,
  places: Arc<Places>,
  folder: PathBuf,
  disk: Disk,
  agents: BTreeMap<String, Life>,
  open: BTreeMap<Name, String>,
  /// What each open ask of each agent waits for, as its sandbox last said it.
  waits: BTreeMap<String, News<String>>,
  /// The model of each agent and what its last reply read, as the log says it.
  works: BTreeMap<String, News<String>>,
  /// What each agent can be told as a command, as it last said it.
  commands: BTreeMap<String, News<Value>>,
  /// How often one of these three changed.
  news: u64,
  config: Arc<Config>,
  /// What the log last said of each setting.
  known: Known,
  /// How often the settings were read, and when their files were last looked at.
  read: u64,
  looked: f64,
  clients: BTreeMap<u64, Client>,
  came: u64,
  people: People,
  /// When this daemon last said that it lives.
  beat: f64,
  /// What each open reply wrote so far.
  streams: BTreeMap<Name, stream::Stream>,
}

/// A step that was cut: its row, how often its event was cut before, the program that ran, and what is told of it.
struct Undone {
  row: i64,
  cuts: u8,
  program: String,
  told: String,
}


/// The state of a write.
#[derive(Debug, Serialize, Deserialize)]
#[serde(untagged)]
enum Written {
  /// The change, known whole: the file, the digest of what stood there, and that of the new text. A kill can have left either.
  Planned(PathBuf, Option<String>, String),
  /// What its agent had last seen there at the step that made the call. What comes after that step gives no new right.
  Seen(Option<String>),
}

#[expect(clippy::disallowed_methods, reason = "the one place where a session reads the clock")]
pub(crate) fn now() -> f64 {
  SystemTime::now().duration_since(UNIX_EPOCH).map_or(0.0, |since| since.as_secs_f64())
}

fn prints(memory: &[u8]) -> Vec<u64> {
  memory.chunks(PAGE).map(|page| {
    let mut print = DefaultHasher::new();
    print.write(page);
    print.finish()
  }).collect()
}

/// The event as its row names it: an ask of a person comes in with no name, and only the place that it takes can give one.
fn named(said: &str, row: i64) -> Cow<'_, str> {
  said.strip_prefix(r#"["ask",null"#).map_or(Cow::Borrowed(said), |rest| Cow::Owned(format!(r#"["ask","ask{row}"{rest}"#)))
}

/// The name by which an agent knows an ask that another one, or itself, asked it.
fn id<'a>((asker, name): &'a Name, reader: &str) -> Cow<'a, str> {
  if asker == reader { Cow::Borrowed(name) } else { Cow::Owned(format!("{asker}.{name}")) }
}

/// The key under which the log of its reader holds an ask.
fn heard((asker, name): &Name) -> String {
  format!("ask {asker}.{name}")
}

fn ended(value: Value) -> Got {
  Got { value, seen: Vec::new() }
}

/// The event that gives a kit to an agent.
fn took((name, code, given): &Run) -> Value {
  json!(["kit", name, code, given])
}

/// The folder of a job of a session.
fn place(folder: &Path, (agent, name): &Name) -> PathBuf {
  folder.join("jobs").join(format!("{agent}.{name}"))
}

/// Whether a call writes while it runs, so that who looks on can read along.
fn flows(said: &str) -> bool {
  matches!(kind(said), "bash" | "reply")
}

/// A name in what an agent says, lent from its text unless JSON had to escape it.
#[derive(Deserialize, PartialEq, Eq, PartialOrd, Ord)]
struct Word<'a>(#[serde(borrow)] Cow<'a, str>);

/// Keep what is said of an agent, with a new number when it is new.
fn note<T: PartialEq>(all: &mut BTreeMap<String, News<T>>, (agent, now): (&str, T), news: &mut u64) {
  if all.get(agent).is_none_or(|old| old.now != now) {
    *news += 1;
    all.insert(agent.to_owned(), News { n: *news, now });
  }
}

/// Run on another thread what blocks.
async fn apart<T: Send + 'static>(work: impl FnOnce() -> Outcome<T> + Send + 'static) -> Outcome<T> {
  spawn_blocking(work).await.unwrap_or_else(|why| Err(format!("furb itself failed: {why:?}")))
}

async fn run(task: Task) -> Done {
  match task {
    Task::Open { agent, from } => Done::Opened { got: opened(from).await, agent },
    Task::Step { mut sandbox, step } => {
      let said = sandbox.step(step.at, step.row, spoken(&step.event.said).as_bytes()).await;
      Done::Stepped { sandbox, step, said }
    }
    Task::Lay { call, folder, made, reply } => {
      let got = apart(move || {
        let files: Vec<(&str, &[u8])> = made.files.iter().map(|(name, text)| (*name, text.as_slice())).collect();
        job::make(&folder, &made.spec, &files).map_err(|why| format!("{}: {why}", folder.display()))
      }).await;
      Done::Laid { call, got, reply }
    }
    Task::Job { call, folder, reply } => Done::Ended { got: worked(folder, reply).await, call },
    Task::Read { call, places, path, cwd } => Done::Ended { call, got: apart(move || files::read(&places, &path, &cwd)).await },
    Task::Files { call, places, wanted } => Done::Ended { call, got: apart(move || Ok(files::find(&places, &wanted))).await },
    Task::Plan { call, real, new, basis, was } => {
      let planned = apart(move || {
        if let Some((path, before, after)) = was && files::stands(&path, before.as_deref(), &after)? {
          return Ok(Err(Got { value: json!(true), seen: vec![(path.display().to_string(), after)] }));
        }
        files::plan(real, &new.path, new.text, &basis).map(Ok)
      }).await;
      match planned {
        Ok(Ok(change)) => Done::Planned { call, change },
        Ok(Err(got)) => Done::Ended { call, got: Ok(got) },
        Err(why) => Done::Ended { call, got: Err(why) },
      }
    }
    Task::Make { call, change } => Done::Ended { call, got: apart(move || change.make()).await },
    Task::Set { call, config, shipped, places, wish } => Done::Ended { call, got: apart(move || config.set(&shipped, &places, &wish).map(|told| ended(json!(told)))).await },
    Task::Cost { call, told, config, places, model } => Done::Ended { call, got: apart(move || Ok(ended(json!(format!("{told}\n{}", look::who(&places, &config, &model)).trim_end())))).await },
    Task::Accept(socket) => {
      let stream = socket.accept().await.ok().map(|(stream, _)| stream);
      Done::Came { socket, stream }
    }
    Task::Receive { client, stream, rest } => Done::Heard { client, lines: furb_protocol::lines(&stream, rest).await },
    Task::Send { client, stream, bytes, last } => {
      let (well, bytes) = furb_protocol::send(&stream, bytes, last).await;
      Done::Sent { client, well: well && !last, bytes }
    }
    Task::Look { client, key, places, config, look } => Done::Looked { client, key, got: apart(move || Ok(look::look(&places, &config, look))).await },
  }
}

/// A sandbox from its saved pages, brought to its last event. Each call of the past must come out as the log holds it.
async fn opened(from: Snapshot) -> Result<Opened> {
  let Snapshot { base, texts, interpreter, pages, size, mut clock, chance, past } = from;
  let mut sandbox = Box::new(interpreter.open(&Start { snapshot: &base, texts: &texts, size, chance }).await?);
  for (at, page) in pages.at.iter().zip(pages.data.chunks(PAGE)) {
    sandbox.put(at * PAGE, page)?;
  }
  drop(pages);
  let prints = prints(sandbox.memory());
  for event in past {
    let stuck = |what| Fault::Refused(format!("row {0} of its past {what}. /back {0} goes on from before it, and what came since is set aside", event.row));
    sandbox.step(event.at, event.row, spoken(&event.said).as_bytes()).await.map_err(|why| stuck(format!("does not run again: {why:?}")))?;
    let said = sandbox.said().map_err(|why| Fault::Refused(format!("{why:?}")))?;
    let calls: Vec<&RawValue> = serde_json::from_str(said.calls.get())?;
    if !calls.iter().map(|call| call.get()).eq(event.calls.iter().map(String::as_str)) {
      return Err(stuck(format!("gives other calls now: {calls:?} and not {:?}", event.calls)));
    }
    clock = said.clock;
  }
  Ok(Opened { sandbox, prints, clock })
}

async fn worked(folder: PathBuf, reply: bool) -> Outcome<Got> {
  let supervisor = Supervisor(env::current_exe().map_err(|why| why.to_string())?);
  let end = job::run(&folder, &supervisor).await?;
  apart(move || {
    let code = end.code;
    if reply {
      if end.how == How::Stopped {
        return furb_protocol::spent(&fs::read_to_string(folder.join("out")).unwrap_or_default()).map(ended).ok_or_else(|| "it was stopped".to_owned());
      }
      let whole = end.how == How::Lost || end.how == How::Ended && code == 0;
      return if whole { furb_protocol::replied(&fs::read_to_string(folder.join("out")).map_err(|why| why.to_string())?).map(ended) } else { Err(Some(job::output(&folder.join("err")).text).filter(|why| !why.trim().is_empty()).unwrap_or_else(|| format!("the program that asks the model ended with code {code} and gave no reason"))) };
    }
    let place = folder.join("out");
    let Output { text: out, cut } = job::output(&place);
    let more = if end.left { "\n[a part of it still runs after its end]" } else { "" };
    match end.how {
      How::Ended | How::Failed if cut => Ok(ended(json!([code, out + more, place]))),
      How::Ended | How::Failed => Ok(ended(json!([code, out + more]))),
      How::Full => Err(format!("it was ended, since it wrote more than 1 GB or left the disk with no room. Let it write less, or to a file. It began with:\n{out}")),
      How::Lost => Err(format!("the process that kept it was killed from outside, so nobody has its exit code. It may have been cut, or never have begun. It runs no more. It wrote:\n{out}{more}")),
      How::Late => Err(format!("it ran longer than its limit and was ended. It wrote:\n{out}")),
      How::Stopped => Err(format!("it was stopped. It wrote:\n{out}")),
    }
  }).await
}

impl Session {
  pub(crate) fn new(folder: PathBuf, places: Places, shipped: Shipped, interpreter: Rc<Interpreter>) -> Result<Self> {
    let (path, jobs) = (folder.join("log"), folder.join("jobs"));
    // A session makes its log first, so jobs with no log are those of a log that was lost. A new one would give their names again.
    if !path.exists() && fs::read_dir(&jobs).is_ok_and(|mut all| all.next().is_some()) {
      return Err(Fault::Refused(format!("{} is gone, and the jobs of its session still stand beside it. furb changed nothing. Put the log back there, or move {} away to begin a new session", path.display(), folder.display())));
    }
    fs::create_dir_all(&folder).map_err(Fault::at(&folder))?;
    let log = Log::open(&path)?;
    fs::create_dir_all(&jobs).map_err(Fault::at(&jobs))?;
    fs::create_dir_all(shipped.home.join("snapshots")).map_err(Fault::at(&shipped.home))?;
    let disk = Disk::new(&folder);
    let mut known = Known::new();
    for (_, said) in log.settings()? {
      let (_, key, value, _, file, line): (String, String, Value, Value, Option<String>, Option<usize>) = serde_json::from_str(&said)?;
      if value.is_null() { known.remove(&key) } else { known.insert(key, (value, file.zip(line))) };
    }
    let config = Arc::new(Config::read(&shipped, &places, &known).kept(&shipped, &places));
    let (rows, last) = log.people()?;
    let people = People::new(account()?, &rows, last.max(people::lived(&folder)), now())?;
    Ok(Self {
      people, beat: 0.0,
      log, interpreter, shipped, places: Arc::new(places), folder, disk, config, known, read: 1, looked: now(), agents: BTreeMap::new(), open: BTreeMap::new(), waits: BTreeMap::new(),
      commands: BTreeMap::new(), works: BTreeMap::new(), news: 0, clients: BTreeMap::new(), came: 0, streams: BTreeMap::new(),
    })
  }

  /// Everything that a start must do. It looks at the log alone, so it does not ask how the last daemon ended.
  fn begin(&mut self) -> Result<Vec<Task>> {
    let mut tasks = Vec::new();
    for (agent, waits) in self.log.waits()? {
      note(&mut self.waits, (&agent, waits), &mut self.news);
    }
    for (agent, said) in self.log.commands()? {
      note(&mut self.commands, (&agent, serde_json::from_str(&said)?), &mut self.news);
    }
    if self.log.agents()?.is_empty() {
      self.create(MAIN, None)?;
    }
    for agent in self.log.agents()? {
      self.know(&agent.name)?;
      tasks.push(self.wake(&agent.name, None)?);
    }
    self.receive(MAIN, Event { agent: MAIN.to_owned(), key: Some("created".to_owned()), said: json!(["created", MAIN, self.config.text("model")]).to_string(), ..Event::default() });
    self.turn()?;
    for call in self.log.open_calls()? {
      tasks.extend(self.start(call)?);
    }
    for agent in self.log.agents()? {
      self.dropped(&agent.name)?;
      if agent.name != MAIN && !self.log.knows(&agent.name, "created")? && self.log.maker(&agent.name)?.is_none() {
        self.created(&agent.name, Err("an older furb was killed before this agent was created, and nothing can begin it now: ask for a new one".to_owned()))?;
      }
    }
    Ok(tasks)
  }

  /// Keep the texts that a new agent runs on, and the agent itself.
  fn create(&mut self, name: &str, copy: Option<(&str, Option<i64>)>) -> Result<()> {
    if let Some((source, before)) = copy {
      return Ok(self.log.copy(name, source, before)?);
    }
    let texts = self.shipped.texts(&self.config, &self.model(name))?;
    Ok(self.log.create(name, &texts.digest(), &texts.said())?)
  }

  /// Look up what model an agent has, for those who look on, and whether that is another one than before.
  fn know(&mut self, agent: &str) -> Result<bool> {
    let works = self.log.works(agent)?;
    if self.works.get(agent).is_some_and(|old| old.now == works) {
      return Ok(false);
    }
    let was = self.model(agent).into_owned();
    note(&mut self.works, (agent, works), &mut self.news);
    Ok(self.model(agent) != was)
  }

  /// The model that an agent works with, by which its kits are set.
  fn model(&self, agent: &str) -> Cow<'_, str> {
    #[derive(Deserialize)]
    struct Works<'a> {
      #[serde(borrow)]
      model: Option<Cow<'a, str>>,
    }
    let works = self.works.get(agent).and_then(|works| serde_json::from_str::<Works>(&works.now).ok()?.model);
    works.unwrap_or_else(|| self.config.text("model").into())
  }

  /// Open the sandbox of an agent, at a start or after a step that was cut. With `before` it opens as it was before the event in that row, which
  /// takes no saved page, since those are of a later moment.
  fn wake(&mut self, name: &str, before: Option<i64>) -> Result<Task> {
    let agent = self.log.agent(name)?;
    let saved = if before.is_some() { Saved { row: 0, size: 0, clock: None } } else { agent.saved };
    let snapshots = self.shipped.home.join("snapshots");
    let said = if let Some(said) = self.log.texts(&agent.base)? {
      said
    } else {
      // The first sessions kept these texts beside the snapshots.
      let path = snapshots.join(format!("{}.json", agent.base));
      let said = fs::read_to_string(&path).map_err(Fault::at(&path))?;
      self.log.create(name, &agent.base, &said)?;
      said
    };
    let mut texts = Texts::of(&said)?;
    for change in self.log.changes(name, before)? {
      texts.after(&change)?;
    }
    let (row, at) = self.log.last(name)?;
    let sent = self.log.sent(name, before)?;
    let old = self.agents.remove(name);
    let (queue, was) = old.map_or_else(|| (VecDeque::new(), 0), |life| (life.queue, life.stepping));
    for (event, _) in queue.iter().filter(|(event, _)| matches!(kind(&event.said), "furb" | "kit")) {
      texts.after(&event.said)?;
    }
    self.agents.insert(name.to_owned(), Life { sandbox: None, queue, stepping: was, row, at, clock: None, prints: Vec::new(), since: 0, sent, texts, halted: None, freed: None });
    self.renew(name)?;
    let from = Snapshot {
      base: snapshots.join(format!("{}.{}", agent.base, self.interpreter.name())),
      texts: said,
      interpreter: Rc::clone(&self.interpreter),
      pages: if before.is_some() { Pages::default() } else { self.log.pages(name)? },
      size: usize::try_from(saved.size).unwrap_or(0),
      clock: saved.clock,
      chance: agent.chance,
      past: self.log.past(name, saved.row, before)?,
    };
    Ok(Task::Open { agent: name.to_owned(), from })
  }

  /// Give an agent each text of furb that changed since it last ran, and name them.
  fn renew(&mut self, name: &str) -> Result<Vec<String>> {
    let model = &self.model(name).into_owned();
    let new = self.shipped.texts(&self.config, model)?;
    let Some(life) = self.agents.get(name) else { return Ok(Vec::new()) };
    let mut events = Vec::new();
    let kernel = life.texts.kernel != new.kernel;
    if kernel {
      events.push(json!(["furb", renewal(&new.kernel)]));
    }
    if kernel || life.texts.engine != new.engine {
      events.push(json!(["furb", new.engine]));
    }
    events.extend(new.kits.iter().filter(|kit| !life.texts.kits.contains(kit)).map(took));
    for old in life.texts.kits.iter().filter(|(kit, ..)| !self.config.runs(kit)) {
      match self.config.kit(&old.0).map(|kit| furb_config::run(&self.config, kit, model)).transpose()?.flatten() {
        None => events.push(json!(["kit", old.0, null])),
        Some(kit) if kit != *old => events.push(took(&kit)),
        Some(_) => {}
      }
    }
    for said in &events {
      self.give(name, said)?;
    }
    Ok(events.iter().filter_map(|said| said.get(usize::from(said.get(2).is_some()))).filter_map(Value::as_str).map(str::to_owned).collect())
  }

  /// Give an agent a text. What it runs on counts from here, so no text is given twice while it waits.
  fn give(&mut self, name: &str, said: &Value) -> Result<()> {
    let said = said.to_string();
    if let Some(life) = self.agents.get_mut(name) {
      life.texts.after(&said)?;
    }
    self.receive(name, Event { agent: name.to_owned(), said, ..Event::default() });
    Ok(())
  }

  /// Read the settings again when a file of them changed.
  fn look(&mut self) -> Result<()> {
    self.looked = now();
    self.check()?;
    if self.config.stale() {
      self.config = Arc::new(self.config.again(&self.shipped, &self.places, &self.known).kept(&self.shipped, &self.places));
      self.read += 1;
      self.turn()?;
    }
    Ok(())
  }

  /// Bring each change of a setting into the log, and to each agent that runs on it. A kit that was turned off leaves every agent.
  fn turn(&mut self) -> Result<()> {
    let agents: Vec<String> = self.agents.keys().cloned().collect();
    for (key, said) in self.config.changes(&mut self.known) {
      self.receive(MAIN, Event { agent: MAIN.to_owned(), said: said.to_string(), ..Event::default() });
      let Some(kit) = key.strip_prefix("kits.").and_then(|key| key.strip_suffix(".on")).filter(|kit| !self.config.runs(kit)) else { continue };
      for agent in &agents {
        if self.agents.get(agent).is_some_and(|life| life.texts.kits.iter().any(|(name, ..)| name == kit)) {
          self.give(agent, &json!(["kit", kit, null]))?;
        }
      }
    }
    for agent in &agents {
      self.renew(agent)?;
    }
    Ok(())
  }

  fn receive(&mut self, agent: &str, event: Event) {
    if let Some(life) = self.agents.get_mut(agent) {
      life.queue.push_back((event, 0));
    }
  }

  /// The end of a call, as its agent hears it.
  fn end(&mut self, call: &Name, got: Outcome<Value>, also: Option<Name>) {
    self.bring(call, got.map(|value| Got { value, seen: Vec::new() }), also);
  }

  /// The end of a call with the files whose text it brings, which its agent knows once it has heard it.
  fn bring(&mut self, call: &Name, got: Outcome<Got>, also: Option<Name>) {
    let (agent, name) = call;
    let (value, why, saw) = match got {
      Ok(Got { value, seen }) => (value, None, seen),
      Err(why) => (Value::Null, Some(why), Vec::new()),
    };
    let (said, key) = (said(&("done", name, value, why)), Some(format!("done {name}")));
    if self.agents.get(agent).is_some_and(|life| life.queue.iter().any(|(event, _)| event.key == key)) {
      return;
    }
    let settles = [Some(call.clone()), also].into_iter().flatten().collect();
    self.receive(agent, Event { agent: agent.clone(), key, said, settles, saw, client: None });
  }

  /// Tell who said an event that it is kept, with its place, or why it changes nothing.
  fn tell(&mut self, event: &Event, got: Outcome<(i64, i64)>) {
    if let Some((client, key)) = &event.client && let Some(one) = self.clients.get_mut(client) {
      match got {
        Ok((n, row)) => one.keep(key, n, row),
        Err(why) => one.refuse(key, &why),
      }
    }
  }

  /// Whether the log holds the event of this key already. Who says it again hears so, and that his key is taken when he says another thing.
  fn known(&mut self, event: &Event) -> Result<bool> {
    let Some(key) = &event.key else { return Ok(false) };
    if event.client.is_none() {
      return Ok(self.log.knows(&event.agent, key)?);
    }
    let got = self.log.place(&event.agent, key, |n, row, said| {
      if said == named(&event.said, row) { Ok((n, row)) } else { Err(format!("this key stands for another event already: {said:.200}")) }
    })?;
    let known = got.is_some();
    if let Some(got) = got {
      self.tell(event, got);
    }
    Ok(known)
  }

  /// The next event that an agent must hear, with how often its step was cut. One that the log holds, or whose calls all ended, brings nothing.
  fn next(&mut self, agent: &str) -> Result<Option<(Event, u8)>> {
    while let Some((event, cuts)) = self.agents.get_mut(agent).and_then(|life| life.queue.pop_front()) {
      if self.known(&event)? {
        continue;
      }
      if let Some(why) = self.denied(&event) {
        self.tell(&event, Err(why));
        continue;
      }
      if event.settles.is_empty() || event.settles.iter().any(|call| self.open.contains_key(call)) {
        return Ok(Some((event, cuts)));
      }
      self.tell(&event, Err("this question has its answer, or was taken back".to_owned()));
    }
    Ok(None)
  }

  /// Each agent that rests and has something to hear takes one step.
  fn due(&mut self) -> Result<Vec<Task>> {
    let now = now();
    if now >= self.looked + LOOK {
      self.look()?;
    }
    let (mut tasks, full) = (Vec::new(), self.disk.full.is_some());
    if !full {
      self.stream()?;
    }
    let rest: Vec<String> = self.agents.iter().filter(|(name, life)| !full && self.steps(name, life) && (!life.queue.is_empty() || life.clock.is_some_and(|due| due <= now))).map(|(name, _)| name.clone()).collect();
    for name in rest {
      let next = self.next(&name)?;
      let Some(life) = self.agents.get_mut(&name) else { continue };
      let (mut event, cuts) = match next {
        Some(next) => next,
        None if life.clock.is_some_and(|due| due <= now) => (Event { agent: name, said: said(&["tick"]), ..Event::default() }, 0),
        None => continue,
      };
      let (row, at) = (life.row + 1, now.max(life.at));
      if let Cow::Owned(said) = named(&event.said, row) {
        event.said = said;
      }
      (life.stepping, life.clock) = (cuts, None);
      if let Some(sandbox) = life.sandbox.take() {
        tasks.push(Task::Step { sandbox, step: Step { event, row, at } });
      }
    }
    self.presence()?;
    self.sends(&mut tasks)?;
    Ok(tasks)
  }

  /// Whether an agent can take a step now. One that goes back takes none until it is there.
  fn steps(&self, name: &str, life: &Life) -> bool {
    life.sandbox.is_some() && life.halted.is_none() && (life.lands() || self.leaving(name).is_none())
  }

  /// How long nothing can be due but what the loop waits for.
  fn rest(&self) -> Duration {
    if self.disk.full.is_some() {
      return Duration::from_secs_f64(LOOK);
    }
    let due = self.agents.iter().filter(|(name, life)| self.steps(name, life)).filter_map(|(_, life)| life.clock).fold(self.people.due(), f64::min);
    let (watched, works) = (self.clients.values().any(|one| one.caller.from.is_some()), self.open.values().any(|said| flows(said)));
    let writes = self.open.values().any(|said| kind(said) == "reply");
    Duration::from_secs_f64((due - now()).clamp(0.0, if writes || watched && works { 0.1 } else if watched || works { LOOK } else { 60.0 }))
  }

  fn took(&mut self, done: Done) -> Result<Vec<Task>> {
    match done {
      Done::Opened { agent, got } => Ok(self.woke(&agent, got)?.into_iter().collect()),
      Done::Stepped { step, .. } if !self.agents.contains_key(&step.event.agent) => {
        self.unheard(&step.event)?;
        Ok(Vec::new())
      }
      Done::Stepped { sandbox, step, said } => self.stepped(sandbox, step, said),
      Done::Laid { call, got: Ok(()), reply } if !self.log.stopped(&call.0, &call.1)? => Ok(vec![Task::Job { folder: self.job(&call), call, reply }]),
      Done::Laid { call, got, .. } => self.ended(call, got.map(|()| ended(Value::Null))),
      Done::Ended { call, got } => self.ended(call, got),
      Done::Planned { call, change } => {
        if !self.open.contains_key(&call) {
          return Ok(Vec::new());
        }
        let state = Written::Planned(change.path.clone(), change.before.clone(), change.after.clone());
        self.log.state(&call.0, &call.1, &serde_json::to_string(&state)?)?;
        Ok(vec![Task::Make { call, change }])
      }
      Done::Came { socket, stream } => {
        let mut tasks = vec![Task::Accept(socket)];
        if let Some(stream) = stream {
          self.came += 1;
          let stream = Rc::new(stream);
          self.clients.insert(self.came, Client::new(Rc::clone(&stream), self.people.owner()));
          tasks.push(Task::Receive { client: self.came, stream, rest: Vec::new() });
        }
        Ok(tasks)
      }
      Done::Heard { client, lines } => self.heard(client, lines),
      Done::Looked { client, key, got } => {
        let Some(one) = self.clients.get_mut(&client) else { return Ok(Vec::new()) };
        one.looks -= 1;
        match got {
          Ok((name, value)) => one.put(&json!({"seen": key, name: value})),
          Err(why) => one.refuse(&key, &why),
        }
        self.resume(client)
      }
      Done::Sent { client, well: true, bytes } => {
        if let Some(one) = self.clients.get_mut(&client) {
          one.sent(bytes);
        }
        self.resume(client)
      }
      Done::Sent { client, .. } => {
        self.clients.remove(&client);
        Ok(Vec::new())
      }
    }
  }

  /// A sandbox is open. When it cannot open, its agent stands still and says why, and one that was not created yet is not begun.
  fn woke(&mut self, agent: &str, got: Result<Opened>) -> Result<Option<Task>> {
    match (got, self.agents.get_mut(agent)) {
      (Err(why), Some(life)) if life.lands() => return self.stays(agent, &format!("that moment does not open again: {why}")).map(Some),
      (Ok(Opened { sandbox, prints, clock }), Some(life)) => (life.sandbox, life.prints, life.clock) = (Some(sandbox), prints, clock),
      (Err(why), Some(_)) if self.log.knows(agent, "created")? => self.halt(agent, &why.to_string()),
      (Err(why), Some(_)) => self.created(agent, Err(why.to_string()))?,
      (_, None) => {}
    }
    self.rehistory(agent)
  }

  /// The world ended a call. Its agent hears so, unless it gave the call up.
  fn ended(&mut self, call: Name, got: Outcome<Got>) -> Result<Vec<Task>> {
    if self.open.get(&call).is_some_and(|said| kind(said) == "config") {
      self.look()?;
    }
    let agent = call.0.clone();
    if self.log.stopped(&call.0, &call.1)? {
      if let Ok(got) = got {
        self.log.stop(&call, &said(&("done", &call.1, got.value)))?;
      }
      self.settle(&[call])?;
    } else if self.open.contains_key(&call) {
      self.bring(&call, got, None);
    }
    Ok(self.rehistory(&agent)?.into_iter().collect())
  }

  /// Whether each open ask of an agent waits for something that can come: a call that is open after this step, or a moment. A step that
  /// leaves one with nothing would leave it silent for ever, so it is undone.
  fn lives<'a>(&self, step: &Step, said: Said<'a>) -> Result<(Said<'a>, Vec<&'a RawValue>), Stopped> {
    let raised = |why: serde_json::Error| Stopped::Raised(why.to_string());
    let calls: Vec<&RawValue> = serde_json::from_str(said.calls.get()).map_err(raised)?;
    let waits: BTreeMap<Word, Vec<Word>> = serde_json::from_str(said.waits.get()).map_err(raised)?;
    let new = |name: &str| calls.iter().zip(step.row + 1..).any(|(call, row)| name.strip_prefix(kind(call.get())).is_some_and(|n| n.parse() == Ok(row)));
    let open = |name: &str| {
      let call = (step.event.agent.clone(), name.to_owned());
      self.open.contains_key(&call) && !step.event.settles.contains(&call)
    };
    let comes = |Word(name): &Word| name == "clock" && said.clock.is_some() || new(name) || open(name);
    if let Some((Word(ask), names)) = waits.iter().find(|(_, names)| names.is_empty() || !names.iter().all(comes)) {
      let names: Vec<&str> = names.iter().map(|Word(name)| &**name).collect();
      return Err(Stopped::Raised(format!("{ask} would wait for ever, since nothing that is open brings {names:?}")));
    }
    Ok((said, calls))
  }

  fn stepped(&mut self, sandbox: Box<Sandbox>, step: Step, done: Result<(), Stopped>) -> Result<Vec<Task>> {
    let (said, says) = match done.and_then(|()| sandbox.said()).and_then(|said| self.lives(&step, said)) {
      Ok(said) => said,
      Err(why) => {
        drop(sandbox);
        return self.undo(step, why);
      }
    };
    self.disk.stands()?;
    let (event, clock, waits) = (&step.event, said.clock, said.waits.get());
    let lines: Vec<Option<Word>> = said.lines.map_or_else(|| Ok(Vec::new()), |lines| serde_json::from_str(lines.get()))?;
    let asked = says.iter().enumerate().map(|(at, call)| furb_log::Call { said: call.get(), line: lines.get(at).and_then(Option::as_ref).map(|Word(line)| &**line) });
    let (calls, count) = (self.log.record(&step, asked, waits)?, says.len());
    if self.waits.get(&event.agent).is_none_or(|old| old.now != waits) {
      note(&mut self.waits, (&event.agent, waits.to_owned()), &mut self.news);
    }
    if let Some(can) = says.iter().rev().find(|call| kind(call.get()) == "commands") {
      let (_, _, can): (String, Value, Value) = serde_json::from_str(can.get())?;
      note(&mut self.commands, (&event.agent, can), &mut self.news);
    }
    let works = matches!(kind(&event.said), "created" | "done" | "set" | "back") || says.iter().any(|call| kind(call.get()) == "reply");
    let another = works && self.know(&event.agent)?;
    for call in &event.settles {
      self.open.remove(call);
    }
    if let Some(life) = self.agents.get_mut(&event.agent) {
      life.row = step.row + i64::try_from(count).unwrap_or(0);
      (life.at, life.clock, life.sandbox) = (step.at, clock, Some(sandbox));
      // After a going back no page stands in the log, so a start would play all of its past again.
      life.since = if kind(&event.said) == "back" { EVERY } else { life.since + 1 };
      if life.since >= EVERY {
        self.save(&event.agent)?;
      }
    }
    self.known(event)?;
    if another {
      self.renew(&event.agent)?;
    }
    if let begun @ ("command" | "ask") = kind(&event.said) && self.denied(event).is_some() {
      self.receive(&event.agent, Event { agent: event.agent.clone(), said: json!(["stop", format!("{begun}{}", step.row)]).to_string(), ..Event::default() });
    }
    let mut tasks = Vec::new();
    for call in calls {
      tasks.extend(self.start(call)?);
    }
    self.dropped(&event.agent)?;
    if kind(&event.said) == "created" {
      self.created(&event.agent, Ok(()))?;
    }
    Ok(tasks)
  }

  /// Why a command cannot go to an agent. It is looked at before the log holds it, so a secret that stands in it is never kept.
  fn refuses(&self, agent: &str, line: &str) -> Option<String> {
    let known = self.commands.get(agent).and_then(|can| can.now.as_array());
    let names: Vec<&str> = known.into_iter().flatten().filter_map(|one| one.get("name")?.as_str()).collect();
    let (name, rest) = line.strip_prefix('/').unwrap_or(line).split_once(char::is_whitespace).unwrap_or((line.strip_prefix('/').unwrap_or(line), ""));
    // An agent that has not told its commands yet, as one that is only being created, answers for itself.
    if !names.is_empty() && !names.contains(&name) {
      return Some(format!("no command has the name /{name}{}", near(name, names.into_iter())));
    }
    let mut words = rest.split_whitespace().filter(|word| !word.starts_with("place=")).map(|word| ["key=", "value="].iter().find_map(|name| word.strip_prefix(name)).unwrap_or(word));
    let (key, value) = (words.next()?, words.collect::<Vec<_>>().join(" "));
    if name == "config" && !value.is_empty() { self.config.wants(key, &json!(value)).err() } else { None }
  }

  /// An ask that its agent took away with no answer, since a person stopped it or its step was cut, ends for who asked it. The log says so
  /// at any moment: the agent heard the ask, and no longer names what it waits for.
  fn dropped(&mut self, agent: &str) -> Result<()> {
    let mut asked = self.open.iter().filter(|(_, said)| kind(said) == "ask").peekable();
    if asked.peek().is_none() {
      return Ok(());
    }
    let waits: BTreeMap<String, &RawValue> = serde_json::from_str(self.waits.get(agent).map_or("{}", |waits| &waits.now))?;
    let mut gone = Vec::new();
    for (call, _) in asked.filter(|(call, said)| !waits.contains_key(id(call, agent).as_ref()) && matches!(Call::of(said), Ok(Call::Ask(one)) if one.to == agent)) {
      if self.log.knows(agent, &heard(call))? {
        gone.push(call.clone());
      }
    }
    for call in gone {
      self.end(&call, Err(format!("{agent} was told to stop this ask before it had an answer")), None);
    }
    Ok(())
  }

  /// Keep the pages of a sandbox that differ from those that stand.
  fn save(&mut self, name: &str) -> Result<()> {
    let Some(life) = self.agents.get_mut(name) else { return Ok(()) };
    let Some(sandbox) = &life.sandbox else { return Ok(()) };
    let memory = sandbox.memory();
    let new = prints(memory);
    let changed = memory.chunks(PAGE).enumerate().filter(|(at, _)| life.prints.get(*at) != new.get(*at));
    self.log.save(name, &Saved { row: life.row, size: i64::try_from(memory.len()).unwrap_or(i64::MAX), clock: life.clock }, changed)?;
    (life.prints, life.since) = (new, 0);
    Ok(())
  }

  /// A step that was cut changed nothing. First the program that ran is stopped and the same event comes again. Then the event comes as a
  /// fault. Then each program is let go, with none of its code run, and then what the kits run too. Only an agent that cannot step after all
  /// that stands still.
  /// The window shows each cut, and the agent reads of it. An answer of a person that is no value of its type raises, so it ends here: he
  /// hears why, and the question stays open.
  fn undo(&mut self, step: Step, why: Stopped) -> Result<Vec<Task>> {
    let (program, why, told) = match why {
      Stopped::Cut { program, why } => {
        let told = format!("{} computed too long or grew too large, so its step was undone: {why}. A step computes for a few seconds at most: do more in a command, such as python3, or in parts with await asyncio.sleep(0.01) between them", if program.is_empty() { "furb" } else { &program });
        (program, why, told)
      }
      Stopped::Raised(why) => {
        let told = format!("furb failed at a step, so it was undone: {}", why.lines().last().unwrap_or_default());
        (String::new(), why, told)
      }
    };
    self.log.record_undone(&step, &why)?;
    let event = step.event;
    let agent = event.agent.clone();
    if kind(&event.said) == "back" {
      if let Some(life) = self.agents.get_mut(&agent) {
        life.queue.push_front((event, 0));
      }
      return Ok(vec![self.stays(&agent, &told)?]);
    }
    let last = why.lines().last().unwrap_or_default();
    if kind(&event.said) == "created" && self.log.maker(&agent)?.is_some() {
      self.created(&agent, Err(format!("this agent could not begin: {last}")))?;
      return Ok(Vec::new());
    }
    let task = self.wake(&agent, None)?;
    if kind(&event.said) == "answered" && last.starts_with("furb.Refused: ") {
      self.tell(&event, Err(last.split_once(": ").map_or(last, |(_, why)| why).to_owned()));
      return Ok(vec![task]);
    }
    let cuts = self.agents.get(&agent).map_or(0, |life| life.stepping);
    if cuts > 3 {
      self.tell(&event, Err(told));
      self.halt(&agent, &format!("{why}\n/back {} goes on without it", step.row));
      return Ok(Vec::new());
    }
    let next = self.again(event, &Undone { row: step.row, cuts, program, told })?;
    if let Some(life) = self.agents.get_mut(&agent) {
      for one in next.into_iter().rev() {
        life.queue.push_front(one);
      }
    }
    Ok(vec![task])
  }

  /// What an agent hears after a step that was cut.
  fn again(&mut self, mut event: Event, Undone { row, cuts, program, told }: &Undone) -> Result<Vec<(Event, u8)>> {
    let undone = |which: Value| json!(["undone", told, which]).to_string();
    let agent = event.agent.clone();
    let first = |said| Event { agent: agent.clone(), said, ..Event::default() };
    let words: Vec<Value> = serde_json::from_str(&event.said)?;
    Ok(match (cuts, kind(&event.said)) {
      (_, "undone") => {
        event.said = undone(if *cuts == 3 { json!(true) } else { Value::Null });
        vec![(event, (*cuts).max(2) + 1)]
      }
      (0, "command") => {
        event.said = Value::Array(words.into_iter().chain([json!(told)]).collect()).to_string();
        vec![(event, 2)]
      }
      (0, _) if !program.is_empty() => vec![(first(undone(json!(program))), 1), (event, 1)],
      (0 | 1, said) => {
        event.said = match said {
          "done" => json!(["done", words.get(1), null, told]).to_string(),
          "answered" => json!(["done", words.get(2), null, told]).to_string(),
          _ => undone(json!("")),
        };
        event.saw.clear();  // the fault comes in the place of what the call brought
        if event.client.is_some() {
          self.tell(&event, Err(told.to_owned()));
          (event.key, event.client) = (None, None);
        }
        vec![(event, 2)]
      }
      (3, _) => vec![(first(undone(json!(true))), 4), (event, 4)],
      _ => {
        // The fault did not help, so it was not the event: it comes as it was, unless a person was told already that it is undone.
        if event.key.is_some() {
          event.said = self.log.said(&agent, row - 1)?;
        }
        vec![(first(undone(Value::Null)), 3), (event, 3)]
      }
    })
  }

  /// Tell each person whose words still wait for an agent why it does not take them. What furb itself brings waits on.
  fn refuse(&mut self, agent: &str, why: &str) {
    let Some(life) = self.agents.get_mut(agent) else { return };
    let (waits, rest): (VecDeque<_>, VecDeque<_>) = mem::take(&mut life.queue).into_iter().partition(|(event, _)| event.client.is_some());
    life.queue = rest;
    for (event, _) in waits {
      self.tell(&event, Err(why.to_owned()));
    }
  }

  /// An agent that cannot go on stands still and says why, also to each person whose words still wait for it.
  fn halt(&mut self, agent: &str, why: &str) {
    let Some(life) = self.agents.get_mut(agent) else { return };
    life.halted = Some(why.to_owned());
    self.refuse(agent, &format!("{agent} cannot go on: {why}"));
    // Another agent that waits for its answer decides itself what to do, since a new build can bring this one back.
    let asks: Vec<(Name, String)> = self.open.iter().filter(|(which, said)| which.0 != agent && matches!(Call::of(said), Ok(Call::Ask(one)) if one.to == agent)).map(|(which, said)| (which.clone(), call::by(said).unwrap_or_default())).collect();
    for ((asker, name), by) in asks {
      let said = json!(["message", agent, by, name, format!("{agent} cannot go on: {why}")]).to_string();
      self.receive(&asker, Event { agent: asker.clone(), key: Some(format!("halted {agent} {name}")), said, ..Event::default() });
    }
  }

  /// Do what a call asks. The log holds it already, so a kill here loses nothing: the next start comes through here again.
  fn start(&mut self, open: Open) -> Result<Option<Task>> {
    let Open { agent, name, said, state } = open;
    let asked = Call::of(&said);
    let call: Name = (agent, name);
    self.open.insert(call.clone(), said);
    let places = Arc::clone(&self.places);
    match asked {
      Err(why) => self.end(&call, Err(why), None),
      // The log is the truth of a stop, and the mark in the folder is only its trace, which a kill can keep from being written.
      Ok(Call::Bash(_) | Call::Reply(_)) if state.as_deref() == Some(STOP) => {
        let folder = self.job(&call);
        if folder.exists() {
          job::stop(&folder).map_err(Fault::at(&folder))?;
          return Ok(Some(Task::Job { call, folder, reply: false }));
        }
        self.settle(&[call])?;
      }
      Ok(Call::Bash(one)) => {
        let spec = Spec { program: ["bash", "-o", "pipefail", "-c", &one.command].map(str::to_owned).to_vec(), cwd: places.real(".", &one.cwd), env: Vec::new(), timeout: one.timeout, apart: false };
        let folder = self.job(&call);
        if folder.exists() {
          return Ok(Some(Task::Job { call, folder, reply: false }));
        }
        return Ok(Some(Task::Lay { call, folder, made: Made { spec, files: vec![("stdin", one.stdin.into_bytes())] }, reply: false }));
      }
      Ok(Call::Reply(one)) => return self.ask(call, one),
      Ok(Call::FirstPrograms(one)) => self.end(&call, Ok(json!([one.code, 0])), None),
      Ok(one @ (Call::Agents(_) | Call::Retire(_) | Call::People(_) | Call::Allow(_))) => self.whole(&call, &one)?,
      Ok(Call::Read(one)) if one.path.starts_with("agent:") => self.look_back(&call, one.path.trim_start_matches("agent:"))?,
      Ok(Call::Read(one)) => return Ok(Some(Task::Read { call, places, path: one.path, cwd: one.cwd })),
      Ok(Call::Files(wanted)) => return Ok(Some(Task::Files { call, places, wanted: wanted.into() })),
      Ok(Call::Write(one)) => return Ok(Some(self.plan(call, one, state)?)),
      Ok(Call::Ask(one)) if state.as_deref() == Some(STOP) => {
        if self.agents.contains_key(&one.to) {
          self.pass(&call, &one);
        }
        self.recall(call, &one.to)?;
      }
      Ok(Call::Ask(one)) => self.pass(&call, &one),
      Ok(Call::Answer(one)) => self.answer(call, &one)?,
      Ok(Call::Stop(one)) => self.stop(call, &one.id)?,
      Ok(Call::Say(one)) => self.says(call, &one)?,
      Ok(Call::Agent(one)) => return self.agent(&call, &one, state),
      Ok(Call::Back(one)) => return self.goes(&call, one.to),
      Ok(Call::Take(one)) => self.take(&call, &one.name)?,
      Ok(Call::Model(one)) => self.end(&call, self.config.takes(&one.name).map(|()| json!(one.name)), None),
      Ok(Call::Setting(one)) => return self.set(call, one),
      Ok(Call::Cost(_)) => {
        let (told, model) = (self.log.cost()?, self.model(&call.0).into_owned());
        return Ok(Some(Task::Cost { call, told, config: Arc::clone(&self.config), places, model }));
      }
      Ok(Call::Reload(_)) => self.reload(&call)?,
    }
    Ok(None)
  }

  /// Tell a setting, or lay the task that changes it.
  fn set(&mut self, call: Name, one: call::Setting) -> Result<Option<Task>> {
    // A kit or a file that a command made just now counts already.
    self.look()?;
    if one.value.is_null() || one.value == "" {
      self.end(&call, self.config.told(&one.key).map(|told| json!(told)), None);
      return Ok(None);
    }
    Ok(Some(Task::Set { call, config: Arc::clone(&self.config), shipped: self.shipped.clone(), places: Arc::clone(&self.places), wish: one.into() }))
  }

  /// Bring each agent what changed in its texts and its settings, and say what that was.
  fn reload(&mut self, call: &Name) -> Result<()> {
    self.look()?;
    let mut changed = BTreeSet::new();
    for agent in self.agents.keys().cloned().collect::<Vec<String>>() {
      changed.extend(self.renew(&agent)?);
    }
    let told = changed.into_iter().collect::<Vec<_>>().join(", ");
    self.end(call, Ok(json!(if told.is_empty() { "nothing changed".to_owned() } else { format!("now anew: {told}") })), None);
    Ok(())
  }

  /// Words of an agent to another one, in the name of the client whose command said them, when it was one.
  fn says(&mut self, call: Name, one: &call::Say) -> Result<()> {
    if one.to == call.0 || !self.agents.contains_key(&one.to) {
      return self.settle(&[call]);
    }
    let who = self.author(&call)?.unwrap_or_else(|| call.0.clone());
    let said = json!(["message", who, "", one.about, one.text]).to_string();
    self.receive(&one.to, Event { agent: one.to.clone(), key: Some(format!("{}.{}", call.0, call.1)), said, settles: vec![call], ..Event::default() });
    Ok(())
  }

  /// A change of a file. It replaces the text that it was made from and no other, whoever else writes there at that moment.
  fn plan(&mut self, call: Name, new: call::Write, state: Option<String>) -> Result<Task> {
    let real = self.places.real(&new.cwd, &new.path);
    let (basis, was) = match (state.map(|state| serde_json::from_str(&state)).transpose()?, new.base.clone()) {
      (Some(Written::Planned(path, before, after)), _) => (Basis::Seen(before.clone()), Some((path, before, after))),
      (Some(Written::Seen(seen)), _) => (Basis::Seen(seen), None),
      (None, Some(base)) => (Basis::Made(base), None),
      (None, None) => {
        let seen = self.log.seen(&call.0, &real.display().to_string())?;
        self.log.state(&call.0, &call.1, &serde_json::to_string(&Written::Seen(seen.clone()))?)?;
        (Basis::Seen(seen), None)
      }
    };
    Ok(Task::Plan { call, real, new, basis, was })
  }

  fn job(&self, call: &Name) -> PathBuf {
    place(&self.folder, call)
  }

  fn settle(&mut self, calls: &[Name]) -> Result<()> {
    for call in calls {
      self.open.remove(call);
    }
    Ok(self.log.settle(calls)?)
  }

  /// Ask a model. The turns that it read before stand at the start, byte for byte, so its provider can find them in its cache.
  fn ask(&mut self, call: Name, one: call::Reply) -> Result<Option<Task>> {
    let folder = self.job(&call);
    let Some(life) = self.agents.get_mut(&call.0) else { return Ok(None) };
    if folder.exists() {
      return Ok(Some(Task::Job { call, folder, reply: true }));
    }
    life.sent.truncate(one.same);
    let same = life.sent.len();
    life.sent.extend(one.new);
    let Some(kit) = self.config.running().find(|kit| kit.answers(&one.model)) else {
      self.end(&call, Err(format!("no kit that is on answers for the model {}", one.model)), None);
      return Ok(None);
    };
    let system = self.shipped.system(&self.config, &life.texts)?;
    let ask = json!({"model": one.model, "system": system, "history": life.sent, "same": same, "agent": call.0, "folder": self.places.folder, "settings": self.config.given(kit, &one.model)}).to_string();
    let spec = Spec { program: vec![kit.folder.join(&kit.program).display().to_string()], cwd: folder.clone(), env: Vec::new(), timeout: None, apart: true };
    Ok(Some(Task::Lay { call, folder, made: Made { spec, files: vec![("ask.json", ask.into_bytes())] }, reply: true }))
  }

  /// Give an agent a kit that it asks for, with those that this one needs.
  fn take(&mut self, call: &Name, name: &str) -> Result<()> {
    let (mut names, mut runs, mut at) = (vec![name.to_owned()], Vec::new(), 0);
    while let Some(name) = names.get(at).cloned() {
      let kit = match self.config.wanted(&name) {
        Ok(kit) => kit,
        Err(why) => {
          self.end(call, Err(why), None);
          return Ok(());
        }
      };
      runs.extend(furb_config::run(&self.config, kit, &self.model(&call.0))?);
      for need in &kit.needs {
        if !names.contains(need) {
          names.push(need.clone());
        }
      }
      at += 1;
    }
    if runs.is_empty() {
      self.end(call, Err(format!("the kit {name} brings nothing for an agent")), None);
      return Ok(());
    }
    for run in runs.iter().rev() {
      if self.agents.get(&call.0).is_some_and(|life| !life.texts.kits.contains(run)) {
        self.give(&call.0, &took(run))?;
      }
    }
    self.end(call, Ok(json!(true)), None);
    Ok(())
  }

  /// Bring an ask to the agent that must answer it. An ask to a person waits in the log until one answers.
  fn pass(&mut self, call: &Name, one: &call::Ask) {
    let to = &one.to;
    if to.starts_with('@') {
      if let Err(why) = if to == "@people" { Ok(()) } else { self.people.known(to) } {
        self.end(call, Err(why), None);
      }
      return;
    }
    if self.agents.contains_key(to) {
      let said = json!(["ask", id(call, to), one.answer_type, one.text, one.first_programs]).to_string();
      self.receive(to, Event { agent: to.clone(), key: Some(heard(call)), said, ..Event::default() });
    } else {
      self.end(call, Err(format!("no agent is named {to}")), None);
    }
  }

  /// The call that an ask answers, by the name that its reader knows. An ask of a person answers none.
  fn asker(&self, agent: &str, id: &str) -> Option<Name> {
    let call = id.split_once('.').map_or_else(|| (agent.to_owned(), id.to_owned()), |(asker, name)| (asker.to_owned(), name.to_owned()));
    self.open.contains_key(&call).then_some(call)
  }

  fn answer(&mut self, call: Name, one: &call::Answer) -> Result<()> {
    match self.asker(&call.0, &one.id) {
      // Who took his question back hears no answer to it.
      Some(asker) if !self.log.stopped(&asker.0, &asker.1)? => self.end(&asker, one.why.clone().map_or_else(|| Ok(one.value.clone()), Err), Some(call)),
      _ => self.settle(&[call])?,
    }
    Ok(())
  }

  fn stop(&mut self, call: Name, name: &str) -> Result<()> {
    self.leave((call.0.clone(), name.to_owned()))?;
    self.settle(&[call])
  }

  /// End a call that its agent gave up. A job stays open until nothing of it runs, and one that has no folder yet never starts. An ask to
  /// another agent stays open until that one has heard of the stop.
  fn leave(&mut self, which: Name) -> Result<()> {
    match self.open.get(&which).map(|said| Call::of(said)) {
      Some(Ok(Call::Bash(_) | Call::Reply(_))) => {
        let folder = self.job(&which);
        self.log.state(&which.0, &which.1, STOP)?;
        job::stop(&folder).map_err(Fault::at(&folder))
      }
      // A creation goes to its end, since an agent that is not created yet cannot stand alone.
      Some(Ok(Call::Agent(_))) => Ok(()),
      Some(Ok(Call::Ask(one))) => {
        self.log.state(&which.0, &which.1, STOP)?;
        self.recall(which, &one.to)
      }
      _ => self.settle(&[which]),
    }
  }

  /// Take an ask back from the agent that was asked. Only the step in which that agent hears so ends the call, so no kill loses the stop.
  fn recall(&mut self, which: Name, to: &str) -> Result<()> {
    if !self.agents.contains_key(to) {
      return self.settle(&[which]);
    }
    let name = id(&which, to);
    self.receive(to, Event { agent: to.to_owned(), key: Some(format!("stop {name}")), said: json!(["stop", name]).to_string(), settles: vec![which], ..Event::default() });
    Ok(())
  }

  /// A new agent, fresh or a copy of another one.
  fn agent(&mut self, call: &Name, one: &call::Agent, state: Option<String>) -> Result<Option<Task>> {
    // `main@212` is main as it was before the event of its row 212.
    let (source, row) = one.source.split_once('@').map_or((one.source.as_str(), None), |(source, row)| (source, Some(row)));
    if !source.is_empty() && !self.agents.contains_key(source) {
      self.end(call, Err(format!("no agent is named {source}")), None);
      return Ok(None);
    }
    let before = row.map(|row| row.parse().ok().map_or(Ok(None), |row| self.log.moment(source, row))).transpose()?.flatten();
    if row.is_some() && before.is_none() {
      self.end(call, Err(format!("{} names no moment that a copy can begin from", one.source)), None);
      return Ok(None);
    }
    let copy = (!source.is_empty()).then_some((source, before));
    let name = if let Some(name) = state {
      name
    } else {
      let plain: String = one.name.chars().map(|c| if c.is_alphanumeric() { c } else { '-' }).collect();
      let (mut name, mut n) = (plain.clone(), 1);
      while name.is_empty() || self.log.named(&name)? {
        n += 1;
        name = format!("{plain}{n}");
      }
      name
    };
    self.log.state(&call.0, &call.1, &name)?;
    let mut task = None;
    if !self.agents.contains_key(&name) {
      self.create(&name, copy)?;
      task = Some(self.wake(&name, None)?);
    }
    if self.log.knows(&name, "created")? {
      self.end(call, Ok(json!(name)), None);
    } else if let Some(life) = self.agents.get_mut(&name) {
      // Nothing comes before it: a copy that hears another event first goes on as its source.
      let mut given = one.given.as_object().cloned().unwrap_or_default();
      given.insert("by".to_owned(), json!(call.0));
      life.queue.push_front((Event { agent: name.clone(), key: Some("created".to_owned()), said: json!(["created", name, one.model, given]).to_string(), ..Event::default() }, 0));
    }
    Ok(task)
  }

  /// An agent is created once its first step stands in the log. Until then the call that asks for it stays open, so a start after a kill begins
  /// the creation again. A creation that fails leaves no agent, and who asked hears why. The main agent is asked for by nobody.
  fn created(&mut self, name: &str, got: Outcome<()>) -> Result<()> {
    let Some(call) = self.log.maker(name)? else {
      if let Err(why) = got {
        self.halt(name, &why);
      }
      return Ok(());
    };
    if got.is_err() {
      self.agents.remove(name);
      self.log.take_back(name)?;
    }
    if !self.agents.contains_key(&call.0) {
      return self.settle(&[call]);
    }
    self.end(&call, got.map(|()| json!(name)), None);
    Ok(())
  }

  /// What a person says to an agent goes in once, or he hears why not.
  fn takes(&mut self, event: Event, command: Option<&str>) -> Result<Option<Task>> {
    if let Some(line) = command && self.ordered(&event, line)? {
      return Ok(None);
    }
    // An agent that cannot go on runs no command, so the one that sends it back is done for it.
    let back = command.and_then(|line| line.strip_prefix("/back ")?.trim().parse().ok());
    let agent = event.agent.clone();
    let still = match self.agents.get(&agent) {
      None => Some(format!("no agent is named {agent}")),
      Some(life) => life.halted.as_ref().filter(|_| back.is_none()).map(|why| format!("{agent} cannot go on: {why}")),
    };
    if still.is_none() && self.known(&event)? {
      return Ok(None);
    }
    if let Some(row) = back && let Some(life) = self.agents.get_mut(&agent) && life.halted.is_some() {
      life.freed = Some((row, event));
      return self.rehistory(&agent);
    }
    match still.or_else(|| self.refuses(&agent, command?)) {
      Some(why) => self.tell(&event, Err(why)),
      None => self.receive(&agent, event),
    }
    Ok(None)
  }

  /// Take the lines that waited until a client had read.
  fn resume(&mut self, client: u64) -> Result<Vec<Task>> {
    let held = self.clients.get_mut(&client).and_then(|one| one.held.take());
    held.map_or(Ok(Vec::new()), |lines| self.heard(client, Some(lines)))
  }

  /// What a client asked, line by line.
  fn heard(&mut self, client: u64, lines: Option<(usize, Vec<u8>)>) -> Result<Vec<Task>> {
    let Some((end, mut text)) = lines else {
      self.clients.remove(&client);
      return Ok(Vec::new());
    };
    let (mut tasks, mut read) = (Vec::new(), 0);
    for line in text.get(..end).unwrap_or_default().split_inclusive(|byte| *byte == b'\n') {
      if self.clients.get(&client).is_none_or(Client::full) {
        break;
      }
      read += line.len();
      self.hear(client, &String::from_utf8_lossy(line), &mut tasks)?;
    }
    text.drain(..read);
    if let Some(one) = self.clients.get_mut(&client) {
      if read < end {
        one.held = Some((end - read, text));
      } else {
        tasks.push(Task::Receive { client, stream: Rc::clone(&one.stream), rest: text });
      }
    }
    Ok(tasks)
  }

  /// One line of a client.
  fn hear(&mut self, client: u64, line: &str, tasks: &mut Vec<Task>) -> Result<()> {
    let Some(one) = self.clients.get_mut(&client) else { return Ok(()) };
    if one.caller.stage == Stage::Ends {
      return Ok(());
    }
    one.spoke = now();
    let (to, key, said, command, settles) = match one.caller.asked(line, self.people.may(&one.caller.who), self.people.owner()) {
      Ok(Asked::Login(name)) => {
        one.login(&name, &self.people);
        return Ok(());
      }
      Ok(Asked::Nothing) => return Ok(()),
      Ok(Asked::Look { key, look }) => {
        one.looks += 1;
        tasks.push(Task::Look { client, key, places: Arc::clone(&self.places), config: Arc::clone(&self.config), look });
        return Ok(());
      }
      Ok(Asked::Older { before, most }) => {
        self.log.older(before, most, &mut one.said)?;
        return Ok(());
      }
      Ok(Asked::Event { to, key, said, command }) => (to.into_owned(), key, said, command, Vec::new()),
      Ok(Asked::Answer { to, name, key, value }) => match self.log.question(&to, &name)?.map(|said| Call::of(&said)) {
        Some(Ok(Call::Ask(asked))) if asked.to == "@people" || asked.to == one.caller.who => {
          let (said, to) = (said(&("answered", &one.caller.who, &name, value, asked.answer_type)), to.into_owned());
          (to.clone(), key, said, None, vec![(to, name.into_owned())])
        }
        Some(Ok(Call::Ask(asked))) => {
          one.refuse(&key, &format!("{} must answer this, and not {}", asked.to, one.caller.who));
          return Ok(());
        }
        _ => {
          one.refuse(&key, &format!("{to} asked nobody by the name {name}"));
          return Ok(());
        }
      },
      Err(Refused { key, why }) => {
        one.refuse(&key, &why);
        return Ok(());
      }
    };
    if let Some(why) = &self.disk.full {
      one.refuse(&key, why);
      return Ok(());
    }
    // The key names the person too, so nobody takes the key of another or one of furb.
    let event = Event { agent: to, key: Some(format!("{} {key}", one.caller.who)), said, settles, client: Some((client, key.into_owned())), ..Event::default() };
    tasks.extend(self.takes(event, command.as_deref())?);
    Ok(())
  }

  /// What each client has not read yet. The log is the only queue, so a slow client costs no memory.
  fn sends(&mut self, tasks: &mut Vec<Task>) -> Result<()> {
    let halted: Vec<(String, String)> = self.agents.iter().filter_map(|(name, life)| self.disk.full.as_ref().or(life.halted.as_ref()).map(|why| (name.clone(), why.clone()))).collect();
    for (id, client) in &mut self.clients {
      if client.sending {
        continue;
      }
      let mut bytes = mem::take(&mut client.said);
      if let (Some(from), Some(last)) = (client.caller.from, client.caller.last.take()) {
        client.caller.from = Some(from.max(self.log.head()?.saturating_sub(last)));
        self.log.open_entries(&mut bytes)?;
      }
      if let Some(from) = client.caller.from {
        client.caller.from = Some(self.log.entries(from, 500, &mut bytes)?);
        for (agent, waits) in self.waits.iter().filter(|(_, waits)| waits.n > client.heard) {
          line(&mut bytes, &One("waits", One(agent, serde_json::from_str::<&RawValue>(&waits.now)?)));
        }
        for (agent, can) in self.commands.iter().filter(|(_, can)| can.n > client.heard) {
          line(&mut bytes, &One("commands", One(agent, &can.now)));
        }
        if client.config != self.read {
          line(&mut bytes, &json!({"config": self.config.said()}));
          client.config = self.read;
        }
        client.flows.retain(|call, _| self.open.contains_key(call));
        for (call, _) in self.open.iter().filter(|(_, said)| flows(said)) {
          let from = client.flows.entry(call.clone()).or_default();
          if let Some((text, upto)) = job::more(&place(&self.folder, call).join("out"), *from) {
            *from = upto;
            line(&mut bytes, &One("flow", (&call.0, &call.1, text)));
          }
        }
        for (agent, works) in self.works.iter().filter(|(_, works)| works.n > client.heard && (client.heard > 0 || works.now != GONE)) {
          line(&mut bytes, &One("agents", One(agent, serde_json::from_str::<&RawValue>(&works.now)?)));
        }
        client.heard = self.news;
        if client.halted != halted {
          line(&mut bytes, &json!({"halted": halted}));
          client.halted.clone_from(&halted);
        }
      }
      let last = client.caller.stage == Stage::Ends;
      if bytes.is_empty() && !last {
        client.said = bytes;
        continue;
      }
      client.sending = true;
      tasks.push(Task::Send { client: *id, stream: Rc::clone(&client.stream), bytes, last });
    }
    Ok(())
  }
}

/// Ready once the process that started this daemon is gone, which the end of stdin says. A daemon that serves more than one run never is.
async fn left(once: bool) -> Result<()> {
  if !once {
    return pending().await;
  }
  apart(|| io::copy(&mut io::stdin().lock(), &mut io::sink()).map_err(|why| format!("stdin: {why}"))).await.map(drop).map_err(Fault::Refused)
}

/// Live until the store fails, or, for the daemon of one run, until the process that started it is gone. A kill at any moment ends it as
/// well as anything else does.
pub(crate) async fn live(mut session: Session, socket: UnixListener, once: bool) -> Result<()> {
  let mut work = Pool::new();
  work.push(run(Task::Accept(Rc::new(socket))));
  for task in session.begin()? {
    work.push(run(task));
  }
  let mut gone = pin!(left(once).fuse());
  loop {
    for task in session.due()? {
      work.push(run(task));
    }
    let done = select_biased! {
      end = gone => return end,
      done = work.next().fuse() => Some(done),
      () = sleep(session.rest()).fuse() => None,
    };
    if let Some(done) = done {
      for task in session.took(done)? {
        work.push(run(task));
      }
    }
  }
}
