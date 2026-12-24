//! change: which text of the kernel, of the engine and of each kit all agents run. `texts.json` beside the agents names each, and events bring
//! every agent there. A text comes in from its file, whoever wrote it there, once it ran in a new agent and in a copy of each open one. One
//! that does not run stays in its file alone, and one that fails later gives way to the text before it.
use super::{find, Home, Host, Job};
use crate::{Fault, Result, build, call, session::Session, trial, work::{Made, Task, Work}};
use furb_agent::{Interpreter, Stopped};
use furb_config::{Config, KERNEL, Known, Source, Stamp, Texts, brought, event, stamp};
use furb_log::{Event, Step};
use furb_machine::{files::{self, Outcome, digest}, job::Spec};
use furb_protocol::MAIN;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{collections::BTreeMap, fs, io::ErrorKind, mem, path::{Path, PathBuf}, rc::Rc, sync::Arc};

/// So many seconds at most a text is tried on the past of an agent.
const TRIAL: f64 = 900.0;

/// An agent and the name of a call of it.
type Name = (String, String);

/// The text that runs under one name.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
struct Held {
  /// It grows with each text of any name, so a call knows what is new since it was made.
  n: i64,
  /// The text, or nothing when the only one that a new kit ever had has failed.
  now: Option<String>,
  /// The text before it, which comes back when this one fails. When `why` is there, it is the one that failed.
  was: Option<String>,
  /// The call that made the last text, such as `main.text12`, or nothing when its file was changed by other means.
  by: String,
  why: Option<String>,
}

/// A text on its way in, and the one that ran when it came. No agent has it yet.
struct New {
  kit: String,
  text: String,
  was: Option<String>,
}

/// What a trial is to show.
enum Trial {
  /// Whether these run, and what a new agent would run on. They are tried together, since those of a new build fit each other and not those before.
  Texts { new: Vec<New>, texts: Texts },
  /// Whether the engine before the one that failed does better at the same step.
  Doubt(Doubt),
}

/// A step that failed in furb itself while a newer engine ran.
struct Doubt {
  agent: String,
  step: Step,
  why: Stopped,
  /// The engine that ran. Another one can come while this is tried.
  failed: String,
}

pub(super) struct Try {
  what: Trial,
  /// The log of each agent that is tried, its name, and what it hears.
  agents: Vec<(PathBuf, String, Vec<String>)>,
  snapshots: PathBuf,
  interpreter: Rc<Interpreter>,
}

/// What a call waits for.
enum Awaited {
  /// The text that it put in the file of this kit runs in each open agent, or was refused.
  Text(String),
  /// This kit runs in its agent.
  Kit(String),
  /// Each file was looked at. This is the number of the last text that ran when it was asked.
  All(i64),
}

#[derive(Default)]
pub(super) struct Running {
  /// The file that says what runs.
  file: PathBuf,
  held: BTreeMap<String, Held>,
  /// What the files hold, and how each of them stood when it was read.
  sources: BTreeMap<String, Source>,
  marks: Vec<Stamp>,
  pub(super) instructions: String,
  /// The text of each name that was tried and did not run, with the reason.
  refused: BTreeMap<String, (String, String)>,
  asks: BTreeMap<Name, Awaited>,
  checking: bool,
  /// Why the files could not be read, as it was last told.
  warned: String,
  /// The digest of what waits for a yes of the person, as it was last told.
  waits: String,
  /// The same as the last look saw it.
  found: String,
}

/// Whether texts run from the start, and in each agent that is open.
pub(super) async fn check(one: Box<Try>) -> (Box<Try>, Option<String>) {
  let interpreter = Rc::clone(&one.interpreter);
  let mut broke = if let Trial::Texts { texts, .. } = &one.what { trial::created(&one.snapshots, texts, &interpreter).await.err() } else { None };
  for (log, agent, said) in &one.agents {
    if broke.is_none() {
      broke = trial::stand(log, &one.snapshots, (agent, said), &interpreter).await.err();
    }
  }
  (one, broke)
}

/// A call as `texts.json` names who made a text.
fn named((agent, call): &Name) -> String {
  format!("{agent}.{call}")
}

fn title(kit: &str) -> String {
  match kit {
    "" => "furb".to_owned(),
    KERNEL => "the kernel of furb".to_owned(),
    kit => format!("the kit {kit}"),
  }
}

impl Running {
  /// What runs in this folder. One in which nothing lived yet runs what the files hold.
  pub(super) fn new(folder: &Path, config: &Config, lived: bool) -> Result<Self> {
    let file = folder.join("texts.json");
    let held = match fs::read(&file) {
      Ok(text) if lived => serde_json::from_slice(&text)?,
      Ok(_) => BTreeMap::new(),
      Err(why) if why.kind() == ErrorKind::NotFound => BTreeMap::new(),
      Err(why) => return Err(Fault::at(&file)(why)),
    };
    let mut one = Self { file, held, ..Self::default() };
    one.read(config)?;
    if one.held.is_empty() {
      one.held = one.sources.iter().map(|(kit, source)| (kit.clone(), Held { now: Some(source.text.clone()), ..Held::default() })).collect();
      one.keep()?;
    }
    Ok(one)
  }

  fn read(&mut self, config: &Config) -> Result<()> {
    self.marks.clear();
    let (instructions, sources, marks) = config.sources()?;
    self.sources = sources.into_iter().map(|source| (source.kit.clone(), source)).collect();
    (self.instructions, self.marks) = (instructions, marks);
    Ok(())
  }

  fn stale(&self) -> bool {
    self.marks.is_empty() || self.marks.iter().any(|(path, was)| stamp(path) != *was)
  }

  fn keep(&self) -> Result<()> {
    files::replace(&self.file, &serde_json::to_vec(&self.held)?).map_err(Fault::at(&self.file))
  }

  fn now(&self, kit: &str) -> Option<&String> {
    self.held.get(kit)?.now.as_ref()
  }

  /// Name the text that runs from now on.
  fn hold(&mut self, kit: &str, held: Held) -> Result<()> {
    self.held.insert(kit.to_owned(), Held { n: self.last() + 1, ..held });
    self.keep()
  }

  fn last(&self) -> i64 {
    self.held.values().map(|held| held.n).max().unwrap_or(0)
  }

  /// Each text that runs and whose file still stands.
  pub(super) fn texts(&self) -> BTreeMap<String, String> {
    self.sources.keys().filter_map(|kit| Some((kit.clone(), self.now(kit)?.clone()))).collect()
  }

  /// Whether what waits for a yes is told by the next look, which then has to come soon.
  pub(super) fn untold(&self) -> bool { self.found != self.waits }

  /// Whether another kernel is being tried. No agent steps meanwhile, since the one that it has may not know what this build says to it.
  pub(super) fn unfit(&self) -> bool {
    self.checking && !self.refused.contains_key(KERNEL) && self.sources.get(KERNEL).is_some_and(|source| self.now(KERNEL) != Some(&source.text))
  }

  /// Why this build cannot go on with its own kernel here.
  pub(super) fn unkerneled(&self) -> Option<&str> {
    self.refused.get(KERNEL).map(|(_, why)| why.as_str())
  }

  /// Write a text in its file, in the place of this one and of no other.
  fn put(&mut self, kit: &str, was: &str, text: &str) -> Outcome<()> {
    let Some(source) = self.sources.get_mut(kit) else { return Ok(()) };
    let path = source.path.display();
    if !fs::read_to_string(&source.path).is_ok_and(|now| now == was) {
      return Err(format!("{path} changed meanwhile: take the text of now, and make your change to that one"));
    }
    files::replace(&source.path, text.as_bytes()).map_err(|why| format!("{path}: {why}"))?;
    text.clone_into(&mut source.text);
    self.refused.remove(kit);
    Ok(())
  }
}

/// From the files to the agents.
impl Host {
  /// See what the files hold now, try what is new, and answer who waited for this look.
  pub(super) fn texts(&mut self) -> Result<()> {
    let config = &self.home.config;
    let turned = config.stale();
    if turned || self.running.stale() {
      let mut config = Arc::clone(config);
      if turned {
        let none = Known::new();
        let known = self.agents.get(MAIN).map_or(&none, |main| &main.known);
        config = Arc::new(config.again(known).kept());
        self.read += 1;
      }
      // While a file cannot be read, what runs goes on, and the next look reads them all again.
      let why = self.running.read(&config).err().map_or_default(|why| why.to_string());
      if mem::replace(&mut self.running.warned, why.clone()) != why && !why.is_empty() {
        self.tell(MAIN, None, ["@people", &why])?;
      }
      self.bring(config)?;
    }
    // The key holds what waits, so a session that starts again says it no second time.
    let (what, said) = self.home.config.waits().unwrap_or_default();
    // Several kits find something at one start, so it is told once nothing more came since the last look.
    let whole = mem::replace(&mut self.running.found, what.clone()) == what;
    if whole && mem::replace(&mut self.running.waits, what.clone()) != what && !what.is_empty() {
      self.tell(MAIN, Some(format!("not trusted {what}")), ["@people", &said])?;
    }
    self.compare()?;
    self.grant(true)
  }

  /// Let all agents run on these settings and on each text that runs now.
  fn bring(&mut self, config: Arc<Config>) -> Result<()> {
    self.home = Rc::new(Home { config, texts: self.running.texts(), instructions: self.running.instructions.clone(), ..(*self.home).clone() });
    for session in self.agents.values_mut() {
      session.home = Rc::clone(&self.home);
      session.turn()?;
    }
    Ok(())
  }

  /// Try each file that holds another text than the one that runs, unless that text was refused.
  fn compare(&mut self) -> Result<()> {
    if self.running.checking {
      return Ok(());
    }
    let Running { held, sources, refused, .. } = &mut self.running;
    let mut new = Vec::new();
    for (kit, Source { text, .. }) in &*sources {
      let one = held.get(kit);
      let was = one.and_then(|held| held.now.as_ref());
      if was == Some(text) {
        refused.remove(kit);
      } else if let Some(why) = one.filter(|held| held.was.as_ref() == Some(text)).and_then(|held| held.why.clone()) {
        // One that was taken and failed stays out until its file changes, also after a start.
        refused.insert(kit.clone(), (text.clone(), why));
      } else if refused.get(kit).is_none_or(|(bad, _)| bad != text) {
        new.push(New { kit: kit.clone(), text: text.clone(), was: was.cloned() });
      }
    }
    if new.is_empty() { Ok(()) } else { self.attempt(new) }
  }

  fn attempt(&mut self, new: Vec<New>) -> Result<()> {
    let mut home = (*self.home).clone();
    home.texts.extend(new.iter().map(|one| (one.kit.clone(), one.text.clone())));
    let model = home.config.model();
    let mut texts = home.all(&model);
    for (name, code, given) in new.iter().flat_map(|one| home.config.needed(&one.kit).unwrap_or_default()).filter_map(|kit| home.run(kit, &model)) {
      texts.after(&event(&name, &code, &given).to_string())?;
    }
    let mut agents = Vec::new();
    for session in self.agents.values().filter(|session| session.born.is_some() && session.halted.is_none() && (*session.name == *MAIN || session.wakes())) {
      let said: Vec<String> = home.lacks(&session.model(), &session.texts()?).into_iter().map(|(_, said)| said.to_string()).collect();
      if !said.is_empty() {
        agents.push((self.log(&session.id), session.id.to_string(), said));
      }
    }
    self.running.checking = true;
    self.jobs.push(Job::Check(Box::new(Try { what: Trial::Texts { new, texts }, agents, snapshots: home.snapshots(), interpreter: home.interpreter })));
    Ok(())
  }

  fn log(&self, agent: &str) -> PathBuf {
    self.folder.join(agent).join("log")
  }

  /// Texts were tried. `texts.json` names each one that runs, and the others stay in their files.
  pub(super) fn checked(&mut self, one: Try, broke: Option<&str>) -> Result<()> {
    let mut new = match one.what {
      Trial::Texts { new, .. } => new,
      Trial::Doubt(doubt) => return self.judged(doubt, broke.is_none()),
    };
    if broke.is_some() && new.len() > 1 {
      // One of them breaks it. A part goes in alone, and the next look tries the rest on that.
      new.truncate(new.len().div_ceil(2));
      return self.attempt(new);
    }
    // The next look comes at once: it answers who waits for this, and sees what changed meanwhile.
    (self.running.checking, self.looked) = (false, 0.0);
    if new.iter().any(|one| self.running.now(&one.kit) != one.was.as_ref()) {
      return Ok(());
    }
    for New { kit, text, was } in new {
      let by = self.running.asks.iter().find(|(_, wanted)| matches!(wanted, Awaited::Text(name) if *name == kit)).map_or_else(String::new, |(call, _)| named(call));
      let Some(why) = broke else {
        self.running.refused.remove(&kit);
        self.running.hold(&kit, Held { now: Some(text), was, by, ..Held::default() })?;
        continue;
      };
      if by.is_empty() {
        let path = self.running.sources.get(&kit).map_or_else(String::new, |source| source.path.display().to_string());
        // An event and no message to people: they cannot repair it, and an agent can. The engine and the kits say who does, and tell people.
        let (key, said) = (Some(format!("not taken {kit} {}", digest(text.as_bytes()))), json!(["untaken", path, why]).to_string());
        self.agents.get_mut(MAIN).map_or(Ok(()), |main| main.hear(Event { key, said, ..Event::default() }, None))?;
      }
      self.running.refused.insert(kit, (text, why.to_owned()));
    }
    self.bring(Arc::clone(&self.home.config))
  }

  /// Say something to an agent as furb. A key lets it be heard once. What is for people alone wakes no model.
  pub(super) fn tell(&mut self, agent: &str, key: Option<String>, [to, text]: [&str; 2]) -> Result<()> {
    let said = json!(["message", "furb", to, "", text]).to_string();
    self.agents.get_mut(agent).map_or(Ok(()), |session| session.hear(Event { key, said, ..Event::default() }, None))
  }
}

/// What a call asks of the texts.
impl Host {
  /// Look at the files at once, and answer this call after it.
  fn wait(&mut self, call: Name, wanted: Awaited) {
    self.running.asks.insert(call, wanted);
    self.looked = 0.0;
  }

  fn ends(&mut self, (agent, call): &Name, got: Outcome<Value>) -> Result<()> {
    self.agents.get_mut(agent).map_or(Ok(()), |session| session.end(call, got))
  }

  pub(super) fn takes(&mut self, call: Name, kit: String) {
    self.wait(call, Awaited::Kit(kit));
  }

  /// Take each text as its file is now, and tell which are new since the call was made, as its state says.
  pub(super) fn reload(&mut self, call: Name, since: Option<String>) -> Result<()> {
    let last = self.running.last();
    let since = since.and_then(|since| since.parse().ok());
    if let (None, Some(session)) = (since, self.agents.get(&call.0)) {
      session.log.state(&call.1, &last.to_string())?;
    }
    self.wait(call, Awaited::All(since.unwrap_or(last)));
    Ok(())
  }

  /// What an agent asks: this text in its file and in each agent, or why not. The file has it first, and it is tried as one of a person is.
  pub(super) fn change(&mut self, call: Name, call::Change { text, kit, .. }: call::Change) -> Result<()> {
    let got = match (self.running.sources.get(&kit), self.running.held.get(&kit)) {
      // A start finds the call open while its text is in its file, or when it went back already.
      (Some(source), Some(held)) if source.text == text || held.by == named(&call) => Ok(()),
      (Some(source), Some(held)) if held.now.as_ref() == Some(&source.text) => {
        let was = source.text.clone();
        self.replace(&kit, &was, &text)
      }
      (Some(source), _) => Err(format!("{} holds another text than the one that runs: that one is tried now, or it does not run and must be repaired there with write()", source.path.display())),
      (None, _) => Err(format!("no kit {kit} stands in .furb/kits, in {} or in furb: write its folder with kit.toml and agent.py, and this session takes it", self.home.shipped.home.join("kits").display())),
    };
    match got {
      Ok(()) => { self.wait(call, Awaited::Text(kit)); Ok(()) }
      Err(why) => self.ends(&call, Err(why)),
    }
  }

  /// A copy of the session writes no file of furb.
  fn replace(&mut self, kit: &str, was: &str, text: &str) -> Outcome<()> {
    if self.build.is_some() { self.running.put(kit, was, text) } else { Ok(()) }
  }

  /// Play the past of an agent on another text, in a process of its own.
  pub(super) fn attempts(&mut self, (agent, call): Name, call::Trial { text, kit, agent: whose, .. }: call::Trial) -> Result<()> {
    let whose = find(&self.agents, &whose).map_or(whose, |session| session.id.to_string());
    let model = self.agents.get(&whose).map(|session| session.model().into_owned());
    let (Some(model), Some(session)) = (model, self.agents.get(&agent)) else { return self.ends(&(agent, call), Err(format!("no agent is named {whose}"))) };
    let (folder, work) = (session.job(&call), Work::Trial);
    let task = if folder.exists() { Task::Job { call, folder, work } } else {
      let given = self.home.config.kit(&kit).map_or(Value::Null, |one| self.home.config.given(one, &model));
      let asked = trial::Asked { log: self.log(&whose), snapshots: self.home.snapshots(), given, kit, text };
      let program = build::asks(&build::program().map_err(Fault::at(&folder))?, "try", &folder);
      let spec = Spec { program, cwd: PathBuf::from("."), env: vec![("FURB_ROOT".to_owned(), self.home.shipped.root.display().to_string())], timeout: Some(TRIAL), memory: Some(self.home.config.memory()), apart: true };
      Task::Lay { call, folder, made: Made { spec, files: vec![("ask.json", serde_json::to_vec(&asked)?)], scratch: None }, work }
    };
    self.jobs.push(Job::Of(agent.into(), task));
    Ok(())
  }

  /// Answer each call that has what it waits for. Only a look at the files says so of a kit and of all texts.
  pub(super) fn grant(&mut self, looked: bool) -> Result<()> {
    if self.running.checking {
      return Ok(());
    }
    for (call, wanted) in mem::take(&mut self.running.asks) {
      if self.agents.get(&call.0).is_none_or(|session| !session.open.contains_key(&call.1)) {
        continue;
      }
      let got = match &wanted {
        Awaited::Text(kit) => self.taken(&call, kit),
        Awaited::Kit(name) if looked => Some(self.take(&call.0, name)?),
        Awaited::All(since) if looked => {
          let new: Vec<String> = self.running.held.iter().filter(|(_, held)| held.now.is_some() && held.n > *since).map(|(kit, _)| title(kit)).collect();
          let told = if new.is_empty() { "nothing changed".to_owned() } else { format!("now anew: {}", new.join(", ")) };
          Some(Ok(json!(self.running.refused.iter().fold(told, |told, (kit, (_, why))| format!("{told}\nnot taken: {}: {why}", title(kit))))))
        }
        Awaited::Kit(_) | Awaited::All(_) => None,
      };
      match got {
        Some(got) => self.ends(&call, got)?,
        None => drop(self.running.asks.insert(call, wanted)),
      }
    }
    Ok(())
  }

  /// What became of the text that a call put in a file, once it was tried and each open agent runs the one that `texts.json` names.
  fn taken(&mut self, call: &Name, kit: &str) -> Option<Outcome<Value>> {
    let (Some(held), Some(source)) = (self.running.held.get(kit), self.running.sources.get(kit)) else { return Some(Err(format!("{} went away meanwhile", title(kit)))) };
    if self.agents.values().any(|session| session.awaits(kit)) {
      return None;
    }
    if let Some(why) = held.why.as_ref().filter(|_| held.by == named(call)) {
      return Some(Err(format!("this text of {} was taken and failed, so the one before it is back in each agent: {why}", title(kit))));
    }
    if held.now.as_ref() == Some(&source.text) {
      return Some(Ok(json!(source.path.display().to_string())));
    }
    let (now, (bad, why)) = (held.now.clone()?, self.running.refused.get(kit)?.clone());
    Some(self.replace(kit, &bad, &now).and(Err(why)))
  }

  /// Give an agent a kit that it asks for, after those that this one needs.
  fn take(&mut self, agent: &str, name: &str) -> Result<Outcome<Value>> {
    let Some(session) = self.agents.get_mut(agent) else { return Ok(Ok(Value::Null)) };
    let kits = match self.home.config.needed(name) {
      Ok(kits) => kits,
      Err(why) => return Ok(Err(why)),
    };
    let mut runs = Vec::new();
    for kit in kits.into_iter().filter(|kit| self.running.sources.contains_key(&kit.name)) {
      let Some(run) = self.home.run(kit, &session.model()) else {
        let why = self.running.refused.get(&kit.name).map_or("mend it there", |(_, why)| why);
        return Ok(Err(format!("{} does not run as it stands: {why}", kit.folder.join("agent.py").display())));
      };
      runs.push(run);
    }
    if runs.is_empty() {
      return Ok(Err(format!("the kit {name} brings nothing for an agent")));
    }
    session.gives(&runs)?;
    Ok(Ok(json!(true)))
  }
}

/// A text that fails after it was taken.
impl Host {
  /// Take the text before in the place of one that failed. The file of a person stays as he left it, and that text is not tried again.
  fn back(&mut self, kit: &str, why: String) -> Result<()> {
    let Some(mut held) = self.running.held.get(kit).cloned() else { return Ok(()) };
    let before = held.was.take().filter(|_| held.why.is_none());
    let bad = mem::replace(&mut held.now, before).unwrap_or_default();
    if held.now.as_ref().is_some_and(|now| !held.by.is_empty() && self.replace(kit, &bad, now).is_err()) {
      self.looked = 0.0;  // the file changed since, so it is looked at as any other
    }
    (held.was, held.why) = (Some(bad), Some(why));
    self.running.hold(kit, held)?;
    self.regret()?;
    self.bring(Arc::clone(&self.home.config))
  }

  /// Tell who made each text that went back, unless its call says so itself. The key lets an agent hear it once, whatever a kill cuts.
  pub(super) fn regret(&mut self) -> Result<()> {
    for (kit, held) in self.running.held.clone() {
      let Some(why) = held.why else { continue };
      let mut agent = MAIN;
      if let Some((by, call)) = held.by.rsplit_once('.') {
        let heard = self.agents.get(by).map(|session| session.log.place(&format!("done {call}"), |_, said| said.ends_with(",null]"))).transpose()?.flatten();
        if heard != Some(true) {
          continue;
        }
        agent = by;
      }
      self.tell(agent, Some(format!("back {kit} {}", held.n)), ["", &format!("The newest text of {} failed, so the one before it is back in each agent: {why}", title(&kit))])?;
    }
    Ok(())
  }

  /// A step failed. When its event brought a text, that one goes back. When furb itself failed and a newer text of it runs, the one before is
  /// tried on the same event. Else the event is to blame, or its program.
  pub(super) fn doubt(&mut self, agent: &str, step: Step, why: Stopped) -> Result<()> {
    let Some(session) = self.agents.get_mut(agent) else { return Ok(()) };
    if let Some((kit, Some(text), _)) = brought(&step.event.said)? {
      let held = self.running.held.get(&kit).filter(|held| held.now.as_ref() == Some(&text));
      if held.is_some_and(|held| (held.was.is_none() || held.why.is_some()) && matches!(kit.as_str(), "" | KERNEL)) {
        // No text before it is known, and no agent runs without one.
        return session.fails(&format!("{} does not run in it: {why}", title(&kit)));
      }
      let named = held.is_some();
      session.sleep();
      if named {
        self.back(&kit, why.to_string())?;
      }
      return self.agents.get_mut(agent).map_or(Ok(()), Session::rouse);
    }
    let engine = session.texts().map(|texts| Some(texts.engine))?;
    let held = self.running.held.get("").filter(|held| held.why.is_none() && held.now.is_some() && held.now == engine);
    let two = held.and_then(|held| held.was.as_ref().zip(held.now.clone())).filter(|_| !matches!(&why, Stopped::Cut { program, .. } if !program.is_empty()));
    let Some((was, failed)) = two else { return session.undo(step, why) };
    let said = vec![event("", was, &Value::Null).to_string(), step.event.said.clone()];
    self.jobs.push(Job::Check(Box::new(Try {
      what: Trial::Doubt(Doubt { agent: agent.to_owned(), step, why, failed }),
      agents: vec![(self.log(agent), agent.to_owned(), said)],
      snapshots: self.home.snapshots(),
      interpreter: Rc::clone(&self.home.interpreter),
    })));
    Ok(())
  }

  fn judged(&mut self, Doubt { agent, step, why, failed }: Doubt, better: bool) -> Result<()> {
    let Some(session) = self.agents.get_mut(&agent) else { return Ok(()) };
    // An engine that came meanwhile is not the one that failed. So it stays, and gets the same event.
    let stands = self.running.now("") == Some(&failed);
    if stands && !better {
      return session.undo(step, why);
    }
    session.sleep();
    if stands {
      self.back("", format!("after {:.200} {why}", step.event.said))?;
    }
    self.agents.get_mut(&agent).map_or(Ok(()), |session| session.retry(step.event))
  }
}
