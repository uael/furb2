//! What follows from each thing that happens. It owns how all sessions stand, and touches no disk, no process and no clock: what happened comes in, and what is
//! to be done goes out.

use crate::{site::Info, stand::{Open, Stand}, work::{Body, Came, Stepped}};
use furb_log::{Entry, row_of};
use furb_protocol::{Command, Did, Does, Hello, Line, May, Page, Row, Stands, State, Stuck, Told, What, Word};
use serde_json::{Value, json};
use std::{collections::{BTreeMap, BTreeSet}, mem, path::{Path, PathBuf}};

/// A session that hears nothing for so many seconds lets its Python go.
const STAYS: f64 = 10.0;
/// After so many seconds what found no place in a log is tried again.
const AGAIN: f64 = 15.0;
/// So many sessions keep their Python at once, though they have nothing to do.
const MOST: usize = 24;

/// Who wants an answer.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub(crate) enum Whom {
  Face(u64),
  /// A call `furb` of a session, by the id of that and the name of the call.
  Call(String, String),
}

pub(crate) enum Happened {
  Joined { face: u64, who: String, notes: BTreeMap<String, Value> },
  Left { face: u64 },
  Line { whom: Whom, line: Line },
  /// A session heard what came, and gives its Python back.
  Stepped { id: String, body: Option<Box<Body>>, stepped: Box<Stepped> },
  Rested { id: String },
  Came { id: String, came: Came },
  Grows { id: String, name: String, thinks: bool, from: u64, text: String },
  Stuck { id: String, name: String, stuck: Option<Stuck> },
  /// The past for a face that opened a session.
  Opened { face: u64, id: String, page: Page, commands: Option<Value> },
  Begun { whom: Whom, key: String, info: Info, project: PathBuf },
  Answered { whom: Whom, told: Told },
  Tick,
}

pub(crate) enum Act {
  Tell { face: u64, told: Told },
  Step { info: Info, stand: Stand, body: Option<Box<Body>>, came: Vec<Came> },
  Rest { info: Info, stand: Stand, body: Box<Body> },
  /// Begins the call of a row, or goes on with it.
  Start { info: Info, row: i64 },
  Stop { id: String, name: String },
  Hold { id: String, name: String, on: bool },
  Open { face: u64, info: Info, after: Option<i64>, most: usize, row: i64, commands: i64 },
  /// Answers what only the disk knows.
  Look { whom: Whom, line: Line, info: Option<Info>, row: i64 },
  Begin { whom: Whom, key: String, info: Info },
  Put(Info),
  Note { who: String, name: String, value: Value },
  Allow { who: String, project: String, may: Option<May> },
  End,
}

enum Phase {
  /// Its Python is not in memory.
  Away,
  /// A thread has it.
  Busy,
  Ready { since: f64, body: Option<Box<Body>> },
  /// It could not go on, at this moment.
  Halted { why: String, at: f64 },
}

struct Session {
  info: Info,
  stand: Stand,
  phase: Phase,
  /// What came and is in no log yet.
  inbox: Vec<Came>,
  /// The calls that a thread has already.
  started: BTreeSet<String>,
  /// The rows of its outbox that others have by now.
  heard: BTreeSet<i64>,
  /// Who follows it. One that still waits for the past keeps here what came meanwhile.
  faces: BTreeMap<u64, Option<Vec<Told>>>,
  stuck: BTreeMap<String, Stuck>,
  commands: Vec<Command>,
  /// What a program of somebody printed so far, for who waits for it.
  prints: BTreeMap<String, (Whom, String, String)>,
  /// The last number that an ask of a person got.
  asks: i64,
  shown: String,
}

struct Face {
  who: String,
  /// The projects whose list it follows: all for an empty name.
  list: Option<String>,
}

/// What somebody waits for who sent a line.
struct Waits {
  whom: Whom,
  key: String,
  ask: bool,
  run: bool,
}

pub(crate) struct Core {
  hello: Hello,
  sessions: BTreeMap<String, Session>,
  projects: BTreeMap<String, PathBuf>,
  people: Vec<(String, String, May)>,
  faces: BTreeMap<u64, Face>,
  waits: BTreeMap<String, Waits>,
  acts: Vec<Act>,
}

impl Session {
  fn new(info: Info, stand: Stand) -> Self {
    Self { info, stand, phase: Phase::Away, inbox: Vec::new(), started: BTreeSet::new(), heard: BTreeSet::new(), faces: BTreeMap::new(), stuck: BTreeMap::new(), commands: Vec::new(), prints: BTreeMap::new(), asks: 0, shown: String::new() }
  }

  fn stands(&self) -> Stands {
    let stand = &self.stand;
    let (mut does, mut why) = (stand.does(), String::new());
    if let Phase::Halted { why: halted, .. } = &self.phase {
      (does, why) = (Does::Halted, halted.clone());
    } else if self.info.ended {
      does = Does::Ended;
    } else if does == Does::Waits {
      why = stand.open.iter().next().map_or_default(|(row, one)| format!("{}{row}", one.kind));
    }
    Stands {
      id: self.info.id.clone(), name: self.info.name.clone(), project: self.info.project.clone(), folder: self.info.folder.clone(), by: self.info.by.clone(), does, why, since: stand.since, born: self.info.born, last: stand.at,
      first: stand.first.clone(), said: stand.said.clone(), question: stand.open.values().find(|one| one.asks_people()).map_or_default(|one| one.text.clone()),
      model: if stand.model.is_empty() { self.info.model.clone() } else { stand.model.clone() }, used: stand.used, window: stand.window, cost: stand.cost,
    }
  }

  fn state(&self) -> State {
    let mut runs = self.stand.runs();
    for one in &mut runs {
      one.stuck = self.stuck.get(&one.name).cloned();
    }
    let cwd = self.info.folder.join(if self.stand.cwd.is_empty() { "." } else { &self.stand.cwd });
    State { stands: self.stands(), cwd, runs, asks: self.stand.asks(), owes: self.stand.owes.clone(), held: self.stand.held.clone(), clock: self.stand.clock, commands: self.commands.clone(), row: self.stand.row, read: self.stand.read }
  }

  /// When something comes due for it by itself.
  fn next(&self) -> Option<f64> {
    let clock = if self.info.ended { None } else { self.stand.clock };
    match &self.phase {
      Phase::Busy => None,
      Phase::Away => clock,
      Phase::Ready { since, .. } => Some(clock.map_or(since + STAYS, |clock| clock.min(since + STAYS))),
      Phase::Halted { at, .. } => (!self.inbox.is_empty()).then_some(at + AGAIN),
    }
  }
}

/// The commands of all kits as data, from the parameters as Python writes them.
fn commands(kits: &Value) -> Vec<Command> {
  let mut all = Vec::new();
  for (kit, one) in kits.as_object().into_iter().flatten() {
    for (name, told) in one.as_object().into_iter().flatten() {
      let words = told.get(0).and_then(Value::as_array).into_iter().flatten().filter_map(Value::as_str).map(word).collect();
      let about = told.get(1).and_then(Value::as_str).unwrap_or_default().to_owned();
      all.push(Command { name: name.clone(), kit: kit.clone(), about, words });
    }
  }
  all
}

fn word(text: &str) -> Word {
  let name: String = text.chars().take_while(|c| !matches!(c, ':' | '=')).collect();
  let rest = text.get(name.len()..).unwrap_or_default();
  let (kind, must) = match rest.strip_prefix(':') {
    Some(kind) => kind.split_once(" = ").map_or((kind, true), |(kind, _)| (kind, false)),
    None => ("", rest.is_empty() && !name.starts_with('*')),
  };
  let kind = kind.trim().trim_matches('\'').to_owned();
  let choices = kind.strip_prefix("typing.Literal[").and_then(|all| all.strip_suffix(']')).and_then(|all| serde_json::from_str(&format!("[{}]", all.replace('\'', "\""))).ok()).unwrap_or_default();
  Word { name: name.trim().to_owned(), kind, choices, must }
}

impl Core {
  /// The sessions as the index holds them. Those that were at work go on at once.
  pub(crate) fn new(hello: Hello, sessions: Vec<(Info, Stand, bool)>, projects: BTreeMap<String, PathBuf>, people: Vec<(String, String, May)>) -> Self {
    let busy: Vec<String> = sessions.iter().filter(|(.., busy)| *busy).map(|(info, ..)| info.id.clone()).collect();
    let sessions = sessions.into_iter().map(|(info, stand, _)| (info.id.clone(), Session::new(info, stand))).collect();
    let mut core = Self { hello, sessions, projects, people, faces: BTreeMap::new(), waits: BTreeMap::new(), acts: Vec::new() };
    for id in busy {
      core.steps(&id, true);
    }
    core
  }

  /// The next moment at which something comes due by itself.
  pub(crate) fn next(&self) -> Option<f64> { self.sessions.values().filter_map(Session::next).min_by(f64::total_cmp) }

  pub(crate) fn acts(&mut self) -> Vec<Act> { mem::take(&mut self.acts) }

  pub(crate) fn happens(&mut self, happened: Happened, now: f64) {
    match happened {
      Happened::Joined { face, who, notes } => {
        self.acts.push(Act::Tell { face, told: Told::Hello(Hello { you: who.clone(), owner: who == self.hello.you, now, ..self.hello.clone() }) });
        self.acts.push(Act::Tell { face, told: Told::Notes(notes) });
        self.faces.insert(face, Face { who, list: None });
      }
      Happened::Left { face } => {
        self.faces.remove(&face);
        self.sessions.values_mut().for_each(|one| drop(one.faces.remove(&face)));
        self.waits.retain(|_, one| one.whom != Whom::Face(face));
      }
      Happened::Line { whom, line } => self.line(whom, line, now),
      Happened::Stepped { id, body, stepped } => self.stepped(&id, body, *stepped, now),
      Happened::Rested { id } => {
        if let Some(one) = self.sessions.get_mut(&id) {
          one.phase = Phase::Away;
        }
        self.steps(&id, false);
      }
      Happened::Came { id, came } => self.comes(&id, came),
      Happened::Grows { id, name, thinks, from, text } => self.follow(&id, &Told::Grows { session: id.clone(), name, thinks, from, text }),
      Happened::Stuck { id, name, stuck } => {
        if let Some(one) = self.sessions.get_mut(&id) {
          match stuck {
            Some(stuck) => drop(one.stuck.insert(name, stuck)),
            None => drop(one.stuck.remove(&name)),
          }
        }
        self.show(&id);
      }
      Happened::Opened { face, id, page, commands: kits } => {
        let Some(one) = self.sessions.get_mut(&id) else { return };
        if let Some(kits) = kits {
          one.commands = commands(&kits);
        }
        let Some(waits) = one.faces.get_mut(&face) else { return };
        let later = waits.take().unwrap_or_default();
        let first = [Told::State(Box::new(one.state())), Told::Rows(page)];
        self.acts.extend(first.into_iter().chain(later).map(|told| Act::Tell { face, told }));
      }
      Happened::Begun { whom, key, info, project } => {
        let id = info.id.clone();
        self.projects.insert(info.project.clone(), project);
        let stand = Stand { name: info.name.clone(), model: info.model.clone(), since: now, at: now, ..Stand::default() };
        let one = self.sessions.entry(id.clone()).or_insert_with(|| Session::new(info, stand));
        let value = json!(one.stands());
        self.tell(&whom, Told::Given { key, value });
        self.steps(&id, true);
        self.show(&id);
      }
      Happened::Answered { whom, told } => self.tell(&whom, told),
      Happened::Tick => self.tick(now),
    }
  }

  fn tick(&mut self, now: f64) {
    let due: Vec<String> = self.sessions.iter().filter(|(_, one)| one.next().is_some_and(|at| at <= now)).map(|(id, _)| id.clone()).collect();
    for id in due {
      let Some(one) = self.sessions.get_mut(&id) else { continue };
      if one.stand.clock.is_some_and(|clock| clock <= now) && !one.info.ended {
        self.comes(&id, Came::new(json!(["clock"])));
      } else if matches!(one.phase, Phase::Halted { .. }) {
        self.steps(&id, true);
      } else {
        self.rests(&id);
      }
    }
  }

  /// Lets the Python of a session go.
  fn rests(&mut self, id: &str) {
    let Some(one) = self.sessions.get_mut(id) else { return };
    if let Phase::Ready { body, .. } = mem::replace(&mut one.phase, Phase::Away) && let Some(body) = body {
      one.phase = Phase::Busy;
      self.acts.push(Act::Rest { info: one.info.clone(), stand: one.stand.clone(), body });
    }
  }

  fn comes(&mut self, id: &str, came: Came) {
    if let Some(one) = self.sessions.get_mut(id) {
      one.inbox.push(came);
    }
    self.steps(id, false);
  }

  /// Gives a session all that came for it, unless a thread has it. With `opens` also when nothing came.
  fn steps(&mut self, id: &str, opens: bool) {
    let Some(one) = self.sessions.get_mut(id) else { return };
    if matches!(one.phase, Phase::Busy) || one.inbox.is_empty() && !opens {
      return;
    }
    let body = if let Phase::Ready { body, .. } = mem::replace(&mut one.phase, Phase::Busy) { body } else { None };
    self.acts.push(Act::Step { info: one.info.clone(), stand: one.stand.clone(), body, came: mem::take(&mut one.inbox) });
  }

  fn stepped(&mut self, id: &str, body: Option<Box<Body>>, stepped: Stepped, now: f64) {
    let Some(one) = self.sessions.get_mut(id) else { return };
    let Stepped { mut stand, rows, kept, todo, unheard, commands: kits, halted } = stepped;
    one.heard.retain(|row| stand.outbox.remove(row));
    one.stand = stand;
    if let Some(kits) = kits {
      one.commands = commands(&kits);
    }
    let open: BTreeSet<String> = one.stand.open.iter().map(|(row, open)| format!("{}{row}", open.kind)).collect();
    one.started.retain(|name| open.contains(name));
    one.stuck.retain(|name, _| open.contains(name));
    one.phase = match &halted {
      Some(why) => Phase::Halted { why: why.clone(), at: now },
      None => Phase::Ready { since: now, body },
    };
    let mut refused = Vec::new();
    for came in unheard {
      // Who speaks hears at once that it found no place. The end of a call waits for the next try.
      match came.key {
        Some(key) => refused.push(key),
        None => one.inbox.push(came),
      }
    }
    for key in refused {
      if let Some(waits) = self.waits.remove(&key) {
        self.tell(&waits.whom, Told::Refused { key: waits.key, why: halted.clone().unwrap_or_default() });
      }
    }
    for (key, row, again) in kept {
      self.kept(id, &key, row, again);
    }
    self.rows(id, rows);
    for call in todo {
      self.others(id, &call);
    }
    self.begins(id);
    if halted.is_none() {
      self.steps(id, false);
    }
    self.show(id);
    let ready: Vec<(f64, String)> = self.sessions.iter().filter_map(|(id, one)| if let Phase::Ready { since, .. } = one.phase { Some((since, id.clone())) } else { None }).collect();
    if ready.len() > MOST && let Some((_, oldest)) = ready.into_iter().min_by(|one, other| one.0.total_cmp(&other.0)) {
      self.rests(&oldest);
    }
  }

  /// A word has its place in a log.
  fn kept(&mut self, id: &str, key: &str, row: i64, again: bool) {
    if let Some(waits) = self.waits.get(key) {
      let (whom, own, ask, run) = (waits.whom.clone(), waits.key.clone(), waits.ask, waits.run);
      if !ask {
        self.waits.remove(key);
      }
      let Some(one) = self.sessions.get_mut(id) else { return };
      if again && (ask || run) {
        // It was heard before the link broke, so what came of it can stand in the log already.
        let line = Line { key: own, session: id.to_owned(), by: key.to_owned(), what: What::Whole { row } };
        self.acts.push(Act::Look { whom, line, info: Some(one.info.clone()), row: one.stand.row });
        return;
      }
      if run {
        one.prints.insert(format!("run{}", row + 1), (whom.clone(), own.clone(), String::new()));
      }
      self.tell(&whom, Told::Kept { key: own, row });
    } else if let Some((from, row)) = key.split_once(' ').and_then(|(from, row)| Some((from, row.parse::<i64>().ok()?))) {
      self.heard(from, row);
    }
  }

  /// What a session said to others has arrived.
  fn heard(&mut self, id: &str, row: i64) {
    if let Some(one) = self.sessions.get_mut(id) && (one.stand.outbox.remove(&row) || matches!(one.phase, Phase::Busy)) {
      one.heard.insert(row);
    }
  }

  fn rows(&mut self, id: &str, rows: Vec<Row>) {
    let Some(one) = self.sessions.get_mut(id) else { return };
    for row in &rows {
      if let Did::Told { name, text, .. } = &row.did && let Some((.., printed)) = one.prints.get_mut(name) {
        printed.push_str(text);
        printed.push('\n');
      }
    }
    let over: Vec<String> = one.prints.keys().filter(|name| !one.stand.running.contains(name)).cloned().collect();
    let over: Vec<_> = over.iter().filter_map(|name| one.prints.remove(name)).collect();
    if !rows.is_empty() {
      self.follow(id, &Told::Rows(Page { session: id.to_owned(), rows, first: false }));
    }
    for (whom, key, text) in over {
      self.tell(&whom, Told::Given { key, value: Value::String(text) });
    }
  }

  /// Says something to each face that follows a session.
  fn follow(&mut self, id: &str, told: &Told) {
    let Some(one) = self.sessions.get_mut(id) else { return };
    for (face, waits) in &mut one.faces {
      match waits {
        Some(later) => later.push(told.clone()),
        None => self.acts.push(Act::Tell { face: *face, told: told.clone() }),
      }
    }
  }

  /// Shows how a session stands to each one who follows it or its list, when that changed.
  fn show(&mut self, id: &str) {
    let Some(one) = self.sessions.get_mut(id) else { return };
    let state = one.state();
    let text = serde_json::to_string(&state).unwrap_or_default();
    if text == one.shown {
      return;
    }
    one.shown = text;
    let (project, stands) = (one.info.project.clone(), state.stands.clone());
    self.follow(id, &Told::State(Box::new(state)));
    for (face, one) in &self.faces {
      if one.list.as_ref().is_some_and(|list| list.is_empty() || *list == project) {
        self.acts.push(Act::Tell { face: *face, told: Told::Sessions(vec![stands.clone()]) });
      }
    }
  }

  fn tell(&mut self, whom: &Whom, told: Told) {
    match whom {
      Whom::Face(face) => self.acts.push(Act::Tell { face: *face, told }),
      Whom::Call(id, name) => {
        let done = match told {
          Told::Given { value, .. } => json!(["done", name, value, null]),
          Told::Refused { why, .. } => json!(["done", name, null, why]),
          // More comes for an ask and a run, and a word is over with that.
          Told::Kept { key, row } if !self.waits.contains_key(&key) => json!(["done", name, row, null]),
          _ => return,
        };
        self.comes(&id.clone(), Came::new(done));
      }
    }
  }

  /// Begins each open call that no thread has.
  fn begins(&mut self, id: &str) {
    let Some(one) = self.sessions.get(id) else { return };
    let new: Vec<(i64, Open)> = one.stand.open.iter().filter(|(row, open)| open.kind != "run" && !one.started.contains(&format!("{}{row}", open.kind))).map(|(row, open)| (*row, open.clone())).collect();
    for (row, open) in new {
      let name = format!("{}{row}", open.kind);
      let Some(one) = self.sessions.get_mut(id) else { return };
      one.started.insert(name.clone());
      if open.kind != "ask" {
        self.acts.push(Act::Start { info: one.info.clone(), row });
      } else if !open.asks_people() && open.to != one.info.name {
        let (from, kind) = (one.info.name.clone(), open.form.get("type").and_then(Value::as_str).unwrap_or("str").to_owned());
        match self.named(id, &open.to) {
          Some(to) => self.comes(&to, Came::keyed(format!("{id} {name}"), json!(["say", format!("{from}.{name}"), format!("{}\n[{from} asks and waits for {kind}]", open.text), kind]))),
          None => self.comes(id, Came::new(json!(["done", name, null, format!("nobody is named {:?}", open.to)]))),
        }
      }
    }
  }

  /// A call that others have to hear, or that takes hold of one of its own.
  fn others(&mut self, id: &str, call: &Entry) {
    let key = format!("{id} {}", call.row);
    match call.kind() {
      "say" => {
        let Some(from) = self.sessions.get(id).map(|one| one.info.name.clone()) else { return };
        match self.named(id, call.text(1)) {
          Some(to) => {
            let who = if call.text(2).is_empty() { from } else { format!("{from} about {}", call.text(2)) };
            self.comes(&to, Came::keyed(key, json!(["say", who, call.text(3)])));
          }
          None => self.comes(id, Came::keyed(key, json!(["say", "furb", format!("nobody is named {:?}, so nobody heard your words", call.text(1))]))),
        }
      }
      "answer" => {
        let Some(asked) = self.sessions.get(id).and_then(|one| one.stand.asked.get(call.text(1)).cloned()) else { return self.heard(id, call.row) };
        self.answers(&key, &asked, call.said.get(2).cloned().unwrap_or_default(), call.text(3));
        if !matches!(asked.split_once(' '), Some((from, _)) if self.sessions.contains_key(from)) {
          self.heard(id, call.row);
        }
      }
      kind => {
        self.holds(id, kind, call.text(1));
        self.heard(id, call.row);
      }
    }
  }

  /// Gives an answer, or why there is none, to who asked with this key.
  fn answers(&mut self, key: &str, asked: &str, value: Value, why: &str) {
    if let Some(waits) = self.waits.remove(asked) {
      let told = if why.is_empty() { Told::Given { key: waits.key, value } } else { Told::Refused { key: waits.key, why: why.to_owned() } };
      self.tell(&waits.whom, told);
    } else if let Some((from, name)) = asked.split_once(' ') && self.sessions.contains_key(from) {
      let error = if why.is_empty() { Value::Null } else { Value::String(why.to_owned()) };
      self.comes(from, Came::keyed(key.to_owned(), json!(["done", name, value, error])));
    }
  }

  /// Stops, pauses or resumes something by its name.
  fn holds(&mut self, id: &str, kind: &str, name: &str) {
    let Some(one) = self.sessions.get_mut(id) else { return };
    if let Some(asked) = one.stand.asked.get(name).cloned() {
      if kind == "stop" {
        self.answers(&format!("{id} stop {name}"), &asked, Value::Null, "it was stopped by who owed it");
      }
      return;
    }
    let Some(open) = row_of(name).and_then(|row| one.stand.open.get(&row)).filter(|open| name.starts_with(&open.kind)).cloned() else { return };
    let begun = !one.started.insert(name.to_owned());
    if open.kind == "ask" && !open.asks_people() {
      let ask = json!(format!("{}.{name}", one.info.name));
      if begun && let Some(to) = self.named(id, &open.to) {
        self.comes(&to, Came::new(json!(["run", format!("# {}\n{kind}({ask})", self.sessions.get(id).map_or_default(|one| one.info.name.clone()))])));
      }
    } else if begun && open.kind != "ask" {
      self.acts.push(if kind == "stop" { Act::Stop { id: id.to_owned(), name: name.to_owned() } } else { Act::Hold { id: id.to_owned(), name: name.to_owned(), on: kind == "pause" } });
      return;
    }
    if kind == "stop" {
      self.comes(id, Came::new(json!(["done", name, null, "it was stopped"])));
    }
  }

  /// The session that a name means to one: that of its project first.
  fn named(&self, near: &str, name: &str) -> Option<String> {
    if self.sessions.contains_key(name) {
      return Some(name.to_owned());
    }
    let project = self.sessions.get(near).map(|one| &one.info.project);
    let mut fits: Vec<&Session> = self.sessions.values().filter(|one| one.info.name == name).collect();
    fits.sort_by_key(|one| (Some(&one.info.project) != project, one.info.ended));
    fits.first().map(|one| one.info.id.clone())
  }

  /// A name that no other session of the project has.
  fn free(&self, name: &str, folder: &Path) -> String {
    let project = self.project(folder);
    let taken = |name: &str| self.sessions.values().any(|one| one.info.name == name && (Some(&one.info.project) == project || one.info.folder == folder));
    let name = if name.is_empty() { "main" } else { name };
    (1..).map(|n| if n == 1 { name.to_owned() } else { format!("{name}{n}") }).find(|name| !taken(name)).unwrap_or_default()
  }

  fn project(&self, folder: &Path) -> Option<&String> { self.projects.iter().filter(|(_, top)| folder.starts_with(top)).max_by_key(|(_, top)| top.as_os_str().len()).map(|(id, _)| id) }

  /// The one question of rights: may this one do this here.
  fn may(&self, who: &str, project: &str, what: &What) -> Result<(), String> {
    if who == self.hello.you {
      return Ok(());
    }
    let own = self.people.iter().filter(|(name, of, _)| name == who && (of.is_empty() || of == project)).map(|(.., may)| *may).max();
    match own {
      Some(own) if own >= what.takes() && !what.owners() => Ok(()),
      Some(_) => Err(format!("{who} may not do that here. {} can allow it", self.hello.you)),
      None => Err(format!("{who} has no right here. {} can give one", self.hello.you)),
    }
  }

  fn line(&mut self, whom: Whom, line: Line, now: f64) {
    let key = line.key.clone();
    if let Err(why) = self.does(&whom, line, now) {
      self.tell(&whom, Told::Refused { key, why });
    }
  }

  fn does(&mut self, whom: &Whom, line: Line, now: f64) -> Result<(), String> {
    // An agent has the rights of who owns this furb, and speaks by its own name.
    let agent = match whom {
      Whom::Call(id, _) => Some(id.clone()),
      Whom::Face(_) => self.named("", &line.by),
    };
    let person = match whom {
      Whom::Face(face) => self.faces.get(face).map_or_default(|face| face.who.clone()),
      Whom::Call(..) => self.hello.you.clone(),
    };
    let who = agent.as_ref().and_then(|id| self.sessions.get(id)).map_or_else(|| person.clone(), |one| one.info.name.clone());
    let near = agent.clone().unwrap_or_default();
    let session = if line.session.is_empty() { agent } else { self.named(&near, &line.session) };
    if session.is_none() && !line.session.is_empty() {
      return Err(format!("no session is named {:?}", line.session));
    }
    let project = session.as_ref().and_then(|id| self.sessions.get(id)).map_or_default(|one| one.info.project.clone());
    self.may(&person, &project, &line.what)?;
    let key = line.key.clone();
    let full = format!("{who} {key}");
    let own = || session.clone().ok_or_else(|| "say which session, by `in`".to_owned());
    match line.what {
      What::Sessions { ref folder, ended } => {
        let list = folder.as_deref().map_or_default(|folder| self.project(folder).cloned().unwrap_or_else(|| "none".to_owned()));
        let all: Vec<Stands> = self.sessions.values().filter(|one| (list.is_empty() || one.info.project == list) && (ended || !one.info.ended)).map(Session::stands).collect();
        if let Whom::Face(face) = whom && let Some(face) = self.faces.get_mut(face) {
          face.list = Some(list);
        }
        self.tell(whom, Told::Given { key, value: json!(all) });
      }
      What::Open { after, most } => {
        let (id, Whom::Face(face)) = (own()?, whom) else { return Err("an agent follows no session".to_owned()) };
        let Some(one) = self.sessions.get_mut(&id) else { return Ok(()) };
        one.faces.insert(*face, Some(Vec::new()));
        self.acts.push(Act::Open { face: *face, info: one.info.clone(), after, most, row: one.stand.row, commands: one.stand.commands });
        let row = one.stand.row;
        self.tell(whom, Told::Kept { key, row });
      }
      What::Close => {
        if let (Some(one), Whom::Face(face)) = (self.sessions.get_mut(&own()?), whom) {
          one.faces.remove(face);
        }
        self.tell(whom, Told::Kept { key, row: 0 });
      }
      What::Say { text, about } => {
        let who = if about.is_empty() { who } else { format!("{who} about {about}") };
        self.speaks(&own()?, whom, key, full, json!(["say", who, text]), false, false);
      }
      What::Ask { text, kind } => {
        let id = own()?;
        let Some(one) = self.sessions.get_mut(&id) else { return Ok(()) };
        one.asks = one.asks.max(one.stand.row) + 1;
        let name = format!("{who}.ask{}", one.asks);
        self.speaks(&id, whom, key, full, json!(["say", name, format!("{text}\n[{who} asks and waits for {kind}]"), kind]), true, false);
      }
      What::Run { code } => self.speaks(&own()?, whom, key, full, json!(["run", format!("# {who}\n{code}")]), false, true),
      What::Answer { name, value, refused } => {
        let id = own()?;
        let open = self.sessions.get(&id).and_then(|one| one.stand.open.get(&row_of(&name)?)).is_some_and(Open::asks_people);
        if !open {
          return Err(format!("{name} is no question that waits for an answer"));
        }
        let error = if refused.is_empty() { Value::Null } else { Value::String(refused) };
        self.speaks(&id, whom, key, full, json!(["done", name, value, error]), false, false);
      }
      What::Begin { folder, name, model, copy } => {
        if copy.is_some() {
          return Err("a copy is not built yet".to_owned());
        }
        let id: String = furb_machine::files::digest(full.as_bytes()).chars().take(16).collect();
        if let Some(one) = self.sessions.get(&id) {
          let value = json!(one.stands());
          self.tell(whom, Told::Given { key, value });
          return Ok(());
        }
        let info = Info { id, name: self.free(&name, &folder), model, project: String::new(), folder, by: if near.is_empty() { who } else { near }, born: now, ended: false };
        self.acts.push(Act::Begin { whom: whom.clone(), key, info });
      }
      What::Name { name } => {
        let id = own()?;
        let folder = self.sessions.get(&id).map_or_default(|one| one.info.folder.clone());
        let name = self.free(&name, &folder);
        let Some(one) = self.sessions.get_mut(&id) else { return Ok(()) };
        one.info.name.clone_from(&name);
        self.acts.push(Act::Put(one.info.clone()));
        self.speaks(&id, whom, key, full, json!(["set", format!("me.name = {}", json!(name))]), false, false);
      }
      What::End => {
        let id = own()?;
        let Some(one) = self.sessions.get_mut(&id) else { return Ok(()) };
        one.info.ended = true;
        self.acts.push(Act::Put(one.info.clone()));
        self.speaks(&id, whom, key, full, json!(["run", format!("# {who}\nstop()")]), false, false);
      }
      What::Note { name, value } => {
        self.acts.push(Act::Note { who: person.clone(), name: name.clone(), value: value.clone() });
        for (face, one) in &self.faces {
          if one.who == person && Whom::Face(*face) != *whom {
            self.acts.push(Act::Tell { face: *face, told: Told::Notes([(name.clone(), value.clone())].into()) });
          }
        }
        self.tell(whom, Told::Kept { key, row: 0 });
      }
      What::Allow { who, may, project: here } => {
        let project = if here { project } else { String::new() };
        self.people.retain(|(name, of, _)| (name, of) != (&who, &project));
        self.people.extend(may.map(|may| (who.clone(), project.clone(), may)));
        self.acts.push(Act::Allow { who, project, may });
        self.tell(whom, Told::Kept { key, row: 0 });
      }
      What::Restart => {
        self.tell(whom, Told::Kept { key, row: 0 });
        self.acts.push(Act::End);
      }
      What::Here => {}
      What::Back { .. } | What::Remove => return Err("that is not built yet".to_owned()),
      _ => {
        let (info, row) = session.as_ref().and_then(|id| self.sessions.get(id)).map_or((None, 0), |one| (Some(one.info.clone()), one.stand.row));
        self.acts.push(Act::Look { whom: whom.clone(), line, info, row });
      }
    }
    Ok(())
  }

  /// Brings the words of a line to a session, and remembers who waits for what comes of them.
  #[expect(clippy::too_many_arguments, reason = "each is a part of one line")]
  fn speaks(&mut self, id: &str, whom: &Whom, key: String, full: String, said: Value, ask: bool, run: bool) {
    self.waits.insert(full.clone(), Waits { whom: whom.clone(), key, ask, run });
    if let Some(one) = self.sessions.get_mut(id) && one.info.ended && said.get(0).and_then(Value::as_str) == Some("say") {
      one.info.ended = false;
      self.acts.push(Act::Put(one.info.clone()));
    }
    self.comes(id, Came::keyed(full, said));
  }
}
