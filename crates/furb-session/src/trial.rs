//! trial: another text of furb, or of a kit, on what an agent lived, in a process of its own that only reads the session. It plays the
//! past of the agent twice side by side, on the text of now and on the other one, with the answers that the log holds, so no model and no
//! command runs. Then it gives the other text to the agent as it stands, and plays on.
use crate::{Fault, Result, build::TEXTS, call::Call, home::Home, session::{known, model, snapshot}, work::opened};
use compio::runtime::Runtime;
use furb_agent::{Interpreter, Sandbox, Start, Stopped};
use furb_config::{Config, Shipped, Texts, event};
use furb_log::{Log, Memory, Past, asks, kind};
use furb_machine::files::{Places, digest};
use furb_protocol::MAIN;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json, value::{RawValue, to_raw_value}};
use std::{array, collections::{BTreeMap, HashMap}, fs, io::{self, Write as _}, path::{Path, PathBuf}, rc::Rc, sync::Arc, thread};

/// So many calls that differ are shown, and the others are counted.
const SHOWN: usize = 3;
/// So many threads share the agents that get the texts of another build.
const SHARES: usize = 4;
/// What a model says while a text is stirred, one after the other.
const WORDS: [&str; 3] = ["print('seen')", "tell('noted')", "pass"];
/// So many programs that a text brings for a new agent run while it is stirred, since one can bring them for ever.
const BEGINS: usize = 32;

#[derive(Debug, Serialize, Deserialize)]
pub(crate) struct Asked {
  /// The log of the agent that lived the past, or the folder of a session, for each agent that lives there.
  pub(crate) log: PathBuf,
  pub(crate) snapshots: PathBuf,
  /// The kit whose text it is, or nothing for furb itself.
  pub(crate) kit: String,
  pub(crate) text: String,
  /// The settings of that kit.
  pub(crate) given: Value,
}

/// What the agent that asked reads.
#[derive(Debug, Default, Serialize)]
struct Told {
  /// How many events the past holds, and how many of them were played on both texts.
  past: usize,
  played: usize,
  /// Those after which the calls differ, and the first of them as the event, the call of now and the call of the other text.
  differ: usize,
  first: Vec<[String; 3]>,
  broke: Option<String>,
}

/// What a sandbox answered to one event, for who gives it the next one.
#[derive(Default)]
struct Heard {
  calls: Vec<String>,
  waits: BTreeMap<String, Value>,
}

async fn hear(sandbox: &mut Sandbox, (at, row): (f64, i64), said: &str) -> Result<Heard, Stopped> {
  sandbox.step(at, row, said.as_bytes()).await?;
  let said = sandbox.said()?;
  let odd = |why: serde_json::Error| Stopped::Raised(why.to_string());
  let calls: Vec<&RawValue> = serde_json::from_str(said.calls.get()).map_err(odd)?;
  Ok(Heard { calls: calls.iter().map(|call| call.get().to_owned()).collect(), waits: serde_json::from_str(said.waits.get()).map_err(odd)? })
}

/// One of the two sandboxes. A call of the log can stand at another row here, so its end is given under the name that it has here.
struct Side {
  sandbox: Sandbox,
  names: HashMap<String, String>,
  silent: Option<String>,
}

impl Side {
  async fn step(&mut self, event: &Past, said: &str) -> Result<Vec<String>, Stopped> {
    let said = self.named(said).unwrap_or_else(|| said.to_owned());
    let got = hear(&mut self.sandbox, (event.at, event.row), &said).await?;
    self.silent = silent(&got);
    let calls = got.calls;
    let mut free: Vec<(i64, &String)> = (event.row + 1..).zip(&calls).collect();
    for (row, was) in (event.row + 1..).zip(&event.calls) {
      let same = free.iter().position(|(_, call)| *call == was).or_else(|| free.iter().position(|(_, call)| kind(call) == kind(was)));
      if let Some(at) = same {
        let (here, _) = free.remove(at);
        if here != row {
          self.names.insert(format!("{}{row}", kind(was)), format!("{}{here}", kind(was)));
        }
      }
    }
    Ok(calls)
  }

  fn named(&self, said: &str) -> Option<String> {
    let at = match kind(said) {
      "done" | "stop" | "ask" if !self.names.is_empty() => 1,
      "answered" if !self.names.is_empty() => 2,
      _ => return None,
    };
    let mut words: Vec<Box<RawValue>> = serde_json::from_str(said).ok()?;
    let name: String = serde_json::from_str(words.get(at)?.get()).ok()?;
    *words.get_mut(at)? = to_raw_value(self.names.get(&name)?).ok()?;
    serde_json::to_string(&words).ok()
  }
}

/// The place where two texts part, with a little before it.
fn parted(was: &[String], now: &[String]) -> [String; 2] {
  let at = was.iter().zip(now).take_while(|(one, two)| one == two).count();
  let (one, two) = (was.get(at).map_or("", String::as_str), now.get(at).map_or("", String::as_str));
  let same = one.chars().zip(two.chars()).take_while(|(a, b)| a == b).count();
  [one, two].map(|text| if text.is_empty() { "no call".to_owned() } else { text.chars().take(40).chain(" ... ".chars()).chain(text.chars().skip(same.saturating_sub(80).max(40)).take(400)).collect() })
}

/// An ask that is open while nothing that it names can wake it.
fn silent(said: &Heard) -> Option<String> {
  let (ask, _) = said.waits.iter().find(|(_, names)| names.as_array().is_none_or(Vec::is_empty))?;
  Some(format!("{ask} is open and waits for nothing"))
}

/// Whether a stir answers this call: what a model says, and what a hook of a kit began, whose call names no ask and can hold a model back. A call
/// of a program from before the stir holds none.
fn serves(call: &str) -> bool {
  let kind = kind(call);
  matches!(kind, "reply" | "first_programs" | "files") || asks(kind) && call.split_once(',').is_some_and(|(_, words)| words.trim_start().starts_with("null"))
}

/// A call that a stir answers, with the program of one that runs what a text brings and asks no model.
struct Open {
  name: String,
  program: Option<Value>,
}

impl Open {
  fn of(name: String, call: &str) -> Self {
    let program = (kind(call) == "first_programs").then(|| serde_json::from_str::<(String, Value, Value)>(call).ok()).flatten();
    Self { name, program: program.map(|(.., program)| program) }
  }
}

/// Play on from the step that gave a sandbox another text: a person speaks, the first programs of an ask run as they stand, a model answers
/// three times, and files are asked for. The sandbox is thrown away after it. A text passes when nothing raises, each call has the words that
/// the world takes, no ask waits for nothing, and a model is asked.
async fn stir(sandbox: &mut Sandbox, (row, at): (i64, f64), said: &Heard, mut open: Vec<Open>) -> Result<(), String> {
  let (mut row, mut asked) = (row, 0);
  let mut take = |said: &Heard, row: &mut i64, open: &mut Vec<Open>| -> Result<(), String> {
    for call in &said.calls {
      *row += 1;
      let kind = kind(call);
      if asks(kind) {
        Call::of(call)?;
      }
      // A program that runs here waits for its own calls too, and none of them reaches anything outside.
      if serves(call) || asks(kind) {
        open.push(Open::of(format!("{kind}{row}"), call));
      }
      asked += usize::from(kind == "reply");
    }
    silent(said).map_or(Ok(()), Err)
  };
  take(said, &mut row, &mut open)?;
  let mut event = json!(["message", "@furb", "", "", "A message, to see whether this text still hears and answers."]);
  let (mut words, mut begins) = (WORDS.iter(), 0);
  loop {
    row += 1;
    let said = hear(sandbox, (at, row), &event.to_string()).await.map_err(|why| format!("after {event:.200} {why}"))?;
    take(&said, &mut row, &mut open)?;
    if open.is_empty() {
      break;
    }
    let Open { name, program } = open.remove(0);
    event = if let Some(program) = program {
      begins += 1;
      if begins > BEGINS {
        return Err(format!("it begins more than {BEGINS} programs before it asks a model"));
      }
      json!(["done", name, [program, 0], null])
    } else if name.starts_with("files") {
      json!(["done", name, [], null])
    } else if name.starts_with("reply") {
      let Some(word) = words.next() else { break };
      json!(["done", name, [word, 10], null])
    } else {
      json!(["done", name, null, "a trial does nothing outside"])
    };
  }
  if asked == 0 { Err("a person spoke, and no model was asked".to_owned()) } else { Ok(()) }
}

/// A sandbox on these texts that has lived nothing, for who throws it away. Most of a boot is the start of Python and of its library, so
/// that comes from a snapshot which other texts gave over the same kernel.
async fn newborn(snapshots: &Path, texts: &Texts, interpreter: &Interpreter, chance: i64) -> Result<Sandbox, String> {
  // An older kernel cannot take other texts, so it needs a snapshot of these.
  let begins = texts.kernel.contains("case [\"begin\", ");
  let base = if begins { digest(texts.kernel.as_bytes()) } else { texts.digest() };
  let path = snapshots.join(format!("{base}.{}", interpreter.name()));
  let mut sandbox = interpreter.open(&Start { memory: None, snapshot: &path, texts: &texts.said(), chance }).await.map_err(|why| why.to_string())?;
  if begins {
    sandbox.step(0.0, 0, json!(["begin", texts.engine, texts.kits]).to_string().as_bytes()).await.map_err(|why| why.to_string())?;
  }
  Ok(sandbox)
}

/// Whether a new agent can live on these texts.
pub(crate) async fn created(snapshots: &Path, texts: &Texts, interpreter: &Interpreter) -> Result<(), String> {
  let mut sandbox = newborn(snapshots, texts, interpreter, 1).await.map_err(|why| format!("it does not run: {why}"))?;
  let went = match hear(&mut sandbox, (0.0, 1), &json!(["created", "new", "model"]).to_string()).await {
    Ok(said) => stir(&mut sandbox, (1, 0.0), &said, Vec::new()).await,
    Err(why) => Err(why.to_string()),
  };
  went.map_err(|why| format!("in a new agent: {why}"))
}

/// Give an agent new texts as it stands, in a copy that is thrown away, and stir it.
pub(crate) async fn stand(log: &Path, snapshots: &Path, (agent, said): (&str, &[String]), interpreter: &Rc<Interpreter>) -> Result<(), String> {
  let went = async {
    let log = Log::look(log)?;
    // One that ended while the text was tried in others takes no text. Its calls ended with it, so its memory waits for what never comes.
    if log.life()?.ended {
      return Ok(Ok(()));
    }
    let (mut row, at) = log.last()?;
    // The agent goes on meanwhile, so what comes after this row is no part of it.
    let (from, _) = snapshot(&log, snapshots, interpreter, Some(row + 1))?;
    let mut open: Vec<Open> = log.open_calls()?.into_iter().filter(|call| serves(&call.said)).map(|call| Open::of(call.name, &call.said)).collect();
    drop(log);
    let mut sandbox = opened(from).await?.0;
    let mut last = Heard::default();
    for said in said {
      for call in &last.calls {
        row += 1;
        if serves(call) {
          open.push(Open::of(format!("{}{row}", kind(call)), call));
        }
      }
      row += 1;
      last = match hear(&mut sandbox, (at, row), said).await {
        Ok(said) => said,
        Err(why) => return Ok(Err(why.to_string())),
      };
    }
    Ok::<_, Fault>(stir(&mut sandbox, (row, at), &last, open).await)
  }.await;
  went.unwrap_or_else(|why| Err(why.to_string())).map_err(|why| format!("in the agent {agent} as it stands: {why}"))
}

async fn tried(asked: &Asked, interpreter: Rc<Interpreter>) -> Result<Told> {
  let Asked { log, snapshots, kit, text, given } = asked;
  let (texts, chance, past) = {
    let log = Log::look(log)?;
    let (from, texts) = snapshot(&log, snapshots, &interpreter, None)?;
    (texts, from.life.chance, Memory::load(log.path(), "", None)?.1)
  };
  let past: Vec<Past> = past.into_iter().filter(|event| !matches!(kind(&event.said), "furb" | "kit")).collect();
  let mut told = Told { past: past.len(), ..Told::default() };
  let mut other = texts.clone();
  other.after(&event(kit, text, given).to_string())?;
  let sandbox = match newborn(snapshots, &other, &interpreter, chance).await {
    Ok(sandbox) => sandbox,
    Err(why) => return Ok(Told { broke: Some(format!("it does not run: {why}")), ..told }),
  };
  let mut two = Side { sandbox, names: HashMap::new(), silent: None };
  let mut one = Side { sandbox: newborn(snapshots, &texts, &interpreter, chance).await.map_err(Fault)?, names: HashMap::new(), silent: None };
  for event in &past {
    let Ok(was) = one.step(event, &event.said).await else { break };
    match two.step(event, &event.said).await {
      Ok(is) => {
        told.played += 1;
        if was != is {
          told.differ += 1;
          if told.first.len() < SHOWN {
            let [was, is] = parted(&was, &is);
            told.first.push([event.said.chars().take(200).collect(), was, is]);
          }
        }
        if let (Some(why), None) = (two.silent.take(), &one.silent) {
          told.broke = Some(format!("on the past, at row {}: {why}", event.row));
          return Ok(told);
        }
      }
      Err(why) => {
        told.broke = Some(format!("on the past, at row {}, after {:.200} {why}", event.row, event.said));
        return Ok(told);
      }
    }
  }
  drop((one, two));
  told.broke = stand(log, snapshots, ("that lived this", &[event(kit, text, given).to_string()]), &interpreter).await.err();
  Ok(told)
}

/// The folder of each agent that lives in the session of `folder`.
fn lives(folder: &Path) -> Result<Vec<PathBuf>> {
  let mut lives = Vec::new();
  for one in fs::read_dir(folder).map_err(Fault::at(folder))? {
    let agent = one.map_err(Fault::at(folder))?.path();
    let log = agent.join("log");
    // A name that an agent had before leads to its folder of now.
    if !agent.is_symlink() && Log::stands(&log) && !Log::look(&log)?.life()?.ended {
      lives.push(agent);
    }
  }
  if lives.is_empty() { Err(Fault(format!("no agent lives in {}", folder.display()))) } else { Ok(lives) }
}

/// Give an agent these texts as it stands, with no past, and tell one line: its name, and why it cannot go on. It gives whether it can.
async fn takes(agent: &Path, said: &[String], (snapshots, interpreter): (&Path, &Rc<Interpreter>)) -> Result<bool> {
  let name = agent.file_name().unwrap_or_default().to_string_lossy();
  let broke = if said.is_empty() { None } else { stand(&agent.join("log"), snapshots, (&name, said), interpreter).await.err() };
  writeln!(io::stdout(), "{}", json!([name, broke])).map_err(Fault::at(agent))?;
  Ok(broke.is_none())
}

/// Give each agent in use the texts of this build that it lacks, before the build serves the session. Most of the time goes into reading what an
/// agent holds, so some threads share them.
#[expect(clippy::disallowed_methods, reason = "this process does nothing else, so no future waits for it")]
pub(crate) fn fits(folder: &Path, places: &Places, shipped: &Shipped, interpreter: impl Fn() -> Result<Interpreter> + Sync) -> Result<bool> {
  let lives = lives(folder)?;
  let config = Arc::new(Config::read(shipped, places, &known(&Log::look(&folder.join(MAIN).join("log"))?)?));
  let share = async |first: usize| -> Result<bool> {
    let (instructions, sources, _) = config.sources()?;
    let texts = sources.into_iter().map(|one| (one.kit, one.text)).collect();
    let home = Home { interpreter: Rc::new(interpreter()?), shipped: shipped.clone(), places: Arc::new(places.clone()), config: Arc::clone(&config), texts, instructions };
    let (snapshots, mut fit) = (home.snapshots(), true);
    for agent in lives.iter().skip(first).step_by(SHARES) {
      if let Some(said) = lacking(&Log::look(&agent.join("log"))?, &home, &folder.join(TEXTS))? {
        fit &= takes(agent, &said, (&snapshots, &home.interpreter)).await?;
      }
    }
    Ok(fit)
  };
  thread::scope(|scope| {
    let shares: [_; SHARES] = array::from_fn(|first| scope.spawn(move || Runtime::new().map_err(Fault::at(folder))?.block_on(share(first))));
    let mut fit = true;
    for share in shares {
      fit &= share.join().map_err(|fell| Fault(format!("a trial of the texts fell: {fell:?}")))??;
    }
    Ok(fit)
  })
}

/// What an agent hears that gets the texts of another build, or nothing for one that rests. It has the kits of furb by the `link` that will lead to
/// that build, so a kit that did not change is none that it lacks.
fn lacking(log: &Log, home: &Home, link: &Path) -> Result<Option<Vec<String>>> {
  if log.rests()?.is_some() {
    return Ok(None);
  }
  let mut has = snapshot(log, &home.snapshots(), &home.interpreter, None)?.1;
  for given in has.kits.iter_mut().filter_map(|(.., given)| given.get_mut("folder")) {
    if let Some(kit) = given.as_str().and_then(|old| Path::new(old).strip_prefix(link).ok()) {
      *given = json!(home.shipped.root.join(kit));
    }
  }
  let works = log.works()?;
  let model = model(&works).unwrap_or_else(|| home.config.model().into());
  Ok(Some(home.lacks(&model, &has).into_iter().map(|(_, said)| said.to_string()).collect()))
}

/// The whole life of the process that runs a trial: what it was asked stands in its folder, and what it tells goes out as one line, or as one for
/// each agent of a session.
pub(crate) async fn run(folder: &Path, interpreter: Rc<Interpreter>) -> Result<()> {
  let path = folder.join("ask.json");
  let asked: Asked = serde_json::from_slice(&fs::read(&path).map_err(Fault::at(&path))?)?;
  if asked.log.is_dir() {
    let said = [event(&asked.kit, &asked.text, &asked.given).to_string()];
    for agent in lives(&asked.log)? {
      takes(&agent, &said, (&asked.snapshots, &interpreter)).await?;
    }
    return Ok(());
  }
  let told = tried(&asked, interpreter).await?;
  writeln!(io::stdout(), "{}", json!(told)).map_err(Fault::at(folder))
}
