//! session: one thread owns a session whole. Its loop takes one thing that ended at a time, keeps it in the log, and starts what follows.
//! All that waits or computes is a future of that loop, so no lock and no queue between threads stands on the way of a step.
use crate::{
  act::{self, Act},
  config::{Config, Known, near},
  door::{self, Asked, Client},
  fault::{Fault, Result},
  look::{self, Look},
  shipped::{self, Run, Shipped, Texts, renewal},
};
use compio::{net::{UnixListener, UnixStream}, runtime::spawn_blocking, time::sleep};
use furb_machine::files::{self, Answer, Basis, Change, Got, Places, Wanted};
use furb_agent::{Guest, Heap, Said, Stopped};
use furb_machine::job::{self, How, Keeper, Spec};
use furb_log::{Event, Log, Open, PAGE, Past, STOP, Saved, Step, kind};
use futures_util::{FutureExt as _, StreamExt as _, select_biased, stream::FuturesUnordered};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json, value::RawValue};
use std::{collections::{BTreeMap, BTreeSet, VecDeque}, env, fs, hash::{DefaultHasher, Hasher as _}, io, future::pending, mem, path::PathBuf, pin::pin, rc::Rc, time::{Duration, SystemTime, UNIX_EPOCH}};

/// The mind that a person speaks to when he names nobody.
pub(crate) const MAIN: &str = "main";
/// After so many events the pages of a heap are saved, so a start plays at most so many again.
const EVERY: u32 = 32;
/// How often the files of the settings are looked at while somebody looks on or work runs, in seconds.
const LOOK: f64 = 0.5;

mod minds;

type Name = (String, String);

/// What the loop waits for.
pub(crate) enum Task {
  Open { mind: String, from: Image },
  Step { heap: Box<Heap>, step: Step },
  Lay { act: Name, folder: PathBuf, made: Made, reply: bool },
  Job { act: Name, folder: PathBuf, reply: bool },
  Read { act: Name, places: Places, path: String, cwd: String },
  Files { act: Name, places: Places, wanted: Wanted },
  Plan { act: Name, real: PathBuf, new: act::Write, basis: Basis, was: Option<(PathBuf, Option<String>, String)> },
  Make { act: Name, change: Change },
  Set { act: Name, config: Box<Config>, shipped: Shipped, places: Places, one: act::Setting },
  Accept(Rc<UnixListener>),
  Hear { client: u64, stream: Rc<UnixStream>, rest: Vec<u8> },
  Send { client: u64, stream: Rc<UnixStream>, bytes: Vec<u8> },
  Look { client: u64, key: String, places: Places, config: Box<Config>, look: Look },
}

/// What a heap opens from: its saved pages over the image that its texts gave, and the events since.
pub(crate) struct Image {
  base: PathBuf,
  texts: String,
  guest: Rc<Guest>,
  pages: Vec<(usize, Vec<u8>)>,
  size: usize,
  /// When the next timer in these pages is due.
  clock: Option<f64>,
  chance: i64,
  past: Vec<Past>,
}

/// A heap at its last event.
pub(crate) struct Opened {
  heap: Box<Heap>,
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
  Opened { mind: String, got: Result<Opened> },
  Stepped { heap: Box<Heap>, step: Step, said: Result<Said, Stopped> },
  Laid { act: Name, got: Answer<()>, reply: bool },
  Ended { act: Name, got: Answer<Got> },
  Planned { act: Name, change: Change },
  Came { door: Rc<UnixListener>, stream: Option<UnixStream> },
  Heard { client: u64, lines: Option<(Vec<String>, Vec<u8>)> },
  Sent { client: u64, well: bool },
  Looked { client: u64, key: String, got: Answer<(&'static str, Value)> },
}

/// A mind in memory. Its heap is away while it opens and while it steps.
struct Life {
  heap: Option<Box<Heap>>,
  queue: VecDeque<(Event, u8)>,
  stepping: u8,
  row: i64,
  at: f64,
  clock: Option<f64>,
  prints: Vec<u64>,
  since: u32,
  asked: Vec<Box<RawValue>>,
  texts: Texts,
  /// Why no more event enters it, until a person acts.
  halted: Option<String>,
}

pub(crate) struct Session {
  log: Log,
  guest: Rc<Guest>,
  shipped: Shipped,
  places: Places,
  folder: PathBuf,
  minds: BTreeMap<String, Life>,
  open: BTreeMap<Name, String>,
  /// What each open prompt of each mind waits for, as its heap last said it.
  waits: BTreeMap<String, String>,
  /// The model of each mind and what its last reply read, as the log says it.
  works: BTreeMap<String, Value>,
  /// What each mind can be told as a command, as it last said it.
  commands: BTreeMap<String, Value>,
  config: Config,
  /// What the log last said of each setting.
  known: Known,
  /// How often the settings were read, and when their files were last looked at.
  read: u64,
  looked: f64,
  clients: BTreeMap<u64, Client>,
  came: u64,
  /// Each file that is written now, so two writes of one file never meet.
  writes: BTreeMap<String, Turns>,
}

/// A step that was cut: its row, how often its event was cut before, the program that ran, and what is told of it.
struct Undone {
  row: i64,
  cuts: u8,
  program: String,
  told: String,
}

/// The writes of one file, one after the other.
struct Turns {
  now: Name,
  later: VecDeque<(Name, Task)>,
}

/// The state of a write.
#[derive(Debug, Serialize, Deserialize)]
#[serde(untagged)]
enum Written {
  /// The change, known whole: the file, the digest of what stood there, and that of the new text. A kill can have left either.
  Planned(PathBuf, Option<String>, String),
  /// What its mind had last seen there at the step that made the act. What comes after that step gives no new right.
  Seen(Option<String>),
}

#[expect(clippy::disallowed_methods, reason = "the one place where a session reads the clock")]
fn now() -> f64 {
  SystemTime::now().duration_since(UNIX_EPOCH).map_or(0.0, |since| since.as_secs_f64())
}

fn prints(memory: &[u8]) -> Vec<u64> {
  memory.chunks(PAGE).map(|page| {
    let mut print = DefaultHasher::new();
    print.write(page);
    print.finish()
  }).collect()
}

/// The event as its row names it: a prompt of a person comes in with no name, and only the place that it takes can give one.
fn named(said: &str, row: i64) -> String {
  said.strip_prefix(r#"["prompt",null"#).map_or_else(|| said.to_owned(), |rest| format!(r#"["prompt","prompt{row}"{rest}"#))
}

/// The name by which a mind knows a prompt that another one, or itself, asked it.
fn id((asker, name): &Name, reader: &str) -> String {
  if asker == reader { name.clone() } else { format!("{asker}.{name}") }
}

/// The key under which the log of its reader holds a prompt.
fn heard((asker, name): &Name) -> String {
  format!("prompt {asker}.{name}")
}

fn ended(value: Value) -> Got {
  Got { value, seen: Vec::new() }
}

/// The event that gives a kit to a mind.
fn took((name, code, given): &Run) -> Value {
  json!(["kit", name, code, given])
}

/// Whether an act writes while it runs, so that who looks on can read along.
fn flows(said: &str) -> bool {
  matches!(kind(said), "bash" | "reply")
}

fn line(bytes: &mut Vec<u8>, value: &Value) {
  bytes.extend_from_slice(value.to_string().as_bytes());
  bytes.push(b'\n');
}

/// Run on another thread what blocks.
async fn apart<T: Send + 'static>(work: impl FnOnce() -> Answer<T> + Send + 'static) -> Answer<T> {
  spawn_blocking(work).await.unwrap_or_else(|why| Err(format!("furb itself failed: {why:?}")))
}

async fn run(task: Task) -> Done {
  match task {
    Task::Open { mind, from } => Done::Opened { got: opened(from).await, mind },
    Task::Step { mut heap, step } => {
      let said = heap.step(step.at, step.row, &step.event.said).await;
      Done::Stepped { heap, step, said }
    }
    Task::Lay { act, folder, made, reply } => {
      let got = apart(move || {
        let files: Vec<(&str, &[u8])> = made.files.iter().map(|(name, text)| (*name, text.as_slice())).collect();
        job::make(&folder, &made.spec, &files).map_err(|why| format!("{}: {why}", folder.display()))
      }).await;
      Done::Laid { act, got, reply }
    }
    Task::Job { act, folder, reply } => Done::Ended { got: worked(folder, reply).await, act },
    Task::Read { act, places, path, cwd } => Done::Ended { act, got: apart(move || files::read(&places, &path, &cwd)).await },
    Task::Files { act, places, wanted } => Done::Ended { act, got: apart(move || Ok(files::find(&places, &wanted))).await },
    Task::Plan { act, real, new, basis, was } => {
      let planned = apart(move || {
        if let Some((path, before, after)) = was && files::stands(&path, before.as_deref(), &after)? {
          return Ok(Err(Got { value: json!(true), seen: vec![(path.display().to_string(), after)] }));
        }
        files::plan(real, &new.path, new.text, &basis).map(Ok)
      }).await;
      match planned {
        Ok(Ok(change)) => Done::Planned { act, change },
        Ok(Err(got)) => Done::Ended { act, got: Ok(got) },
        Err(why) => Done::Ended { act, got: Err(why) },
      }
    }
    Task::Make { act, change } => Done::Ended { act, got: apart(move || change.make()).await },
    Task::Set { act, config, shipped, places, one } => Done::Ended { act, got: apart(move || config.set(&shipped, &places, &one).map(|told| ended(json!(told)))).await },
    Task::Accept(door) => {
      let stream = door.accept().await.ok().map(|(stream, _)| stream);
      Done::Came { door, stream }
    }
    Task::Hear { client, stream, rest } => Done::Heard { client, lines: door::lines(&stream, rest).await },
    Task::Send { client, stream, bytes } => Done::Sent { client, well: door::send(&stream, bytes).await },
    Task::Look { client, key, places, config, look } => Done::Looked { client, key, got: apart(move || Ok(look::look(&places, &config, look))).await },
  }
}

/// A heap from its saved pages, brought to its last event. Each act of the past must come out as the log holds it.
async fn opened(from: Image) -> Result<Opened> {
  let Image { base, texts, guest, pages, size, mut clock, chance, past } = from;
  let mut image = match fs::read(&base) {
    Ok(image) => image,
    Err(_) => {
      let image = guest.boot(&texts).await?;
      files::replace(&base, &image).map_err(Fault::at(&base))?;
      image
    }
  };
  image.resize(size.max(image.len()), 0);
  for (at, page) in pages {
    let place = image.get_mut(at * PAGE..at * PAGE + page.len()).ok_or_else(|| Fault::Refused(format!("page {at} stands past its heap")))?;
    place.copy_from_slice(&page);
  }
  let mut heap = Box::new(guest.wake(&image, chance).await?);
  let prints = prints(&image);
  drop(image);
  for event in past {
    let said = heap.step(event.at, event.row, &event.said).await.map_err(|why| Fault::Refused(format!("row {} of the past does not run again: {why:?}", event.row)))?;
    if !said.acts.iter().map(|act| act.get()).eq(event.acts.iter().map(String::as_str)) {
      return Err(Fault::Refused(format!("row {} of the past gives other acts now: {:?} and not {:?}", event.row, said.acts, event.acts)));
    }
    clock = said.clock;
  }
  Ok(Opened { heap, prints, clock })
}

async fn worked(folder: PathBuf, reply: bool) -> Answer<Got> {
  let keeper = Keeper(env::current_exe().map_err(|why| why.to_string())?);
  let end = job::run(&folder, &keeper).await?;
  apart(move || {
    let out = job::output(&folder.join("out"));
    let code = end.code;
    if reply {
      let whole = end.how == How::Lost || end.how == How::Ended && code == 0;
      return if whole { door::replied(&fs::read_to_string(folder.join("out")).map_err(|why| why.to_string())?).map(ended) } else { Err(Some(job::output(&folder.join("err"))).filter(|why| !why.trim().is_empty()).unwrap_or(out)) };
    }
    let more = if end.left { "\n[a part of it still runs after its end]" } else { "" };
    match end.how {
      How::Ended | How::Failed => Ok(ended(json!([code, out + more]))),
      How::Lost => Err(format!("the process that kept it was killed from outside, so nobody has its exit code, and it may have been cut. It runs no more. It wrote:\n{out}{more}")),
      How::Late => Err(format!("it ran longer than its limit and was ended. It wrote:\n{out}")),
      How::Stopped => Err(format!("it was stopped. It wrote:\n{out}")),
    }
  }).await
}

impl Session {
  pub(crate) fn new(folder: PathBuf, places: Places, shipped: Shipped, guest: Rc<Guest>) -> Result<Self> {
    fs::create_dir_all(folder.join("jobs")).map_err(Fault::at(&folder))?;
    fs::create_dir_all(shipped.home.join("images")).map_err(Fault::at(&shipped.home))?;
    let log = Log::open(&folder.join("log"))?;
    let mut known = Known::new();
    for (_, said) in log.settings()? {
      let (_, key, value, _, file, line): (String, String, Value, Value, Option<String>, Option<usize>) = serde_json::from_str(&said)?;
      known.insert(key, (value, file.zip(line)));
    }
    let config = Config::read(&shipped, &places, None, &known).kept(&shipped, &places);
    Ok(Self {
      log, guest, shipped, places, folder, config, known, read: 1, looked: now(), minds: BTreeMap::new(), open: BTreeMap::new(), waits: BTreeMap::new(),
      commands: BTreeMap::new(), works: BTreeMap::new(), clients: BTreeMap::new(), came: 0, writes: BTreeMap::new(),
    })
  }

  /// Everything that a start must do. It looks at the log alone, so it does not ask how the last daemon ended.
  fn begin(&mut self) -> Result<Vec<Task>> {
    let mut tasks = Vec::new();
    self.waits = self.log.waits()?.into_iter().collect();
    for (mind, said) in self.log.commands()? {
      self.commands.insert(mind, serde_json::from_str(&said)?);
    }
    if self.log.minds()?.is_empty() {
      self.birth(MAIN, None)?;
    }
    for mind in self.log.minds()? {
      self.know(&mind.name)?;
      tasks.push(self.wake(&mind.name)?);
    }
    self.hear(MAIN, Event { mind: MAIN.to_owned(), key: Some("born".to_owned()), said: json!(["born", MAIN, self.config.text("model")]).to_string(), ..Event::default() });
    self.turn()?;
    for act in self.log.open_acts()? {
      tasks.extend(self.start(act)?);
    }
    for mind in self.log.minds()? {
      self.dropped(&mind.name)?;
      if mind.name != MAIN && !self.log.knows(&mind.name, "born")? && self.log.maker(&mind.name)?.is_none() {
        self.born(&mind.name, Err("an older furb was killed before this mind was born, and nothing can begin it now: ask for a new one".to_owned()))?;
      }
    }
    Ok(tasks)
  }

  /// Keep the texts that a new mind runs on, and the mind itself.
  fn birth(&mut self, name: &str, copy: Option<&str>) -> Result<()> {
    if let Some(source) = copy {
      return Ok(self.log.copy(name, source)?);
    }
    let texts = self.shipped.texts(&self.config)?;
    let path = self.shipped.home.join("images").join(texts.digest() + ".json");
    if !path.exists() {
      files::replace(&path, texts.said().as_bytes()).map_err(Fault::at(&path))?;
    }
    Ok(self.log.birth(name, &texts.digest())?)
  }

  /// Look up what model a mind has, for those who look on.
  fn know(&mut self, mind: &str) -> Result<()> {
    self.works.insert(mind.to_owned(), serde_json::from_str(&self.log.works(mind)?)?);
    Ok(())
  }

  /// Open the heap of a mind, at a start or after a step that was cut.
  fn wake(&mut self, name: &str) -> Result<Task> {
    let mind = self.log.mind(name)?;
    let images = self.shipped.home.join("images");
    let path = images.join(format!("{}.json", mind.base));
    let said = fs::read_to_string(&path).map_err(Fault::at(&path))?;
    let mut texts = Texts::of(&said)?;
    for change in self.log.changes(name)? {
      texts.after(&change)?;
    }
    let (row, at) = self.log.last(name)?;
    let asked = self.log.asked(name)?;
    let old = self.minds.remove(name);
    let (queue, was) = old.map_or_else(|| (VecDeque::new(), 0), |life| (life.queue, life.stepping));
    for (event, _) in queue.iter().filter(|(event, _)| matches!(kind(&event.said), "furb" | "kit")) {
      texts.after(&event.said)?;
    }
    self.minds.insert(name.to_owned(), Life { heap: None, queue, stepping: was, row, at, clock: None, prints: Vec::new(), since: 0, asked, texts, halted: None });
    self.renew(name)?;
    let from = Image {
      base: images.join(format!("{}.{}", mind.base, self.guest.name())),
      texts: said,
      guest: Rc::clone(&self.guest),
      pages: self.log.pages(name)?,
      size: usize::try_from(mind.saved.size).unwrap_or(0),
      clock: mind.saved.clock,
      chance: mind.chance,
      past: self.log.past(name, mind.saved.row)?,
    };
    Ok(Task::Open { mind: name.to_owned(), from })
  }

  /// Give a mind each text of furb that changed since it last ran, and name them.
  fn renew(&mut self, name: &str) -> Result<Vec<String>> {
    let new = self.shipped.texts(&self.config)?;
    let Some(life) = self.minds.get(name) else { return Ok(Vec::new()) };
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
      match self.config.kit(&old.0).map(|kit| shipped::run(&self.config, kit)).transpose()?.flatten() {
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

  /// Give a mind a text. What it runs on counts from here, so no text is given twice while it waits.
  fn give(&mut self, name: &str, said: &Value) -> Result<()> {
    let said = said.to_string();
    if let Some(life) = self.minds.get_mut(name) {
      life.texts.after(&said)?;
    }
    self.hear(name, Event { mind: name.to_owned(), said, ..Event::default() });
    Ok(())
  }

  /// Read the settings again when a file of them changed.
  fn look(&mut self) -> Result<()> {
    self.looked = now();
    if self.config.stale() {
      self.config = Config::read(&self.shipped, &self.places, Some(&self.config), &self.known).kept(&self.shipped, &self.places);
      self.read += 1;
      self.turn()?;
    }
    Ok(())
  }

  /// Bring each change of a setting into the log, and to each mind that runs on it. A kit that was turned off leaves every mind.
  fn turn(&mut self) -> Result<()> {
    let minds: Vec<String> = self.minds.keys().cloned().collect();
    for (key, said) in self.config.changes(&mut self.known) {
      self.hear(MAIN, Event { mind: MAIN.to_owned(), said: said.to_string(), ..Event::default() });
      let Some(kit) = key.strip_prefix("kits.").and_then(|key| key.strip_suffix(".on")).filter(|kit| !self.config.runs(kit)) else { continue };
      for mind in &minds {
        if self.minds.get(mind).is_some_and(|life| life.texts.kits.iter().any(|(name, ..)| name == kit)) {
          self.give(mind, &json!(["kit", kit, null]))?;
        }
      }
    }
    for mind in &minds {
      self.renew(mind)?;
    }
    Ok(())
  }

  fn hear(&mut self, mind: &str, event: Event) {
    if let Some(life) = self.minds.get_mut(mind) {
      life.queue.push_back((event, 0));
    }
  }

  /// The end of an act, as its mind hears it.
  fn end(&mut self, act: &Name, got: Answer<Value>, also: Option<Name>) {
    self.bring(act, got, also, Vec::new());
  }

  /// The end of an act with the files whose text it brings, which its mind knows once it has heard it.
  fn bring(&mut self, act: &Name, got: Answer<Value>, also: Option<Name>, saw: Vec<(String, String)>) {
    let (mind, name) = act;
    let said = match got {
      Ok(value) => json!(["done", name, value, null]),
      Err(why) => json!(["done", name, null, why]),
    };
    let key = Some(format!("done {name}"));
    if self.minds.get(mind).is_some_and(|life| life.queue.iter().any(|(event, _)| event.key == key)) {
      return;
    }
    let settles = [Some(act.clone()), also].into_iter().flatten().collect();
    self.hear(mind, Event { mind: mind.clone(), key, said: said.to_string(), settles, saw, client: None });
  }

  /// Tell who said an event that it is kept, with its place, or why it changes nothing.
  fn tell(&mut self, event: &Event, got: Answer<(i64, i64)>) {
    if let Some((client, key)) = &event.client && let Some(one) = self.clients.get_mut(client) {
      match got {
        Ok((n, row)) => one.put(&json!({"kept": key, "n": n, "row": row})),
        Err(why) => one.refuse(key, &why),
      }
    }
  }

  /// Whether the log holds the event of this key already. Who says it again hears so, and that his key is taken when he says another thing.
  fn known(&mut self, event: &Event) -> Result<bool> {
    let Some(key) = &event.key else { return Ok(false) };
    if event.client.is_none() {
      return Ok(self.log.knows(&event.mind, key)?);
    }
    let Some((n, row, said)) = self.log.place(&event.mind, key)? else { return Ok(false) };
    self.tell(event, if said == named(&event.said, row) { Ok((n, row)) } else { Err(format!("this key stands for another event already: {said:.200}")) });
    Ok(true)
  }

  /// The next event that a mind must hear, with how often its step was cut. One that the log holds, or whose acts all ended, brings nothing.
  fn next(&mut self, mind: &str) -> Result<Option<(Event, u8)>> {
    while let Some((event, cuts)) = self.minds.get_mut(mind).and_then(|life| life.queue.pop_front()) {
      if self.known(&event)? {
        continue;
      }
      if event.settles.is_empty() || event.settles.iter().any(|act| self.open.contains_key(act)) {
        return Ok(Some((event, cuts)));
      }
      self.tell(&event, Err("this question has its answer, or was taken back".to_owned()));
    }
    Ok(None)
  }

  /// Each mind that rests and has something to hear takes one step.
  fn due(&mut self) -> Result<Vec<Task>> {
    let now = now();
    if now >= self.looked + LOOK {
      self.look()?;
    }
    let mut tasks = Vec::new();
    let rest: Vec<String> = self.minds.iter().filter(|(_, life)| life.heap.is_some() && life.halted.is_none()).map(|(name, _)| name.clone()).collect();
    for name in rest {
      let next = self.next(&name)?;
      let Some(life) = self.minds.get_mut(&name) else { continue };
      let (mut event, cuts) = match next {
        Some(next) => next,
        None if life.clock.is_some_and(|due| due <= now) => (Event { mind: name, said: json!(["tick"]).to_string(), ..Event::default() }, 0),
        None => continue,
      };
      let (row, at) = (life.row + 1, now.max(life.at));
      event.said = named(&event.said, row);
      (life.stepping, life.clock) = (cuts, None);
      if let Some(heap) = life.heap.take() {
        tasks.push(Task::Step { heap, step: Step { event, row, at } });
      }
    }
    tasks.extend(self.sends()?);
    Ok(tasks)
  }

  /// How long nothing can be due but what the loop waits for.
  fn rest(&self) -> Duration {
    let due = self.minds.values().filter(|life| life.heap.is_some() && life.halted.is_none()).filter_map(|life| life.clock).fold(f64::INFINITY, f64::min);
    let (watched, works) = (self.clients.values().any(|one| one.from.is_some()), self.open.values().any(|said| flows(said)));
    Duration::from_secs_f64((due - now()).clamp(0.0, if watched && works { 0.1 } else if watched || works { LOOK } else { 60.0 }))
  }

  fn took(&mut self, done: Done) -> Result<Vec<Task>> {
    match done {
      Done::Opened { mind, got } => {
        self.woke(&mind, got)?;
        Ok(Vec::new())
      }
      Done::Stepped { step, .. } if !self.minds.contains_key(&step.event.mind) => {
        self.unheard(&step.event)?;
        Ok(Vec::new())
      }
      Done::Stepped { heap, step, said } => match said.and_then(|said| self.lives(&step, &said).map(|()| said)) {
        Ok(said) => self.stepped(heap, &step, &said),
        Err(why) => {
          drop(heap);
          self.cut(step, why)
        }
      },
      Done::Laid { act, got: Ok(()), reply } if !self.log.stopped(&act.0, &act.1)? => Ok(vec![Task::Job { folder: self.job(&act), act, reply }]),
      Done::Laid { act, got, .. } => self.ended(act, got.map(|()| ended(Value::Null))),
      Done::Ended { act, got } => self.ended(act, got),
      Done::Planned { act, change } => {
        if !self.open.contains_key(&act) {
          return Ok(self.follow(&act).into_iter().collect());
        }
        let state = Written::Planned(change.path.clone(), change.before.clone(), change.after.clone());
        self.log.state(&act.0, &act.1, &serde_json::to_string(&state)?)?;
        Ok(vec![Task::Make { act, change }])
      }
      Done::Came { door, stream } => {
        let mut tasks = vec![Task::Accept(door)];
        if let Some(stream) = stream {
          self.came += 1;
          let stream = Rc::new(stream);
          self.clients.insert(self.came, Client::new(Rc::clone(&stream)));
          tasks.push(Task::Hear { client: self.came, stream, rest: Vec::new() });
        }
        Ok(tasks)
      }
      Done::Heard { client, lines } => self.heard(client, lines),
      Done::Looked { client, key, got } => {
        if let Some(one) = self.clients.get_mut(&client) {
          match got {
            Ok((name, value)) => one.put(&json!({"seen": key, name: value})),
            Err(why) => one.refuse(&key, &why),
          }
        }
        Ok(Vec::new())
      }
      Done::Sent { client, well } => {
        if let Some(one) = self.clients.get_mut(&client) {
          one.sending = false;
          if !well {
            self.clients.remove(&client);
          }
        }
        Ok(Vec::new())
      }
    }
  }

  /// A heap is open. When it cannot open, its mind stands still and says why, and one that was not born yet is not begun.
  fn woke(&mut self, mind: &str, got: Result<Opened>) -> Result<()> {
    match (got, self.minds.get_mut(mind)) {
      (Ok(Opened { heap, prints, clock }), Some(life)) => (life.heap, life.prints, life.clock) = (Some(heap), prints, clock),
      (Err(why), Some(_)) if self.log.knows(mind, "born")? => self.halt(mind, &why.to_string()),
      (Err(why), Some(_)) => self.born(mind, Err(why.to_string()))?,
      (_, None) => {}
    }
    Ok(())
  }

  /// The world ended an act. Its mind hears so, unless it gave the act up. When it was a write, the next one of that file begins.
  fn ended(&mut self, act: Name, got: Answer<Got>) -> Result<Vec<Task>> {
    let next = self.follow(&act);
    if self.open.get(&act).is_some_and(|said| kind(said) == "config") {
      self.look()?;
    }
    if self.log.stopped(&act.0, &act.1)? {
      self.settle(&[act])?;
    } else if self.open.contains_key(&act) {
      match got {
        Ok(Got { value, seen }) => self.bring(&act, Ok(value), None, seen),
        Err(why) => self.end(&act, Err(why), None),
      }
    }
    Ok(next.into_iter().collect())
  }

  /// Whether each open prompt of a mind waits for something that can come: an act that is open after this step, or a moment. A step that
  /// leaves one with nothing would leave it silent for ever, so it is undone.
  fn lives(&self, step: &Step, said: &Said) -> Result<(), Stopped> {
    let (mind, settles) = (&step.event.mind, &step.event.settles);
    let waits: BTreeMap<String, Vec<String>> = serde_json::from_str(&said.waits.to_string()).map_err(|why| Stopped::Raised(why.to_string()))?;
    let new: Vec<String> = said.acts.iter().zip(step.row + 1..).map(|(act, row)| format!("{}{row}", kind(act.get()))).collect();
    let comes = |name: &String| {
      let act = (mind.clone(), name.clone());
      name == "clock" && said.clock.is_some() || new.contains(name) || self.open.contains_key(&act) && !settles.contains(&act)
    };
    match waits.iter().find(|(_, names)| names.is_empty() || !names.iter().all(comes)) {
      Some((prompt, names)) => Err(Stopped::Raised(format!("{prompt} would wait for ever, since nothing that is open brings {names:?}"))),
      None => Ok(()),
    }
  }

  fn stepped(&mut self, heap: Box<Heap>, step: &Step, said: &Said) -> Result<Vec<Task>> {
    let (event, waits) = (&step.event, said.waits.to_string());
    let acts = self.log.took(step, &said.acts, &waits)?;
    self.waits.insert(event.mind.clone(), waits);
    if let Some(can) = said.acts.iter().rev().find(|act| kind(act.get()) == "commands") {
      let (_, _, can): (String, Value, Value) = serde_json::from_str(can.get())?;
      self.commands.insert(event.mind.clone(), can);
    }
    if matches!(kind(&event.said), "born" | "done") || said.acts.iter().any(|act| kind(act.get()) == "reply") {
      self.know(&event.mind)?;
    }
    for act in &event.settles {
      self.open.remove(act);
    }
    if let Some(life) = self.minds.get_mut(&event.mind) {
      life.row = step.row + i64::try_from(said.acts.len()).unwrap_or(0);
      (life.at, life.clock, life.heap) = (step.at, said.clock, Some(heap));
      life.since += 1;
      if life.since >= EVERY {
        self.save(&event.mind)?;
      }
    }
    self.known(event)?;
    let mut tasks = Vec::new();
    for act in acts {
      tasks.extend(self.start(act)?);
    }
    self.dropped(&event.mind)?;
    if kind(&event.said) == "born" {
      self.born(&event.mind, Ok(()))?;
    }
    Ok(tasks)
  }

  /// Why a command cannot go to a mind. It is looked at before the log holds it, so a secret that stands in it is never kept.
  fn refuses(&self, mind: &str, line: &str) -> Option<String> {
    let known = self.commands.get(mind).and_then(Value::as_array);
    let names: Vec<&str> = known.into_iter().flatten().filter_map(|one| one.get("name")?.as_str()).collect();
    let (name, rest) = line.strip_prefix('/').unwrap_or(line).split_once(char::is_whitespace).unwrap_or((line.strip_prefix('/').unwrap_or(line), ""));
    // A mind that has not told its commands yet, as one that is only being born, answers for itself.
    if !names.is_empty() && !names.contains(&name) {
      return Some(format!("no command has the name /{name}{}", near(name, names.into_iter())));
    }
    let (key, value) = rest.trim().split_once(char::is_whitespace)?;
    if name == "config" { self.config.wants(key, &json!(value)).err() } else { None }
  }

  /// A prompt that its mind took away with no answer, since a person stopped it or its step was cut, ends for who asked it. The log says so
  /// at any moment: the mind heard the prompt, and no longer names what it waits for.
  fn dropped(&mut self, mind: &str) -> Result<()> {
    let waits: Value = serde_json::from_str(self.waits.get(mind).map_or("{}", String::as_str))?;
    let mut gone = Vec::new();
    for (act, _) in self.open.iter().filter(|(act, said)| waits.get(id(act, mind)).is_none() && matches!(Act::of(said), Ok(Act::Prompt(one)) if one.to == mind)) {
      if self.log.knows(mind, &heard(act))? {
        gone.push(act.clone());
      }
    }
    for act in gone {
      self.end(&act, Err(format!("{mind} was told to stop this prompt before it had an answer")), None);
    }
    Ok(())
  }

  /// Keep the pages of a heap that differ from those that stand.
  fn save(&mut self, name: &str) -> Result<()> {
    let Some(life) = self.minds.get_mut(name) else { return Ok(()) };
    let Some(heap) = &life.heap else { return Ok(()) };
    let memory = heap.memory();
    let new = prints(memory);
    let changed = memory.chunks(PAGE).enumerate().filter(|(at, _)| life.prints.get(*at) != new.get(*at));
    self.log.save(name, &Saved { row: life.row, size: i64::try_from(memory.len()).unwrap_or(i64::MAX), clock: life.clock }, changed)?;
    (life.prints, life.since) = (new, 0);
    Ok(())
  }

  /// A step that was cut changed nothing. First the program that ran is stopped and the same event comes again. Then the event comes as a
  /// fault. Then each program is let go, with none of its code run, and then what the kits run too. Only a mind that cannot step after all
  /// that stands still.
  /// The window shows each cut, and the mind reads of it. An answer of a person that is no value of its shape raises, so it ends here: he
  /// hears why, and the question stays open.
  fn cut(&mut self, step: Step, why: Stopped) -> Result<Vec<Task>> {
    let (program, why, told) = match why {
      Stopped::Cut { program, why } => {
        let told = format!("{} computed too long or grew too large, so its step was undone: {why}", if program.is_empty() { "furb" } else { &program });
        (program, why, told)
      }
      Stopped::Raised(why) => {
        let told = format!("furb failed at a step, so it was undone: {}", why.lines().last().unwrap_or_default());
        (String::new(), why, told)
      }
    };
    self.log.cut(&step, &why)?;
    let event = step.event;
    let mind = event.mind.clone();
    let last = why.lines().last().unwrap_or_default();
    if kind(&event.said) == "born" && self.log.maker(&mind)?.is_some() {
      self.born(&mind, Err(format!("this mind could not begin: {last}")))?;
      return Ok(Vec::new());
    }
    let task = self.wake(&mind)?;
    if kind(&event.said) == "answer" && last.starts_with("furb.Refused: ") {
      self.tell(&event, Err(last.split_once(": ").map_or(last, |(_, why)| why).to_owned()));
      return Ok(vec![task]);
    }
    let cuts = self.minds.get(&mind).map_or(0, |life| life.stepping);
    if cuts > 3 {
      self.tell(&event, Err(told));
      self.halt(&mind, &why);
      return Ok(vec![task]);
    }
    let next = self.again(event, &Undone { row: step.row, cuts, program, told })?;
    if let Some(life) = self.minds.get_mut(&mind) {
      for one in next.into_iter().rev() {
        life.queue.push_front(one);
      }
    }
    Ok(vec![task])
  }

  /// What a mind hears after a step that was cut.
  fn again(&mut self, mut event: Event, Undone { row, cuts, program, told }: &Undone) -> Result<Vec<(Event, u8)>> {
    let undone = |which: Value| json!(["undone", told, which]).to_string();
    let mind = event.mind.clone();
    let first = |said| Event { mind: mind.clone(), said, ..Event::default() };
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
          "answer" => json!(["done", words.get(2), null, told]).to_string(),
          _ => undone(json!("")),
        };
        event.saw.clear();  // the fault comes in the place of what the act brought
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
          event.said = self.log.said(&mind, row - 1)?;
        }
        vec![(first(undone(Value::Null)), 3), (event, 3)]
      }
    })
  }

  /// A mind that cannot go on stands still and says why, also to each person whose words still wait for it.
  fn halt(&mut self, mind: &str, why: &str) {
    let Some(life) = self.minds.get_mut(mind) else { return };
    life.halted = Some(why.to_owned());
    let (waits, rest): (VecDeque<_>, VecDeque<_>) = mem::take(&mut life.queue).into_iter().partition(|(event, _)| event.client.is_some());
    life.queue = rest;
    for (event, _) in waits {
      self.tell(&event, Err(format!("{mind} cannot go on: {why}")));
    }
    // Another mind that waits for its answer decides itself what to do, since a new build can bring this one back.
    let asks: Vec<(Name, String)> = self.open.iter().filter(|(which, said)| which.0 != mind && matches!(Act::of(said), Ok(Act::Prompt(one)) if one.to == mind)).map(|(which, said)| (which.clone(), act::by(said).unwrap_or_default())).collect();
    for ((asker, name), by) in asks {
      let said = json!(["say", mind, by, name, format!("{mind} cannot go on: {why}")]).to_string();
      self.hear(&asker, Event { mind: asker.clone(), key: Some(format!("halted {mind} {name}")), said, ..Event::default() });
    }
  }

  /// Do what an act asks. The log holds it already, so a kill here loses nothing: the next start comes through here again.
  fn start(&mut self, open: Open) -> Result<Option<Task>> {
    let Open { mind, name, said, state } = open;
    let asked = Act::of(&said);
    let act: Name = (mind, name);
    self.open.insert(act.clone(), said);
    let places = self.places.clone();
    match asked {
      Err(why) => self.end(&act, Err(why), None),
      // The log is the truth of a stop, and the mark in the folder is only its trace, which a kill can keep from being written.
      Ok(Act::Bash(_) | Act::Reply(_)) if state.as_deref() == Some(STOP) => {
        let folder = self.job(&act);
        if folder.exists() {
          job::stop(&folder).map_err(Fault::at(&folder))?;
          return Ok(Some(Task::Job { act, folder, reply: false }));
        }
        self.settle(&[act])?;
      }
      Ok(Act::Bash(one)) => {
        let spec = Spec { program: ["bash", "-c", &one.command].map(str::to_owned).to_vec(), cwd: places.real(".", &one.cwd), env: Vec::new(), timeout: one.timeout, apart: false };
        let folder = self.job(&act);
        if folder.exists() {
          return Ok(Some(Task::Job { act, folder, reply: false }));
        }
        return Ok(Some(Task::Lay { act, folder, made: Made { spec, files: vec![("stdin", one.stdin.into_bytes())] }, reply: false }));
      }
      Ok(Act::Reply(one)) => return self.ask(act, one),
      Ok(Act::Craft(one)) => self.end(&act, Ok(json!([one.code, 0])), None),
      Ok(one @ (Act::Minds(_) | Act::Retire(_))) => self.whole(&act, &one)?,
      Ok(Act::Read(one)) if one.path.starts_with("mind:") => self.look_back(&act, one.path.trim_start_matches("mind:"))?,
      Ok(Act::Read(one)) => return Ok(Some(Task::Read { act, places, path: one.path, cwd: one.cwd })),
      Ok(Act::Files(wanted)) => return Ok(Some(Task::Files { act, places, wanted: wanted.into() })),
      Ok(Act::Write(one)) => return self.plan(act, one, state),
      Ok(Act::Prompt(one)) if state.as_deref() == Some(STOP) => {
        if self.minds.contains_key(&one.to) {
          self.pass(&act, &one);
        }
        self.recall(act, &one.to)?;
      }
      Ok(Act::Prompt(one)) => self.pass(&act, &one),
      Ok(Act::Close(one)) => self.close(act, &one)?,
      Ok(Act::Stop(one)) => self.stop(act, &one.id)?,
      Ok(Act::Tell(one)) => self.tells(act, &one)?,
      Ok(Act::Mind(one)) => return self.mind(&act, &one, state),
      Ok(Act::Take(one)) => self.take(&act, &one.name)?,
      Ok(Act::Model(one)) => {
        let models: Vec<&str> = self.config.running().flat_map(|kit| kit.models.iter().map(String::as_str)).collect();
        let why = || format!("no kit that is on answers for the model {}{}. They answer for {}", one.name, near(&one.name, models.iter().copied()), models.join(", "));
        self.end(&act, if self.config.running().any(|kit| kit.answers(&one.name)) { Ok(json!(one.name)) } else { Err(why()) }, None);
      }
      Ok(Act::Setting(one)) => {
        if one.value.is_null() || one.value == "" {
          self.end(&act, self.config.told(&one.key).map(|told| json!(told)), None);
        } else {
          return Ok(Some(Task::Set { act, config: Box::new(self.config.clone()), shipped: self.shipped.clone(), places, one }));
        }
      }
      Ok(Act::Cost(_)) => self.end(&act, Ok(json!(self.log.cost()?)), None),
      Ok(Act::Reload(_)) => {
        self.look()?;
        let mut changed = BTreeSet::new();
        for mind in self.minds.keys().cloned().collect::<Vec<String>>() {
          changed.extend(self.renew(&mind)?);
        }
        let told = changed.into_iter().collect::<Vec<_>>().join(", ");
        self.end(&act, Ok(json!(if told.is_empty() { "nothing changed".to_owned() } else { format!("now anew: {told}") })), None);
      }
    }
    Ok(None)
  }

  /// Words of a mind to another one, in the name of the client whose command said them, when it was one.
  fn tells(&mut self, act: Name, one: &act::Tell) -> Result<()> {
    if one.to == act.0 || !self.minds.contains_key(&one.to) {
      return self.settle(&[act]);
    }
    let row = self.open.get(&act).and_then(|said| act::by(said)?.strip_prefix("command")?.parse().ok());
    let who = row.map(|row| self.log.author(&act.0, row)).transpose()?.flatten().unwrap_or_else(|| act.0.clone());
    let said = json!(["say", who, "", one.about, one.text]).to_string();
    self.hear(&one.to, Event { mind: one.to.clone(), key: Some(format!("{}.{}", act.0, act.1)), said, settles: vec![act], ..Event::default() });
    Ok(())
  }

  /// A change of a file. It replaces the text that it was made from and no other, and it takes its turn when that file is written now.
  fn plan(&mut self, act: Name, new: act::Write, state: Option<String>) -> Result<Option<Task>> {
    let real = self.places.real(&new.cwd, &new.path);
    let (basis, was) = match (state.map(|state| serde_json::from_str(&state)).transpose()?, new.base.clone()) {
      (Some(Written::Planned(path, before, after)), _) => (Basis::Seen(before.clone()), Some((path, before, after))),
      (Some(Written::Seen(seen)), _) => (Basis::Seen(seen), None),
      (None, Some(base)) => (Basis::Made(base), None),
      (None, None) => {
        let seen = self.log.seen(&act.0, &real.display().to_string())?;
        self.log.state(&act.0, &act.1, &serde_json::to_string(&Written::Seen(seen.clone()))?)?;
        (Basis::Seen(seen), None)
      }
    };
    let at = files::identity(&real);
    let task = Task::Plan { act: act.clone(), real, new, basis, was };
    if let Some(turns) = self.writes.get_mut(&at) {
      turns.later.push_back((act, task));
      return Ok(None);
    }
    self.writes.insert(at, Turns { now: act, later: VecDeque::new() });
    Ok(Some(task))
  }

  /// The next write of the file that this act wrote, when it was a write.
  fn follow(&mut self, act: &Name) -> Option<Task> {
    let at = self.writes.iter().find(|(_, turns)| turns.now == *act).map(|(at, _)| at.clone())?;
    let turns = self.writes.get_mut(&at)?;
    while let Some((next, task)) = turns.later.pop_front() {
      if self.open.contains_key(&next) {
        turns.now = next;
        return Some(task);
      }
    }
    self.writes.remove(&at);
    None
  }

  fn job(&self, (mind, name): &Name) -> PathBuf {
    self.folder.join("jobs").join(format!("{mind}.{name}"))
  }

  fn settle(&mut self, acts: &[Name]) -> Result<()> {
    for act in acts {
      self.open.remove(act);
    }
    Ok(self.log.settle(acts)?)
  }

  /// Ask a model. The turns that it read before stand at the start, byte for byte, so its provider can find them in its cache.
  fn ask(&mut self, act: Name, one: act::Reply) -> Result<Option<Task>> {
    let folder = self.job(&act);
    let Some(life) = self.minds.get_mut(&act.0) else { return Ok(None) };
    if folder.exists() {
      return Ok(Some(Task::Job { act, folder, reply: true }));
    }
    life.asked.truncate(one.same);
    let same = life.asked.len();
    life.asked.extend(one.new);
    let Some(kit) = self.config.running().find(|kit| kit.answers(&one.model)) else {
      self.end(&act, Err(format!("no kit that is on answers for the model {}", one.model)), None);
      return Ok(None);
    };
    let system = self.shipped.system(&self.config, &life.texts)?;
    let ask = json!({"model": one.model, "system": system, "turns": life.asked, "same": same, "mind": act.0, "settings": self.config.given(kit)}).to_string();
    let spec = Spec { program: vec![kit.folder.join(&kit.program).display().to_string()], cwd: folder.clone(), env: Vec::new(), timeout: None, apart: true };
    Ok(Some(Task::Lay { act, folder, made: Made { spec, files: vec![("ask.json", ask.into_bytes())] }, reply: true }))
  }

  /// Give a mind a kit that it asks for, with those that this one needs.
  fn take(&mut self, act: &Name, name: &str) -> Result<()> {
    let (mut names, mut runs, mut at) = (vec![name.to_owned()], Vec::new(), 0);
    while let Some(name) = names.get(at).cloned() {
      let kit = match self.config.wanted(&name) {
        Ok(kit) => kit,
        Err(why) => {
          self.end(act, Err(why), None);
          return Ok(());
        }
      };
      runs.extend(shipped::run(&self.config, kit)?);
      for need in &kit.needs {
        if !names.contains(need) {
          names.push(need.clone());
        }
      }
      at += 1;
    }
    if runs.is_empty() {
      self.end(act, Err(format!("the kit {name} brings nothing for a mind")), None);
      return Ok(());
    }
    for run in runs.iter().rev() {
      if self.minds.get(&act.0).is_some_and(|life| !life.texts.kits.contains(run)) {
        self.give(&act.0, &took(run))?;
      }
    }
    self.end(act, Ok(json!(true)), None);
    Ok(())
  }

  /// Bring a prompt to the mind that must answer it. A prompt to a person waits in the log until one answers.
  fn pass(&mut self, act: &Name, one: &act::Prompt) {
    let to = &one.to;
    if to.starts_with('@') {
      return;
    }
    if self.minds.contains_key(to) {
      let said = json!(["prompt", id(act, to), one.shape, one.text, one.craft]).to_string();
      self.hear(to, Event { mind: to.clone(), key: Some(heard(act)), said, ..Event::default() });
    } else {
      self.end(act, Err(format!("no mind is named {to}")), None);
    }
  }

  /// The act that a prompt answers, by the name that its reader knows. A prompt of a person answers none.
  fn asker(&self, mind: &str, id: &str) -> Option<Name> {
    let act = id.split_once('.').map_or_else(|| (mind.to_owned(), id.to_owned()), |(asker, name)| (asker.to_owned(), name.to_owned()));
    self.open.contains_key(&act).then_some(act)
  }

  fn close(&mut self, act: Name, one: &act::Close) -> Result<()> {
    match self.asker(&act.0, &one.id) {
      // Who took his question back hears no answer to it.
      Some(asker) if !self.log.stopped(&asker.0, &asker.1)? => self.end(&asker, Ok(one.value.clone()), Some(act)),
      _ => self.settle(&[act])?,
    }
    Ok(())
  }

  /// End an act that its mind gave up. A job stays open until nothing of it runs, and one that has no folder yet never starts. A prompt to
  /// another mind stays open until that one has heard of the stop.
  fn stop(&mut self, act: Name, name: &str) -> Result<()> {
    self.leave((act.0.clone(), name.to_owned()))?;
    self.settle(&[act])
  }

  fn leave(&mut self, which: Name) -> Result<()> {
    match self.open.get(&which).map(|said| Act::of(said)) {
      Some(Ok(Act::Bash(_) | Act::Reply(_))) => {
        let folder = self.job(&which);
        self.log.state(&which.0, &which.1, STOP)?;
        return job::stop(&folder).map_err(Fault::at(&folder));
      }
      // A birth goes to its end, since a mind that is not born yet cannot stand alone.
      Some(Ok(Act::Mind(_))) => return Ok(()),
      Some(Ok(Act::Prompt(one))) => {
        self.log.state(&which.0, &which.1, STOP)?;
        self.recall(which, &one.to)
      }
      _ => self.settle(&[which]),
    }
  }

  /// Take a prompt back from the mind that was asked. Only the step in which that mind hears so ends the act, so no kill loses the stop.
  fn recall(&mut self, which: Name, to: &str) -> Result<()> {
    if !self.minds.contains_key(to) {
      return self.settle(&[which]);
    }
    let name = id(&which, to);
    self.hear(to, Event { mind: to.to_owned(), key: Some(format!("stop {name}")), said: json!(["stop", name]).to_string(), settles: vec![which], ..Event::default() });
    Ok(())
  }

  /// A new mind, fresh or a copy of another one.
  fn mind(&mut self, act: &Name, one: &act::Mind, state: Option<String>) -> Result<Option<Task>> {
    let source = &one.source;
    let copy = (!source.is_empty()).then_some(source.as_str());
    if let Some(source) = copy && !self.minds.contains_key(source) {
      self.end(act, Err(format!("no mind is named {source}")), None);
      return Ok(None);
    }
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
    self.log.state(&act.0, &act.1, &name)?;
    let mut task = None;
    if !self.minds.contains_key(&name) {
      self.birth(&name, copy)?;
      task = Some(self.wake(&name)?);
    }
    if self.log.knows(&name, "born")? {
      self.end(act, Ok(json!(name)), None);
    } else if let Some(life) = self.minds.get_mut(&name) {
      // Nothing comes before it: a copy that hears another event first goes on as its source.
      let mut given = one.given.as_object().cloned().unwrap_or_default();
      given.insert("by".to_owned(), json!(act.0));
      life.queue.push_front((Event { mind: name.clone(), key: Some("born".to_owned()), said: json!(["born", name, one.model, given]).to_string(), ..Event::default() }, 0));
    }
    Ok(task)
  }

  /// A mind is born once its first step stands in the log. Until then the act that asks for it stays open, so a start after a kill begins
  /// the birth again. A birth that fails leaves no mind, and who asked hears why. The main mind is asked for by nobody.
  fn born(&mut self, name: &str, got: Answer<()>) -> Result<()> {
    let Some(act) = self.log.maker(name)? else {
      if let Err(why) = got {
        self.halt(name, &why);
      }
      return Ok(());
    };
    if got.is_err() {
      self.minds.remove(name);
      self.log.unborn(name)?;
    }
    if !self.minds.contains_key(&act.0) {
      return self.settle(&[act]);
    }
    self.end(&act, got.map(|()| json!(name)), None);
    Ok(())
  }

  /// What a client asked, line by line.
  fn heard(&mut self, client: u64, lines: Option<(Vec<String>, Vec<u8>)>) -> Result<Vec<Task>> {
    let Some((lines, rest)) = lines else {
      self.clients.remove(&client);
      return Ok(Vec::new());
    };
    let mut tasks = Vec::new();
    for line in lines {
      let Some(one) = self.clients.get_mut(&client) else { return Ok(Vec::new()) };
      let (to, key, words, settles) = match one.asked(&line) {
        Ok(Asked::Nothing) => continue,
        Ok(Asked::Look { key, look }) => {
          tasks.push(Task::Look { client, key, places: self.places.clone(), config: Box::new(self.config.clone()), look });
          continue;
        }
        Ok(Asked::Older { before, most }) => {
          one.put(&json!({"older": self.log.older(before, most)?}));
          continue;
        }
        Ok(Asked::Event { to, key, words }) => (to, key, Value::Array(words), Vec::new()),
        Ok(Asked::Answer { to, name, key, value }) => match self.log.question(&to, &name)?.map(|said| Act::of(&said)) {
          Some(Ok(Act::Prompt(asked))) if asked.to == "@people" || asked.to == one.who => {
            let words = json!(["answer", one.who, name, value, asked.shape]);
            (to.clone(), key, words, vec![(to, name)])
          }
          Some(Ok(Act::Prompt(asked))) => {
            one.refuse(&key, &format!("{} must answer this, and not {}", asked.to, one.who));
            continue;
          }
          _ => {
            one.refuse(&key, &format!("{to} asked nobody by the name {name}"));
            continue;
          }
        },
        Err(why) => {
          one.refuse("", &why);
          continue;
        }
      };
      match self.minds.get(&to) {
        None => {
          one.refuse(&key, &format!("no mind is named {to}"));
          continue;
        }
        Some(Life { halted: Some(why), .. }) => {
          one.refuse(&key, &format!("{to} cannot go on: {why}"));
          continue;
        }
        Some(_) => {}
      }
      // The key names the person too, so nobody takes the key of another or one of furb.
      let event = Event { mind: to, key: Some(format!("{} {key}", one.who)), said: words.to_string(), settles, client: Some((client, key)), ..Event::default() };
      if self.known(&event)? {
        continue;
      }
      match words.get(2).and_then(Value::as_str).filter(|_| words.get(0) == Some(&json!("command"))).and_then(|line| self.refuses(&event.mind, line)) {
        Some(why) => self.tell(&event, Err(why)),
        None => self.hear(&event.mind.clone(), event),
      }
    }
    tasks.extend(self.clients.get(&client).map(|one| Task::Hear { client, stream: Rc::clone(&one.stream), rest }));
    Ok(tasks)
  }

  /// What each client has not read yet. The log is the only queue, so a slow client costs no memory.
  fn sends(&mut self) -> Result<Vec<Task>> {
    let halted: Vec<(String, String)> = self.minds.iter().filter_map(|(name, life)| life.halted.clone().map(|why| (name.clone(), why))).collect();
    let (jobs, mut tasks) = (self.folder.join("jobs"), Vec::new());
    for (id, client) in &mut self.clients {
      if client.sending {
        continue;
      }
      let mut bytes = mem::take(&mut client.said);
      if let (Some(from), Some(last)) = (client.from, client.last.take()) {
        client.from = Some(from.max(self.log.head()?.saturating_sub(last)));
        line(&mut bytes, &json!({"open": self.log.open_facts()?}));
      }
      if let Some(from) = client.from {
        for fact in self.log.facts(from, 500)? {
          client.from = Some(fact.n);
          line(&mut bytes, &json!({"fact": fact}));
        }
        for (mind, waits) in &self.waits {
          if client.waiting.get(mind) != Some(waits) {
            bytes.extend_from_slice(format!("{{\"waits\":{{{}:{waits}}}}}\n", json!(mind)).as_bytes());
            client.waiting.insert(mind.clone(), waits.clone());
          }
        }
        for (mind, commands) in &self.commands {
          if client.commands.get(mind) != Some(commands) {
            line(&mut bytes, &json!({"commands": {mind: commands}}));
            client.commands.insert(mind.clone(), commands.clone());
          }
        }
        if client.config != self.read {
          line(&mut bytes, &json!({"config": self.config.said()}));
          client.config = self.read;
        }
        client.flows.retain(|act, _| self.open.contains_key(act));
        for (act, _) in self.open.iter().filter(|(_, said)| flows(said)) {
          let from = client.flows.entry(act.clone()).or_default();
          if let Some((text, upto)) = job::more(&jobs.join(format!("{}.{}/out", act.0, act.1)), *from) {
            *from = upto;
            line(&mut bytes, &json!({"flow": [act.0, act.1, text]}));
          }
        }
        for gone in client.minds.extract_if(.., |mind, _| !self.works.contains_key(mind)) {
          line(&mut bytes, &json!({"minds": {gone.0: null}}));
        }
        for (mind, works) in &self.works {
          if client.minds.get(mind) != Some(works) {
            line(&mut bytes, &json!({"minds": {mind: works}}));
            client.minds.insert(mind.clone(), works.clone());
          }
        }
        if client.halted != halted {
          line(&mut bytes, &json!({"halted": halted}));
          client.halted.clone_from(&halted);
        }
      }
      if !bytes.is_empty() {
        client.sending = true;
        tasks.push(Task::Send { client: *id, stream: Rc::clone(&client.stream), bytes });
      }
    }
    Ok(tasks)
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
pub(crate) async fn live(mut session: Session, door: UnixListener, once: bool) -> Result<()> {
  let mut work = FuturesUnordered::new();
  work.push(run(Task::Accept(Rc::new(door))));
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
      done = work.select_next_some() => Some(done),
      () = sleep(session.rest()).fuse() => None,
    };
    if let Some(done) = done {
      for task in session.took(done)? {
        work.push(run(task));
      }
    }
  }
}
