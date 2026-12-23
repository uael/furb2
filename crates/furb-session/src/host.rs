//! host: one thread serves all agents of a folder. Its loop takes one thing that ended at a time and brings it to whom it is for, so no lock and
//! no queue between threads stands on the way of a step. Each agent is a file and knows no other. What one says to another passes here, as the
//! line of a client.
use crate::{
  Fault, Result,
  client::{Client, To, refused},
  look,
  session::{BORN, Home, Session, Want, flows, known},
  work::{self, Done, Task, apart},
};
use compio::{net::{UnixListener, UnixStream}, time::sleep};
use furb_agent::Interpreter;
use furb_config::{Config, Known, Shipped};
use furb_log::{Birth, Event, Log, kind};
use furb_machine::{files::{Outcome, Places}, job};
use furb_protocol::{Asked, Begin, Caller, Look, MAIN};
use futures_util::{FutureExt as _, StreamExt as _, select_biased, stream::FuturesUnordered};
use serde_json::{Value, json};
use std::{collections::{BTreeMap, BTreeSet}, fs, future::pending, io, mem, path::PathBuf, pin::pin, rc::Rc, time::{Duration, SystemTime, UNIX_EPOCH}};

/// How often the files of the settings are looked at while somebody looks on or work runs, in seconds.
const LOOK: f64 = 0.5;

/// What the loop waits for.
enum Job {
  Of(String, Task),
  Accept(Rc<UnixListener>),
  Receive { client: u64, stream: Rc<UnixStream>, rest: Vec<u8> },
  Send { client: u64, stream: Rc<UnixStream>, bytes: Vec<u8> },
  Look { client: u64, key: String, places: Places, config: Box<Config>, look: Look },
}

/// What came.
enum Came {
  Of(String, Done),
  Client { socket: Rc<UnixListener>, stream: Option<UnixStream> },
  Heard { client: u64, lines: Option<(Vec<String>, Vec<u8>)> },
  Sent { client: u64, well: bool },
  Looked { client: u64, key: String, got: Outcome<(&'static str, Value)> },
}

pub(crate) struct Host {
  folder: PathBuf,
  home: Rc<Home>,
  agents: BTreeMap<String, Session>,
  clients: BTreeMap<u64, Client>,
  came: u64,
  /// How often the settings were read, and when their files were last looked at.
  read: u64,
  looked: f64,
  jobs: Vec<Job>,
}

#[expect(clippy::disallowed_methods, reason = "the one place where a session reads the clock")]
fn now() -> f64 {
  SystemTime::now().duration_since(UNIX_EPOCH).map_or(0.0, |since| since.as_secs_f64())
}

async fn run(job: Job) -> Came {
  match job {
    Job::Of(agent, task) => Came::Of(agent, work::run(task).await),
    Job::Accept(socket) => {
      let stream = socket.accept().await.ok().map(|(stream, _)| stream);
      Came::Client { socket, stream }
    }
    Job::Receive { client, stream, rest } => Came::Heard { client, lines: furb_protocol::lines(&stream, rest).await },
    Job::Send { client, stream, bytes } => Came::Sent { client, well: furb_protocol::send(&stream, bytes).await },
    Job::Look { client, key, places, config, look } => Came::Looked { client, key, got: apart(move || Ok(look::look(&places, &config, look))).await },
  }
}

impl Host {
  pub(crate) fn new(folder: PathBuf, places: Places, shipped: Shipped, interpreter: Rc<Interpreter>) -> Result<Self> {
    fs::create_dir_all(shipped.home.join("snapshots")).map_err(Fault::at(&shipped.home))?;
    if folder.join("log").exists() {
      return Err(Fault::Refused(format!("{}: this session is from before each agent had a file of its own, so this furb cannot go on with it. Move that folder away to begin a new one, or start the furb that made it", folder.display())));
    }
    let main = folder.join(MAIN).join("log");
    let was = if main.exists() { known(&Log::open(&main)?)? } else { Known::new() };
    let config = Config::read(&shipped, &places, &was).kept(&shipped, &places);
    let home = Rc::new(Home { interpreter, shipped, places, config });
    let mut host = Self { folder, home, agents: BTreeMap::new(), clients: BTreeMap::new(), came: 0, read: 1, looked: now(), jobs: Vec::new() };
    if !main.exists() {
      let first = json!([BORN, MAIN, host.home.config.text("model")]).to_string();
      host.create(MAIN, BORN, &first, None)?;
    }
    for one in fs::read_dir(&host.folder).map_err(Fault::at(&host.folder))? {
      let one = one.map_err(Fault::at(&host.folder))?;
      if one.path().join("log").is_file() {
        let name = one.file_name().to_string_lossy().into_owned();
        let session = Session::new(&name, one.path(), Rc::clone(&host.home))?;
        host.agents.insert(name, session);
      }
    }
    Ok(host)
  }

  /// Make the file of an agent, fresh or as a copy of another one up to the step of an event.
  fn create(&self, name: &str, made: &str, first: &str, copy: Option<(&Session, i64)>) -> Result<()> {
    let folder = self.folder.join(name);
    fs::create_dir_all(folder.join("jobs")).map_err(Fault::at(&folder))?;
    let path = folder.join("log");
    if let Some((source, row)) = copy {
      return Ok(source.log.copy(&path, Birth { made, first, source: &source.name }, (row > 0).then_some(row))?);
    }
    let texts = self.home.shipped.texts(&self.home.config)?;
    Ok(Log::begin(&path, Birth { made, first, source: "" }, &texts.digest(), &texts.said())?)
  }

  /// Read the settings again when a file of them changed, and bring each agent what is new.
  fn look(&mut self) -> Result<()> {
    self.looked = now();
    let Home { interpreter, shipped, places, config } = &*self.home;
    if config.stale() {
      let none = Known::new();
      let known = self.agents.get(MAIN).map_or(&none, |main| &main.known);
      let config = config.again(shipped, places, known).kept(shipped, places);
      self.home = Rc::new(Home { interpreter: Rc::clone(interpreter), shipped: shipped.clone(), places: places.clone(), config });
      self.read += 1;
      for session in self.agents.values_mut() {
        session.home = Rc::clone(&self.home);
        session.turn()?;
      }
    }
    Ok(())
  }

  /// All that is due now: a step of each agent that rests, what follows from it, and what clients have not read yet.
  fn due(&mut self) -> Result<Vec<Job>> {
    let now = now();
    if now >= self.looked + LOOK {
      self.look()?;
    }
    for session in self.agents.values_mut() {
      session.due(now)?;
    }
    self.follow()?;
    self.sends()?;
    Ok(mem::take(&mut self.jobs))
  }

  /// Do what the agents want, until none wants more. A word of one to another is there before anything else runs.
  fn follow(&mut self) -> Result<()> {
    loop {
      let wants: Vec<(String, Vec<Want>)> = self.agents.values_mut().filter(|session| !session.wants.is_empty()).map(|session| (session.name.clone(), mem::take(&mut session.wants))).collect();
      if wants.is_empty() {
        break;
      }
      for (agent, wants) in wants {
        for want in wants {
          self.want(&agent, want)?;
        }
      }
    }
    for (name, _) in self.agents.extract_if(.., |_, session| session.gone && session.open.is_empty()) {
      let folder = self.folder.join(name);
      fs::remove_dir_all(&folder).map_err(Fault::at(&folder))?;
    }
    Ok(())
  }

  fn want(&mut self, agent: &str, want: Want) -> Result<()> {
    match want {
      Want::Do(task) => self.jobs.push(Job::Of(agent.to_owned(), task)),
      Want::Tell(client, line) => self.put(client, &line)?,
      Want::Say { call, who, line } => {
        let client = self.speaker(agent, call, who);
        self.hear(client, &line.to_string())?;
      }
      Want::TakeBack { call, to } => {
        let key = format!("{agent} {agent}.{call}");
        let client = self.speaker(agent, call, agent.to_owned());
        match self.agents.get_mut(&to) {
          Some(session) => session.take_back(client, &key)?,
          None => self.put(client, &json!({"ended": key, "why": format!("no agent is named {to}")}))?,
        }
      }
      Want::Reload(call) => {
        self.look()?;
        let mut changed = BTreeSet::new();
        for session in self.agents.values_mut() {
          changed.extend(session.renew()?);
        }
        let told = changed.into_iter().collect::<Vec<_>>().join(", ");
        if let Some(session) = self.agents.get_mut(agent) {
          session.end(&call, Ok(json!(if told.is_empty() { "nothing changed".to_owned() } else { format!("now anew: {told}") })))?;
        }
      }
    }
    Ok(())
  }

  /// The client as which a call speaks.
  fn speaker(&mut self, agent: &str, call: String, who: String) -> u64 {
    let known = self.clients.iter().find(|(_, one)| matches!(&one.to, To::Call(name, own) if name == agent && *own == call)).map(|(id, _)| *id);
    known.unwrap_or_else(|| {
      self.came += 1;
      self.clients.insert(self.came, Client::new(To::Call(agent.to_owned(), call), Caller { who, from: None, last: None }));
      self.came
    })
  }

  /// Give a client a line.
  fn put(&mut self, client: u64, line: &Value) -> Result<()> {
    let Some(one) = self.clients.get_mut(&client) else { return Ok(()) };
    let over = match &one.to {
      To::Stream(_) => {
        one.put(line);
        false
      }
      To::Call(agent, call) => self.agents.get_mut(agent).map_or(Ok(true), |session| session.receipt(call, line))?,
    };
    if over {
      self.clients.remove(&client);
    }
    Ok(())
  }

  /// What a client asked with one line.
  fn hear(&mut self, client: u64, line: &str) -> Result<()> {
    let Some(one) = self.clients.get_mut(&client) else { return Ok(()) };
    let asked = one.caller.asked(line);
    let who = one.caller.who.clone();
    let none = |to: &str| format!("no agent is named {to}");
    let (to, key, words, settles) = match asked {
      Ok(Asked::Nothing) => return Ok(()),
      Ok(Asked::Look { key, look }) => {
        self.jobs.push(Job::Look { client, key, places: self.home.places.clone(), config: Box::new(self.home.config.clone()), look });
        return Ok(());
      }
      Ok(Asked::Agents { key }) => {
        let all = self.agents.values().map(Session::about).collect::<Result<Vec<_>>>()?;
        return self.put(client, &json!({"seen": key, "agents": all}));
      }
      Ok(Asked::Past { to, key, row }) => {
        let past = self.agents.get(&to).map(|session| session.past(row)).transpose()?.flatten();
        return self.put(client, &past.map_or_else(|| refused(&key, &format!("nothing of an agent stands at {to}")), |past| json!({"seen": key, "past": past})));
      }
      Ok(Asked::Older { to, before, most }) => {
        let entries = match self.agents.get(&to) {
          Some(session) => session.log.older(before, most)?.iter().filter(|entry| session.born.is_some_and(|born| entry.row >= born)).map(|entry| told(&to, entry)).collect::<Result<Vec<_>>>()?,
          None => Vec::new(),
        };
        return self.put(client, &json!({"older": entries, "agent": to}));
      }
      Ok(Asked::Begin { label, key, begin }) => return self.begin(client, &who, &label, key, &begin),
      Ok(Asked::End { to, key, delete }) => return self.end(client, &to, &key, delete),
      Ok(Asked::Event { to, key, words }) => (to, key, words, Vec::new()),
      Ok(Asked::Answer { to, name, key, value }) => {
        let asked: Option<Vec<Value>> = self.agents.get(&to).map(|session| session.log.question(&name)).transpose()?.flatten().map(|said| serde_json::from_str(&said)).transpose()?;
        let word = |at: usize| asked.as_ref().and_then(|words| words.get(at)).cloned().unwrap_or_default();
        match word(2).as_str() {
          Some(reader) if reader == "@people" || reader == who => (to, key, vec![json!("answered"), json!(who), json!(name), value, word(3)], vec![name]),
          Some(reader) => return self.put(client, &refused(&key, &format!("{reader} must answer this, and not {who}"))),
          None => return self.put(client, &refused(&key, &format!("{to} asked nobody by the name {name}"))),
        }
      }
      Err(why) => return self.put(client, &refused("", &why)),
    };
    // The key names who speaks too, so nobody takes the key of another or one of furb.
    let event = Event { key: Some(format!("{who} {key}")), said: Value::Array(words).to_string(), settles, client: Some((client, key.clone())), ..Event::default() };
    match self.agents.get_mut(&to) {
      Some(session) => session.hear(event),
      None => self.put(client, &refused(&key, &none(&to))),
    }
  }

  /// Begin an agent, once for each key. Who asks hears its name when its creation stands in its log.
  fn begin(&mut self, client: u64, who: &str, label: &str, key: String, begin: &Begin) -> Result<()> {
    let made = format!("{who} {key}");
    let known = self.agents.values().find(|session| session.made == made).map(|session| session.name.clone());
    let name = if let Some(name) = known { name } else {
      let source = (!begin.source.is_empty()).then(|| self.agents.get(&begin.source).filter(|source| !source.ended).ok_or(&begin.source)).transpose();
      let source = match source {
        Ok(source) => source,
        Err(name) => {
          let why = format!("no agent is named {name}");
          return self.put(client, &refused(&key, &why));
        }
      };
      let plain: String = label.chars().map(|c| if c.is_alphanumeric() { c } else { '-' }).collect();
      let (mut name, mut n) = (plain.clone(), 1);
      while self.agents.contains_key(&name) {
        n += 1;
        name = format!("{plain}{n}");
      }
      let first = json!([BORN, name, begin.model, begin.given]).to_string();
      self.create(&name, &made, &first, source.map(|source| (source, begin.row)))?;
      let session = Session::new(&name, self.folder.join(&name), Rc::clone(&self.home))?;
      self.agents.insert(name.clone(), session);
      name
    };
    let Some(session) = self.agents.get_mut(&name) else { return Ok(()) };
    let first = session.log.life()?.first;
    session.hear(Event { key: Some(made), said: first, client: Some((client, key)), ..Event::default() })
  }

  /// End an agent. One that is gone has ended.
  fn end(&mut self, client: u64, to: &str, key: &str, delete: bool) -> Result<()> {
    if to == MAIN {
      return self.put(client, &refused(key, &format!("{MAIN} is where people come in, so it stays")));
    }
    let row = match self.agents.get_mut(to) {
      Some(session) => {
        session.finish()?;
        session.gone |= delete;
        session.row
      }
      None => 0,
    };
    self.put(client, &json!({"kept": key, "agent": to, "row": row}))
  }

  fn came(&mut self, came: Came) -> Result<()> {
    match came {
      Came::Of(agent, done) => {
        let set = matches!(&done, Done::Ended { call, .. } if self.agents.get(&agent).and_then(|session| session.open.get(call)).is_some_and(|said| kind(said) == "config"));
        if set {
          self.look()?;
        }
        if let Some(session) = self.agents.get_mut(&agent) {
          session.took(done)?;
        }
      }
      Came::Client { socket, stream } => {
        self.jobs.push(Job::Accept(socket));
        if let Some(stream) = stream.map(Rc::new) {
          self.came += 1;
          self.clients.insert(self.came, Client::new(To::Stream(Rc::clone(&stream)), Caller::new()));
          self.jobs.push(Job::Receive { client: self.came, stream, rest: Vec::new() });
        }
      }
      Came::Heard { client, lines: Some((lines, rest)) } => {
        for line in lines {
          self.hear(client, &line)?;
        }
        if let Some(Client { to: To::Stream(stream), .. }) = self.clients.get(&client) {
          self.jobs.push(Job::Receive { client, stream: Rc::clone(stream), rest });
        }
      }
      Came::Heard { client, lines: None } | Came::Sent { client, well: false } => drop(self.clients.remove(&client)),
      Came::Sent { client, well: true } => {
        if let Some(one) = self.clients.get_mut(&client) {
          one.sending = false;
        }
      }
      Came::Looked { client, key, got } => self.put(client, &match got {
        Ok((name, value)) => json!({"seen": key, name: value}),
        Err(why) => refused(&key, &why),
      })?,
    }
    Ok(())
  }

  /// How long nothing can be due but what the loop waits for.
  fn rest(&self) -> Duration {
    let due = self.agents.values().filter_map(Session::clock).fold(f64::INFINITY, f64::min);
    let (watched, works) = (self.clients.values().any(|one| one.caller.from.is_some()), self.agents.values().any(|session| session.open.values().any(|said| flows(said))));
    Duration::from_secs_f64((due - now()).clamp(0.0, if watched && works { 0.1 } else if watched || works { LOOK } else { 60.0 }))
  }

  /// What each client has not read yet. The logs are the only queue, so a slow client costs no memory.
  fn sends(&mut self) -> Result<()> {
    let halted: Vec<(String, String)> = self.agents.values().filter_map(|session| Some((session.name.clone(), session.halted.clone()?))).collect();
    for (id, client) in &mut self.clients {
      let To::Stream(stream) = &client.to else { continue };
      let stream = Rc::clone(stream);
      if client.sending {
        continue;
      }
      if let Some(mut from) = client.caller.from.take() {
        if let Some(last) = client.caller.last.take() {
          let mut open = Vec::new();
          for session in self.agents.values().filter(|session| session.born.is_some()) {
            let works = session.name == MAIN || !session.open.is_empty() || session.waits != "{}";
            from.entry(session.name.clone()).or_insert(if works { session.row.saturating_sub(last) } else { session.row });
            for entry in session.log.open_entries()? {
              open.push(told(&session.name, &entry)?);
            }
          }
          client.put(&json!({"open": open}));
        }
        for session in self.agents.values() {
          // A copy holds the rows of its source, which are read there.
          let Some(born) = session.born else { continue };
          let place = from.entry(session.name.clone()).or_default();
          *place = (*place).max(born - 1);
          if *place < session.row {
            for entry in session.log.entries(*place, 500)? {
              *place = entry.row;
              client.put(&json!({"entry": told(&session.name, &entry)?}));
            }
          }
        }
        client.caller.from = Some(from);
        changes(client, &self.agents, &self.home.config, self.read);
        if client.halted != halted {
          client.put(&json!({"halted": halted}));
          client.halted.clone_from(&halted);
        }
      }
      if !client.said.is_empty() {
        client.sending = true;
        self.jobs.push(Job::Send { client: *id, stream, bytes: mem::take(&mut client.said) });
      }
    }
    Ok(())
  }
}

/// A row as a client reads it.
fn told(agent: &str, entry: &furb_log::Entry) -> Result<Value> {
  let mut said = serde_json::to_value(entry)?;
  said["agent"] = json!(agent);
  Ok(said)
}

/// What changed for a client that reads along, of what no row holds.
fn changes(client: &mut Client, agents: &BTreeMap<String, Session>, config: &Config, read: u64) {
  let live = || agents.values().filter(|session| !session.ended && session.born.is_some());
  for session in live() {
    let agent = &session.name;
    if client.waiting.get(agent) != Some(&session.waits) {
      client.said.extend_from_slice(format!("{{\"waits\":{{{}:{}}}}}\n", json!(agent), session.waits).as_bytes());
      client.waiting.insert(agent.clone(), session.waits.clone());
    }
    if !session.commands.is_null() && client.commands.get(agent) != Some(&session.commands) {
      client.put(&json!({"commands": {agent: session.commands}}));
      client.commands.insert(agent.clone(), session.commands.clone());
    }
    if client.agents.get(agent) != Some(&session.works) {
      client.put(&json!({"agents": {agent: session.works}}));
      client.agents.insert(agent.clone(), session.works.clone());
    }
    for (call, _) in session.open.iter().filter(|(_, said)| flows(said)) {
      let from = client.flows.entry((agent.clone(), call.clone())).or_default();
      if let Some((text, upto)) = job::more(&session.job(call).join("out"), *from) {
        *from = upto;
        client.put(&json!({"flow": [agent, call, text]}));
      }
    }
  }
  client.flows.retain(|(agent, call), _| agents.get(agent).is_some_and(|session| session.open.contains_key(call)));
  let gone: Vec<String> = client.agents.keys().filter(|agent| live().all(|session| session.name != **agent)).cloned().collect();
  for agent in gone {
    client.put(&json!({"agents": {agent.as_str(): null}}));
    client.agents.remove(&agent);
    client.waiting.remove(&agent);
    client.commands.remove(&agent);
  }
  if client.config != read {
    client.put(&json!({"config": config.said()}));
    client.config = read;
  }
}

/// Ready once the process that started this daemon is gone, which the end of stdin says. A daemon that serves more than one run never is.
async fn left(once: bool) -> Result<()> {
  if !once {
    return pending().await;
  }
  apart(|| io::copy(&mut io::stdin().lock(), &mut io::sink()).map_err(|why| format!("stdin: {why}"))).await.map(drop).map_err(Fault::Refused)
}

/// Live until a log fails, or, for the daemon of one run, until the process that started it is gone. A kill at any moment ends it as well as
/// anything else does.
pub(crate) async fn live(mut host: Host, socket: UnixListener, once: bool) -> Result<()> {
  let mut work = FuturesUnordered::new();
  work.push(run(Job::Accept(Rc::new(socket))));
  let mut gone = pin!(left(once).fuse());
  loop {
    for job in host.due()? {
      work.push(run(job));
    }
    let came = select_biased! {
      end = gone => return end,
      came = work.select_next_some() => Some(came),
      () = sleep(host.rest()).fuse() => None,
    };
    if let Some(came) = came {
      host.came(came)?;
    }
  }
}
