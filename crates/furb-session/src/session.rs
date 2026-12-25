//! session: one agent on its log. It takes one thing that ended at a time, keeps it in the log, and says what must follow. It opens no other
//! log and knows no other agent: a word to one goes out as a line of a client, and what comes of it comes back to the call.
use crate::{Fault, Result, call::{self, Call, Forgets}, client::{CALL, News, refused, text}, disk::{Held, note}, far, home::Home, look, people::needs, work::{Done, Made, Opened, Plays, Snapshot, Task, Work, apart, copied, ended, opened, planned, rare}};
use furb_agent::{Said, Sandbox, Stopped};
use furb_config::{Known, Run, TRUST, Texts, Wish, event, near};
use furb_log::{Begins, Damage, Event, Log, Memory, Open, Rest, STOP, Step, kind};
use furb_machine::{files::{self, Basis, Change, Got, Outcome, Places, Wanted, digest}, job::{self, Spec}};
use furb_protocol::{BY, MAIN, May, Stands};
use serde::{Deserialize, Serialize, de::IgnoredAny};
use serde_json::{Map, Value, json, value::RawValue};
use std::{borrow::Cow, collections::{BTreeMap, BTreeSet, HashSet, VecDeque}, fs, iter, mem, path::{Path, PathBuf}, rc::Rc, sync::Arc};

mod back;
mod clear;
mod past;
mod stream;
use back::Way;
use stream::LOST;

/// No sandbox takes less, in bytes.
const LEAST: u64 = 25 << 20;
/// After so much work, in instructions of the interpreter, the pages of a sandbox are saved, so a start plays at most so much again, a third of a
/// second. A save writes some 60 MB, so after a fifth of this the agents of one session wrote 1.5 GB a minute, and the disk gave back what each
/// save replaced more slowly than they wrote: it lost 0.8 GB a minute.
const WORK: u64 = 2_000_000_000;
/// An agent that has no pages yet gets them after so much, some quarter of a second. To begin takes half of it, so one that did little else needs no
/// 23 MB on the disk.
const YOUNG: u64 = 1_500_000_000;
/// After a play of so much, a second or more, the pages go to the disk before the next event. A step that is cut opens the agent from there again, and up to
/// four times the whole past of a long day played, for minutes each.
const LONG: u64 = 4 * WORK;
/// So many jobs of each kind keep their folder after their end. That of a reply holds its whole conversation.
const LAST: [(&str, usize); 2] = [("bash", 64), ("reply", 4)];
/// So much of what an agent is asked stands beside its name.
const SHORT: usize = 200;
/// The last row, how many calls are open, the bytes of the memory, the number of its news and whether it has ended.
type Moment = (i64, usize, u64, u64, bool);
/// The key of the first event of an agent that nobody asked for.
pub(crate) const BORN: &str = "created";
/// The scratch folder of an agent, beside its log. It goes with the agent.
pub(crate) const SCRATCH: &str = "tmp";

/// What must follow from a step of the session.
pub(crate) enum Want {
  /// Something to wait for.
  Do(Task),
  /// A line for a client, as JSON.
  Tell(u64, String),
  /// The last line of a question, as JSON. A client that reads entries first gets those that led to it.
  Ends(u64, String),
  /// A line that a call says as a client named `who`.
  Say { call: String, who: String, line: Value },
  /// A question of a call that must be taken back from whom it went to.
  TakeBack { call: String, to: String },
  /// Whether this person takes part, since a question to nobody would wait for ever.
  Known { call: String, to: String },
  /// Look at the files of the settings, then tell one or change it.
  Set(String, call::Setting),
  /// The files must be looked at again, for a call that waits for this kit, or for each text.
  Texts(String, Option<String>),
  /// A step failed, and it must be found out whether a text of furb is to blame. The agent rests only after that.
  Doubt(Step, Stopped),
  /// The agent does not open from its log.
  Unopened(String),
}

/// The living Python of the agent, from its first event of a start until it ends.
struct Life {
  sandbox: Place,
  prints: Vec<u64>,
  /// The work that its memory on the disk lacks.
  since: u64,
  /// What the agent runs on, and what it runs on once it heard all that waits in its queue.
  texts: Texts,
  next: Texts,
}

impl Life {
  /// How much work the disk may lack.
  fn most(&self) -> u64 { if self.prints.is_empty() { YOUNG } else { WORK } }
}

/// What the loop does for an agent though nothing comes for it.
#[derive(PartialEq, Eq)]
pub(crate) enum Act {
  /// It hears what waits, or that its timer is over. With no sandbox it needs a place first.
  Hears,
  /// It gives its place away.
  Leaves,
}

/// Where the sandbox of an agent is: with the work that opens it, with a step, with a save that reads it, or here.
enum Place {
  /// With how far the play of its past is, in hundredths, and 0 while there is nothing to tell.
  Opens(Plays),
  Steps,
  Copies,
  /// With the work that opens it or with a step still, though its agent has ended since. No other one opens until it is back, and what it brings is dropped.
  Leaves,
  Rests(Box<Sandbox>),
}

/// Whether an agent goes on.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub(crate) enum Stand {
  Lives,
  /// It only stands to be read.
  Ended,
  /// Its files go once nothing of it runs.
  Gone,
}

pub(crate) struct Session {
  /// The name of its birth, which its folder, the host and the keys of its calls have for ever.
  pub(crate) id: Rc<str>,
  /// What it is called now, as people and agents read it.
  pub(crate) name: Rc<str>,
  /// Each name that it has or had, that of its birth first: all of them lead to it, and no other agent takes one.
  names: Vec<Rc<str>>,
  /// The field that names it at the start of each row that a client reads.
  pub(crate) also: String,
  pub(crate) log: Log,
  pub(crate) home: Rc<Home>,
  /// Where its paths begin: as for all in this folder, with a scratch folder of its own.
  places: Arc<Places>,
  /// The key of its first event, by which who asked for it finds it again, and the row of that event once it is kept.
  pub(crate) made: String,
  pub(crate) born: Option<i64>,
  /// When it began, in milliseconds.
  pub(crate) since: i64,
  pub(crate) row: i64,
  pub(crate) open: BTreeMap<String, String>,
  /// What each open ask waits for, as the sandbox last said it.
  pub(crate) waits: News<String>,
  /// The model and what its last reply read, as the log says it.
  pub(crate) works: News<String>,
  /// What can be told as a command, as the agent last said it.
  /// At which of its news it last told its commands. The list stands in the log alone, since each agent has nearly the same one of 190 kB.
  pub(crate) commands: u64,
  /// Each write that is on its way to its file: its right to take the place there, which ends as it is dropped, and its plan. One that was told to stop stands here
  /// no more, and the log says so.
  writes: BTreeMap<String, (Arc<()>, String)>,
  /// How often one of these three changed.
  pub(crate) news: u64,
  /// What the log last said of each setting.
  pub(crate) known: Known,
  /// Why no more event enters it, until a person acts.
  pub(crate) halted: Option<String>,
  way: Option<Way>,
  pub(crate) stand: Stand,
  /// Since when it rests: nobody uses it, so its timers do not count and its sandbox goes. The log holds it too.
  asleep: Option<f64>,
  /// What [`Session::about`] gave last, by the marks of that moment, and for one that has ended the keys of what people said to it: each window asks for
  /// all agents, each word to nobody by name asks who has its key, and the log of one at rest is closed or lies cold on the disk.
  told: (Moment, Value, HashSet<String>),
  /// The row at which [`Log::first`] was asked last, how what it gave begins, on one line, and who said it. The first words of a person stay that for ever.
  pub(crate) first: (i64, String, Option<String>),
  /// What leaves the agent, once the disk holds the rows that give the reason for it.
  pub(crate) wants: Vec<Want>,
  /// What stays in the agent and waits for no disk: its sandbox opens or takes a step.
  pub(crate) steps: Vec<Task>,
  /// What came for the agent since its log is on the way to the disk, or nothing while it is not.
  pub(crate) late: Option<Vec<Done>>,
  /// The last row that somebody outside may hear of.
  pub(crate) synced: i64,
  /// The bytes of its memory, as it last opened or was saved.
  size: u64,
  /// Whether its memory is on the way to the disk. Until it is there, no more of it follows.
  pub(crate) saves: bool,
  /// The row to which it played [`LONG`] while the disk does not hold that yet, so it hears nothing. A play to the same row after a save that failed
  /// waits for none.
  long: Option<i64>,
  folder: PathBuf,
  /// The file of the log.
  held: Held,
  /// What each open reply wrote so far.
  streams: BTreeMap<String, stream::Stream>,
  /// The output of each job that runs, open for all who read along.
  tails: BTreeMap<String, job::Tail>,
  life: Option<Life>,
  /// What it ran on as it gave its place away, so its wake asks the log for none of it: from a cold disk that held the loop for up to 0.2 s.
  texts: Option<Rc<Texts>>,
  /// The name and the length of each turn of the request in this row. A window asks again and again how full an agent is, and its some 200 requests
  /// come from as many places of the disk, up to a second for the loop.
  sizes: (i64, Vec<(String, usize)>),
  queue: VecDeque<(Event, u8)>,
  /// How often the event of this step was cut before.
  cuts: u8,
  /// The state of the rights by which [`Self::lose`] looked last. A start does not know it, so it looks.
  pub(crate) judged: u64,
  pub(crate) at: f64,
  /// When a person last spoke to it, since this start.
  called: Option<f64>,
  /// When it last said something to people or gave one of them an answer, since this start.
  pub(crate) said: Option<f64>,
  clock: Option<f64>,
  /// Each client that waits for an answer, with the key of its question and the name that the question has here.
  asked: Vec<(u64, String, String)>,
}

/// The state of a write.
#[derive(Debug, Serialize, Deserialize)]
#[serde(untagged)]
enum Written {
  /// The change, known whole: the file, the digest of what stood there, and that of the new text. A kill can have left either.
  Planned(PathBuf, Option<String>, String),
  /// The same, once its agent gave it up: what a kill cut comes to its end, and nothing begins.
  Stopped { stop: (PathBuf, Option<String>, String) },
  /// What its agent had last seen there at the step that made the call. What comes after that step gives no new right.
  Seen(Option<String>),
}

/// The event as its row names it: a question of a client comes in with no name, and only the place that it takes can give one.
pub(crate) fn named(said: &str, row: i64) -> Cow<'_, str> {
  said.strip_prefix(r#"["ask",null"#).map_or(Cow::Borrowed(said), |rest| Cow::Owned(format!(r#"["ask","ask{row}"{rest}"#)))
}

/// The session and the home of furb, when the event of a birth names them: the texts of that agent then name the folders of its kits from there.
pub(crate) fn born_at(first: &str) -> Result<Option<[PathBuf; 2]>> {
  let mut words: Vec<Value> = serde_json::from_str(first)?;
  Ok(words.get_mut(4).map(Value::take).map(serde_json::from_value).transpose()?)
}

/// What a new agent runs on that begins with this event, as its log keeps it.
pub(crate) fn first(home: &Home, first: &str) -> Result<Texts> {
  let texts = home.all();
  Ok(if let Some(at) = born_at(first)? { texts.apart(&at) } else { texts })
}

/// After so many changes of its texts the log of an agent keeps the texts that stand, so a wake reads no more changes than these.
const MANY: usize = 32;

/// What an agent runs on, or ran on before the event in a row.
fn ran(log: &Log, before: Option<i64>) -> Result<Texts> {
  let (kept, changes) = log.changes(before)?;
  let mut texts = if let Some(kept) = kept {
    Texts::of(&kept)?
  } else {
    let life = log.life()?;
    let texts = Texts::of(&life.texts)?;
    match born_at(&life.first)? {
      Some(at) => texts.placed(&at),
      None => texts,
    }
  };
  for change in &changes {
    texts.after(change)?;
  }
  // Each landing brings some, and a wake holds the loop while it reads them. The texts take half a megabyte, so not at each change.
  if before.is_none() && changes.len() > MANY && let Err(why) = log.keep_texts(&texts.said()) {
    note(&format!("{} does not keep the texts of its agent, so its next wake reads each change again: {why}", log.path().display()));
  }
  Ok(texts)
}

/// Whether an event says that somebody uses the agent, or that what he had it do came to its end. A text of furb, a setting and what a kit looked
/// up on its own say neither.
fn uses(event: &Event) -> bool {
  match kind(&event.said) {
    "kit" | "furb" | "set" | "named" => false,
    "done" => event.key.as_deref().and_then(|key| key.strip_prefix("done ")).is_none_or(|call| ["ask", "bash", "reply", "first_programs"].iter().any(|kind| call.starts_with(kind))),
    _ => true,
  }
}

/// Whether a person says this to the agent itself, and not to other people.
fn speaks(event: &Event) -> bool {
  event.client.is_some() && serde_json::from_str::<(Cow<str>, Cow<str>, Cow<str>, IgnoredAny, IgnoredAny)>(&event.said).is_ok_and(|(kind, who, to, ..)| kind == "message" && who.starts_with('@') && !to.starts_with('@'))
}

/// The field that names an agent at the start of each row that a client reads.
fn also(name: &str) -> String {
  format!("\"agent\":{},", json!(name))
}

/// The row in the name of a call, an ask or a command.
pub(crate) fn placed(name: &str) -> i64 {
  name.trim_start_matches(|sign: char| !sign.is_ascii_digit()).parse().unwrap_or(0)
}

fn said(words: &impl Serialize) -> Event {
  Event { said: text(words), ..Event::default() }
}

/// What says that the log of an agent holds an event.
#[derive(Serialize)]
struct Receipt<'a> {
  kept: &'a str,
  agent: &'a str,
  row: i64,
  /// The people who read it, when it is for them.
  #[serde(rename = "for", skip_serializing_if = "Option::is_none")]
  reader: Option<&'a RawValue>,
}

/// The people for whom a message is.
fn reader(said: &str) -> Option<&RawValue> {
  let (_, _, reader, _, _): (IgnoredAny, IgnoredAny, &RawValue, IgnoredAny, IgnoredAny) = serde_json::from_str(said).ok().filter(|_| kind(said) == "message")?;
  Some(reader).filter(|reader| reader.get() != r#""""#)
}

/// A name in what an agent says, lent from its text unless JSON had to escape it.
#[derive(Deserialize, PartialEq, Eq, PartialOrd, Ord)]
struct Word<'a>(#[serde(borrow)] Cow<'a, str>);

/// What a step said that can stand in the log: all of it, its calls, and the line of the program that made each.
type Lived<'a> = (Said<'a>, Vec<&'a RawValue>, Vec<Option<Word<'a>>>);

/// Whether a call writes while it runs, so that who looks on can read along.
pub(crate) fn flows(said: &str) -> bool {
  matches!(kind(said), "bash" | "reply")
}

/// Whether a call only shows people how its agent stands, as that it is paused. It is an ask that nobody answers.
fn tells(said: &str) -> bool {
  serde_json::from_str::<Value>(said).is_ok_and(|said| said.pointer("/0") == Some(&json!("ask")) && said.pointer("/5/0/state").is_some())
}

/// What the rows of a log say of each setting.
fn known(settings: &[String]) -> Result<Known> {
  let mut known = Known::new();
  for said in settings {
    let (_, key, value, ..): (String, String, Value, Value, Value, Value) = serde_json::from_str(said)?;
    if value.is_null() { known.remove(&key) } else { known.insert(key, value) };
  }
  Ok(known)
}

/// Beginning, and coming back.
/// The first words of a text on one line.
pub(crate) fn short(said: &str) -> String { said.split_whitespace().collect::<Vec<_>>().join(" ").chars().take(Stands::LONGEST).collect() }

impl Session {
  /// The agent of this log, which stands in this folder. Its sandbox opens when it must hear something.
  pub(crate) fn new(name: &str, folder: PathBuf, (log, begins): (Log, Begins), home: Rc<Home>) -> Result<Self> {
    let (life, (row, at)) = (begins.life, begins.last);
    let id: Rc<str> = name.into();
    let name = begins.called.as_ref().map_or_else(|| Rc::clone(&id), |(name, _)| Rc::from(&**name));
    let places = Arc::new(Places { own: Some(folder.join(SCRATCH)), ..(*home.places).clone() });
    let names = iter::once(Rc::clone(&id)).chain(begins.names.into_iter().map(Rc::from)).collect();
    let first = begins.first.map_or_else(|| (row, String::new(), None), |(said, who)| (row, short(&said), who));
    let mut session = Self {
      names, also: also(&name), name, id, known: known(&begins.settings)?, works: News::new(begins.works), commands: 1, writes: BTreeMap::new(), news: 1,
      born: life.born, log, home, places, held: Held::new(folder.join("log")), size: Memory::size(&folder.join("log")), folder, row, at, streams: BTreeMap::new(), tails: BTreeMap::new(),
      made: life.made, since: life.since, waits: News::new(life.waits), clock: life.clock, stand: if life.ended { Stand::Ended } else { Stand::Lives }, asleep: begins.rests, told: <_>::default(), said: None, called: None, first, halted: None, way: None, open: BTreeMap::new(), wants: Vec::new(), steps: Vec::new(), late: None, synced: row, saves: false, long: None, life: None, texts: None, sizes: (0, Vec::new()), queue: VecDeque::new(), cuts: 0, judged: 0, asked: Vec::new(),
    };
    if session.ended() {
      session.told = (session.moment(), session.asked(begins.about)?, begins.people);
    }
    // It hears first that its log was lost, so no name of a call that was lost with it is given again.
    let lost = session.log.lost()?;
    let back = lost.is_some();
    session.queue.extend(lost.map(|event| (event, 0)));
    for call in begins.open_calls {
      if back && kind(&call.said) == "bash" && call.state.is_none() && !session.job(&call.name).exists() {
        let name = call.name.clone();
        session.open.insert(call.name, call.said);
        session.end(&name, Err("the log that says whether this ran is lost. Look whether it did before you run it again".to_owned()))?;
      } else {
        session.start(call)?;
      }
    }
    session.dropped()?;
    session.regains()?;
    session.recalls(begins.called);
    session.tells_way(begins.returned)?;
    if session.born.is_none() && session.life.is_none() {
      session.begins()?;
    }
    session.log.idles();
    Ok(session)
  }

  /// An agent that heard nothing yet begins on the texts of now: those that it was made with can be what kept it from its first step. It says
  /// whether they are others.
  fn begins(&mut self) -> Result<bool> {
    let texts = first(&self.home, &self.log.life()?.first)?;
    let others = self.log.renew(&texts.said())?;
    if others {
      self.queue.retain(|(event, _)| !matches!(kind(&event.said), "furb" | "kit"));
    }
    Ok(others)
  }

  /// The name of its log that was lost, while the agent has not heard of that yet.
  pub(crate) fn lost_log(&self) -> Option<&str> { self.queue.iter().find_map(|(event, _)| event.key.as_deref().filter(|key| key.starts_with("log.lost"))) }

  /// Open the sandbox, for the first event since a start or after a step that was cut, or as it was before the event in a row.
  pub(crate) fn wake(&mut self, before: Option<i64>) -> Result<()> {
    let texts = self.texts.take().filter(|_| before.is_none()).map_or_else(|| ran(&self.log, before), |one| Ok(Rc::unwrap_or_clone(one)));
    let (life, texts) = match self.log.life().and_then(|life| Ok((life, texts?))) {
      Err(why) if *self.id != *MAIN => {
        self.wants.push(Want::Unopened(why.to_string()));
        return Ok(());
      }
      got => got?,
    };
    let mut next = texts.clone();
    for (event, _) in self.queue.iter().filter(|(event, _)| matches!(kind(&event.said), "furb" | "kit")) {
      next.after(&event.said)?;
    }
    // Nothing comes before it, also not what came sooner: a copy that hears another event first goes on as its source, and then forgets it.
    if self.born.is_none() {
      let made = self.queue.iter().position(|(event, _)| event.key.as_ref() == Some(&self.made)).and_then(|at| self.queue.remove(at));
      self.queue.push_front(made.unwrap_or((Event { key: Some(self.made.clone()), said: life.first.clone(), ..Event::default() }, 0)));
    }
    (self.row, self.at) = self.log.last()?;
    let plays = Rc::default();
    self.life = Some(Life { sandbox: Place::Opens(Rc::clone(&plays)), prints: Vec::new(), since: 0, texts, next });
    self.turn()?;
    self.steps.push(Task::Rare(rare(opened(Snapshot {
      base: self.home.base(&life.base), life, interpreter: Rc::clone(&self.home.interpreter), log: self.log.path().to_owned(), before, saves: self.saves, plays,
    }), Self::woke)));
    Ok(())
  }

  /// Bring each change of a setting into the log and to the agent, and each text that changed. One that sleeps hears of it when it wakes, and wakes
  /// for a setting while its reply is open.
  pub(crate) fn turn(&mut self) -> Result<()> {
    if self.ended() {
      return Ok(());
    }
    let home = Rc::clone(&self.home);
    if self.life.is_none() {
      if self.born.is_none() && self.halted.is_some() && self.begins()? {
        self.halted = None;
      } else if self.queue.is_empty() && self.replies() && !home.config.changes(&mut self.known.clone()).is_empty() {
        // The reply can wait for this very setting. It opens in its turn, and takes the change itself only then.
        self.queue.push_back((said(&["tick"]), 0));
      }
      return Ok(());
    }
    let changes = home.config.changes(&mut self.known);
    self.queue.extend(changes.iter().map(|(_, words)| (said(words), 0)));
    for kit in changes.iter().filter_map(|(key, _)| key.strip_prefix("kits.")?.strip_suffix(".on")).filter(|kit| !home.config.runs(kit)) {
      if self.life.as_ref().is_some_and(|life| life.next.of_kit(kit).is_some()) {
        self.give(&json!(["kit", kit, null]))?;
      }
    }
    if !changes.is_empty() {
      // What was turned off writes no more, also when it was asked before.
      let asked: Vec<(String, Option<String>)> = self.open.iter().filter_map(|(call, said)| if let Ok(Call::Reply(one)) = Call::of(said) { Some((call.clone(), home.config.takes(&one.model).err())) } else { None }).collect();
      for (call, none) in asked {
        if let Some(why) = none.map_or_else(|| self.unanswered(&call), |why| Ok(Some(why)))? {
          self.cut(&call, why)?;
        }
      }
    }
    self.renew()
  }

  /// Look up what model the agent has, for those who look on.
  fn know(&mut self) -> Result<()> {
    self.works.note(self.log.works()?, &mut self.news);
    Ok(())
  }

  /// The model that the agent works with.
  pub(crate) fn model(&self) -> String {
    let works: Option<Value> = serde_json::from_str(&self.works.now).ok();
    works.and_then(|works| Some(works.get("model")?.as_str()?.to_owned())).unwrap_or_else(|| self.home.config.model())
  }

  /// The model that it has once it heard all that waits for it: a person can name a model and an effort in one breath.
  fn named(&self) -> String {
    let model = |event: &Event| serde_json::from_str::<(IgnoredAny, IgnoredAny, Option<String>, IgnoredAny)>(&event.said).ok()?.2;
    let mut ends = self.queue.iter().rev().filter(|(event, _)| event.key.as_deref().is_some_and(|key| key.starts_with("done model")));
    ends.find_map(|(event, _)| model(event)).unwrap_or_else(|| self.model())
  }

  /// Give the agent each text that it lacks.
  fn renew(&mut self) -> Result<()> {
    let home = Rc::clone(&self.home);
    let events = self.life.as_ref().map_or_else(Vec::new, |life| home.lacks(&life.next));
    events.iter().try_for_each(|words| self.give(words))
  }

  /// Give the agent these kits, but those that it has.
  pub(crate) fn gives(&mut self, runs: &[Run]) -> Result<()> {
    // After a start it can be asleep still, and only its life says what it has.
    self.rouse()?;
    for run in runs {
      if self.life.as_ref().is_none_or(|life| !life.next.kits.contains(run)) {
        self.give(&event(&run.0, &run.1, &run.2))?;
      }
    }
    Ok(())
  }

  /// The texts that the agent runs on.
  pub(crate) fn texts(&self) -> Result<Cow<'_, Texts>> {
    self.life.as_ref().map(|life| &life.texts).or(self.texts.as_deref()).map_or_else(|| ran(&self.log, None).map(Cow::Owned), |texts| Ok(Cow::Borrowed(texts)))
  }

  /// Whether the agent is open and still has to hear a text.
  pub(crate) fn awaits(&self) -> bool {
    self.life.as_ref().is_some_and(|life| !self.home.lacks(&life.texts).is_empty())
  }

  /// Whether the agent runs this kit.
  pub(crate) fn has(&self, run: &Run) -> bool { self.life.as_ref().is_some_and(|life| life.texts.kits.contains(run)) }

  /// Give the agent a text. What it runs on counts from here, so no text is given twice while it waits.
  fn give(&mut self, words: &Value) -> Result<()> {
    let event = said(words);
    if let Some(life) = &mut self.life {
      life.next.after(&event.said)?;
    }
    self.receive(event)
  }

  /// End the agent. Each call that it has open is given up as a stop does it, and who waits for its answer hears that none comes. A kill on
  /// the way leaves the call that asks for this open, and the next start does it again.
  pub(crate) fn finish(&mut self) -> Result<()> {
    if self.ended() {
      return Ok(());
    }
    // What it asked itself needs no word to anybody.
    for own in self.lets_go()? {
      self.settle(&own)?;
    }
    self.log.end()?;
    if !self.saves {
      Memory::remove(&self.folder.join("log"))?;
    }
    (self.stand, self.clock) = (Stand::Ended, None);
    self.life = self.life.take().filter(|life| !matches!(life.sandbox, Place::Copies | Place::Rests(_))).map(|life| Life { sandbox: Place::Leaves, ..life });
    self.waits.note("{}".to_owned(), &mut self.news);
    let way = self.way.take().map(|way| (way.event, 0));
    for (event, _) in way.into_iter().chain(mem::take(&mut self.queue)) {
      self.misses(&event)?;
    }
    self.answered()
  }

  /// Let the agent rest until somebody uses it, or say what it still does.
  pub(crate) fn lay(&mut self, now: f64) -> Result<Outcome<()>> {
    if self.ended() {
      return Ok(Err(format!("{} has ended", self.name)));
    }
    if self.asleep.is_none() {
      if self.waits.now != "{}" || !self.queue.is_empty() || self.open.values().any(|said| flows(said)) {
        return Ok(Err(format!("{} works, so it does not rest now", self.name)));
      }
      self.dozes(Some(now))?;
    }
    Ok(Ok(()))
  }

  fn dozes(&mut self, since: Option<f64>) -> Result<()> {
    self.log.rest(since)?;
    self.asleep = since;
    self.know()
  }

  /// End each call that is open as a stop does it, with no step of the agent. It gives those by which the agent asked itself, which stay open.
  fn lets_go(&mut self) -> Result<Vec<String>> {
    let own = |said: &String| matches!(Call::of(said), Ok(Call::Ask(one)) if self.is(&one.to));
    let (own, others): (Vec<_>, Vec<_>) = self.open.iter().map(|(call, said)| (call.clone(), own(said))).partition(|(_, own)| *own);
    for (call, _) in others {
      self.leave(&call)?;
    }
    Ok(own.into_iter().map(|(call, _)| call).collect())
  }

  /// An event does not reach the agent any more, since it has ended. Who said it hears so. No other end comes of a call that it would have ended.
  fn misses(&mut self, event: &Event) -> Result<()> {
    self.tell(event, Err(format!("{} has ended", self.name)));
    for call in &event.settles {
      self.open.remove(call);
      self.log.stop(call, &event.said)?;
    }
    Ok(())
  }

  /// How far the play of its past is, in hundredths, once it takes long.
  pub(crate) fn plays(&self) -> Option<usize> { if let Place::Opens(plays) = &self.life.as_ref()?.sandbox { Some(plays.get()).filter(|done| *done > 0) } else { None } }

  pub(crate) fn ended(&self) -> bool { self.stand > Stand::Lives }

  /// What a client reads of the agent as a whole. Its log is asked only once something changed, since a cold one holds the loop for up to half a second.
  pub(crate) fn about(&mut self) -> Result<Value> {
    if self.told.0 != self.moment() {
      self.told = (self.moment(), self.asked(self.log.about()?)?, if self.ended() { self.log.people()? } else { <_>::default() });
    }
    let mut all = self.told.1.clone();
    if let Some(all) = all.as_object_mut() { all.extend([("name".to_owned(), json!(&*self.name)), ("halted".to_owned(), json!(self.halted))]); }
    Ok(all)
  }

  /// With none of these changed, the log says of it what it said before.
  fn moment(&self) -> Moment { (self.row, self.open.len(), self.size, self.news, self.ended()) }

  /// Leave beside its log what a start asks. Without that file the next start asks the log, so a failure is told and stops nothing.
  pub(crate) fn leaves(&self) {
    if let Err(why) = self.log.leaves() { note(&format!("{} leaves nothing for the next start: {why}", self.name)); }
  }

  /// Whether a person said this to it, by the whole key.
  pub(crate) fn has_heard(&self, key: &str) -> Result<bool> { if self.told.0.4 && self.told.0.0 == self.row { Ok(self.told.2.contains(key)) } else { Ok(self.log.place(key, |_, _| ())?.is_some()) } }

  fn asked(&self, about: Value) -> Result<Value> {
    let waits: Map<String, Value> = serde_json::from_str(&self.waits.now)?;
    let mut asks = Map::new();
    for (ask, on) in waits.into_iter().filter(|(ask, _)| ask != "room") {
      let (text, who) = self.log.heard(&ask)?.unwrap_or_default();
      asks.insert(ask, json!({"text": text.chars().take(SHORT).collect::<String>(), "who": who, "waits": on}));
    }
    let mut all = json!({"born": &*self.id, "asks": asks});
    for more in [about, serde_json::from_str(&self.works.now)?] {
      if let (Some(all), Value::Object(more)) = (all.as_object_mut(), more) {
        all.extend(more);
      }
    }
    Ok(all)
  }
}

/// The key, the value and the place that a line such as `/config <key> <value> place=here` names. A line with a key alone has an empty value.
pub(crate) fn setting(line: &str) -> Option<(&str, String, &str)> {
  let rest = line.strip_prefix('/').unwrap_or(line).strip_prefix("config")?.strip_prefix(char::is_whitespace)?;
  let place = rest.split_whitespace().find_map(|word| word.strip_prefix("place=")).unwrap_or_default();
  let mut words = rest.split_whitespace().filter(|word| !word.starts_with("place=")).map(|word| ["key=", "value="].iter().find_map(|name| word.strip_prefix(name)).unwrap_or(word));
  Some((words.next()?, words.collect::<Vec<_>>().join(" "), place))
}

/// Events, on their way into the agent.
impl Session {
  fn receive(&mut self, event: Event) -> Result<()> {
    if self.ended() {
      return self.misses(&event);
    }
    if self.asleep.is_some() && uses(&event) {
      self.dozes(None)?;
    }
    self.queue.push_back((event, 0));
    Ok(())
  }

  /// An event that a client says. What cannot be is told at once, and all else once the log holds it.
  pub(crate) fn hear(&mut self, event: Event, command: Option<&str>) -> Result<()> {
    if self.known(&event)? {
      return self.answered();
    }
    if let Some(words) = command.and_then(|line| line.strip_prefix("/clear")).filter(|words| !self.ended() && (words.is_empty() || words.starts_with(' '))) {
      return self.clear(words, event);
    }
    // An agent that cannot go on runs no command, so this one is done for it.
    let back: Option<i64> = command.and_then(|line| line.strip_prefix("/back ")?.trim().parse().ok()).filter(|_| self.halted.is_some() && !self.ended());
    if let Some(row) = back {
      return self.leads(Way { to: row, event, ..Way::default() });
    }
    if self.stand == Stand::Ended && speaks(&event) {
      self.reopens()?;
    }
    let refused = match &self.halted {
      _ if self.ended() => Some(format!("{} has ended", self.name)),
      Some(why) => Some(format!("{} cannot go on: {why}", self.name)),
      None => command.map(|line| self.refuses(line)).transpose()?.flatten(),
    };
    match refused {
      Some(why) => {
        self.tell(&event, Err(why));
        Ok(())
      }
      None => self.receive(event),
    }
  }

  /// Open the agent again after its end, for the words of a person. It hears that it begins, as a copy does: what ran and what it was asked stays
  /// over, and it keeps all that it knew. Its log calls it ended until it holds that event, so a kill before leaves it as it was.
  fn reopens(&mut self) -> Result<()> {
    self.stand = Stand::Lives;
    self.queue.push_front((said(&("created", &*self.name, self.model(), json!({}))), 0));
    self.rouse()
  }

  /// Tell a setting, or lay the task that changes it.
  pub(crate) fn set(&mut self, call: String, one: call::Setting) -> Result<()> {
    let config = Arc::clone(&self.home.config);
    if one.value.is_null() || one.value == "" {
      return self.end(&call, config.told(&one.key).map(|told| json!(told)));
    }
    if one.key == TRUST {
      return self.end(&call, Err("only a person says yes to what a folder brings: he types /config trust yes himself".to_owned()));
    }
    let wish = Wish { key: one.key, value: one.value, place: one.place };
    self.wants.push(Want::Do(Task::Apart { call, work: Box::new(move || config.set(&wish).map(|told| ended(json!(told)))) }));
    Ok(())
  }

  /// The commands that the agent told, and the one that needs no agent, or null before it told any.
  pub(crate) fn orders(&self) -> Result<Value> {
    let mut all = self.log.commands()?.unwrap_or_default();
    if let Some(all) = all.as_array_mut() && !all.iter().any(|one| one.get("name").is_some_and(|name| name == "clear")) {
      all.push(json!({"name": "clear", "kit": "furb", "label": "Begin anew", "about": clear::ABOUT, "words": [{"name": "what", "type": "text", "must": false}]}));
    }
    Ok(all)
  }

  /// Why a command cannot be. It is looked at before the log holds it, so a secret that stands in it is never kept.
  fn refuses(&self, line: &str) -> Result<Option<String>> {
    let orders = self.orders()?;
    let all: Vec<(&str, &str)> = orders.as_array().into_iter().flatten().filter_map(|one| Some((one.get("kit").and_then(Value::as_str).unwrap_or_default(), one.get("name")?.as_str()?))).collect();
    let name = line.strip_prefix('/').unwrap_or(line).split(char::is_whitespace).next().unwrap_or_default();
    // An agent that has not told its commands yet, as one that is only being created, answers for itself.
    if !all.is_empty() && !all.iter().any(|&(kit, own)| own == name || kit != "furb" && name.split_once(':') == Some((kit, own))) {
      let none = || format!("no command has the name /{name}{}", near(name, all.into_iter().map(|(_, own)| own)));
      let off = |kit| format!("/{name} comes with the kit {kit}, which is off. /config kits.{kit}.on yes turns it on");
      return Ok(Some(self.home.config.asleep(name).map_or_else(none, off)));
    }
    Ok(setting(line).filter(|(_, value, _)| !value.is_empty()).and_then(|(key, value, _)| self.home.config.wants(key, &json!(value)).err()))
  }

  /// Take a question back that an agent asked by the call with this key. One that waits still is never heard. The call hears that it has ended.
  pub(crate) fn take_back(&mut self, agent: &str, key: String) -> Result<()> {
    let own = format!("{agent} {key}");
    if let Some(at) = self.queue.iter().position(|(event, cuts)| event.key.as_ref() == Some(&own) && *cuts == 0) {
      self.queue.remove(at);
    } else if !self.ended() && self.halted.is_none() {
      return self.receive(Event { key: Some(format!("stop {own}")), said: json!(["stop", null, own]).to_string(), client: Some((CALL, key)), ..Event::default() });
    }
    self.takes_back(Some((CALL, key)));
    Ok(())
  }

  /// Tell who took a question back that no agent ever heard it.
  fn takes_back(&mut self, who: Option<(u64, String)>) {
    self.wants.extend(who.map(|(client, key)| Want::Ends(client, json!({"ended": key, "why": "it was taken back"}).to_string())));
  }

  /// The end of a call, as the agent hears it.
  pub(crate) fn end(&mut self, call: &str, got: Outcome<Value>) -> Result<()> {
    self.bring(call, got.map(|value| Got { value, seen: Vec::new() }), None)
  }

  /// The end of a call with the files whose text it brings, which the agent knows once it has heard it.
  fn bring(&mut self, call: &str, got: Outcome<Got>, also: Option<String>) -> Result<()> {
    if self.ended() {
      return self.settle(call);
    }
    let (value, why, saw) = match got {
      Ok(Got { value, seen }) => (value, None, seen),
      Err(why) => (Value::Null, Some(why), Vec::new()),
    };
    if self.ends(call) {
      return Ok(());
    }
    let settles = [Some(call.to_owned()), also].into_iter().flatten().collect();
    self.receive(Event { key: Some(format!("done {call}")), saw, settles, ..said(&("done", call, value, why)) })
  }

  /// Tell who said an event that it is kept, with its place, or why it changes nothing.
  fn tell(&mut self, event: &Event, got: Outcome<i64>) {
    if let Some((client, key)) = &event.client {
      self.wants.push(Want::Tell(*client, match got {
        Ok(row) => text(&Receipt { kept: key, agent: &self.name, row, reader: reader(&event.said) }),
        Err(why) => refused(key, &why),
      }));
    }
  }

  /// Whether the log holds the event of this key already. Who says it again hears so, and that his key is taken when he says another thing.
  fn known(&mut self, event: &Event) -> Result<bool> {
    let Some(key) = &event.key else { return Ok(false) };
    // By the command `/back` a person can take it back himself, and then its row says that it came back.
    let Some(got) = self.log.place(key, |row, said| match kind(said) {
      "back" => Ok((row, "back")),
      _ if said != named(&event.said, row) => Err(format!("this key stands for another event already: {said:.200}")),
      "ask" => Ok((row, "ask")),
      // A command of an agent is answered by its call alone.
      "command" if key.split_once(' ').is_some_and(|(who, _)| who.contains('@')) => Ok((row, "command")),
      _ => Ok((row, "")),
    })? else { return Ok(false) };
    self.tell(event, got.clone().map(|(row, _)| row));
    if let (Some((client, key)), Ok((row, word))) = (&event.client, got) {
      match word {
        "" => {}
        "back" => self.wants.push(Want::Ends(*client, json!({"answered": key, "value": format!("{} is there now", self.name)}).to_string())),
        word => self.asked.push((*client, key.clone(), format!("{word}{row}"))),
      }
    }
    Ok(true)
  }

  /// Tell each client what came of its question or its command, or that nothing comes. The log says so at any moment: a question that is open
  /// waits for something, a command goes on until it said how it ended, and what came has its row.
  fn answered(&mut self) -> Result<()> {
    if self.asked.is_empty() {
      return Ok(());
    }
    let waits: BTreeMap<Word, &RawValue> = serde_json::from_str(&self.waits.now)?;
    for (client, key, name) in mem::take(&mut self.asked) {
      let command = name.starts_with("command");
      let waits = self.halted.is_none() && waits.contains_key(&Word(Cow::Borrowed(&name)));
      // A question that it came back to waits again, also when it had an answer before, so the log is not asked for each open one at each step.
      let got = if command { self.log.told(&name)? } else if waits { None } else { self.log.answer(&name)? };
      // A command has its answer although a part of it still runs.
      if got.is_none() && (waits || command && self.halted.is_none() && !self.ended() && !self.log.left(&name)?) {
        self.asked.push((client, key, name));
        continue;
      }
      let line = match got {
        Some(Ok(value)) => json!({"answered": key, "value": value}),
        Some(Err(why)) => json!({"ended": key, "why": why}),
        None => {
          let why = match &self.halted {
            Some(why) => format!("cannot go on: {why}"),
            None if self.ended() => "has ended before it answered this".to_owned(),
            None if self.log.left(&name)? => "went back to before this task, so nobody works on it".to_owned(),
            None => "was told to stop this ask before it had an answer".to_owned(),
          };
          json!({"ended": key, "why": format!("{} {why}", self.name)})
        }
      };
      self.wants.push(Want::Ends(client, line.to_string()));
    }
    Ok(())
  }

  /// The next event that the agent must hear, with how often its step was cut. One that the log holds, or whose calls all ended, brings nothing.
  fn takes(&mut self) -> Result<Option<(Event, u8)>> {
    while let Some((mut event, cuts)) = self.queue.pop_front() {
      if let Some(rest) = event.said.strip_prefix(r#"["stop",null,"#) {
        // Only now the question has its place, so it has its name.
        let key: String = serde_json::from_str(rest.trim_end_matches(']'))?;
        let Some(row) = self.log.place(&key, |row, _| row)? else {
          self.takes_back(event.client.take());
          continue;
        };
        event.said = json!(["stop", format!("ask{row}")]).to_string();
        if let Some((client, key)) = event.client.take().filter(|(client, key)| !self.asked.iter().any(|(known, own, _)| (known, own) == (client, key))) {
          self.asked.push((client, key, format!("ask{row}")));
        }
      }
      if self.known(&event)? {
        continue;
      }
      // A command can come before the agent had told its commands.
      if event.client.is_some() && kind(&event.said) == "command" && let Ok((_, _, line)) = serde_json::from_str::<(Value, Value, Cow<str>)>(&event.said) && let Some(why) = self.refuses(&line)? {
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

  /// Take one step, when the agent rests and has something to hear.
  pub(crate) fn due(&mut self, now: f64) -> Result<()> {
    if self.returns()? || self.hears() > now {
      return Ok(());
    }
    if self.life.is_none() {
      return self.wake(None);
    }
    let next = self.takes()?;
    self.answered()?;
    let (mut event, cuts) = match next {
      Some(next) => next,
      None if self.hears() <= now => (said(&["tick"]), 0),
      None => return Ok(()),
    };
    self.called = if event.key.as_ref().is_some_and(|key| key.starts_with('@')) { Some(now) } else { self.called };
    // The first row of a log that began anew comes after each one of the log that was lost.
    let far = if self.row == 0 || event.key.as_ref().is_some_and(|key| key.starts_with("log.lost")) { self.log.gap()?.max(1) } else { 1 };
    let (row, at) = (self.row + far, now.max(self.at));
    if let Cow::Owned(said) = named(&event.said, row) {
      event.said = said;
    }
    if let Some(life) = &mut self.life && let Place::Rests(sandbox) = mem::replace(&mut life.sandbox, Place::Steps) {
      (self.cuts, self.clock) = (cuts, None);
      self.steps.push(Task::Step { sandbox, step: Step { event, row, at } });
    }
    Ok(())
  }

  /// Let the sandbox go, so another agent can have its place. The next event opens it and plays the little that the disk lacks. `ran` is what the last
  /// one ran on that did so: those with the same texts hold them once, since 315 copies of half a megabyte took 160 MB. After a kill the next start asks no
  /// log of one at rest.
  pub(crate) fn leaves_place(&mut self, ran: &mut Rc<Texts>) {
    if self.needs_nothing() { self.leaves(); }
    self.log.idles();
    self.texts = self.life.take().map(|life| { if **ran != life.texts { *ran = Rc::new(life.texts); } Rc::clone(ran) });
  }

  /// The work that its memory on the disk lacks, once that is so much that it should go there. On a way back this is the memory of a moment that is
  /// over, and a start would take it for that of now.
  pub(crate) fn ripe(&self) -> Option<u64> {
    let life = self.life.as_ref().filter(|life| matches!(life.sandbox, Place::Rests(_)) && !self.saves && self.way.is_none())?;
    (life.since >= life.most()).then_some(life.since)
  }

  /// The moment from which it has something to hear: at once, once its timer is over, or never while something else has to come first.
  fn hears(&self) -> f64 {
    if self.ended() || self.late.is_some() || self.halted.is_some() || !self.rests() || self.long.is_some() && self.wakes() {
      return f64::INFINITY;
    }
    if self.born.is_none() || !self.queue.is_empty() { 0.0 } else { self.clock.filter(|_| self.asleep.is_none()).unwrap_or(f64::INFINITY) }
  }

  /// What is due for it next though nothing comes, and from which moment on. The loop acts by this and sleeps by it, so it neither wakes too late nor
  /// turns for nothing. Its sandbox goes once it heard nothing for `stays` seconds.
  pub(crate) fn next(&self, stays: f64) -> (f64, Act) {
    let (hears, leaves) = (if self.way.is_some() { f64::INFINITY } else { self.hears() }, self.at + stays);
    // The disk lacks so little of its memory that its sandbox can go at once.
    let goes = self.wakes() && self.rests() && self.late.is_none() && !self.saves && self.way.is_none() && self.ripe().is_none();
    if leaves < hears && goes { (leaves, Act::Leaves) } else { (hears, Act::Hears) }
  }

  /// Whether it has something to hear, such as that it begins, and no sandbox to hear it. One to whom a person speaks waits for no other agent.
  pub(crate) fn waits_for_place(&self, now: f64) -> bool {
    !self.wakes() && self.next(f64::INFINITY).0 <= now && !self.queue.iter().any(|(event, _)| event.key.as_ref().is_some_and(|key| key.starts_with('@')))
  }

  /// Each reply that is open, with the model that it asks.
  pub(crate) fn replying(&self) -> impl Iterator<Item = (&str, String)> {
    self.open.iter().filter_map(|(id, said)| if let Ok(Call::Reply(one)) = Call::of(said) { Some((id.as_str(), one.model)) } else { None })
  }

  /// Whether a person spoke to it who has no word of it since.
  pub(crate) fn owes(&self) -> bool { self.called > self.said }

  /// Whether a model still answers it.
  pub(crate) fn replies(&self) -> bool { self.open.values().any(|said| kind(said) == "reply") }

  /// Whether the sandbox is open, or opens.
  pub(crate) fn wakes(&self) -> bool { self.life.is_some() }

  /// The bytes that its sandbox takes while it is open. One that begins has no size yet.
  pub(crate) fn holds(&self) -> u64 { self.size.max(LEAST) }

  /// Let the sandbox go. The next event opens it again.
  pub(crate) fn sleep(&mut self) {
    (self.life, self.texts) = (None, None);
  }

  /// Open the sandbox, unless it is open or cannot be.
  pub(crate) fn rouse(&mut self) -> Result<()> {
    if self.wakes() || self.ended() || self.halted.is_some() { Ok(()) } else { self.wake(None) }
  }

  /// What waited for the program of a kit tries again once that is there: the setting that turns the kit on comes once more.
  pub(crate) fn tries(&mut self) -> Result<()> {
    let Some(kit) = self.open.values().filter(|said| kind(said) == "ask").find_map(|said| look::came(said)) else { return Ok(()) };
    self.known.remove(&format!("kits.{kit}.on"));
    self.rouse()?;
    self.turn()
  }

  /// Whether it needs no process: nothing of it runs or comes by itself, and it asks no person. Its log holds all that it was told.
  pub(crate) fn needs_nothing(&self) -> bool {
    let rests = self.queue.is_empty() && self.steps.is_empty() && !self.saves && self.late.is_none() && self.rests();
    rests && (self.ended() || self.waits.now == "{}" && self.halted.is_none() && self.next(f64::INFINITY).0.is_infinite() && self.open.values().all(|said| tells(said)))
  }

  pub(crate) fn rests(&self) -> bool {
    self.life.as_ref().is_none_or(|life| matches!(life.sandbox, Place::Rests(_)))
  }

  /// Whether its sandbox is not open yet.
  pub(crate) fn opens(&self) -> bool { self.life.as_ref().is_some_and(|life| matches!(life.sandbox, Place::Opens(_))) }
}

/// Steps.
impl Session {
  /// The memory of an agent was read for its save, on another thread.
  fn copied(&mut self, got: Outcome<(Box<Sandbox>, Vec<u64>, Memory)>) {
    // The agent can have ended since, and even live again by another sandbox. What was read still goes to the disk, as `saves` says.
    let life = self.life.as_mut().filter(|life| matches!(life.sandbox, Place::Copies));
    match got {
      Ok((sandbox, prints, memory)) => {
        self.size = memory.size as u64;
        if let Some(life) = life {
          (life.sandbox, life.prints) = (Place::Rests(sandbox), prints);
        }
        let log = self.folder.join("log");
        self.wants.push(Want::Do(Task::Rare(rare(apart(move || memory.save(&log).map_err(|why| why.to_string())), Self::stored))));
      }
      Err(why) => {
        note(&format!("the memory of {} could not be read for its save, so the agent opens again from the one before: {why}", self.name));
        self.saves = false;
        if life.is_some() {
          self.sleep();
        }
      }
    }
  }

  fn stored(&mut self, got: Outcome<()>) -> Result<()> {
    (self.saves, self.long) = (false, None);
    if self.ended() {
      Memory::remove(&self.folder.join("log"))?;
    } else if let (Err(_), Some(life)) = (got, &mut self.life) {
      // It is kept for speed alone, so the agent goes on: the next save takes each page.
      life.prints.clear();
    }
    Ok(())
  }

  /// The plan of a write is kept, and then it is made.
  fn plans(&mut self, call: String, change: Change) -> Result<()> {
    if self.open.contains_key(&call) {
      let state = Written::Planned(change.path().to_owned(), change.before().map(str::to_owned), change.after().to_owned());
      let (state, mark, right) = (serde_json::to_string(&state)?, self.mark(&call), Arc::new(()));
      let has = Arc::downgrade(&right);
      self.log.state(&call, &state)?;
      self.writes.insert(call.clone(), (right, state));
      self.wants.push(Want::Do(Task::Apart { call, work: Box::new(move || change.make(&mark, || has.strong_count() == 0)) }));
    }
    Ok(())
  }

  pub(crate) fn took(&mut self, done: Done) -> Result<()> {
    if let Some(late) = &mut self.late {
      late.push(done);
      return Ok(());
    }
    match done {
      Done::Stepped { step, .. } if self.over() => self.misses(&step.event),
      Done::Stepped { sandbox, step, said } => self.stepped(sandbox, step, said),
      Done::Laid { call, got: Ok(()), work } if !self.log.stopped(&call)? => {
        if matches!(work, Work::Reply) && let Some(why) = self.unanswered(&call)? {
          return self.finished(&call, Err(why));
        }
        self.wants.push(Want::Do(Task::Job { folder: self.job(&call), call, work }));
        Ok(())
      }
      Done::Laid { call, got, .. } => self.finished(&call, got.map(|()| Got { value: Value::Null, seen: Vec::new() })),
      Done::Ended { call, got } => {
        self.finished(&call, got)?;
        if call.starts_with("model") { self.think() } else { Ok(()) }
      }
      Done::Rare(then) => then(self),
      Done::Spared(Ok(Some(Damage { why, spare: true }))) => Err(Fault(why)),
      Done::Spared(Ok(Some(Damage { why, .. }))) => {
        // One word for each log, by its key, though each later copy finds the same.
        let told = said(&("message", "furb", "@people", "", format!("{why}. No whole copy of it stands, so {} goes on with it as long as it can be read. Save what matters of it.", self.name)));
        self.queue.push_back((Event { key: Some("log.alone".to_owned()), ..told }, 0));
        Ok(())
      }
      Done::Spared(Ok(None)) => Ok(()),
      Done::Spared(Err(why)) => {
        note(&format!("the log of {} has no new spare: {why}", self.name));
        Ok(())
      }
    }
  }

  /// Whether the life is over from which a sandbox comes back. From here on another one can begin.
  fn over(&mut self) -> bool {
    self.life.take_if(|life| matches!(life.sandbox, Place::Leaves));
    self.life.is_none()
  }

  /// The sandbox is open. When it cannot open, the agent stands still and says why, and one that was not created yet is not begun.
  fn woke(&mut self, got: Result<Opened>) -> Result<()> {
    if self.over() { return Ok(()); }
    match (got, &mut self.life) {
      (Ok((sandbox, prints, clock, played)), Some(life)) => {
        self.size = sandbox.memory().len() as u64;
        (life.sandbox, life.prints, life.since, self.clock) = (Place::Rests(sandbox), prints, played, clock);
        self.long = Some(self.row).filter(|row| played > LONG && self.long != Some(*row));
        Ok(())
      }
      // A log that cannot be read is no fault of its agent, and the next start goes on from a spare.
      (Err(why), Some(_)) if Log::mend(&self.folder.join("log"))? => Err(Fault(format!("the log of {} is damaged: {why}", self.name))),
      (Err(why), Some(_)) if self.way.is_some() => self.stays(&format!("that moment does not open again: {why}")),
      (Err(why), Some(_)) if self.born.is_none() => self.fails(&why.to_string()),
      (Err(why), Some(_)) => { self.wants.push(Want::Unopened(why.to_string())); Ok(()) }
      (_, None) => Ok(()),
    }
  }

  /// Tell each client why its words that still wait are not taken, when `why` gives a reason for them. All others wait on, as what furb itself brings.
  pub(crate) fn refuse(&mut self, why: impl Fn(&Event) -> Option<String>) {
    for (event, cuts) in mem::take(&mut self.queue) {
      if let Some(why) = why(&event) { self.tell(&event, Err(why)) } else { self.queue.push_back((event, cuts)) }
    }
  }

  /// The agent cannot go on. One whose creation failed leaves nothing, but the one that nobody asked for.
  pub(crate) fn fails(&mut self, why: &str) -> Result<()> {
    if self.born.is_none() && self.made != BORN {
      self.stand = Stand::Gone;
    }
    (self.halted, self.life) = (Some(why.to_owned()), None);
    let told = format!("{} cannot go on: {why}", self.name);
    self.refuse(|event| event.client.is_some().then(|| told.clone()));
    self.answered()
  }

  /// The world ended a call. The agent hears so, unless it gave the call up. What a reply spent until then counts in any case.
  fn finished(&mut self, call: &str, got: Outcome<Got>) -> Result<()> {
    self.writes.remove(call);
    if self.log.stopped(call)? {
      let Ok(got) = got else { return self.settle(call) };
      self.open.remove(call);
      self.log.stop(call, &text(&("done", call, got.value)))?;
      self.know()
    } else if self.open.contains_key(call) {
      let got = if self.lost(call, true)? { Err(LOST.to_owned()) } else { got };
      self.bring(call, got, None)
    } else {
      Ok(())
    }
  }

  /// Whether each open ask waits for something that can come: a call that is open after this step, or a moment. A step that leaves one with
  /// nothing would leave it silent for ever, so it is undone. So is one with a call that no log can hold.
  fn lives<'a>(&self, step: &Step, said: Said<'a>) -> Result<Lived<'a>, Stopped> {
    let raised = |why: serde_json::Error| Stopped::Raised(why.to_string());
    let calls: Vec<&RawValue> = serde_json::from_str(said.calls.get()).map_err(raised)?;
    calls.iter().try_for_each(|call| call::stands(call.get())).map_err(Stopped::Raised)?;
    let lines = said.lines.map_or_else(|| Ok(Vec::new()), |lines| serde_json::from_str(lines.get())).map_err(raised)?;
    let waits: BTreeMap<Word, Vec<Word>> = serde_json::from_str(said.waits.get()).map_err(raised)?;
    let new = |name: &str| calls.iter().zip(step.row + 1..).any(|(call, row)| name.strip_prefix(kind(call.get())).is_some_and(|n| n.parse() == Ok(row)));
    let open = |name: &str| self.open.contains_key(name) && !step.event.settles.iter().any(|call| call == name);
    let comes = |Word(name): &Word| name.split(' ').next() == Some("clock") && said.clock.is_some() || new(name) || open(name);
    if let Some((Word(ask), names)) = waits.iter().find(|(_, names)| names.is_empty() || !names.iter().all(comes)) {
      let names: Vec<&str> = names.iter().map(|Word(name)| &**name).collect();
      return Err(Stopped::Raised(format!("{ask} would wait for ever, since nothing that is open brings {names:?}")));
    }
    Ok((said, calls, lines))
  }

  fn stepped(&mut self, sandbox: Box<Sandbox>, step: Step, done: Result<(), Stopped>) -> Result<()> {
    let (said, says, lines) = match done.and_then(|()| sandbox.said()).and_then(|said| self.lives(&step, said)) {
      Ok(said) => said,
      Err(why) => {
        drop(sandbox);
        // An answer that is no value of its type is the fault of who gave it, and a way back that fails leaves all as it was.
        if matches!(kind(&step.event.said), "back" | "answered") {
          return self.undo(step, why);
        }
        self.wants.push(Want::Doubt(step, why));
        return Ok(());
      }
    };
    let (event, clock, waits) = (&step.event, said.clock, said.waits.get());
    self.held.stands()?;
    let asked = says.iter().enumerate().map(|(at, call)| furb_log::Call { said: call.get(), line: lines.get(at).and_then(Option::as_ref).map(|Word(line)| &**line) });
    let calls = self.log.record(&step, asked, Rest { waits, clock })?;
    if self.waits.now != waits {
      self.waits.note(waits.to_owned(), &mut self.news);
    }
    if says.iter().any(|call| kind(call.get()) == "commands") {
      self.news += 1;
      self.commands = self.news;
    }
    let works = event.key.as_deref().is_some_and(|key| key.starts_with("done reply") || key.starts_with("done model"));
    if works || matches!(kind(&event.said), "created" | "set" | "back") || says.iter().any(|call| matches!(kind(call.get()), "reply" | "bash")) {
      self.know()?;
    }
    (self.row, self.at, self.clock) = (step.row + i64::try_from(says.len()).unwrap_or(0), step.at, clock);
    if event.key.as_ref() == Some(&self.made) {
      self.born = Some(step.row);
    }
    for call in &event.settles {
      self.open.remove(call);
    }
    if event.settles.iter().any(|call| LAST.iter().any(|(kind, _)| call.starts_with(kind))) {
      self.sweep();
    }
    if let Some(life) = &mut self.life {
      let spent = sandbox.spent();
      life.sandbox = Place::Rests(sandbox);
      if matches!(kind(&event.said), "furb" | "kit") {
        life.texts.after(&event.said)?;
      }
      // After it went back the saved memory can be of a moment that it left, so a start would play all of its past again.
      life.since = if kind(&event.said) == "back" { u64::MAX } else { life.since.saturating_add(spent) };
    }
    if event.client.is_some() {
      self.known(event)?;
    }
    if kind(&event.said) == "back" { self.way = None; let named = self.log.called(i64::MAX)?; self.recalls(named); let back = self.log.returned()?; self.tells_way(back)?; }
    for call in calls {
      self.start(call)?;
    }
    match self.log.spare(self.at) {
      Ok(spare) => self.wants.extend(spare.map(|spare| Want::Do(Task::Spare(spare)))),
      Err(why) => note(&format!("the log of {} has no new spare: {why}", self.name)),
    }
    self.dropped()?;
    self.answered()
  }

  /// Remove the folder of each job whose end the log holds, but the last ones, where a person finds what went wrong, and the agent the whole of an
  /// output that was cut. It goes by the folders that stand, so it takes one that a kill or a part that still ran had left. One that cannot go
  /// stops nobody, and is tried again.
  fn sweep(&mut self) {
    let mut old = Vec::new();
    let jobs: Vec<PathBuf> = fs::read_dir(self.folder.join("jobs")).into_iter().flatten().filter_map(|one| Some(one.ok()?.path())).collect();
    for (kind, most) in LAST {
      let row = |path: &PathBuf| path.file_stem()?.to_str().filter(|name| !self.open.contains_key(*name))?.strip_prefix(kind)?.parse::<i64>().ok();
      let mut ended: Vec<(i64, &PathBuf)> = jobs.iter().filter_map(|path| Some((row(path)?, path))).collect();
      ended.sort_unstable_by(|one, other| other.cmp(one));
      old.extend(ended.into_iter().skip(most).map(|(_, folder)| folder.clone()));
    }
    // The loop waits for no delete: with many commands at once half of its time went there. A folder that a kill leaves goes at the next look.
    if !old.is_empty() {
      let clears = move || {
        for folder in &old { job::clear(folder).unwrap_or_else(|why| note(&format!("{} stays until the next look: {why}", folder.display()))); }
        Ok(())
      };
      self.wants.push(Want::Do(Task::Rare(rare(apart(clears), |_: &mut Self, got| { got.unwrap_or_else(|why| note(&why)); Ok(()) }))));
    }
  }

  /// A question of the agent to itself that it took away with no answer, since a person stopped it or its step was cut, ends for who asked
  /// it. The log says so at any moment: the agent heard it, and no longer names what it waits for.
  fn dropped(&mut self) -> Result<()> {
    let own = |said: &str| kind(said) == "ask" && matches!(Call::of(said), Ok(Call::Ask(one)) if self.is(&one.to));
    let asks: Vec<String> = self.open.iter().filter(|(_, said)| own(said)).map(|(call, _)| call.clone()).collect();
    if asks.is_empty() {
      return Ok(());
    }
    let waits: Map<String, Value> = serde_json::from_str(&self.waits.now)?;
    for call in asks {
      if !waits.contains_key(&call) && self.log.place(&format!("ask {call}"), |_, _| ())?.is_some() {
        self.end(&call, Err(format!("{} was told to stop this ask before it had an answer", self.name)))?;
      }
    }
    Ok(())
  }

  /// Send the pages of the sandbox that differ from those that stand to the disk. To find them can wait for the disk, and to write
  /// them takes longer, so other threads do both. The agent hears nothing until they are found.
  pub(crate) fn save(&mut self) {
    let Some(life) = self.life.as_mut().filter(|life| !self.saves && matches!(life.sandbox, Place::Rests(_))) else { return };
    if let Place::Rests(sandbox) = mem::replace(&mut life.sandbox, Place::Copies) {
      (life.since, self.saves) = (0, true);
      let (prints, at, by) = (mem::take(&mut life.prints), (self.row, self.at), self.home.interpreter.name().to_owned());
      self.steps.push(Task::Rare(rare(apart(move || copied(sandbox, &prints, at, by)), |one: &mut Self, got| { one.copied(got); Ok(()) })));
    }
  }

  /// A step that was cut changed nothing. First the program that ran is stopped and the same event comes again. Then the event comes as a
  /// fault. Then each program is let go, with none of its code run, and then what the kits run too. Only an agent that cannot step after all
  /// that stands still.
  /// The window shows each cut, and the agent reads of it. An answer of a person that is no value of its type raises, so it ends here: he
  /// hears why, and the question stays open.
  pub(crate) fn undo(&mut self, step: Step, why: Stopped) -> Result<()> {
    if self.over() {
      return self.misses(&step.event);
    }
    let (program, why) = match why {
      Stopped::Cut { program, why } => (Some(program), why),
      Stopped::Raised(why) => (None, why),
    };
    let last = why.lines().last().unwrap_or_default();
    let told = match program.as_deref() {
      Some(name) => format!("{} computed too long or grew too large, so its step was undone: {why}. A step computes for a few seconds at most: do more in a command, such as python3, or in parts with await asyncio.sleep(0.01) between them", if name.is_empty() { "furb" } else { name }),
      None => format!("furb failed at a step, so it was undone: {last}"),
    };
    self.log.record_undone(&step, &why)?;
    let event = &step.event;
    if kind(&event.said) == "back" {
      return self.stays(&told);
    }
    if self.born.is_none() && self.made != BORN {
      self.tell(event, Err(format!("this agent could not begin: {last}")));
      return self.fails(last);
    }
    let next = if kind(&event.said) == "answered" && last.starts_with("furb.Refused: ") {
      self.tell(event, Err(last.split_once(": ").map_or(last, |(_, why)| why).to_owned()));
      Vec::new()
    } else if self.cuts > 3 {
      self.tell(event, Err(told));
      return self.fails(&format!("{why}\n/back {} goes on without it", step.row));
    } else {
      self.again(step, &program.unwrap_or_default(), &told)?
    };
    for one in next.into_iter().rev() {
      self.queue.push_front(one);
    }
    self.wake(None)
  }

  /// What the agent hears after a step that was cut while `program` ran, or with no name while furb itself did.
  fn again(&mut self, Step { mut event, row, .. }: Step, program: &str, told: &str) -> Result<Vec<(Event, u8)>> {
    let undone = |which: Value| json!(["undone", told, which]).to_string();
    let first = |said| Event { said, ..Event::default() };
    let words: Vec<Value> = serde_json::from_str(&event.said)?;
    Ok(match (self.cuts, kind(&event.said)) {
      (_, "undone") => {
        event.said = undone(if self.cuts == 3 { json!(true) } else { Value::Null });
        vec![(event, self.cuts.max(2) + 1)]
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
        if event.key.is_some() && let Some(was) = self.log.said(row - 1)? {
          event.said = was;
        }
        vec![(first(undone(Value::Null)), 3), (event, 3)]
      }
    })
  }
}

/// Calls, and what the world does for them.
impl Session {
  /// Do what a call asks. The log holds it already, so a kill here loses nothing: the next start comes through here again.
  fn start(&mut self, open: Open) -> Result<()> {
    let Open { name: call, said, state, .. } = open;
    let (asked, stopped) = (Call::of(&said), state.as_deref() == Some(STOP));
    self.open.insert(call.clone(), said);
    let (home, places) = (Rc::clone(&self.home), Arc::clone(&self.places));
    let want = match asked {
      Err(why) => return self.end(&call, Err(why)),
      // The log is the truth of a stop, and the mark in the folder is only its trace, which a kill can keep from being written.
      Ok(Call::Bash(_) | Call::Reply(_)) if stopped => {
        let folder = self.job(&call);
        if !folder.exists() {
          return self.settle(&call);
        }
        job::stop(&folder).map_err(Fault::at(&folder))?;
        Want::Do(Task::Job { work: if self.open.get(&call).is_some_and(|said| kind(said) == "reply") { Work::Reply } else { Work::Command }, call, folder })
      }
      Ok(Call::Bash(one)) => {
        let spec = Spec { program: ["bash", "-o", "pipefail", "-c", &one.command].map(str::to_owned).to_vec(), cwd: places.real(".", &one.cwd), env: self.signs(), timeout: one.timeout, memory: Some(self.home.config.memory()), apart: false };
        let folder = self.job(&call);
        Want::Do(if folder.exists() { Task::Job { call, folder, work: Work::Command } } else { Task::Lay { call, folder, made: Made { spec, file: ("stdin", Box::new(|| Ok(one.stdin.into_bytes()))), scratch: Some(self.folder.join(SCRATCH)) }, work: Work::Command } })
      }
      Ok(Call::Reply(one)) => return self.reply(call, &one),
      Ok(Call::Read(one)) => match one.path.strip_prefix("agent://") {
        Some(path) => {
          let place = |sign| path.rsplit_once(sign).and_then(|(name, row)| Some((name, row.parse::<i64>().ok().filter(|row| *row > 0)?)));
          let (to, row, upto) = place('/').map(|(to, row)| (to, row, None)).or_else(|| place('@').map(|(to, row)| (to, 0, Some(row)))).unwrap_or((path, 0, None));
          let who = self.called(&call)?;
          self.speaks(call, who, json!({"look": "", "to": to, "past": row, "upto": upto}))?
        }
        None => Want::Do(Task::Apart { call, work: Box::new(move || files::read(&places, &one.path, &one.cwd)) }),
      },
      Ok(Call::Files(call::Files { patterns, known, most, cwd, .. })) => {
        Want::Do(Task::Apart { call, work: Box::new(move || files::find(&places, &Wanted { patterns, known, most, cwd })) })
      }
      Ok(Call::Write(one)) => Want::Do(self.plan(call, one, state)?),
      Ok(Call::Setting(one)) => Want::Set(call, one),
      Ok(Call::FirstPrograms(one)) => return self.end(&call, Ok(json!([one.code, 0]))),
      Ok(Call::Ask(one)) => return self.ask(call, one, stopped),
      Ok(Call::Talk(call::Talk { to, mut line, .. })) => {
        line.insert("to".to_owned(), json!(to));
        // A person who has it said by a command stays who says it, so nobody gets more by asking an agent for it.
        let who = if line.contains_key("command") { self.author(&call)? } else { self.called(&call)? };
        self.speaks(call, who, Value::Object(line))?
      }
      Ok(Call::Say(one)) => return self.say(call, &one),
      Ok(Call::Answer(one)) => return self.answer(call, one),
      Ok(Call::Stop(one)) => return self.leave(&one.id).and_then(|()| self.settle(&call)),
      // The way back begins once each call of this step stands here.
      Ok(Call::Back(one)) => return self.leads(Way { to: one.to, model: one.model, given: one.given, event: Event { settles: vec![call], ..Event::default() }, stands: false }),
      Ok(Call::Take(one)) => Want::Texts(call, Some(one.name)),
      Ok(Call::Model(_)) => return if self.thinks().first().is_some_and(|(first, _)| *first == call) { self.think() } else { Ok(()) },
      Ok(Call::Trusts(one)) => {
        let config = Arc::clone(&home.config);
        Want::Do(Task::Apart { call, work: Box::new(move || config.hand(&one.things).map(|said| ended(json!(said)))) })
      }
      Ok(Call::Reload(_)) => Want::Texts(call, None),
    };
    self.wants.push(want);
    Ok(())
  }

  /// Take the models and the efforts that were named, in their order. Which one of a list answers is asked of programs, which take their time, and what was
  /// named after it waits for that: the last word counts.
  fn think(&mut self) -> Result<()> {
    for (call, one) in self.thinks() {
      let config = Arc::clone(&self.home.config);
      if let Some(level) = one.effort {
        self.end(&call, config.effort(&self.named(), &level).map(Value::from))?;
      } else if furb_config::lists(&one.name) {
        let places = Arc::clone(&self.home.places);
        self.wants.push(Want::Do(Task::Apart { call, work: Box::new(move || look::begins(&places, &config, &one.name).map(|model| ended(json!(model)))) }));
        break;
      } else {
        self.end(&call, config.takes(&one.name).map(|_| json!(one.name)))?;
      }
    }
    Ok(())
  }

  /// Each open call for a model or an effort that has no end yet, the oldest first.
  fn thinks(&self) -> Vec<(String, call::Model)> {
    let mut calls: Vec<_> = self.open.iter().filter(|(call, _)| call.starts_with("model") && !self.ends(call)).filter_map(|(call, said)| {
      if let Ok(Call::Model(one)) = Call::of(said) { Some((call.clone(), one)) } else { None }
    }).collect();
    calls.sort_unstable_by_key(|(call, _)| placed(call));
    calls
  }

  /// The line of a call, said as a client named `who` does, with the key of the call. One for an agent of another session, as `kits@7f49a9f82298`,
  /// goes there in the name of this agent, whoever gave the command.
  fn speaks(&self, call: String, who: String, mut line: Value) -> Result<Want> {
    let mut key = self.key(&call);
    let far = line.get("to").and_then(Value::as_str).and_then(|to| to.split_once('@')).filter(|(to, _)| !to.is_empty()).map(|(to, at)| (to.to_owned(), at.to_owned()));
    if let (Some((to, _)), Value::Object(line)) = (&far, &mut line) {
      let here = self.at();
      key = format!("{here}.{key}");
      line.insert("to".to_owned(), json!(to));
      if ["say", "ask", "command"].iter().any(|word| line.contains_key(*word)) {
        line.insert("by".to_owned(), json!(format!("{}@{here}", self.called(&call)?)));
      }
    }
    if let Value::Object(line) = &mut line {
      line.insert(if line.contains_key("look") { "look" } else { "key" }.to_owned(), json!(key));
    }
    Ok(match far {
      Some((_, session)) => {
        let stopped = self.log.stopped(&call)?;
        let told = async move { far::says(&session, &line, stopped).await };
        Want::Do(Task::Rare(rare(told, move |one: &mut Self, line| one.receipt(&call, &line))))
      }
      None => Want::Say { call, who, line },
    })
  }

  /// The key under which another agent holds what a call of this one says to it.
  pub(crate) fn key(&self, call: &str) -> String {
    format!("{}.{call}", self.id)
  }

  /// Bring a question to who must answer it, or word that it is taken back. One to a person waits in the log until somebody answers.
  fn ask(&mut self, call: String, one: call::Ask, stopped: bool) -> Result<()> {
    if self.is(&one.to) {
      let words = json!(["ask", call, one.answer_type, one.text, one.first_programs, self.called(&call)?]);
      self.receive(Event { key: Some(format!("ask {call}")), ..said(&words) })?;
      if !stopped {
        return Ok(());
      }
      // Only the step in which the agent hears that it took this back ends the call, so no kill loses the stop.
      let said = said(&("stop", &call));
      return self.receive(Event { key: Some(format!("stop {call}")), settles: vec![call], ..said });
    }
    let want = match one.to.find('@') {
      Some(0) if !stopped => Want::Known { call, to: one.to },
      None | Some(0) if stopped => Want::TakeBack { call, to: one.to },
      _ => {
        let line = json!({"to": one.to, "ask": one.text, "answer_type": one.answer_type, "first_programs": one.first_programs});
        let who = self.called(&call)?;
        self.speaks(call, who, line)?
      }
    };
    self.wants.push(want);
    Ok(())
  }

  /// Bring the agent its answer to a question to itself. When it took that back it hears none, and another asker reads his from the log.
  fn answer(&mut self, call: String, one: call::Answer) -> Result<()> {
    self.said = self.log.heard(&one.id)?.filter(|(_, by)| by.starts_with('@')).map_or(self.said, |_| Some(self.at));
    if !self.open.contains_key(&one.id) || self.log.stopped(&one.id)? {
      return self.settle(&call);
    }
    self.bring(&one.id, one.why.map_or(Ok(Got { value: one.value, seen: Vec::new() }), Err), Some(call))
  }

  /// The id of its session.
  fn at(&self) -> Cow<'_, str> {
    self.folder.parent().and_then(Path::file_name).unwrap_or_default().to_string_lossy()
  }

  /// What each command of this agent gets beside what the daemon has: who speaks by a `furb` in it.
  fn signs(&self) -> Vec<(String, String)> {
    vec![(BY.to_owned(), format!("{}@{}", self.name, self.at()))]
  }

  /// Whether it is called so, or was once, in letters of any case: the disk of a Mac takes both for one name, so no session has both.
  pub(crate) fn is(&self, name: &str) -> bool {
    self.names.iter().any(|one| one.chars().flat_map(char::to_lowercase).eq(name.chars().flat_map(char::to_lowercase)))
  }

  /// People and agents call it so from here on. The entry that says it comes, and what a call said before it stays under the name of then.
  pub(crate) fn takes_name(&mut self, name: &str) {
    (self.also, self.name) = (also(name), name.into());
    self.names.push(Rc::clone(&self.name));
  }

  /// The name that it had as it made a call. Another agent holds what the call said under that name, so a start says it again under the same one.
  pub(crate) fn called(&self, call: &str) -> Result<String> {
    Ok(self.log.called(placed(call))?.map_or_else(|| self.id.to_string(), |(name, _)| name))
  }

  /// An agent that went back to before it had its name keeps it, but its sandbox knows it no more and hears it again. The log says so at any
  /// moment, so a kill between the two loses nothing.
  fn recalls(&mut self, called: Option<(String, Option<i64>)>) {
    if let Some((name, Some(row))) = called {
      self.queue.push_front((Event { key: Some(format!("named {row}")), ..said(&("named", name, "furb")) }, 0));
    }
  }

  /// The person whose command made a call, or the agent itself.
  fn author(&self, name: &str) -> Result<String> {
    let row = self.open.get(name).and_then(|said| call::by(said)?.strip_prefix("command")?.parse().ok());
    row.map(|row| self.log.author(row)).transpose()?.flatten().map_or_else(|| self.called(name), Ok)
  }

  /// Each ask and each command of which something goes on here, by its name, and `room` for what the words of a person began.
  fn busy(&self) -> Result<BTreeSet<String>> {
    let waits: BTreeMap<String, &RawValue> = serde_json::from_str(&self.waits.now)?;
    let by = self.open.values().filter_map(|said| call::by(said)).filter(|name| name.starts_with("command") || name.starts_with("ask"));
    let words = self.queue.iter().any(|(event, _)| kind(&event.said) == "message" && event.key.as_deref().is_some_and(|key| key.starts_with('@')));
    Ok(waits.into_keys().chain(by).chain(words.then(|| "room".to_owned())).collect())
  }

  /// End all that goes on here, and give the name of each with the key of its stop.
  pub(crate) fn stops(&mut self, who: &str, key: &str) -> Result<Vec<(String, String)>> {
    if self.ended() {
      return Ok(Vec::new());
    }
    let busy: Vec<_> = self.busy()?.into_iter().map(|name| { let key = format!("stop {name} by {who} {key}"); (name, key) }).collect();
    if self.halted.is_some() {
      self.lets_go()?;
      // An end that came while it could not hear it is all that comes of that call.
      for (event, cuts) in mem::take(&mut self.queue) {
        if event.settles.is_empty() { self.queue.push_back((event, cuts)) } else { self.misses(&event)? }
      }
      return Ok(busy);
    }
    for (name, key) in &busy {
      self.receive(Event { key: Some(key.clone()), ..said(&("stop", name, who)) })?;
    }
    Ok(busy)
  }

  /// Whether nothing is to come of the event with this key: the disk holds it, or this agent takes no step any more.
  pub(crate) fn kept(&self, key: &str) -> Result<bool> { Ok(self.ended() || self.halted.is_some() || self.log.place(key, |row, _| row)?.is_some_and(|row| row <= self.synced)) }

  /// End what somebody may not do any more: what he said and no step took, what his asks and his commands still do, and each question that
  /// waits for him.
  pub(crate) fn lose(&mut self, may: impl Fn(&str) -> May) -> Result<()> {
    if self.ended() {
      return Ok(());
    }
    self.refuse(|event| {
      let (needs, who) = (needs(&event.said), event.key.as_deref()?.split_once(' ')?.0);
      (who.starts_with('@') && may(who) < needs).then(|| format!("{who} may not {} here any more", needs.word()))
    });
    let asked = |said: &str| if let Ok(Call::Ask(one)) = Call::of(said) { Some(one.to).filter(|who| who.starts_with('@') && who != "@people" && may(who) < May::Speak) } else { None };
    let sent: Vec<(String, String)> = self.open.iter().filter_map(|(name, said)| Some((name.clone(), asked(said)?))).collect();
    for (name, who) in sent {
      self.end(&name, Err(format!("{who} may not answer any more: ask somebody else")))?;
    }
    for name in self.busy()? {
      let row = placed(&name);
      // The room works for who spoke last in it.
      let (by, needs) = if name == "room" { (self.log.speaker()?, May::Speak) } else {
        let Some(told) = self.log.said(row)? else { continue };
        (if kind(&told) == "ask" { self.log.heard(&name)?.map(|(_, by)| by) } else { self.log.author(row)? }, needs(&told))
      };
      if by.is_some_and(|by| may(&by) < needs) {
        self.receive(said(&("stop", name)))?;
      }
    }
    Ok(())
  }

  /// Words to another agent, in the name of the person whose command said them, when it was one. Words to people, and to an agent of another
  /// session, stand in the log alone: `furb ask` reads them there while it waits. Those with no author are of a kit and those about their own author are what a command gave, so nobody was spoken to.
  fn say(&mut self, call: String, one: &call::Say) -> Result<()> {
    let told = self.open.get(&call).and_then(|said| call::by(said)).filter(|by| *by != one.about && (one.to.is_empty() || one.to.starts_with('@')));
    self.said = told.map_or(self.said, |_| Some(self.at));
    if one.to.is_empty() || one.to.contains('@') || self.is(&one.to) {
      return self.settle(&call);
    }
    let who = self.author(&call)?;
    let want = self.speaks(call, who, json!({"to": one.to, "say": one.text, "about": one.about}))?;
    self.wants.push(want);
    Ok(())
  }

  /// What came of the line of a call, as a client reads it. The call ends only here, once the other side
  /// has kept its part, so a kill between the two leaves it open and the next start says it again.
  pub(crate) fn receipt(&mut self, call: &str, line: &Value) -> Result<()> {
    let Some(asked) = self.open.get(call) else { return Ok(()) };
    let (stopped, kind) = (self.log.stopped(call)?, kind(asked));
    let got = match line.as_object().into_iter().flatten().find(|(name, _)| !matches!(name.as_str(), "seen" | "key")) {
      _ if line.get("why").is_some() => Err(line.get("why").and_then(Value::as_str).unwrap_or_default().to_owned()),
      _ if line.get("answered").is_some() => Ok(line.get("value").cloned().unwrap_or_default()),
      _ if line.get("kept").is_some() && kind == "ask" => return Ok(()),
      _ if line.get("kept").is_some() => Ok(line.get("agent").or_else(|| line.get("text")).cloned().unwrap_or_default()),
      Some((_, seen)) if line.get("seen").is_some() => Ok(seen.clone()),
      _ => return Ok(()),
    };
    match (got, Call::of(asked)) {
      // Nobody waits for the end of a word, so its agent hears of one that did not arrive as a message, at the ask that said it.
      (Err(why), Ok(Call::Say(one))) if !stopped => {
        let words = said(&("message", "furb", call::by(asked).unwrap_or_default(), "", format!("{} did not get what you said, since {why}", one.to)));
        self.receive(Event { settles: vec![call.to_owned()], ..words })
      }
      (_, Ok(Call::Say(_))) => self.settle(call),
      _ if stopped => self.settle(call),
      (got, _) => self.end(call, got),
    }
  }

  /// Why the program that was laid for a reply may not run: its kit is off, also when another one that is on has the same model.
  fn unanswered(&self, call: &str) -> Result<Option<String>> {
    let folder = self.job(call);
    let program = job::program(&folder).map_err(Fault::at(&folder))?.unwrap_or_default();
    // What runs the file can stand before it. The folder of a kit has its name and stands in one named `kits`, wherever the kit came from.
    let kit = program.last().and_then(|one| Path::new(one).ancestors().find(|at| at.parent().is_some_and(|up| up.ends_with("kits")))?.file_name()?.to_str());
    Ok(kit.filter(|kit| !self.home.config.runs(kit)).map(|kit| format!("the kit {kit} was turned off before this reply ended")))
  }

  /// End a reply that still runs, and tell the agent why. What it ran stands.
  fn cut(&mut self, call: &str, why: String) -> Result<()> {
    let folder = self.job(call);
    job::stop(&folder).map_err(Fault::at(&folder))?;
    self.end(call, Err(why))
  }

  /// End a call that the agent gave up. A job stays open until nothing of it runs, and one that has no folder yet never starts. A question to
  /// another agent stays open until that one has given it up.
  fn leave(&mut self, call: &str) -> Result<()> {
    let Some(asked) = self.open.get(call).map(|said| Call::of(said)) else { return Ok(()) };
    match asked {
      Ok(Call::Bash(_) | Call::Reply(_)) => {
        let folder = self.job(call);
        self.log.state(call, STOP)?;
        job::stop(&folder).map_err(Fault::at(&folder))
      }
      Ok(Call::Ask(one)) if !one.to.starts_with('@') => {
        self.log.state(call, STOP)?;
        self.ask(call.to_owned(), one, true)
      }
      // It can wait for its turn, or be done at this moment. It looks for its right in its turn, and its end ends the call.
      Ok(Call::Write(_)) if let Some((_, plan)) = self.writes.remove(call) => Ok(self.log.state(call, &format!("{{\"stop\":{plan}}}"))?),
      Ok(Call::Write(_)) if self.log.stopped(call)? => Ok(()),
      // It is said already, so what comes of it ends the call.
      Ok(Call::Talk(_)) => Ok(self.log.state(call, STOP)?),
      _ => self.settle(call),
    }
  }

  /// End a call of which the agent does not hear.
  pub(crate) fn settle(&mut self, call: &str) -> Result<()> {
    self.open.remove(call);
    self.log.settle(call)
  }

  /// The name of one write among all of this machine, which is the same after a restart.
  fn mark(&self, call: &str) -> String { digest(self.job(call).as_os_str().as_encoded_bytes()).split_off(48) }

  /// A change of a file. It replaces the text that it was made from and no other, whoever else writes there at that moment.
  fn plan(&mut self, call: String, new: call::Write, state: Option<String>) -> Result<Task> {
    let real = self.places.real(&new.cwd, &new.path);
    let (basis, was) = match (state.map(|state| serde_json::from_str(&state)).transpose()?, new.base.clone()) {
      (Some(Written::Planned(path, before, after)), _) => (Basis::Seen(before.clone()), Some((path, before, after, self.mark(&call)))),
      (Some(Written::Stopped { stop: (path, before, after) }), _) => {
        let mark = self.mark(&call);
        return Ok(Task::Apart { call, work: Box::new(move || files::stands(&path, before.as_deref(), &after, &mark).map(|_whole| Got { value: Value::Null, seen: Vec::new() })) });
      }
      (Some(Written::Seen(seen)), _) => (Basis::Seen(seen), None),
      (None, Some(base)) => (Basis::Made(base), None),
      (None, None) => {
        let seen = self.log.seen(&real.display().to_string())?;
        self.log.state(&call, &serde_json::to_string(&Written::Seen(seen.clone()))?)?;
        (Basis::Seen(seen), None)
      }
    };
    Ok(Task::Rare(rare(apart(move || planned(real, new, &basis, was)), move |one: &mut Self, got| match got {
      Ok(Ok(change)) => one.plans(call, change),
      Ok(Err(got)) => one.finished(&call, Ok(got)),
      Err(why) => one.finished(&call, Err(why)),
    })))
  }

  /// What stands before the turns of its model, in parts: as it was last sent, or as the next request sends it once the agent let its past go. The log
  /// says what an agent with no sandbox runs on, so none opens for this: after a start hundreds can have a reply that was not laid yet.
  fn system(&self) -> Result<Vec<(String, String)>> {
    let home = &self.home;
    if let Some(sent) = self.log.system()? {
      // An agent that a furb of before asked keeps one text, so it stays as it was sent.
      return Ok(serde_json::from_str(&sent).unwrap_or_else(|_| vec![("instructions".to_owned(), sent)]));
    }
    Ok(home.config.parts(&home.instructions, &*self.texts()?))
  }

  /// The text of one part that stands before the turns, as a look at an agent asks for it. The refusal names those that there are.
  pub(crate) fn part(&self, name: &str) -> Result<Outcome<String>> {
    let parts = self.system()?;
    let known = || parts.iter().map(|(name, _)| name.as_str()).collect::<Vec<_>>().join(", ");
    Ok(parts.iter().find(|(one, _)| one == name).map(|(_, text)| text.clone()).ok_or_else(|| format!("nothing named {name} stands before the turns of {}. There are {}", self.name, known())))
  }

  /// What its model reads, in bytes: each part that stands before its turns, then its turns by their names without the number at the end, and
  /// whether it let go of a part of them since its last reply. Then each time that it did so before.
  pub(crate) fn context(&mut self) -> Result<Value> {
    let (asked, forgets) = self.log.since(Some("forget"))?;
    if self.sizes.0 != asked {
      let part = |turn: &RawValue| (serde_json::from_str::<(String, IgnoredAny)>(turn.get()).map_or_default(|(name, _)| name), turn.get().len());
      self.sizes = (asked, self.log.sent(None)?.iter().map(|turn| part(turn)).collect());
    }
    let (mut parts, mut cut) = (self.sizes.1.clone(), false);
    for (_, said) in &forgets {
      // The log of an older furb can hold one with other words.
      let Ok(Forgets(_, _, stay, text, _)) = serde_json::from_str(said) else { continue };
      parts.retain(|(name, _)| stay.contains(name));
      parts.push(("past".to_owned(), text.len()));
      cut = true;
    }
    let mut turns = BTreeMap::<&str, usize>::new();
    for (name, size) in &parts {
      *turns.entry(name.trim_end_matches(|sign: char| sign.is_ascii_digit())).or_default() += size;
    }
    let turns: Vec<_> = turns.into_iter().collect();
    let system: Vec<_> = self.system()?.into_iter().map(|(name, text)| (name, text.len())).collect();
    Ok(json!({"agent": &*self.name, "system": system, "turns": turns, "cut": cut, "pasts": self.log.cuts()?}))
  }

  /// The folder of what a call runs.
  pub(crate) fn job(&self, call: &str) -> PathBuf {
    self.folder.join("jobs").join(call)
  }

  /// Ask a model. The turns that it read before stand at the start, byte for byte, so its provider can find them in its cache.
  fn reply(&mut self, call: String, one: &call::Reply) -> Result<()> {
    let folder = self.job(&call);
    if folder.exists() {
      if let Some(why) = self.unanswered(&call)? {
        return self.cut(&call, why);
      }
      self.wants.push(Want::Do(Task::Job { call, folder, work: Work::Reply }));
      return Ok(());
    }
    let home = Rc::clone(&self.home);
    let kit = match home.config.takes(&one.model) {
      Ok(kit) => kit,
      // The same ask would only meet it again, so the agent asks the people at once.
      Err(why) => return self.end(&call, Err(format!("needs a person: {why}"))),
    };
    // The log alone says what stands before a reply: one that no model answered, or that was stopped at once, stands there too.
    let row = call.strip_prefix("reply").and_then(|row| row.parse::<i64>().ok()).ok_or_else(|| Fault(format!("{call} is no name of a reply")))?;
    // What it read first stays as it was sent until it forgets its past, so its provider finds all of that in its cache.
    let parts = self.system()?;
    if self.log.system()?.is_none() { self.log.keep_system(&serde_json::to_string(&parts)?)? }
    let system: String = parts.into_iter().map(|(_, text)| text).collect();
    let (model, effort) = kit.split(&one.model);
    let mut ask = BTreeMap::from([("model", json!(model)), ("effort", json!(effort)), ("system", json!(system)), ("same", json!(one.same)), ("agent", json!(&*self.name)), ("folder", json!(home.places.folder)), ("settings", json!(home.config.given(kit)))]);
    let (log, same, new) = (self.log.path().to_owned(), one.same, one.new.len());
    let lays = move || match Log::sends(&log, Some(row.saturating_add(1))) {
      Ok(history) if history.len() == same.saturating_add(new) => {
        ask.insert("history", json!(history));
        Ok(text(&ask).into_bytes())
      }
      Ok(history) => Err(format!("this reply goes on from {same} turns and brings {new}, and the log holds {}", history.len())),
      Err(why) => Err(why.to_string()),
    };
    let spec = Spec { program: look::starts(&kit.folder.join(&kit.program)), cwd: folder.clone(), env: Vec::new(), timeout: None, memory: Some(home.config.memory()), apart: true };
    self.wants.push(Want::Do(Task::Lay { call, folder, made: Made { spec, file: ("ask.json", Box::new(lays)), scratch: None }, work: Work::Reply }));
    Ok(())
  }
}
