//! change: which text of the kernel, of the engine and of each kit all agents run: the one in its file. The log of each agent says what it has, and
//! events bring it to the one of now. A furb that takes over was made ready with its texts. What stands outside of its folder, and what changed in
//! place, is tried once in an agent that lived nothing. One that does not run stays in its file alone, and the text before it runs on.
use super::{Home, Host, Job};
use crate::{Result, session::Session};
use furb_agent::Stopped;
use furb_config::{Config, KERNEL, Source, Stamp, brought, event};
use furb_log::{Event, Step};
use furb_machine::files::{Outcome, digest};
use furb_protocol::MAIN;
use serde_json::{Value, json};
use std::{collections::{BTreeMap, btree_map::Entry}, fs, mem, path::{Path, PathBuf}, rc::Rc, slice, sync::Arc};

/// An agent and the name of a call of it.
type Name = (String, String);

/// A text that stands in its file and that no agent gets.
struct Out {
  text: String,
  /// What runs in its place.
  was: Option<String>,
  /// Why it does not run, or nothing while it is tried.
  why: Option<String>,
}

/// Texts on their way in, each by its name, beside what runs now.
pub(super) struct Try {
  home: Rc<Home>,
  new: Vec<(String, String)>,
}

/// Each text that was tried, by its name, and why it does not run.
pub(super) type Tried = Vec<(String, String, Option<String>)>;

/// What a call waits for.
enum Awaited {
  /// This kit runs in its agent.
  Kit(String),
  /// Each open agent runs what the files hold.
  All,
}

#[derive(Default)]
pub(super) struct Running {
  /// The folder of the furb whose texts were read last.
  root: PathBuf,
  /// What the files hold, and how each of them stood when it was read.
  sources: BTreeMap<String, Source>,
  marks: Vec<Stamp>,
  pub(super) instructions: String,
  out: BTreeMap<String, Out>,
  /// What calls wait for, and whether the files were looked at since.
  asks: BTreeMap<Name, (Awaited, bool)>,
  /// What ran when a call was last told what is new, or since this furb serves. A look by itself can find a change just before the call for it.
  told: Option<Rc<Home>>,
  /// The text of each kit that ran last, also of one that is gone: once its file is back, it needs no try.
  ran: BTreeMap<String, String>,
  /// Why the files could not be read, as it was last told.
  warned: String,
  /// The digest of what waits for a yes of the person, as it was last told.
  waits: String,
  /// The same as the last look saw it.
  found: String,
}

/// Whether texts run in an agent that lived nothing. Those that come together fit each other, so they are tried so first, and then one after the other.
pub(super) async fn check(Try { home, new }: Try) -> Tried {
  let mut runs = home.all();
  let brings = |kit: &str, text: &str| event(kit, text, &home.config.kit(kit).map_or(Value::Null, |one| home.config.given(one))).to_string();
  let mut all = runs.clone();
  let whole = new.iter().try_for_each(|(kit, text)| all.after(&brings(kit, text))).is_ok();
  if whole && home.boots(&all).await.is_ok() {
    return new.into_iter().map(|(kit, text)| (kit, text, None)).collect();
  }
  let mut tried = Vec::new();
  for (kit, text) in new {
    let mut with = runs.clone();
    let broke = match with.after(&brings(&kit, &text)) {
      Ok(()) => home.boots(&with).await.err(),
      Err(why) => Some(why.to_string()),
    };
    if broke.is_none() {
      runs = with;
    }
    tried.push((kit, text, broke));
  }
  tried
}

fn title(kit: &str) -> String {
  match kit {
    "" => "furb".to_owned(),
    KERNEL => "the kernel of furb".to_owned(),
    kit => format!("the kit {kit}"),
  }
}

impl Running {
  pub(super) fn new(config: &Config) -> Result<Self> {
    let mut one = Self::default();
    one.read(config)?;
    Ok(one)
  }

  fn read(&mut self, config: &Config) -> Result<()> {
    self.marks.clear();
    let (instructions, sources, marks) = config.sources()?;
    self.sources = sources.into_iter().map(|source| (source.kit.clone(), source)).collect();
    (self.instructions, self.marks) = (instructions, marks);
    Ok(())
  }

  /// Each text that runs and whose file still stands.
  pub(super) fn texts(&self) -> BTreeMap<String, String> {
    self.sources.iter().filter_map(|(kit, source)| Some((kit.clone(), self.out.get(kit).map_or_else(|| Some(source.text.clone()), |out| out.was.clone())?))).collect()
  }

  /// Whether what waits for a yes is told by the next look, which then has to come soon.
  pub(super) fn untold(&self) -> bool { self.found != self.waits }

  fn path<'a>(&'a self, kit: &'a str) -> &'a Path {
    self.sources.get(kit).map_or(Path::new(kit), |source| &source.path)
  }
}

/// From the files to the agents.
impl Host {
  /// See what the files hold now, try what is new, and answer who waited for this look.
  pub(super) fn texts(&mut self) -> Result<()> {
    let config = &self.home.config;
    // Who calls for each text gets those too at which no look goes by itself.
    let turned = config.stale() || self.running.asks.values().any(|(wanted, seen)| matches!(wanted, Awaited::All) && !seen);
    if turned || self.running.marks.is_empty() || config.changed(&self.running.marks) {
      let mut config = Arc::clone(config);
      if turned {
        config = Arc::new(config.again());
        self.read += 1;
      }
      // While a file cannot be read, what runs goes on, and the next look reads them all again.
      let why = self.running.read(&config).err().map_or_default(|why| why.to_string());
      if mem::replace(&mut self.running.warned, why.clone()) != why && !why.is_empty() {
        self.tell(MAIN, None, ["@people", &why])?;
      }
      if turned {
        // A setting can be what kept a text from running.
        self.running.out.clear();
      }
      if why.is_empty() {
        self.running.ran.extend(self.home.texts.clone());
        self.compare(config)?;
      } else {
        self.bring(config)?;
      }
    }
    // The key holds what waits, so a session that starts again says it no second time.
    let (what, said) = self.home.config.waits().unwrap_or_default();
    // Several kits find something at one start, so it is told once nothing more came since the last look.
    let whole = mem::replace(&mut self.running.found, what.clone()) == what;
    if whole && mem::replace(&mut self.running.waits, what.clone()) != what && !what.is_empty() {
      self.tell(MAIN, Some(format!("not trusted {what}")), ["@people", &said])?;
    }
    self.grant(true)
  }

  /// At a start with a past: a kit that changed while nobody looked is tried before an agent gets it.
  pub(super) fn first_look(&mut self) -> Result<()> {
    let main = self.agents.get(MAIN).map(Session::texts).transpose()?;
    self.running.ran = self.home.texts.clone().into_iter().chain(main.into_iter().flat_map(|main| main.kits).map(|(kit, text, _)| (kit, text))).collect();
    self.compare(Arc::clone(&self.home.config))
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

  /// Whether a text is one of the furb that serves.
  fn ours(&self, kit: &str) -> bool { self.running.path(kit).starts_with(&self.home.shipped.root) }

  /// Try each file that holds another text than the one that ran, and bring all else to the agents.
  fn compare(&mut self, config: Arc<Config>) -> Result<()> {
    let root = fs::canonicalize(&self.home.shipped.root).unwrap_or_default();
    let moved = mem::replace(&mut self.running.root, root.clone()) != root;
    let names: Vec<String> = self.running.sources.keys().filter(|kit| !moved || !self.ours(kit)).cloned().collect();
    let Running { out, sources, ran, .. } = &mut self.running;
    out.retain(|kit, one| names.contains(kit) && sources.get(kit).is_some_and(|source| source.text == one.text));
    let mut new = Vec::new();
    for kit in names {
      if let Some(source) = sources.get(&kit) && !out.contains_key(&kit) && ran.get(&kit) != Some(&source.text) {
        out.insert(kit.clone(), Out { text: source.text.clone(), was: ran.get(&kit).cloned(), why: None });
        new.push((kit, source.text.clone()));
      }
    }
    self.bring(config)?;
    if moved {
      self.running.told = Some(Rc::clone(&self.home));
    }
    if !new.is_empty() {
      self.jobs.push(Job::Check(Try { home: Rc::clone(&self.home), new }));
    }
    Ok(())
  }

  /// Texts were tried. One that changed meanwhile is tried anew already.
  pub(super) fn checked(&mut self, tried: Tried) -> Result<()> {
    for (kit, text, broke) in tried {
      if let Entry::Occupied(out) = self.running.out.entry(kit.clone()) && out.get().text == text {
        let out = out.remove();
        if let Some(why) = broke {
          self.refuse(&kit, out.was, &why)?;
        }
      }
    }
    self.bring(Arc::clone(&self.home.config))
  }

  /// Leave a text out until its file or a setting changes, and let `was` run in its place. The key lets it be heard once.
  fn refuse(&mut self, kit: &str, was: Option<String>, why: &str) -> Result<()> {
    let Some(source) = self.running.sources.get(kit) else { return Ok(()) };
    let (path, text) = (source.path.clone(), source.text.clone());
    let key = format!("not taken {kit} {}", digest(text.as_bytes()));
    self.running.ran.remove(kit);
    self.running.out.insert(kit.to_owned(), Out { text, was, why: Some(why.to_owned()) });
    // Who waits for this look hears it from the answer.
    if self.running.asks.values().any(|(wanted, _)| matches!(wanted, Awaited::All)) { Ok(()) } else { self.untaken(key, &path, why) }
  }

  /// Say something to an agent as furb. A key lets it be heard once. What is for people alone wakes no model.
  pub(super) fn tell(&mut self, agent: &str, key: Option<String>, [to, text]: [&str; 2]) -> Result<()> {
    let said = json!(["message", "furb", to, "", text]).to_string();
    self.agents.get_mut(agent).map_or(Ok(()), |session| session.hear(Event { key, said, ..Event::default() }, None))
  }

  /// A step failed. When a text of this furb is to blame, one that the event brought or the engine that ran, the session goes back to the furb before,
  /// whole. With none before it, and for any other text, the one that failed is left out. Else the event is to blame, or its program.
  pub(super) fn doubt(&mut self, agent: &str, step: Step, why: Stopped) -> Result<()> {
    let Some(session) = self.agents.get(agent) else { return Ok(()) };
    let has = session.texts()?;
    let brings = brought(&step.event.said)?.and_then(|(kit, text, _)| Some((kit, text?)));
    let (kit, runs) = brings.as_ref().map_or(("", &has.engine), |(kit, text)| (kit, text));
    let program = brings.is_none() && matches!(&why, Stopped::Cut { program, .. } if !program.is_empty());
    let runs = self.home.texts.get(kit) == Some(runs);
    if runs && !program && self.ours(kit) {
      self.goes_back((agent, &step.event.said), Some(self.running.path(kit).to_owned()), &why.to_string())?;
    }
    let Some(session) = self.agents.get_mut(agent) else { return Ok(()) };
    let Some((kit, text)) = brings else { return session.undo(step, why) };
    let was = has.of_kit(&kit).filter(|was| **was != text).cloned();
    if was.is_none() && matches!(kit.as_str(), "" | KERNEL) {
      // No other text is known, and no agent runs without one.
      return session.fails(&format!("{} does not run in it: {why}", title(&kit)));
    }
    session.sleep();
    if runs {
      self.refuse(&kit, was, &why.to_string())?;
      self.bring(Arc::clone(&self.home.config))?;
    }
    self.agents.get_mut(agent).map_or(Ok(()), Session::rouse)
  }
}

/// What a call asks of the texts.
impl Host {
  /// Look at the files at once, and answer this call after it.
  fn wait(&mut self, call: Name, wanted: Awaited) {
    self.running.asks.insert(call, (wanted, false));
    self.looked = 0.0;
  }

  pub(super) fn takes(&mut self, call: Name, kit: String) {
    self.wait(call, Awaited::Kit(kit));
  }

  /// Take each text as its file is now, and tell which are new.
  pub(super) fn reload(&mut self, call: Name) {
    self.wait(call, Awaited::All);
  }

  /// Answer each call that has what it waits for.
  pub(super) fn grant(&mut self, looked: bool) -> Result<()> {
    let tries = self.running.out.values().any(|out| out.why.is_none());
    let mut told = false;
    for (call, (wanted, seen)) in mem::take(&mut self.running.asks) {
      if self.agents.get(&call.0).is_none_or(|session| !session.open.contains_key(&call.1)) {
        continue;
      }
      let seen = seen || looked;
      let got = match &wanted {
        _ if tries || !seen => None,
        Awaited::Kit(name) => self.take(&call.0, name)?,
        Awaited::All => {
          // It hears the texts before the answer, also when it slept since a start.
          self.agents.get_mut(&call.0).map_or(Ok(()), Session::rouse)?;
          let got = self.reloaded();
          told |= got.is_some();
          got
        }
      };
      match (got, self.agents.get_mut(&call.0)) {
        (Some(got), Some(session)) => session.end(&call.1, got)?,
        _ => drop(self.running.asks.insert(call, (wanted, seen))),
      }
    }
    if told {
      self.running.told = Some(Rc::clone(&self.home));
    }
    Ok(())
  }

  /// What is new, once each open agent runs it.
  fn reloaded(&self) -> Option<Outcome<Value>> {
    if self.agents.values().any(Session::awaits) {
      return None;
    }
    let new: Vec<String> = self.home.texts.iter().filter(|(kit, text)| self.running.told.as_ref().is_none_or(|was| was.texts.get(*kit) != Some(text))).map(|(kit, _)| title(kit)).collect();
    let told = if new.is_empty() { "nothing changed".to_owned() } else { format!("now anew: {}", new.join(", ")) };
    let out = self.running.out.iter().filter_map(|(kit, out)| Some(format!("\nnot taken: {}: {}", title(kit), out.why.as_ref()?)));
    Some(Ok(json!([told].into_iter().chain(out).collect::<String>())))
  }

  /// Give an agent a kit that it asks for. It is answered once that runs in it, so no kill leaves an agent without one of which it heard that it has it.
  fn take(&mut self, agent: &str, name: &str) -> Result<Option<Outcome<Value>>> {
    let Some(session) = self.agents.get_mut(agent) else { return Ok(None) };
    let kit = match self.home.config.wanted(name) {
      Ok(kit) => kit,
      Err(why) => return Ok(Some(Err(why))),
    };
    if !self.running.sources.contains_key(name) {
      return Ok(Some(Err(format!("the kit {name} brings nothing for an agent"))));
    }
    let Some(run) = self.home.run(kit) else {
      let why = self.running.out.get(name).and_then(|out| out.why.as_deref()).unwrap_or("mend it there");
      return Ok(Some(Err(format!("{} does not run as it stands: {why}", kit.folder.join("agent.py").display()))));
    };
    session.gives(slice::from_ref(&run))?;
    Ok(session.has(&run).then_some(Ok(json!(true))))
  }
}
