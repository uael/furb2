//! Each setting and each kit of furb, and the texts that they give an agent to run on.
//!
//! A *setting* has a key, such as `model`. Its value comes from a line of a `furb.toml`, or it is the default. A *kit* is a folder that adds
//! something to furb: code for each agent, a part of the window, or a program that asks models. An *agent* is one model with its living
//! Python, and that Python runs on *texts*: the kernel, the engine, and the code of each kit that is on.
//!
//! # From the files to an agent
//!
//! 1. [`Shipped`] says where furb, its home and the settings of the person stand.
//! 2. [`Config::read`] reads each file of settings and each kit. A line that cannot be is told as wrong, and all others hold.
//! 3. [`Shipped::sources`] gives each text that an agent can run, and [`Shipped::system`] what its model reads first.
//! 4. [`Config::stale`] says when a file changed. [`Config::again`] then reads them anew, and [`Config::changes`] gives what is now another.
//!
//! # Which value holds
//!
//! The file of the person holds over a default, that of the project over it, and over both what the person says for this one folder. A
//! model on the command line holds over them, and the file of the session over them all. A part `models."opus*"` of a file says what a kit
//! does with some models alone: it holds over what that file and those before it say for all models. Kits stand in the project, in the home of furb and in furb itself. Of two with one name,
//! the first of these places wins.
//!
//! A secret never stands in a setting. Its value names the file, the variable or the keychain that holds it.

pub use furb_machine::{Fault, Result};

use furb_machine::files::{Outcome, Places};
use serde_json::Value;
use std::{collections::{BTreeMap, BTreeSet}, path::{Path, PathBuf}};

mod config;
mod shipped;

/// Where furb stands, and what the command line says of it.
#[derive(Clone, Debug)]
pub struct Shipped {
  /// The folder with `text`, `interpreter` and `kits`.
  pub root: PathBuf,
  /// The folder of the person, where sessions, snapshots and his own kits stand.
  pub home: PathBuf,
  /// The file with the settings of the person.
  pub mine: PathBuf,
  /// The file with the settings of this session alone, in its folder.
  pub own: PathBuf,
  /// The model that the command line gives for one run, over each file but that of the session.
  pub model: Option<String>,
}

/// Each setting with its value, and each kit, as the files said them when they were read.
#[derive(Clone, Debug)]
pub struct Config(config::Config);

/// A kit, as its `kit.toml` describes it.
#[derive(Clone, Debug)]
pub struct Kit {
  /// Its name, which is that of its folder.
  pub name: String,
  /// Its folder.
  pub folder: PathBuf,
  /// The kits without which it cannot run.
  pub needs: Vec<String>,
  /// The models for which it answers. One that ends with `*` stands for each model that begins so.
  pub models: Vec<String>,
  /// The program in its folder that asks these models.
  pub program: String,
  /// Whether that program says who answers, when it is started with the word `who`.
  pub who: bool,
  /// The models that its manifest names, and the setting whose names are the start of more.
  fixed: Vec<String>,
  names: String,
  /// The setting that turns it on, with what the kit is for.
  on: config::Setting,
  settings: Vec<config::Setting>,
}

/// What somebody wants a setting to be.
#[derive(Debug)]
pub struct Wish {
  /// The key, such as `kits.<name>.on`, or `models."opus*".kits.<name>.<setting>` for some models alone.
  pub key: String,
  /// The value. A text is read as a person types it, and `default` takes the setting back.
  pub value: Value,
  /// Where it goes: `mine` is the file of the person, `here` the part of that file for this folder, or a folder such as `~/src` for the part
  /// of that one, `project` the file of the project, and `session` that of the session.
  /// Nothing stands for the place where it counts.
  pub place: String,
}

/// The value of each setting as the log of a session last said it, with the file and the line that gave it.
pub type Known = BTreeMap<String, (Value, Option<(String, usize)>)>;

/// What tells a file from the same one after a change: when it changed, its size and its place on the disk. Nothing when none stands there.
pub type Mark = Option<(i64, i64, u64, u64)>;

/// A file or a folder, as it stood when it was read.
pub type Stamp = (PathBuf, Mark);

/// The code of a kit for an agent: the name of the kit, the code, and the settings of the kit.
pub type Run = (String, String, Value);

/// What an agent runs on.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Texts {
  /// The code that steps the engine.
  pub kernel: String,
  /// The code that the model reads and calls.
  pub engine: String,
  /// The code of each kit, in the order in which they run.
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

/// The name of the kernel among the texts. No kit has it, since no folder can.
pub const KERNEL: &str = "/kernel";

/// What a wrong name may have meant, as the end of a sentence: `. Did you mean model?`, or nothing when no known name is near.
pub fn near<'a>(name: &str, known: impl Iterator<Item = &'a str>) -> String {
  config::near(name, known)
}

/// The mark of a file as it stands now. Take it before you read the file, so a change in between shows later.
pub fn stamp(path: &Path) -> Mark {
  config::stamp(path)
}

/// The event that gives an agent this text, with the settings of its kit. A kernel of any age takes the text of another one.
pub fn event(kit: &str, text: &str, given: &Value) -> Value {
  shipped::event(kit, text, given)
}

/// What such an event brings: the name of the text, the text itself unless its kit goes, and the settings. Any other event brings nothing.
pub fn brought(said: &str) -> Result<Option<(String, Option<String>, Value)>> {
  shipped::brought(said)
}

/// Whether a pattern names a model: `opus` names it with each effort, and a star at the end stands for any rest.
pub fn names(pattern: &str, model: &str) -> bool {
  config::names(pattern, model)
}

/// Reading the settings.
impl Config {
  /// Reads all files. Where one says what cannot be, its last good value in `known` stays.
  pub fn read(shipped: &Shipped, places: &Places, known: &Known) -> Self {
    Self(config::Config::read(shipped, places, None, known))
  }

  /// Reads all files anew. A kit whose `kit.toml` is wrong now stays as it was in these settings.
  #[must_use]
  pub fn again(&self, shipped: &Shipped, places: &Places, known: &Known) -> Self {
    Self(config::Config::read(shipped, places, Some(&self.0), known))
  }

  /// The same settings, once the home of furb holds their JSON Schema, by which an editor completes the file of the person. A schema that
  /// cannot be written is told among what is wrong, and stops nothing.
  #[must_use]
  pub fn kept(self, shipped: &Shipped, places: &Places) -> Self {
    Self(self.0.kept(shipped, places))
  }

  /// Whether a file or a folder changed since it was read.
  pub fn stale(&self) -> bool {
    self.0.stale()
  }

  /// Each setting that is not what `known` says, by its key, with the event that tells it to a session. `known` then holds the new values.
  pub fn changes(&self, known: &mut Known) -> Vec<(String, Value)> {
    self.0.changes(known)
  }
}

/// Values, and who may change them.
impl Config {
  /// The value of a setting that is a text, or an empty one.
  pub fn text(&self, key: &str) -> &str {
    self.0.text(key)
  }

  /// Each setting for a person, with what it does and the line that gives it, or only those under a key. What is wrong stands at the end.
  pub fn told(&self, which: &str) -> Outcome<String> {
    self.0.told(which)
  }

  /// All settings and all that is wrong, as a session gives them to a window.
  pub fn said(&self) -> Value {
    self.0.said()
  }

  /// A JSON Schema of `furb.toml` with each key that these kits have.
  pub fn schema(&self) -> Value {
    self.0.schema()
  }

  /// The value that a person means by what he typed, or why the setting cannot be that. Nothing stands for the default.
  pub fn wants(&self, key: &str, said: &Value) -> Outcome<Option<Value>> {
    self.0.wants(key, said)
  }

  /// Writes a setting into the file where it counts, and tells the file, the line, the old value and the new one. All else in that file
  /// stays as it stands. These settings do not change: read them [`again`](Self::again).
  pub fn set(&self, shipped: &Shipped, places: &Places, wish: &Wish) -> Outcome<String> {
    self.0.set(shipped, places, wish)
  }
}

/// Kits.
impl Config {
  /// The kit of this name, also one that is off.
  pub fn kit(&self, name: &str) -> Option<&Kit> {
    self.0.kit(name)
  }

  /// Whether the kit of this name is on.
  pub fn runs(&self, kit: &str) -> bool {
    self.0.runs(kit)
  }

  /// The kits that are on, in the order in which they run.
  pub fn running(&self) -> impl Iterator<Item = &Kit> {
    self.0.running()
  }

  /// Where each kit that a window shows keeps its parts of the window, when it has some: the kits that run, then those that agents took.
  pub fn windows(&self, taken: &BTreeSet<String>) -> impl Iterator<Item = (&str, PathBuf)> {
    self.0.windows(taken)
  }

  /// A kit that an agent takes by itself, or why it cannot, such as that a person turned it off.
  pub fn wanted(&self, name: &str) -> Outcome<&Kit> {
    self.0.wanted(name)
  }

  /// A kit that an agent takes by itself, after all those that it needs.
  pub fn needed(&self, name: &str) -> Outcome<Vec<&Kit>> {
    self.0.needed(name)
  }

  /// The kit of this name when a program of it may run beside the window of the person, or why it may not. A kit that came with a folder is
  /// not enough for that: the person must have turned it on for that folder himself.
  pub fn trusts(&self, shipped: &Shipped, home: &Path, name: &str) -> Outcome<&Kit> {
    self.0.trusts(shipped, home, name)
  }

  /// Whether a kit that is on answers for a model, or which models they answer for.
  pub fn takes(&self, model: &str) -> Outcome<()> {
    self.0.takes(model)
  }

  /// The value of each setting of a kit for a model, by its name without that of the kit.
  pub fn given(&self, kit: &Kit, model: &str) -> Value {
    self.0.given(kit, model)
  }

  /// Each model that a kit answers for, who answers for it, and why it cannot be used now when it cannot. `ask` starts the program of a kit
  /// with the word `who`, and gives what it says.
  pub fn models(&self, home: &Path, ask: impl Fn(&Kit, &Value) -> Value) -> Value {
    self.0.models(home, ask)
  }
}

impl Kit {
  /// Whether this kit answers for a model, such as `opus/high`.
  pub fn answers(&self, model: &str) -> bool {
    config::answers(self, model)
  }
}

impl Shipped {
  /// The instructions, and each text that an agent can run: that of the engine, that of the kernel, and that of each kit which brings one, on or
  /// off. It gives all of them or none. While each stamp still holds, reading them again gives the same.
  pub fn sources(&self, config: &Config) -> Result<(String, Vec<Source>, Vec<Stamp>)> {
    shipped::sources(self, config)
  }

  /// What the model of an agent reads before its turns: how to work here, and the code that runs under it. A kit that the agent took by itself
  /// stands in its turns, so taking one leaves the start of each request as it was.
  pub fn system(instructions: &str, config: &Config, texts: &Texts) -> String {
    Self::parts(instructions, config, texts).into_iter().map(|(_, text)| text).collect()
  }

  /// The same as its parts, each with its name: the instructions, the engine as furb, and each kit.
  pub fn parts(instructions: &str, config: &Config, texts: &Texts) -> Vec<(String, String)> {
    shipped::parts(instructions, config, texts)
  }
}

impl Texts {
  /// The text of this name.
  pub fn of_kit(&self, kit: &str) -> Option<&String> {
    shipped::of_kit(self, kit)
  }

  /// The texts as JSON, which is how the interpreter takes them.
  pub fn said(&self) -> String {
    shipped::said(self)
  }

  /// The digest of these texts, which names the snapshot that they give.
  pub fn digest(&self) -> String {
    shipped::digest(self)
  }

  /// The texts that [`said`](Self::said) gave.
  pub fn of(said: &str) -> Result<Self> {
    shipped::of(said)
  }

  /// Makes of these texts those that hold after an event of an agent. Most events change none.
  pub fn after(&mut self, said: &str) -> Result<()> {
    shipped::after(self, said)
  }
}
