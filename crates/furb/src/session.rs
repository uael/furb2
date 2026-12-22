//! session: one thread owns a session whole. Its loop takes one thing that ended at a time, keeps it in the log, and starts what follows.
//! All that waits or computes is a future of that loop, so no lock and no queue between threads stands on the way of a step.
use crate::{
  door::{self, Asked, Client},
  fault::{Fault, Result},
  files::{self, Answer, Change, Got, Places},
  guest::{Guest, Heap, Said, Stopped},
  job::{self, How, Spec},
  log::{Event, Log, Open, PAGE, Past, kind},
  shipped::{Shipped, Texts},
};
use compio::{net::{UnixListener, UnixStream}, runtime::spawn_blocking, time::sleep};
use futures_util::{FutureExt as _, StreamExt as _, select_biased, stream::FuturesUnordered};
use serde_json::{Value, json, value::RawValue};
use std::{collections::{BTreeMap, HashMap, VecDeque}, fs, hash::{DefaultHasher, Hasher as _}, mem, path::{Path, PathBuf}, rc::Rc, time::{Duration, SystemTime, UNIX_EPOCH}};

/// The mind that a person speaks to when he names nobody.
pub(crate) const MAIN: &str = "main";
/// After so many events the pages of a heap are saved, so a start plays at most so many again.
const EVERY: u32 = 32;

type Name = (String, String);

/// What the loop waits for.
pub(crate) enum Task {
  Open { mind: String, base: PathBuf, texts: String, guest: Rc<Guest>, pages: Vec<(usize, Vec<u8>)>, size: usize, past: Vec<Past> },
  Step { heap: Box<Heap>, event: Event, row: i64, at: f64 },
  Job { act: Name, folder: PathBuf, made: Option<Made>, reply: bool },
  Read { act: Name, places: Places, path: String, cwd: String },
  Files { act: Name, places: Places, patterns: Vec<String>, known: HashMap<String, String>, most: usize, cwd: String },
  Plan { act: Name, places: Places, path: String, cwd: String, new: New, seen: Option<String>, was: Option<(PathBuf, Option<String>, String)> },
  Make { act: Name, change: Change },
  Accept(Rc<UnixListener>),
  Hear { client: u64, stream: Rc<UnixStream>, rest: Vec<u8> },
  Send { client: u64, stream: Rc<UnixStream>, bytes: Vec<u8> },
}

/// The folder of a job that does not stand yet.
pub(crate) struct Made {
  spec: Spec,
  files: Vec<(&'static str, Vec<u8>)>,
}

pub(crate) enum New {
  Whole(String),
  Pairs(Vec<(String, String)>),
}

/// What ended.
pub(crate) enum Done {
  Opened { mind: String, got: Result<(Box<Heap>, Vec<u64>, Option<f64>)> },
  Stepped { heap: Box<Heap>, event: Event, row: i64, at: f64, said: Result<Said, Stopped> },
  Ended { act: Name, got: Answer<Got> },
  Planned { act: Name, change: Change },
  Came { door: Rc<UnixListener>, stream: Option<UnixStream> },
  Heard { client: u64, lines: Option<(Vec<String>, Vec<u8>)> },
  Sent { client: u64, well: bool },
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
  clients: BTreeMap<u64, Client>,
  came: u64,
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

fn ended(value: Value) -> Got {
  Got { value, seen: Vec::new() }
}

/// Run on another thread what blocks.
async fn apart<T: Send + 'static>(work: impl FnOnce() -> Answer<T> + Send + 'static) -> Answer<T> {
  spawn_blocking(work).await.unwrap_or_else(|why| Err(format!("furb itself failed: {why:?}")))
}

async fn run(task: Task) -> Done {
  match task {
    Task::Open { mind, base, texts, guest, pages, size, past } => Done::Opened { got: opened(&base, &texts, &guest, pages, size, past).await, mind },
    Task::Step { mut heap, event, row, at } => {
      let said = heap.step(at, row, &event.said).await;
      Done::Stepped { heap, event, row, at, said }
    }
    Task::Job { act, folder, made, reply } => Done::Ended { got: worked(folder, made, reply).await, act },
    Task::Read { act, places, path, cwd } => Done::Ended { act, got: apart(move || files::read(&places, &path, &cwd)).await },
    Task::Files { act, places, patterns, known, most, cwd } => Done::Ended { act, got: apart(move || Ok(files::files(&places, &patterns, &known, most, &cwd))).await },
    Task::Plan { act, places, path, cwd, new, seen, was } => {
      let planned = apart(move || {
        if let Some((path, before, after)) = was && files::stands(&path, before.as_deref(), &after)? {
          return Ok(Err(Got { value: json!(true), seen: vec![(path.display().to_string(), after)] }));
        }
        match new {
          New::Whole(text) => files::write(&places, &path, text, &cwd, |_| seen),
          New::Pairs(pairs) => files::edit(&places, &path, &pairs, &cwd),
        }.map(Ok)
      }).await;
      match planned {
        Ok(Ok(change)) => Done::Planned { act, change },
        Ok(Err(got)) => Done::Ended { act, got: Ok(got) },
        Err(why) => Done::Ended { act, got: Err(why) },
      }
    }
    Task::Make { act, change } => Done::Ended { act, got: apart(move || change.make()).await },
    Task::Accept(door) => {
      let stream = door.accept().await.ok().map(|(stream, _)| stream);
      Done::Came { door, stream }
    }
    Task::Hear { client, stream, rest } => Done::Heard { client, lines: door::lines(&stream, rest).await },
    Task::Send { client, stream, bytes } => Done::Sent { client, well: door::send(&stream, bytes).await },
  }
}

/// A heap from its saved pages, brought to its last event. Each act of the past must come out as the log holds it.
async fn opened(base: &Path, texts: &str, guest: &Guest, pages: Vec<(usize, Vec<u8>)>, size: usize, past: Vec<Past>) -> Result<(Box<Heap>, Vec<u64>, Option<f64>)> {
  let mut image = match fs::read(base) {
    Ok(image) => image,
    Err(_) => {
      let image = guest.boot(texts).await?;
      files::replace(base, &image).map_err(Fault::at(base))?;
      image
    }
  };
  image.resize(size.max(image.len()), 0);
  for (at, page) in pages {
    let place = image.get_mut(at * PAGE..at * PAGE + page.len()).ok_or_else(|| Fault::Refused(format!("page {at} stands past its heap")))?;
    place.copy_from_slice(&page);
  }
  let mut heap = Box::new(guest.wake(&image).await?);
  let prints = prints(&image);
  drop(image);
  let mut clock = None;
  for event in past {
    let said = heap.step(event.at, event.row, &event.said).await.map_err(|why| Fault::Refused(format!("row {} of the past does not run again: {why:?}", event.row)))?;
    if !said.acts.iter().map(|act| act.get()).eq(event.acts.iter().map(String::as_str)) {
      return Err(Fault::Refused(format!("row {} of the past gives other acts now: {:?} and not {:?}", event.row, said.acts, event.acts)));
    }
    clock = said.clock;
  }
  Ok((heap, prints, clock))
}

async fn worked(folder: PathBuf, made: Option<Made>, reply: bool) -> Answer<Got> {
  let place = folder.clone();
  if let Some(made) = made {
    apart(move || {
      let files: Vec<(&str, &[u8])> = made.files.iter().map(|(name, text)| (*name, text.as_slice())).collect();
      job::make(&place, &made.spec, &files).map_err(|why| format!("{}: {why}", place.display()))
    }).await?;
  }
  let end = job::end(folder.clone()).await?;
  apart(move || {
    let out = job::output(&folder.join("out"));
    let code = end.code.get();
    if reply {
      return if end.how == How::Ended && code == 0 { door::replied(&fs::read_to_string(folder.join("out")).map_err(|why| why.to_string())?).map(ended) } else { Err(job::output(&folder.join("err")) + &out) };
    }
    let more = if end.left { "\n[a part of it still runs after its end]" } else { "" };
    match end.how {
      How::Ended | How::Failed => Ok(ended(json!([code, out + more]))),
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
    Ok(Self { log, guest, shipped, places, folder, minds: BTreeMap::new(), open: BTreeMap::new(), clients: BTreeMap::new(), came: 0 })
  }

  /// Everything that a start must do. It looks at the log alone, so it does not ask how the last daemon ended.
  fn begin(&mut self, model: &str) -> Result<Vec<Task>> {
    let mut tasks = Vec::new();
    if self.log.minds()?.is_empty() {
      self.birth(MAIN, None)?;
    }
    for mind in self.log.minds()? {
      tasks.push(self.wake(&mind.name)?);
    }
    self.hear(MAIN, Event { mind: MAIN.to_owned(), key: Some("born".to_owned()), said: json!(["born", MAIN, model]).to_string(), settles: Vec::new() });
    for act in self.log.open_acts()? {
      tasks.extend(self.start(act)?);
    }
    Ok(tasks)
  }

  /// Keep the texts that a new mind runs on, and the mind itself.
  fn birth(&mut self, name: &str, copy: Option<&str>) -> Result<()> {
    if let Some(source) = copy {
      return self.log.copy(name, source);
    }
    let texts = self.shipped.texts(&self.places.folder)?;
    let path = self.shipped.home.join("images").join(texts.digest() + ".json");
    if !path.exists() {
      files::replace(&path, texts.said().as_bytes()).map_err(Fault::at(&path))?;
    }
    self.log.birth(name, &texts.digest())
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
    self.minds.insert(name.to_owned(), Life { heap: None, queue, stepping: was, row, at, clock: None, prints: Vec::new(), since: 0, asked, texts, halted: None });
    self.renew(name)?;
    Ok(Task::Open {
      mind: name.to_owned(),
      base: images.join(format!("{}.{}", mind.base, self.guest.name())),
      texts: said,
      guest: Rc::clone(&self.guest),
      pages: self.log.pages(name)?,
      size: usize::try_from(mind.size).unwrap_or(0),
      past: self.log.past(name, mind.saved)?,
    })
  }

  /// Give a mind each text of furb that changed since it last ran.
  fn renew(&mut self, name: &str) -> Result<()> {
    let new = self.shipped.texts(&self.places.folder)?;
    let Some(life) = self.minds.get(name) else { return Ok(()) };
    let mut events = Vec::new();
    if life.texts.engine != new.engine {
      events.push(json!(["furb", new.engine]));
    }
    events.extend(new.kits.iter().filter(|kit| !life.texts.kits.contains(kit)).map(|(kit, code)| json!(["kit", kit, code])));
    for said in events {
      self.hear(name, Event { mind: name.to_owned(), key: None, said: said.to_string(), settles: Vec::new() });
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
    let (mind, name) = act;
    let said = match got {
      Ok(value) => json!(["done", name, value, null]),
      Err(why) => json!(["done", name, null, why]),
    };
    let settles = [Some(act.clone()), also].into_iter().flatten().collect();
    self.hear(mind, Event { mind: mind.clone(), key: Some(format!("done {name}")), said: said.to_string(), settles });
  }

  /// Each mind that rests and has something to hear takes one step.
  fn due(&mut self) -> Result<Vec<Task>> {
    let now = now();
    let mut tasks = Vec::new();
    for (name, life) in &mut self.minds {
      if life.heap.is_none() || life.halted.is_some() {
        continue;
      }
      let (mut event, cuts) = loop {
        let Some((event, cuts)) = life.queue.pop_front() else {
          if life.clock.is_some_and(|due| due <= now) {
            life.clock = None;
            break (Event { mind: name.clone(), key: None, said: json!(["tick"]).to_string(), settles: Vec::new() }, 0);
          }
          break (Event { mind: String::new(), key: None, said: String::new(), settles: Vec::new() }, 0);
        };
        if let Some(key) = &event.key && self.log.knows(name, key)? {
          continue;
        }
        break (event, cuts);
      };
      if event.mind.is_empty() {
        continue;
      }
      let (row, at) = (life.row + 1, now.max(life.at));
      event.said = event.said.replacen("\"prompt?\"", &format!("\"prompt{row}\""), 1);
      life.stepping = cuts;
      if let Some(heap) = life.heap.take() {
        tasks.push(Task::Step { heap, event, row, at });
      }
    }
    tasks.extend(self.sends()?);
    Ok(tasks)
  }

  /// How long nothing can be due but what the loop waits for.
  fn rest(&self) -> Duration {
    let due = self.minds.values().filter(|life| life.heap.is_some()).filter_map(|life| life.clock).fold(f64::INFINITY, f64::min);
    Duration::from_secs_f64((due - now()).clamp(0.0, 60.0))
  }

  fn took(&mut self, done: Done) -> Result<Vec<Task>> {
    match done {
      Done::Opened { mind, got } => {
        if let Some(life) = self.minds.get_mut(&mind) {
          match got {
            Ok((heap, prints, clock)) => (life.heap, life.prints, life.clock) = (Some(heap), prints, clock),
            Err(why) => life.halted = Some(why.to_string()),
          }
        }
        Ok(Vec::new())
      }
      Done::Stepped { heap, event, row, at, said } => match said {
        Ok(said) => self.stepped(heap, &event, row, at, said),
        Err(why) => {
          drop(heap);
          self.cut(event, row, at, why)
        }
      },
      Done::Ended { act, got } => {
        if self.open.contains_key(&act) {
          let got = match got {
            Ok(got) => {
              for (path, digest) in got.seen {
                self.log.saw(&act.0, &path, &digest)?;
              }
              Ok(got.value)
            }
            Err(why) => Err(why),
          };
          self.end(&act, got, None);
        }
        Ok(Vec::new())
      }
      Done::Planned { act, change } => {
        if !self.open.contains_key(&act) {
          return Ok(Vec::new());
        }
        self.log.state(&act.0, &act.1, &json!([change.path, change.before, change.after]).to_string())?;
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

  fn stepped(&mut self, heap: Box<Heap>, event: &Event, row: i64, at: f64, said: Said) -> Result<Vec<Task>> {
    let acts = self.log.took(event, row, at, &said.acts, &said.waits.to_string())?;
    for act in &event.settles {
      self.open.remove(act);
    }
    if let Some(life) = self.minds.get_mut(&event.mind) {
      life.row = row + i64::try_from(said.acts.len()).unwrap_or(0);
      (life.at, life.clock, life.heap) = (at, said.clock, Some(heap));
      life.since += 1;
      if matches!(kind(&event.said), "furb" | "kit") {
        life.texts.after(&event.said)?;
      }
      if life.since >= EVERY {
        self.save(&event.mind)?;
      }
    }
    if let Some(key) = &event.key {
      for client in self.clients.values_mut() {
        client.kept(key, row);
      }
    }
    let mut tasks = Vec::new();
    for act in acts {
      tasks.extend(self.start(act)?);
    }
    Ok(tasks)
  }

  /// Keep the pages of a heap that differ from those that stand.
  fn save(&mut self, name: &str) -> Result<()> {
    let Some(life) = self.minds.get_mut(name) else { return Ok(()) };
    let Some(heap) = &life.heap else { return Ok(()) };
    let memory = heap.memory();
    let new = prints(memory);
    let changed = memory.chunks(PAGE).enumerate().filter(|(at, _)| life.prints.get(*at) != new.get(*at));
    self.log.save(name, life.row, memory.len(), changed)?;
    (life.prints, life.since) = (new, 0);
    Ok(())
  }

  /// A step that was cut changed nothing. The program that ran is stopped, then the same event comes again. When it is cut once more,
  /// its act ends with that as its fault. A third time says that the mind itself cannot go on.
  fn cut(&mut self, event: Event, row: i64, at: f64, why: Stopped) -> Result<Vec<Task>> {
    let (program, why) = match why {
      Stopped::Cut { program, why } => (program, why),
      Stopped::Raised(why) => (String::new(), why),
    };
    self.log.cut(&event, row, at, &why)?;
    let mind = event.mind.clone();
    let task = self.wake(&mind)?;
    let Some(life) = self.minds.get_mut(&mind) else { return Ok(Vec::new()) };
    let cuts = life.stepping + 1;
    match cuts {
      1 if !program.is_empty() => {
        life.queue.push_front((event, cuts));
        life.queue.push_front((Event { mind, key: None, said: json!(["stop", program]).to_string(), settles: Vec::new() }, cuts));
      }
      1 | 2 => {
        let words: Vec<Value> = serde_json::from_str(&event.said)?;
        let told = format!("{} computed too long or grew too large, so its step was undone: {why}", if program.is_empty() { "furb" } else { &program });
        let said = if kind(&event.said) == "done" { json!(["done", words.get(1), null, told]) } else { json!(["say", "furb", "", "", told]) };
        life.queue.push_front((Event { said: said.to_string(), ..event }, 3));
      }
      _ => life.halted = Some(why),
    }
    Ok(vec![task])
  }

  /// Do what an act asks. The log holds it already, so a kill here loses nothing: the next start comes through here again.
  fn start(&mut self, act: Open) -> Result<Option<Task>> {
    let Open { mind, name, said, state } = act;
    let words: Vec<Value> = serde_json::from_str(&said)?;
    let act: Name = (mind, name);
    self.open.insert(act.clone(), said);
    let places = self.places.clone();
    let task = match words.as_slice() {
      [Value::String(kind), _, Value::String(command), Value::String(stdin), timeout, Value::String(cwd)] if kind == "bash" => {
        let spec = Spec { program: ["bash", "-c", command].map(str::to_owned).to_vec(), cwd: places.real(".", cwd), env: Vec::new(), timeout: timeout.as_f64(), apart: false };
        let made = Some(Made { spec, files: vec![("stdin", stdin.clone().into_bytes())] });
        Task::Job { folder: self.job(&act), act, made, reply: false }
      }
      [Value::String(kind), _, Value::String(model), Value::Number(same), Value::Array(new)] if kind == "reply" => return self.ask(act, model, same.as_u64(), new),
      [Value::String(kind), _, code] if kind == "craft" => {
        self.end(&act, Ok(json!([code, 0])), None);
        return Ok(None);
      }
      [Value::String(kind), _, Value::String(path), Value::String(cwd)] if kind == "read" => Task::Read { act, places, path: path.clone(), cwd: cwd.clone() },
      [Value::String(kind), _, patterns, known, most, Value::String(cwd)] if kind == "files" => {
        let most = most.as_u64().and_then(|most| usize::try_from(most).ok()).unwrap_or(0);
        Task::Files { act, places, patterns: serde_json::from_value(patterns.clone())?, known: serde_json::from_value(known.clone())?, most, cwd: cwd.clone() }
      }
      [Value::String(kind), _, Value::String(path), new, Value::String(cwd)] if kind == "write" || kind == "edit" => {
        let new = if kind == "edit" { New::Pairs(serde_json::from_value(new.clone())?) } else { New::Whole(new.as_str().unwrap_or_default().to_owned()) };
        let seen = self.log.seen(&act.0, &places.real(cwd, path).display().to_string())?;
        let was = state.map(|state| serde_json::from_str(&state)).transpose()?;
        Task::Plan { act, places, path: path.clone(), cwd: cwd.clone(), new, seen, was }
      }
      [Value::String(kind), _, Value::String(to), shape, text, craft] if kind == "prompt" => {
        self.pass(&act, to, shape, text, craft);
        return Ok(None);
      }
      [Value::String(kind), _, Value::String(id), value] if kind == "close" => {
        self.close(act, id, value)?;
        return Ok(None);
      }
      [Value::String(kind), _, Value::String(id)] if kind == "stop" => {
        self.stop(act, id)?;
        return Ok(None);
      }
      [Value::String(kind), _, Value::String(to), about, text] if kind == "tell" => {
        if to != &act.0 && self.minds.contains_key(to) {
          let said = json!(["say", act.0, "", about, text]).to_string();
          self.hear(to, Event { mind: to.clone(), key: Some(format!("{}.{}", act.0, act.1)), said, settles: vec![act] });
        } else {
          self.settle(&[act])?;
        }
        return Ok(None);
      }
      [Value::String(kind), _, Value::String(label), Value::String(source), model] if kind == "mind" => return self.mind(&act, label, source, model, state),
      _ => {
        let why = format!("nothing here answers {}", words.first().and_then(Value::as_str).unwrap_or_default());
        self.end(&act, Err(why), None);
        return Ok(None);
      }
    };
    Ok(Some(task))
  }

  fn job(&self, (mind, name): &Name) -> PathBuf {
    self.folder.join("jobs").join(format!("{mind}.{name}"))
  }

  fn settle(&mut self, acts: &[Name]) -> Result<()> {
    for act in acts {
      self.open.remove(act);
    }
    self.log.settle(acts)
  }

  /// Ask a model. The turns that it read before stand at the start, byte for byte, so its provider can find them in its cache.
  fn ask(&mut self, act: Name, model: &str, same: Option<u64>, new: &[Value]) -> Result<Option<Task>> {
    let folder = self.job(&act);
    let Some(life) = self.minds.get_mut(&act.0) else { return Ok(None) };
    if folder.exists() {
      return Ok(Some(Task::Job { act, folder, made: None, reply: true }));
    }
    let same = same.and_then(|same| usize::try_from(same).ok()).unwrap_or(0).min(life.asked.len());
    life.asked.truncate(same);
    for turn in new {
      life.asked.push(serde_json::value::to_raw_value(turn)?);
    }
    let Some(answers) = self.shipped.provider(&self.places.folder, model)? else {
      self.end(&act, Err(format!("no kit answers for the model {model}")), None);
      return Ok(None);
    };
    let system = self.shipped.system(&life.texts)?;
    let ask = json!({"model": model, "system": system, "turns": life.asked, "same": same, "mind": act.0, "settings": answers.settings}).to_string();
    let spec = Spec { program: vec![answers.program.display().to_string()], cwd: folder.clone(), env: Vec::new(), timeout: None, apart: true };
    Ok(Some(Task::Job { act, folder, made: Some(Made { spec, files: vec![("ask.json", ask.into_bytes())] }), reply: true }))
  }

  /// Bring a prompt to the mind that must answer it. A prompt to a person waits in the log until one answers.
  fn pass(&mut self, act: &Name, to: &str, shape: &Value, text: &Value, craft: &Value) {
    let (mind, name) = act;
    if to.starts_with('@') {
      return;
    }
    let id = if to == mind { name.clone() } else { format!("{mind}.{name}") };
    if self.minds.contains_key(to) {
      let said = json!(["prompt", id, shape, text, craft]).to_string();
      self.hear(to, Event { mind: to.to_owned(), key: Some(format!("prompt {mind}.{name}")), said, settles: Vec::new() });
    } else {
      self.end(act, Err(format!("no mind is named {to}")), None);
    }
  }

  /// The act that a prompt answers, by the name that its reader knows. A prompt of a person answers none.
  fn asker(&self, mind: &str, id: &str) -> Option<Name> {
    let act = id.split_once('.').map_or_else(|| (mind.to_owned(), id.to_owned()), |(asker, name)| (asker.to_owned(), name.to_owned()));
    self.open.contains_key(&act).then_some(act)
  }

  fn close(&mut self, act: Name, id: &str, value: &Value) -> Result<()> {
    match self.asker(&act.0, id) {
      Some(asker) => self.end(&asker, Ok(value.clone()), Some(act)),
      None => self.settle(&[act])?,
    }
    Ok(())
  }

  /// End an act that its mind gave up.
  fn stop(&mut self, act: Name, id: &str) -> Result<()> {
    let which: Name = (act.0.clone(), id.to_owned());
    let words: Vec<Value> = self.open.get(&which).map(|said| serde_json::from_str(said)).transpose()?.unwrap_or_default();
    match words.as_slice() {
      [Value::String(kind), ..] if kind == "bash" || kind == "reply" => {
        let folder = self.job(&which);
        job::stop(&folder).map_err(Fault::at(&folder))?;
      }
      [Value::String(kind), _, Value::String(to), ..] if kind == "prompt" && self.minds.contains_key(to) => {
        let name = if *to == act.0 { id.to_owned() } else { format!("{}.{id}", act.0) };
        self.hear(to, Event { mind: to.clone(), key: Some(format!("stop {name}")), said: json!(["stop", name]).to_string(), settles: Vec::new() });
      }
      _ => {}
    }
    self.settle(&[which, act])
  }

  /// A new mind, fresh or a copy of another one.
  fn mind(&mut self, act: &Name, label: &str, source: &str, model: &Value, state: Option<String>) -> Result<Option<Task>> {
    let copy = (!source.is_empty()).then_some(source);
    if let Some(source) = copy && !self.minds.contains_key(source) {
      self.end(act, Err(format!("no mind is named {source}")), None);
      return Ok(None);
    }
    let name = state.unwrap_or_else(|| {
      let plain: String = label.chars().map(|c| if c.is_alphanumeric() { c } else { '-' }).collect();
      (1..).map(|n| if n == 1 { plain.clone() } else { format!("{plain}{n}") }).find(|name| !name.is_empty() && !self.minds.contains_key(name)).unwrap_or_default()
    });
    self.log.state(&act.0, &act.1, &name)?;
    let mut task = None;
    if !self.minds.contains_key(&name) {
      if let Some(source) = copy {
        self.save(source)?;
      }
      self.birth(&name, copy)?;
      task = Some(self.wake(&name)?);
    }
    self.hear(&name, Event { mind: name.clone(), key: Some("born".to_owned()), said: json!(["born", name, model]).to_string(), settles: Vec::new() });
    self.end(act, Ok(json!(name)), None);
    Ok(task)
  }

  /// What a client asked, line by line.
  fn heard(&mut self, client: u64, lines: Option<(Vec<String>, Vec<u8>)>) -> Result<Vec<Task>> {
    let Some((lines, rest)) = lines else {
      self.clients.remove(&client);
      return Ok(Vec::new());
    };
    for line in lines {
      let Some(one) = self.clients.get_mut(&client) else { return Ok(Vec::new()) };
      match one.asked(&line) {
        Ok(Asked::Nothing) => {}
        Ok(Asked::Event { to, key, words }) => {
          let to = if to.is_empty() { MAIN.to_owned() } else { to };
          if !self.minds.contains_key(&to) {
            one.refuse(&key, &format!("no mind is named {to}"));
          } else if self.log.knows(&to, &key)? {
            one.kept(&key, 0);
          } else {
            self.hear(&to, Event { mind: to.clone(), key: Some(key), said: Value::Array(words).to_string(), settles: Vec::new() });
          }
        }
        Ok(Asked::Answer { mind, name, key, value }) => {
          let act = (mind, name);
          let theirs = self.open.get(&act).is_some_and(|said| kind(said) == "prompt");
          if theirs {
            one.answers(&key, &format!("done {}", act.1));
            self.end(&act, Ok(value), None);
          } else {
            one.refuse(&key, "this question is answered, or was never asked");
          }
        }
        Err(why) => one.refuse("", &why),
      }
    }
    Ok(self.clients.get(&client).map(|one| Task::Hear { client, stream: Rc::clone(&one.stream), rest }).into_iter().collect())
  }

  /// What each client has not read yet. The log is the only queue, so a slow client costs no memory.
  fn sends(&mut self) -> Result<Vec<Task>> {
    let halted: Vec<(String, String)> = self.minds.iter().filter_map(|(name, life)| life.halted.clone().map(|why| (name.clone(), why))).collect();
    let mut tasks = Vec::new();
    for (id, client) in &mut self.clients {
      if client.sending {
        continue;
      }
      let mut bytes = mem::take(&mut client.said);
      if let Some(from) = client.from {
        for fact in self.log.facts(from, 500)? {
          client.from = Some(fact.n);
          serde_json::to_writer(&mut bytes, &json!({"fact": fact}))?;
          bytes.push(b'\n');
        }
        if client.halted != halted {
          serde_json::to_writer(&mut bytes, &json!({"halted": halted}))?;
          bytes.push(b'\n');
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

/// Live until the store fails. A kill at any moment ends it as well as anything else does.
pub(crate) async fn live(mut session: Session, door: UnixListener, model: &str) -> Result<()> {
  let mut work = FuturesUnordered::new();
  work.push(run(Task::Accept(Rc::new(door))));
  for task in session.begin(model)? {
    work.push(run(task));
  }
  loop {
    for task in session.due()? {
      work.push(run(task));
    }
    let done = select_biased! {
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
