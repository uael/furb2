//! Each setting and each kit of furb, and the texts that they give an agent to run on.
//!
//! A *setting* has a key, such as `model`. Its value comes from a line of a `furb.toml`, or it is the default. A *kit* is a folder that adds
//! something to furb: code for each agent, a part of the window, or a program that asks models. An *agent* is one model with its living
//! Python, and that Python runs on *texts*: the kernel, the engine, and the code of each kit that is on.
//!
//! # From the files to an agent
//!
//! 1. [`Shipped`] says where furb, its home and the settings of the person stand.
//! 2. [`Config::read`] reads each file of settings and each kit. A line that cannot be is told as wrong and counts as not there.
//! 3. [`Config::sources`] gives each text that an agent can run, and [`Config::parts`] what its model reads first.
//! 4. [`Config::stale`] says when a file changed. [`Config::again`] then reads them anew, and [`Config::changes`] gives what is now another.
//!
//! # Which value holds
//!
//! The file of the person holds over a default, that of the project over it, and over both what the person says for this one folder. The
//! file of the session holds over them all. Kits stand in `.furb/kits` of the folder of the session, in that of the project, in the home of
//! furb and in furb itself. Of two with one name, the first of these places wins.
//!
//! What a project brings, its file and its kits as one, counts only once the person said yes to it, as it was then. Until then a value gives way to
//! the next file, and a kit is as if it were not there. The setting [`TRUST`] keeps what he said, in the part of his own file for that very folder
//! and nowhere else. So a folder that somebody cloned starts nothing. After a change that a pull brings all of it waits again: the values from
//! before hold meanwhile, and the kits do not.
//!
//! A secret never stands in a setting. Its value names the file, the variable or the keychain that holds it.
//!
//! # The words of this page
//!
//! - `furb.toml` holds values that a person chose. `kit.toml` stands in the folder of a kit and says what the kit is: its program, the models
//!   that it answers for, and each setting that it adds, with its type and its default. So a line `kits.<name>.<setting>` of a `furb.toml` can
//!   only set what the `kit.toml` of that kit declares.
//! - [`Places`] of `furb-machine` says which folders a path can begin in: that of the session, the home of the person, and those of furb.
//! - [`Outcome`] of `furb-machine` is a value, or why there is none, in words for who asked. A [`Fault`] says that furb itself cannot go on.
//! - [`Known`] is what a session was told of its settings until now. It is empty for a new session. The caller keeps it, so that
//!   [`Config::changes`] tells only what is new.

pub use furb_machine::{Fault, Result};

use furb_machine::files::{Outcome, Places};
use serde_json::Value;
use std::{collections::{BTreeMap, BTreeSet}, path::{Path, PathBuf}, time::Duration};

mod config;
mod shipped;

/// Where furb stands.
#[derive(Clone, Debug)]
pub struct Shipped {
  /// The folder with `text`, `interpreter` and `kits`.
  pub root: PathBuf,
  /// The folder of the person, where sessions and his own kits stand.
  pub home: PathBuf,
  /// The file with the settings of the person.
  pub mine: PathBuf,
  /// The file with the settings of this session alone, in its folder.
  pub own: PathBuf,
}

impl Shipped {
  /// Where the first memories stand that each agent and each window begins from, some 20 MB each. A furb with a folder `snapshots` keeps them there, so
  /// they go when it goes. Else they stand in that of the person.
  pub fn snapshots(&self) -> PathBuf { shipped::snapshots(self) }
}

/// Each setting with its value, and each kit, as the files said them when they were read.
#[derive(Clone, Debug)]
pub struct Config(config::Config);

/// A kit, as its `kit.toml` describes it.
#[derive(Clone, Debug)]
pub struct Kit {
  /// Its name, which is that of its folder.
  pub name: String,
  /// Where its `kit.toml` stands. All its other paths begin here.
  pub folder: PathBuf,
  /// The program in its folder that asks its models.
  pub program: String,
  /// The words with which that program can be started beside its asks: `who` says who answers, and `first` what the person had set in the
  /// program that it stands on.
  words: Vec<&'static str>,
  /// Its model for each of the lists, such as `cheap`, or an empty one.
  lists: Vec<String>,
  /// The efforts that its models take, by a pattern of their names. The first that fits holds.
  efforts: Vec<(String, Vec<String>)>,
  /// The models for which it answers, and the setting whose names are the start of more.
  models: Vec<String>,
  names: String,
  /// The names by which its code can be called as a command, the older ones too.
  verbs: Vec<String>,
  /// What turns it on, then each setting of its own.
  settings: Vec<config::Setting>,
}

/// What somebody wants a setting to be.
#[derive(Debug)]
pub struct Wish {
  /// The key, such as `kits.<name>.on`.
  pub key: String,
  /// The value. A text is read as a person types it, and `default` takes the setting back.
  pub value: Value,
  /// Where it goes: `mine` is the file of the person, `here` the part of that file for this folder, or a folder such as `~/src` for the part
  /// of that one, `project` the file of the project, and `session` that of the session. Nothing stands for the place where it counts.
  pub place: String,
}

/// The value of each setting as the log of a session last said it.
pub type Known = BTreeMap<String, Value>;

/// How a file stood when it was looked at. Two marks of one path that differ say that the file changed in between, with no need to read it.
///
/// It holds when the file changed, its size and its place on the disk, or nothing when none stood there.
pub type Mark = Option<(i64, i64, u64, u64)>;

/// A file or a folder, as it stood when it was read.
pub type Stamp = (PathBuf, Mark);

/// The code of a kit for an agent: the name of the kit, the code, and the settings of the kit.
pub type Run = (String, String, Value);

/// What an agent runs on: the code that steps the engine, the code that the model reads and calls, and that of each kit in its order.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
#[expect(missing_docs, reason = "the line above says each")]
pub struct Texts {
  pub kernel: String,
  pub engine: String,
  pub kits: Vec<Run>,
}

/// A text that an agent can run, as the disk holds it.
#[derive(Debug)]
pub struct Source {
  /// The name of its kit, [`KERNEL`], or nothing for the engine.
  pub kit: String,
  /// Its file.
  pub path: PathBuf,
  /// What stands there.
  pub text: String,
}

/// The setting that holds what the person said yes to of all that a folder brings. [`Config::set`] cannot know who asks, so its caller lets only a
/// person say it.
pub const TRUST: &str = "trust";

/// The name of the kernel among the texts. No kit has it, since no folder can.
pub const KERNEL: &str = "/kernel";

/// What a wrong name may have meant, as the end of a sentence: `. Did you mean model?`, or nothing when no known name is near.
pub fn near<'a>(name: &str, known: impl Iterator<Item = &'a str>) -> String { config::near(name, known) }

/// The mark of a file as it stands now. Take it before you read the file, so a change in between shows later.
pub fn stamp(path: &Path) -> Mark { config::stamp(path) }

/// The event that gives an agent this text, with the settings of its kit. A kernel of any age takes the text of another one.
pub fn event(kit: &str, text: &str, given: &Value) -> Value { shipped::event(kit, text, given) }

/// What such an event brings: the name of the text, the text itself unless its kit goes, and the settings. Any other event brings nothing.
pub fn brought(said: &str) -> Result<Option<(String, Option<String>, Value)>> { shipped::brought(said) }

/// Whether this names no model and a list of them, `cheap` or `strong`.
pub fn lists(name: &str) -> bool { config::lists(name) }

/// Whether a pattern names a model: `opus` names it with each effort, and a star at the end stands for any rest.
pub fn names(pattern: &str, model: &str) -> bool { config::names(pattern, model) }

/// Reading and changing the settings.
impl Config {
  /// Reads all files. While one is no TOML its last whole text counts, which the home of furb keeps.
  pub fn read(shipped: &Shipped, places: &Places) -> Self {
    Self(config::Config::read(shipped.clone(), places.clone(), None))
  }

  /// Reads all files anew, as `read` does. While a `kit.toml` is torn, its kit counts as it stood in these settings.
  #[must_use]
  pub fn again(&self) -> Self { Self(self.0.again()) }

  /// Whether a file or a folder changed since it was read, as [`changed`](Self::changed) says it.
  pub fn stale(&self) -> bool { self.0.stale() }

  /// Each file and folder that was read, also one that is not there, for who lets the system tell of a change.
  pub fn stands_on(&self) -> impl Iterator<Item = &Path> { self.0.stands_on() }

  /// Whether one of these files changed since, for who asks again and again. A new text counts once it stood for two seconds: who writes one and
  /// calls for it at once hears of it by that call alone, and one that is half written is tried by nobody.
  ///
  /// What stands beside a built program counts as it was: a newer furb comes in a folder of its own, and who changes a text there by hand says so.
  pub fn changed(&self, stamps: &[Stamp]) -> bool { self.0.changed(stamps, Duration::from_secs(2)) }

  /// Each setting that is not what `known` says, by its key, with the event that tells it to a session. `known` then holds the new values.
  /// The first is `machine`, which nobody sets: the system that furb runs on, the time zone and the folder of the
  /// session, such as `macos aarch64, Europe/Paris, in ~/src/shop`. The second is `places`: that folder and the home of the person, each whole,
  /// so that an agent knows a file by one name in whichever way its path was written.
  pub fn changes(&self, known: &mut Known) -> Vec<(String, Value)> { self.0.changes(known) }

  /// The model with which an agent begins that was given none.
  pub fn model(&self) -> String { self.0.model() }

  /// The model that a name stands for: itself, or for `cheap` and `strong` the first of that setting that answers now, and with none the model
  /// of the session. `ask` is that of [`Config::models`].
  pub fn real(&self, name: &str, ask: impl Fn(&Kit, &Value) -> Value) -> String { self.0.real(name, &ask) }

  /// The share of the memory of the machine that one command may hold with all that it started, above 0 and at most 1.
  pub fn memory(&self) -> f64 { self.0.memory() }

  /// After how many minutes with nothing to do the process of a session ends, or a number below 0 when it stays.
  pub fn close(&self) -> f64 { self.0.close() }

  /// Each setting for a person, with what it does and the line that gives it, or only those under a key. What is wrong stands at the end.
  pub fn told(&self, which: &str) -> Outcome<String> { self.0.told(which) }

  /// What this folder brings and nobody said yes to: a digest that is another one once any of it changes, and the words that ask a person for it.
  pub fn waits(&self) -> Option<(String, String)> { self.0.waits() }

  /// All settings, all that is wrong and all that waits for a yes, as a session gives them to a window.
  pub fn said(&self) -> Value { self.0.said() }

  /// The value that a person means by what he typed, or why the setting cannot be that. Nothing stands for the default.
  /// A no is judged by the files as they are now, so a kit that was made just now has its name already.
  pub fn wants(&self, key: &str, said: &Value) -> Outcome<Option<Value>> { self.0.wants(key, said) }

  /// Begins the file of a person who has none with the model and the effort that he had set elsewhere, such as in Claude Code. Of the kits
  /// that know of one, the one that he used last and that can answer counts. `ask` gives what the program of a kit prints for a word.
  pub fn first(&self, ask: impl Fn(&Kit, &str, &Value) -> Value) -> Outcome<()> { self.0.first(ask) }

  /// Writes a setting into the file where it counts, and tells the file, the line, the old value and the new one. All else in that file
  /// stays as it stands. These settings do not change: read them [`again`](Self::again).
  ///
  /// What it writes into the file of the project counts at once, and it writes nothing there while that file waits for a yes. To turn on a kit
  /// that waits, for this folder or in that file, says yes to all that stands beside it.
  pub fn set(&self, wish: &Wish) -> Outcome<String> { self.0.set(wish) }
}

/// Kits.
impl Config {
  /// The kit of this name, also one that is off.
  pub fn kit(&self, name: &str) -> Option<&Kit> { self.0.kit(name) }

  /// Whether the kit of this name is on.
  pub fn runs(&self, kit: &str) -> bool { self.0.runs(kit) }

  /// The kit that is off and gives a command of this name, also with its own name in front, as `git:commit`.
  pub fn asleep(&self, command: &str) -> Option<&str> { self.0.asleep(command) }

  /// The kits that are on, in the order in which they run.
  pub fn running(&self) -> impl Iterator<Item = &Kit> { self.0.running() }

  /// Where each kit that a window shows keeps its parts of the window, when it has some: the kits that run, then those that agents took.
  pub fn windows(&self, taken: &BTreeSet<String>) -> impl Iterator<Item = (&str, PathBuf)> { self.0.windows(taken) }

  /// A kit that an agent takes by itself, or why it cannot, such as that a person turned it off.
  pub fn wanted(&self, name: &str) -> Outcome<&Kit> { self.0.wanted(name) }

  /// The kit of this name when a program of it may run beside the window of the person, or why it may not. A kit that an agent made in the
  /// folder of the session may not: the person must have turned it on for this folder himself.
  pub fn trusts(&self, name: &str) -> Outcome<&Kit> { self.0.trusts(name) }

  /// Whether what a kit found in this folder may run, by the name of each thing with its text: an empty text, or why not, in words for a person.
  /// A name says what it is, with its path. What may not run waits from now on beside all else that the folder brings, also over a restart, and
  /// a change of its text waits again. A thing with no text is gone, and waits no more.
  pub fn hand(&self, things: &BTreeMap<String, Option<String>>) -> Outcome<BTreeMap<String, String>> { self.0.hand(things) }

  /// The first kit that is on and answers for a model, such as `opus/high`, or which models they answer for.
  pub fn takes(&self, model: &str) -> Outcome<&Kit> { self.0.takes(model) }

  /// A model with another effort at the end of its name, with none for `default`, or which efforts it takes.
  pub fn effort(&self, model: &str, level: &str) -> Outcome<String> {
    self.0.effort(model, level)
  }

  /// The value of each setting of a kit, by its name without that of the kit.
  pub fn given(&self, kit: &Kit) -> Value { self.0.given(kit) }

  /// Each model that a kit answers for, who answers for it, and why it cannot be used now when it cannot. `ask` starts the program of a kit
  /// with the word `who`, and gives what it says. What stands there under `has` is passed on as it is, for a window that knows the kit.
  pub fn models(&self, ask: impl Fn(&Kit, &Value) -> Value) -> Value { self.0.models(ask) }
}

impl Kit {
  /// A model without the effort at the end of its name, and that effort.
  pub fn split<'a>(&self, model: &'a str) -> (&'a str, Option<&'a str>) { config::split(self, model) }
}

/// What the kits bring.
impl Config {
  /// The instructions, and each text that an agent can run: that of the engine, that of the kernel, and that of each kit which brings one, on or
  /// off. Of a kit whose code is gone or cannot be read it gives none, and a text of furb itself that cannot be read is a fault. While each stamp still holds, reading them again gives the same.
  pub fn sources(&self) -> Result<(String, Vec<Source>, Vec<Stamp>)> { shipped::sources(self) }

  /// What the model of an agent reads before its turns: how to work here, and the code that runs under it. A kit that the agent took by itself
  /// stands in its turns, so taking one leaves the start of each request as it was.
  /// It comes in its parts, each with its name: the instructions, the engine as furb, and each kit.
  pub fn parts(&self, instructions: &str, texts: &Texts) -> Vec<(String, String)> { shipped::parts(self, instructions, texts) }

  /// The parts of a whole text that a model was sent, as [`parts`](Self::parts) names them. The code of a kit that is gone since then counts to
  /// the part before it.
  pub fn cut<'a>(&self, system: &'a str) -> Vec<(String, &'a str)> { shipped::cut(self, system) }
}

impl Texts {
  /// The text of this name.
  pub fn of_kit(&self, kit: &str) -> Option<&String> {
    shipped::of_kit(self, kit)
  }

  /// The texts as JSON, which is how the interpreter takes them.
  pub fn said(&self) -> String { shipped::said(self) }

  /// These texts with the folder of each kit named from the session or from the home of furb, which `at` gives in this order. So they are the
  /// same in each session, and an agent that begins from them hears both places at its birth.
  #[must_use]
  pub fn apart(self, at: &[PathBuf; 2]) -> Self { shipped::apart(self, at) }

  /// These texts with the whole path of each folder that [`apart`](Self::apart) cut, as an agent has them that was born there.
  #[must_use]
  pub fn placed(self, at: &[PathBuf; 2]) -> Self { shipped::placed(self, at) }

  /// The digest of these texts, which names the snapshot that they give.
  pub fn digest(&self) -> String { shipped::digest(self) }

  /// The texts that [`said`](Self::said) gave.
  pub fn of(said: &str) -> Result<Self> { shipped::of(said) }

  /// Makes of these texts those that hold after an event of an agent. Most events change none.
  pub fn after(&mut self, said: &str) -> Result<()> { shipped::after(self, said) }
}
