//! config: each setting of furb and of its kits, its value, and the line that gives it. One function reads the files and gives a value, and
//! nothing else looks for a setting. A kit names its settings in its `kit.toml`, and furb names its own six in `Config::read`.
use crate::{Kit, Known, Mark, Shipped, Stamp, TRUST, Wish};
use furb_machine::files::{self, Outcome, Places};
use serde::{Deserialize as _, Serialize, de::{DeserializeOwned, IntoDeserializer as _}};
use serde_json::{Map, Value, json};
use std::{collections::{BTreeMap, BTreeSet}, env, fmt::Write as _, fs, io, os::unix::fs::MetadataExt as _, path::{Path, PathBuf}};
use toml_edit::{Document, DocumentMut, Item, Table, TableLike, TomlError, Value as Toml, ser::ValueSerializer};
use trust::{ELSEWHERE, Trust, Waiting, way};

mod trust;

const HEAD: &str = "# Your settings of furb. `furb config` lists each key with what it does.\n";
/// The schema that furb keeps in its home for an editor, and its title, by which furb knows a file that it made.
const SCHEMA: &str = "furb.schema.json";
const TITLE: &str = "furb.toml";
const FOREIGN: &str = "furb did not make this file, so your editor cannot check furb.toml. Move it away, and furb writes its schema there";
const SECRET: &str = "the place of a secret and never the secret: { file = \"~/a.key\" }, { env = \"NAME\" } or { keychain = \"service\" }";
const KINDS: &str = "text, number, percent, seconds, secret, yes or no, words with \" or \" between them, or list of texts, numbers or tables";
/// The models by what they are for. Where a model is named, the name of such a list stands for the first one of it that answers now.
const LISTS: [(&str, &str, &str); 2] = [
  ("cheap", "Models for simple tasks", "The models for small work, such as [\"haiku/low\", \"codex/gpt-6-luna\"]. Where a model is named, cheap stands for the first of them that answers now, with its effort. By default the one that each provider names"),
  ("strong", "Models for complex tasks", "The models for hard work, such as [\"opus/xhigh\"]. Where a model is named, strong stands for the first of them that answers now, with its effort. By default the one that each provider names"),
];
const SOME: &str = "What a kit does with some models alone, by their name or its start, such as [models.\"opus*\".kits.clock]";
const PARTS: &str = "What you alone want in one project, by its folder, such as [project.\"~/src/name\"]. It stands in your own file alone";

/// How much of the memory of the machine one command may hold, in percent, when nobody says another share.
const HALF: f64 = 50.0;
/// After so many minutes with nothing to do the process of a session ends.
const CLOSE: f64 = 10.0;
const MODEL: &str = "sonnet";

/// A setting as furb or a kit names it.
#[derive(Clone, Debug)]
pub(crate) struct Setting {
  key: String,
  kind: String,
  default: Value,
  about: String,
  /// What a person reads in place of the key, or nothing where a kit names none.
  title: String,
  /// What he reads and may type for a value, by the text of that value. `*` stands for each other one, and in its words for that value.
  words: BTreeMap<String, String>,
  /// The lowest number that it takes.
  least: f64,
  /// What each table holds, in a list of tables.
  fields: Vec<Self>,
}

/// A setting with its value of now.
#[derive(Clone, Debug)]
struct Key {
  one: Setting,
  value: Value,
  /// The file and the line that give the value, or nothing when the default holds.
  from: Option<(String, usize)>,
  /// The place of the table that gives it. A later one wins, also over one that names the model.
  rank: Layer,
  /// What another kit made of it, and why. What the files ask stays beside it.
  turned: Option<(Value, String)>,
}

/// Where a value stands. A later one wins. What a broken file of the person gave `Last` wins over the project, since it did then, and of the parts
/// of his file that are for this folder the one with the longer path.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
enum Layer { Default, Mine, Project, Last, Part(usize), Own }

/// What a file says that cannot be, for one key or, with none, as a whole. Each other line of it holds.
#[derive(Clone, Debug, Serialize)]
struct Wrong {
  file: String,
  line: usize,
  key: String,
  why: String,
  /// Whether it is no mistake: a project names what this furb does not know, and a newer one may.
  unknown: bool,
  /// The rank that the value would have.
  #[serde(skip)]
  rank: Layer,
}

#[derive(Clone, Debug)]
pub(crate) struct Config {
  pub(crate) shipped: Shipped,
  places: Places,
  keys: Vec<Key>,
  /// Each kit once: that of the project before that of the person, and both before that of furb.
  pub(crate) kits: Vec<Kit>,
  wrong: Vec<Wrong>,
  /// Each file and folder that was read, as it stood before.
  stamps: Vec<Stamp>,
  machine: String,
  /// The folder that this one is a worktree of. What the person set for that one counts here too.
  origin: Option<PathBuf>,
  trust: Trust,
  /// Kits of the build that the last look alone missed.
  leaving: Vec<String>,
  /// Kits of the build that went after that look, each with its `kit.toml`, for as long as that is not back.
  gone: Vec<(String, PathBuf)>,
  waits: Vec<Waiting>,
}

/// A file as it was read, by the name that a person gives it.
struct Source {
  file: String,
  doc: Document<String>,
}

impl Source {
  /// The line where a table of it names something.
  fn line(&self, table: &dyn TableLike, name: &str) -> usize {
    let at = table.key(name).and_then(toml_edit::Key::span).or_else(|| table.get(name)?.span()).map_or(0, |span| span.start);
    line(self.doc.raw(), at)
  }
}

/// A link into the folder that holds each time zone by its name.
const ZONE: &str = "/etc/localtime";

/// The system that furb runs on, the time zone of its person and the folder of the session, which an agent in its sandbox cannot see.
fn machine(places: &Places) -> String {
  let zone = env::var("TZ").ok().filter(|zone| !zone.is_empty()).or_else(|| Some(fs::read_link(ZONE).ok()?.to_str()?.split_once("zoneinfo/")?.1.to_owned()));
  let zone = zone.map_or_else(String::new, |zone| format!(", {zone}"));
  // With no terminal the commands take the path of the login shell, which nobody knows yet, so nothing is said to be missing.
  let path = env::var_os("TERM").and(env::var_os("PATH"));
  let lacks = if path.is_none_or(|path| env::split_paths(&path).any(|folder| folder.join("rg").is_file())) { "" } else { " with no rg" };
  format!("{} {}{lacks}{zone}, in {}", env::consts::OS, env::consts::ARCH, places.short(&places.folder))
}

pub(crate) fn stamp(path: &Path) -> Mark {
  fs::metadata(path).ok().map(|one| (one.ctime(), one.ctime_nsec(), one.size(), one.ino()))
}

/// The same folder in the repository from which git made this worktree. A repository itself, and a module in one, has none.
///
/// What he said for that repository counts here too, so the repository must know this worktree: anybody can write a `.git` that names it.
fn origin(folder: &Path) -> Option<PathBuf> {
  let root = folder.ancestors().find(|one| one.join(".git").exists())?;
  let git = root.join(fs::read_to_string(root.join(".git")).ok()?.strip_prefix("gitdir: ")?.trim_end());
  let git = fs::canonicalize(git).ok()?;
  let named = |file: &str| fs::canonicalize(git.join(fs::read_to_string(git.join(file)).ok()?.trim_end())).ok();
  let common = named("commondir")?;
  let known = git.parent()? == common.join("worktrees") && named("gitdir")? == fs::canonicalize(root.join(".git")).ok()?;
  (known && common.file_name()? == ".git").then_some(common.parent()?.join(folder.strip_prefix(root).ok()?))
}

fn on(kit: &str) -> String {
  format!("kits.{kit}.on")
}

/// What a file says at a place, as the type that is wanted there, or the empty one when nothing stands there.
fn given<T: DeserializeOwned + Default>(item: Option<&Item>) -> Outcome<T> {
  let Some(value) = item.and_then(|item| item.clone().into_value().ok()) else { return Ok(T::default()) };
  // A date is the text that stands there.
  let value = if let Toml::Datetime(at) = value { Toml::from(at.value().to_string()) } else { value };
  T::deserialize(value.into_deserializer()).map_err(|why| why.message().to_owned())
}

fn toml(value: &Value) -> Outcome<Toml> {
  value.serialize(ValueSerializer::new()).map_err(|why| format!("{value} cannot stand in such a file: {why}"))
}

fn written(value: &Value) -> String {
  if value.is_null() { "nothing".to_owned() } else { toml(value).map_or_else(|_| value.to_string(), |value| value.to_string().trim().to_owned()) }
}

/// The kit that a key names.
fn kit_of(key: &str) -> Option<&str> { key.strip_prefix("kits.")?.split('.').next() }

/// The models and the setting that a key for some models alone names, such as `models."opus*".kits.clock.quiet`. The quotes can be left out.
fn modeled(key: &str) -> Option<(&str, &str)> {
  let rest = key.strip_prefix("models.")?;
  match rest.strip_prefix('"') {
    Some(rest) => rest.split_once("\"."),
    None => rest.find(".kits.").and_then(|at| Some((rest.get(..at)?, rest.get(at + 1..)?))),
  }
}

/// The parts of a key, as the tables of a file hold it.
fn parts(key: &str) -> Vec<&str> {
  modeled(key).map_or_else(|| key.split('.').collect(), |(pattern, key)| ["models", pattern].into_iter().chain(key.split('.')).collect())
}

pub(crate) fn lists(name: &str) -> bool { LISTS.iter().any(|(list, ..)| *list == name) }

pub(crate) fn names(pattern: &str, model: &str) -> bool {
  pattern.strip_suffix('*').map_or_else(|| model.strip_prefix(pattern).is_some_and(|rest| rest.is_empty() || rest.starts_with('/')), |head| model.starts_with(head))
}

/// Whether some model can fit two patterns.
fn meets(one: &str, two: &str) -> bool {
  names(one, two.trim_end_matches('*')) || names(two, one.trim_end_matches('*'))
}

pub(crate) fn near<'a>(name: &str, known: impl Iterator<Item = &'a str>) -> String {
  let last = |one: &str| one.rsplit('.').next().unwrap_or_default().to_owned();
  let far = |one: &str| if one.contains(name) || last(one) == last(name) { 1 } else { strsim::levenshtein(name, one) };
  let mut near: Vec<(usize, &str)> = known.map(|one| (far(one), one)).filter(|(far, _)| *far <= 2.max(name.len() / 4)).collect();
  near.sort_unstable();
  let best = near.first().map_or(0, |(far, _)| *far);
  let near: Vec<&str> = near.into_iter().filter(|(far, _)| *far <= best + 1).map(|(_, one)| one).take(3).collect();
  if near.is_empty() { String::new() } else { format!(". Did you mean {}?", near.join(" or ")) }
}

/// A model that no kit answers for, with those that they do.
fn other(model: &str, models: &[String]) -> String {
  format!("{model}{}. They answer for {}", near(model, models.iter().map(String::as_str)), models.join(", "))
}

fn object(all: &Map<String, Value>, others: &Value, about: &str) -> Value {
  json!({"type": "object", "properties": all, "additionalProperties": others, "description": about})
}

/// The schema of each setting, by its name after `head`.
fn schemas<'a>(all: impl IntoIterator<Item = &'a Setting>, head: &str) -> Map<String, Value> {
  all.into_iter().map(|one| (one.key.strip_prefix(head).unwrap_or(&one.key).to_owned(), one.schema())).collect()
}

impl Setting {
  fn new(key: String, kind: &str, default: Value, about: String) -> Self {
    Self { key, kind: kind.to_owned(), default, about, title: String::new(), words: BTreeMap::new(), least: 0.0, fields: Vec::new() }
  }

  /// The settings that a table names.
  fn all(table: Option<&Item>, head: &str) -> Outcome<Vec<Self>> {
    let Some(table) = table else { return Ok(Vec::new()) };
    table.as_table_like().ok_or("settings are a table")?.iter().map(|(name, item)| Self::of(format!("{head}{name}"), item)).collect()
  }

  fn of(key: String, item: &Item) -> Outcome<Self> {
    let kind: String = given(item.get("type"))?;
    let mut one = Self::new(key, &kind, given(item.get("default"))?, given(item.get("about"))?);
    (one.title, one.words, one.least) = (given(item.get("title"))?, given(item.get("words"))?, given(item.get("least"))?);
    one.fields = Self::all(item.get("fields"), "")?;
    let known = ["text", "number", "percent", "seconds", "secret", "list of texts", "list of numbers", "list of tables"];
    let why = if !known.contains(&kind.as_str()) && !kind.contains(" or ") {
      format!("has the type {kind:?}, and a type is {KINDS}")
    } else if kind == "list of tables" && one.fields.is_empty() {
      "is a list of tables and names no fields".to_owned()
    } else if !one.default.is_null() && let Err(why) = one.fits(&one.default) {
      format!("has a default that cannot be: {why}")
    } else {
      return Ok(one);
    };
    Err(format!("{} {why}", one.key))
  }

  /// What each value of a list is.
  fn each(&self) -> Option<Self> {
    let kind = self.kind.strip_prefix("list of ")?.trim_end_matches('s');
    Some(Self { fields: self.fields.clone(), ..Self::new(String::new(), kind, Value::Null, String::new()) })
  }

  /// Whether a value fits, or what would. A secret that stands where its place should is never said again.
  fn fits(&self, value: &Value) -> Outcome<()> {
    let such = match (self.kind.as_str(), value) {
      ("text", Value::String(_)) | ("yes or no", Value::Bool(_)) => return Ok(()),
      ("number" | "seconds", Value::Number(number)) if number.as_f64().is_some_and(|number| number >= self.least) => return Ok(()),
      ("percent", Value::Number(number)) if number.as_f64().is_some_and(|number| number > 0.0 && number <= 100.0) => return Ok(()),
      ("secret", place) => {
        let named = |(key, one): (&String, &Value)| matches!(key.as_str(), "file" | "env" | "keychain") && one.is_string();
        let fits = place.as_object().is_some_and(|all| all.len() == 1 && all.iter().all(named));
        return if fits { Ok(()) } else { Err(format!("it takes {SECRET}")) };
      }
      ("table", Value::Object(all)) => {
        return all.iter().try_for_each(|(key, one)| {
          let field = self.fields.iter().find(|field| field.key == *key);
          let known = self.fields.iter().map(|field| field.key.as_str());
          field.ok_or_else(|| format!("nothing in it has the name {key}{}", near(key, known)))?.fits(one).map_err(|why| format!("{key}: {why}"))
        });
      }
      (_, Value::Array(all)) if let Some(each) = self.each() => {
        return all.iter().try_for_each(|one| each.fits(one)).map_err(|why| format!("in its list: {why}"));
      }
      ("yes or no", _) => ", as true or false",
      (words, Value::String(text)) if words.contains(" or ") && words.split(" or ").any(|word| word == text) => return Ok(()),
      ("number", _) => return Err(format!("it takes a number, {} or more, and not {}", self.least, self.shown(value))),
      ("seconds", _) => ", such as 30",
      ("percent", _) => ", above 0 and at most 100",
      ("list of texts", _) => ", such as [\"one\", \"two\"]",
      ("table" | "list of tables", _) => ", such as [{ name = \"work\" }]",
      _ => "",
    };
    let a = if ["list ", "table"].iter().any(|kind| self.kind.starts_with(kind)) { "a " } else { "" };
    Err(format!("it takes {a}{}{such}, and not {}", self.kind, self.shown(value)))
  }

  /// A wrong value as a refusal names it. A key can stand in the clear where a table was meant, so of what holds more than one value only its kind is said.
  fn shown(&self, value: &Value) -> String {
    let secret = self.fields.iter().any(|field| field.kind == "secret");
    let kind = if value.is_object() { "a table" } else if value.is_array() { "a list" } else if secret { "what stands there" } else { "" };
    if kind.is_empty() { format!("{:.80}", written(value)) } else { kind.to_owned() }
  }

  /// What `fits` lets through, as a JSON Schema says it.
  fn schema(&self) -> Value {
    let mut all = match self.kind.as_str() {
      "text" => json!({"type": "string"}),
      "number" | "seconds" => json!({"type": "number", "minimum": self.least}),
      "percent" => json!({"type": "number", "exclusiveMinimum": 0, "maximum": 100}),
      "yes or no" => json!({"type": "boolean"}),
      "secret" => {
        let place = json!({"file": {"type": "string"}, "env": {"type": "string"}, "keychain": {"type": "string"}});
        json!({"type": "object", "minProperties": 1, "maxProperties": 1, "additionalProperties": false, "properties": place})
      }
      "table" => object(&schemas(&self.fields, ""), &json!(false), ""),
      words => self.each().map_or_else(|| json!({"enum": words.split(" or ").collect::<Vec<_>>()}), |each| json!({"type": "array", "items": each.schema()})),
    };
    if let Some(all) = all.as_object_mut() {
      all.insert("description".to_owned(), json!(self.about));
      all.extend((!self.title.is_empty()).then(|| ("title".to_owned(), json!(self.title))));
      all.extend((!self.default.is_null()).then(|| ("default".to_owned(), self.default.clone())));
    }
    all
  }

  /// A value as a person types it: one of its words, a text as it stands, and all else as TOML or JSON.
  fn typed(&self, said: &str) -> Value {
    let means = |(value, words): &(&String, &String)| *value != "*" && *words == said.trim();
    let said = self.words.iter().find(means).map_or(said.trim(), |(value, _)| value);
    match (self.kind.as_str(), said) {
      ("yes or no", "yes" | "on") => json!(true),
      ("yes or no", "no" | "off") => json!(false),
      (kind, _) if !said.starts_with('"') && (kind == "text" || kind != "yes or no" && kind.contains(" or ")) => json!(said),
      _ => {
        let read = said.parse::<Toml>().ok().and_then(|one| given(Some(&Item::Value(one))).ok());
        read.or_else(|| serde_json::from_str(said).ok()).unwrap_or_else(|| json!(said))
      }
    }
  }
}

impl Key {
  /// What gives the value, or nothing when the default holds.
  fn source(&self) -> Option<String> {
    self.turned.as_ref().map(|(_, why)| why.clone()).or_else(|| self.from.as_ref().map(|(file, line)| format!("{file}:{line}")))
  }

  /// What counts: the word of another kit before that of a file.
  fn holds(&self) -> &Value { self.turned.as_ref().map_or(&self.value, |(value, _)| value) }
}

fn line(text: &str, at: usize) -> usize {
  text.bytes().take(at).filter(|byte| *byte == b'\n').count() + 1
}

/// The line of the first mistake, counted from 1, and what is wrong there, in one line.
fn torn(text: &str, why: &TomlError) -> (usize, String) {
  (line(text, why.span().map_or(0, |span| span.start)), why.message().trim().replace('\n', ", "))
}

impl Kit {
  fn of(name: &str, folder: &Path, file: &Item) -> Outcome<Self> {
    let provider = |key: &str| file.get("provider").and_then(|all| all.get(key));
    let turn = Setting { title: given(file.get("title"))?, ..Setting::new(on(name), "yes or no", json!(given::<bool>(file.get("default"))?), given(file.get("about"))?) };
    let mut settings = Setting::all(file.get("settings"), &format!("kits.{name}."))?;
    if settings.iter().any(|one| one.key == turn.key) {
      return Err("a setting named on: that name turns the kit on and off".to_owned());
    }
    settings.insert(0, turn);
    let program: String = given(provider("program"))?;
    if program.is_empty() && file.get("provider").is_some() {
      return Err("its [provider] names no program that asks its models, such as program = \"ask.py\"".to_owned());
    }
    Ok(Self {
      name: name.to_owned(),
      folder: folder.to_owned(),
      needs: given(file.get("needs"))?,
      models: given(provider("models"))?,
      names: format!("kits.{name}.{}", given::<String>(provider("names"))?),
      words: ["who", "first"].into_iter().map(|word| Ok(given::<bool>(provider(word))?.then_some(word))).filter_map(Outcome::transpose).collect::<Outcome<_>>()?,
      program,
      lists: LISTS.map(|(list, ..)| given(provider(list))).into_iter().collect::<Outcome<_>>()?,
      efforts: provider("efforts").and_then(Item::as_table_like).into_iter().flat_map(|all| all.iter()).map(|(pattern, levels)| Ok((pattern.to_owned(), given(Some(levels))?))).collect::<Outcome<_>>()?,
      settings,
    })
  }
}

/// A model without its effort, and that effort: the end of its name, when the kit knows it as one.
pub(crate) fn split<'a>(kit: &Kit, model: &'a str) -> (&'a str, Option<&'a str>) {
  let known = |last: &str| kit.efforts.iter().any(|(_, levels)| levels.iter().any(|one| one == last));
  model.rsplit_once('/').filter(|(_, last)| known(last)).map_or((model, None), |(name, level)| (name, Some(level)))
}

/// The efforts that a model takes: those of the first pattern that names it.
fn efforts<'a>(kit: &'a Kit, name: &str) -> &'a [String] {
  kit.efforts.iter().find(|(pattern, _)| names(pattern, name)).map_or(&[], |(_, levels)| levels)
}

fn fits(kit: &Kit, name: &str, level: &str) -> Outcome<()> {
  let levels = efforts(kit, name);
  if levels.iter().any(|one| one == level) { return Ok(()) }
  Err(if levels.is_empty() { format!("{name} takes no effort") } else { format!("{name} takes no effort {level}. It takes {}, or default", levels.join(", ")) })
}

/// Reading.
impl Config {
  /// Read all. `known` holds the last good values, which stay where a file says what cannot be, and `old` the kits, for the same.
  pub(crate) fn read(shipped: Shipped, places: Places, old: Option<&Self>, known: &Known) -> Self {
    let (origin, machine) = (origin(&places.folder), machine(&places));
    let mut all = Self { shipped, places, origin, keys: Vec::new(), kits: Vec::new(), wrong: Vec::new(), trust: Trust::default(), waits: Vec::new(), leaving: Vec::new(), gone: Vec::new(), stamps: vec![(PathBuf::from(ZONE), stamp(Path::new(ZONE)))], machine };
    let mine = all.parsed(&all.shipped.mine.clone(), Layer::Last);
    all.trusted(mine.as_ref(), known);
    all.find(old);
    let model = "The model that answers in a session, such as \"opus\" or \"opus/high\"".to_owned();
    let order = "The kits that come before the others, such as when two of them answer for one model".to_owned();
    let trust = "What you said yes to of all that this folder brings, each with its digest. Say yes, all or no".to_owned();
    let memory = "How much of the memory of the machine, in percent, one command may hold with all that it started, before furb ends it. A third of that while the machine is critically short".to_owned();
    let core = [("model", "Model", "text", json!(MODEL), model), ("order", "Load order of kits", "list of texts", json!([]), order), ("memory", "Memory limit per command", "percent", json!(HALF), memory), (TRUST, "Trusted project files", "list of texts", json!([]), trust)];
    let close = "How many minutes the process of a session stays once nothing runs in it, no window looks on, no timer is set and no question waits for you. Nothing is lost: your next word or window begins it again. -1 lets it stay".to_owned();
    let words = [("-1", "never"), ("0", "at once"), ("*", "* minutes")].map(|(value, word)| (value.to_owned(), word.to_owned()));
    let close = Setting { title: "Close an idle session after".to_owned(), least: -1.0, words: words.into_iter().collect(), ..Setting::new("close".to_owned(), "number", json!(CLOSE), close) };
    let lists = LISTS.map(|(key, title, about)| (key, title, "list of texts", json!([]), about.to_owned()));
    let core = core.into_iter().chain(lists).map(|(key, title, kind, default, about)| Setting { title: title.to_owned(), ..Setting::new(key.to_owned(), kind, default, about) });
    let each = core.chain([close]).chain(all.kits.iter().flat_map(|kit| kit.settings.clone()));
    all.keys = each.map(|one| Key { value: one.default.clone(), one, from: None, rank: Layer::Default, turned: None }).collect();
    let schema = all.shipped.home.join(SCHEMA);
    if !ours(&schema) {
      all.stamps.push((schema.clone(), stamp(&schema)));
      all.refuse((all.places.short(&schema), 0, Layer::Default), "", FOREIGN.to_owned());
    }

    let [shared, own] = [(all.shared(), Layer::Project), (all.shipped.own.clone(), Layer::Own)].map(|(path, rank)| all.parsed(&path, rank));
    let whole = [(&mine, Layer::Mine), (&shared, Layer::Project), (&own, Layer::Own)];
    let [of_mine, of_all, of_own] = whole.map(|(source, rank)| source.as_ref().map(|source| (source, source.doc.as_table() as &dyn TableLike, rank)));
    let mut tables: Vec<_> = of_mine.into_iter().chain(of_all).collect();
    if let Some((mine, all_parts)) = mine.as_ref().and_then(|mine| Some((mine, mine.doc.get("project")?.as_table_like()?))) {
      for (path, _) in all_parts.iter().filter(|(_, part)| !part.is_table_like()) {
        all.refuse((mine.file.clone(), mine.line(all_parts, path), Layer::Part(0)), "project", format!("what counts in {path} alone is a table"));
      }
      let mut here: Vec<_> = all_parts.iter().filter_map(|(path, part)| Some((all.covers(path)?, path, part.as_table_like()?))).collect();
      here.sort_by_key(|(near, ..)| *near);
      for (rank, (_, path, table)) in (0..).map(Layer::Part).zip(here) {
        if table.contains_key(TRUST) && !all.exact(path) {
          all.refuse((mine.file.clone(), mine.line(table, TRUST), rank), TRUST, ELSEWHERE.to_owned());
        }
        tables.push((mine, table, rank));
      }
    }
    tables.extend(of_own);
    for (source, table, rank) in &tables {
      all.walk(source, *table, ("", *rank));
    }
    // What is for some models comes last, since each table can name the service that they are of.
    for (source, table, rank) in &tables {
      if let Some(models) = table.get("models").and_then(Item::as_table_like) {
        all.walk(source, models, ("models.", *rank));
      }
    }
    if let (Some(from), Ok(one)) = (all.trust.from.clone(), all.setting(TRUST)) {
      all.give(one, all.trust.value(), (from, Layer::Part(0)));
    }
    all.keep(old, known);
    if let (Some((_, why)), Some(one)) = (all.waits(), all.waits.last()) {
      all.refuse((one.file.clone(), one.line, Layer::Default), TRUST, why);
    }
    all.join();
    all.order();
    all
  }

  /// Give each wrong line the last good value that it had.
  fn keep(&mut self, old: Option<&Self>, known: &Known) {
    let shared = self.places.short(&self.shared());
    // What another kit turned was never told as the value of its line, so these settings say it.
    let turned = old.into_iter().flat_map(|old| &old.keys).filter(|key| key.turned.is_some()).map(|key| (&key.one.key, &key.value, &key.from));
    for (name, value, from) in known.iter().map(|(name, (value, from))| (name, value, from)).chain(turned) {
      let Some(from) = from.as_ref().filter(|from| name != TRUST && (from.0 != shared || self.holds_yes(name, value))) else { continue };
      let lost = self.wrong.iter().filter(|one| one.file == from.0 && (one.key.is_empty() || one.key == *name)).map(|one| one.rank).max();
      // The value to which he said yes holds on while another one waits.
      let lost = lost.or_else(|| (from.0 == shared && self.waits_for(name)).then_some(Layer::Project));
      if let Some(rank) = lost && let Ok(one) = self.setting(name) && one.fits(value).is_ok() {
        self.give(one, value.clone(), (from.clone(), rank));
      }
    }
  }

  /// Put the kits in the order of the person, which is also that of the models that they name for each list.
  fn order(&mut self) {
    let order: Vec<String> = self.value("order").and_then(|order| Vec::deserialize(order).ok()).unwrap_or_default();
    self.kits.sort_by_key(|kit| order.iter().position(|name| *name == kit.name).unwrap_or(usize::MAX));
    for (at, (list, ..)) in LISTS.iter().enumerate() {
      let named: Vec<&String> = self.running().filter_map(|kit| kit.lists.get(at)).filter(|model| !model.is_empty()).collect();
      let named = json!(named);
      if let Some(key) = self.keys.iter_mut().find(|key| key.one.key == *list) {
        if key.from.is_none() { key.value.clone_from(&named) }
        key.one.default = named;
      }
    }
  }

  pub(crate) fn again(&self, known: &Known) -> Self {
    Self::read(self.shipped.clone(), self.places.clone(), Some(self), known)
  }

  fn long(&self, path: &str) -> PathBuf {
    let home = &self.places.home;
    if path == "~" { home.clone() } else { path.strip_prefix("~/").map_or_else(|| PathBuf::from(path), |rest| home.join(rest)) }
  }

  /// How near a part for some folder is to this one, or nothing when it is for others. What is for both a worktree and its repository gives way
  /// to what is for the repository, and that to what is for the worktree alone. Of two such the longer path wins.
  fn covers(&self, part: &str) -> Option<(bool, bool, usize)> {
    let part = self.long(part);
    let (here, there) = (self.places.folder.starts_with(&part), self.origin.as_ref().is_some_and(|one| one.starts_with(&part)));
    (here || there).then(|| (!there, !here, part.as_os_str().len()))
  }

  /// The file of the project.
  fn shared(&self) -> PathBuf {
    self.places.folder.join(".furb/furb.toml")
  }

  fn refuse(&mut self, (file, line, rank): (String, usize, Layer), key: &str, why: String) {
    // What else was wrong in the last whole text of a torn file stands at other lines by now.
    if self.wrong.iter().any(|one| one.key.is_empty() && one.file == file) { return }
    let newer = (rank == Layer::Project).then_some(key).and_then(|key| self.newer(key));
    self.wrong.push(Wrong { file, line, key: key.to_owned(), unknown: newer.is_some(), why: newer.unwrap_or(why), rank });
  }

  /// What a file says, or nothing when it is absent or cannot be read, and then what is wrong names it.
  fn parsed(&mut self, path: &Path, rank: Layer) -> Option<Source> {
    self.stamps.push((path.to_owned(), stamp(path)));
    let file = self.places.short(path);
    let (line, why) = match fs::read_to_string(path) {
      Err(why) if why.kind() == io::ErrorKind::NotFound => return None,
      Err(why) => (0, why.to_string()),
      Ok(text) => match Document::parse(text.clone()) {
        Ok(doc) => return Some(Source { file, doc }),
        Err(why) => torn(&text, &why),
      },
    };
    let why = if line == 0 { why } else { format!("this is no TOML, so all that this file gave before stays: {why}") };
    self.refuse((file.clone(), line, rank), "", why);
    // A session that begins now knows no older value, so the last whole text of the file says them.
    let whole = fs::read_to_string(self.whole(path)).ok()?;
    Some(Source { file, doc: Document::parse(whole).ok()? })
  }

  /// Where furb keeps the last text of a file of settings that was TOML.
  fn whole(&self, path: &Path) -> PathBuf {
    self.shipped.home.join("whole").join(files::digest(path.as_os_str().as_encoded_bytes()))
  }

  /// Find each kit. One whose `kit.toml` is wrong stays as it was.
  fn find(&mut self, old: Option<&Self>) {
    let mut kits = BTreeMap::new();
    // The folder of an agent has its name, so `kits` alone would be that of an agent, and a kit `log` right below would be taken for a log.
    let session = self.shipped.own.parent().map(|folder| folder.join(".furb/kits"));
    let shared = self.places.folder.join(".furb/kits");
    for place in session.into_iter().chain([shared.clone(), self.shipped.home.join("kits"), self.shipped.root.join("kits")]) {
      self.stamps.push((place.clone(), stamp(&place)));
      let before: Vec<&Kit> = old.into_iter().flat_map(|old| &old.kits).filter(|kit| kit.folder.parent() == Some(&place)).collect();
      // A person takes away kits of his own. Those of furb go with the folder of its build, which is no wish of anybody.
      let lost = !before.is_empty() && place == self.shipped.root.join("kits");
      let all = match fs::read_dir(&place) {
        Err(why) if lost || why.kind() != io::ErrorKind::NotFound => {
          self.refuse((self.places.short(&place), 0, Layer::Default), "", format!("no kit in it can be found, so those of before stay: {why}"));
          for kit in &before {
            kits.entry(kit.name.clone()).or_insert_with(|| (*kit).clone());
          }
          None
        }
        all => all.ok(),
      };
      for one in all.into_iter().flatten().flatten() {
        let (folder, Ok(name)) = (one.path(), one.file_name().into_string()) else { continue };
        let path = folder.join("kit.toml");
        // Beside the kits stand files that are none, such as an AGENTS.md.
        if kits.contains_key(&name) || folder.is_file() {
          continue;
        }
        let of = |source: &Source| Kit::of(&name, &folder, source.doc.as_item());
        if place == shared && path.exists() && !self.lets_kit(&name, &folder, |all| of(&all.parsed(&path, Layer::Default)?).ok()) {
          continue;
        }
        let read = self.parsed(&path, Layer::Default).map(|source| of(&source).map_err(|why| (source.file, why)));
        let kit = match read {
          Some(Ok(kit)) => Some(kit),
          Some(Err((file, why))) => { self.refuse((file, 1, Layer::Default), "", why); None }
          None => None,
        };
        let kit = kit.or_else(|| old.filter(|_| path.exists())?.kits.iter().find(|kit| kit.folder == folder).cloned());
        let code = folder.join("agent.py");
        if kit.is_none() && path.exists() && let Some(last) = self.wrong.last_mut() {
          last.why = format!("{}. The kit {name} is left out until then", last.why);
        } else if kit.is_none() && !lost && code.exists() {
          self.refuse((self.places.short(&path), 0, Layer::Default), "", format!("it is not there, so {name} is no kit yet. A line such as `about = \"What it gives\"` makes it one"));
        }
        if let Some(kit) = &kit && kit.program.is_empty() && ["agent.py", "window.py", "skills"].iter().all(|one| !folder.join(one).exists()) {
          self.stamps.push((code.clone(), stamp(&code)));
          self.refuse((self.places.short(&code), 0, Layer::Default), "", format!("it is not there, so the kit {name} does nothing until it is"));
        }
        if kit.is_some() && let Err(why) = fs::read_to_string(&code) && why.kind() != io::ErrorKind::NotFound {
          self.stamps.push((code.clone(), stamp(&code)));
          self.refuse((self.places.short(&code), 0, Layer::Default), "", format!("the kit {name} is left out until this file can be read: {why}"));
          continue;
        }
        kits.extend(kit.map(|kit| (name, kit)));
      }
      if place == self.shipped.root.join("kits") {
        self.missed(&place, &mut kits, old);
      }
    }
    self.kits = kits.into_values().collect();
  }

  /// The kits of the build that stood at the last look and stand no more. A folder that is being deleted loses one kit after the other, so one that
  /// is gone counts only at the second look, while the others still stand. Then a line names it until it is back or the next start, since nobody
  /// turned it off and what an agent does with it fails.
  fn missed(&mut self, place: &Path, kits: &mut BTreeMap<String, Kit>, old: Option<&Self>) {
    let Some(old) = old else { return };
    let mut gone = Vec::new();
    for kit in old.kits.iter().filter(|kit| kit.folder.parent() == Some(place)) {
      let path = kit.folder.join("kit.toml");
      if path.exists() || kits.contains_key(&kit.name) {
        continue;
      }
      if old.leaving.contains(&kit.name) {
        gone.push((kit.name.clone(), path));
      } else {
        self.leaving.push(kit.name.clone());
        self.stamps.push((kit.folder.clone(), stamp(place)));  // no folder has the mark of another one, so the next look reads all again
        kits.insert(kit.name.clone(), kit.clone());
      }
    }
    gone.extend(old.gone.iter().filter(|(name, path)| !kits.contains_key(name) && path.starts_with(place) && !path.exists()).cloned());
    for (name, path) in &gone {
      self.refuse((self.places.short(path), 0, Layer::Default), "", format!("it is gone, so the kit {name} is off. It comes back with this file"));
    }
    self.gone = gone;
  }

  /// Take each value that a table gives. `head` is the start of its keys, and `rank` its place among the tables.
  fn walk(&mut self, source: &Source, table: &dyn TableLike, (head, rank): (&str, Layer)) {
    let apart = |name: &str| head.is_empty() && (name == "models" || (rank, name) == (Layer::Mine, "project"));
    for (name, item) in table.iter().filter(|(name, one)| !apart(name) || !one.is_table_like()) {
      let key = if head == "models." { format!("models.\"{name}\"") } else { format!("{head}{name}") };
      let under = format!("{key}.");
      let plain = modeled(&under).map_or(under.as_str(), |(_, plain)| plain);
      let more = key == "models" || self.keys.iter().map(|one| &one.one).chain(self.brought().flat_map(|kit| &kit.settings)).any(|one| one.key.starts_with(plain));
      if let Some(table) = item.as_table_like().filter(|_| more) {
        self.walk(source, table, (&under, rank));
        continue;
      }
      let (line, value) = (source.line(table, name), given::<Value>(Some(item)));
      if key == TRUST {
        // His parts are read before all else, and tell there what is wrong.
        if !matches!(rank, Layer::Part(_)) {
          self.refuse((source.file.clone(), line, rank), TRUST, ELSEWHERE.to_owned());
        }
        continue;
      }
      if rank == Layer::Project && value.as_ref().is_ok_and(|value| !self.lets(&key, value, (&source.file, line))) {
        continue;
      }
      let fits = |one: Setting| value.and_then(|value| one.fits(&value).map(|()| (one, value)));
      match self.setting(&key).and_then(fits) {
        Ok((one, value)) => self.give(one, value, ((source.file.clone(), line), rank)),
        Err(why) => self.refuse((source.file.clone(), line, rank), &key, why),
      }
    }
  }

  fn give(&mut self, one: Setting, value: Value, (from, rank): ((String, usize), Layer)) {
    let key = Key { one, value, from: Some(from), rank, turned: None };
    match self.keys.iter_mut().find(|old| old.one.key == key.one.key) {
      Some(old) if old.rank > rank => {}
      Some(old) => *old = key,
      None => self.keys.push(key),
    }
  }

  /// A kit and those that it needs go together. What a person turned off stays off, and so does each kit that cannot run without it. Only then does
  /// what is left bring all that it needs, so nothing comes for a kit that does not run.
  fn join(&mut self) {
    let kits: Vec<(String, Vec<String>)> = self.kits.iter().map(|kit| (kit.name.clone(), kit.needs.clone())).collect();
    let needs = || kits.iter().flat_map(|(name, needs)| needs.iter().map(move |need| (name, need)));
    let mut off: BTreeSet<&String> = kits.iter().map(|(name, _)| name).filter(|name| !self.runs(name) && self.turned(name).is_some_and(|key| key.from.is_some())).collect();
    while let Some((name, need)) = needs().find(|(name, need)| !off.contains(name) && (off.contains(need) || self.kit(need).is_none())) {
      let state = if self.kit(need).is_some() { "off" } else { "not there" };
      if self.runs(name) && self.kit(need).is_none() && let Some(kit) = self.kit(name) {
        let file = self.places.short(&kit.folder.join("kit.toml"));
        self.refuse((file, 1, Layer::Default), "", format!("the kit {name} is off, since it needs {need}, which is not there. It comes once {need} does, and `kits.{name}.on = false` ends this line"));
      }
      self.turn(name, false, format!("off, since it needs {need}, which is {state}"));
      off.insert(name);
    }
    while let Some((name, need)) = needs().find(|(name, need)| self.runs(name) && !self.runs(need)) {
      self.turn(need, true, format!("on, since {name} needs it"));
    }
  }

  fn turn(&mut self, kit: &str, to: bool, why: String) {
    if let Some(key) = self.keys.iter_mut().find(|key| key.one.key == on(kit)) {
      key.turned = Some((json!(to), why));
    }
  }
}

/// Asking.
impl Config {
  fn key(&self, key: &str) -> Option<&Key> {
    self.keys.iter().find(|one| one.one.key == key)
  }

  fn value(&self, key: &str) -> Option<&Value> {
    self.key(key).map(Key::holds)
  }

  /// The model of the session. A list is looked at with no program asked, since this holds a start.
  pub(crate) fn model(&self) -> String { self.real(self.value("model").and_then(Value::as_str).unwrap_or_default(), &|_: &Kit, _: &Value| Value::Null) }

  /// The models of a list, when this is the name of one.
  fn list(&self, name: &str) -> Option<impl Iterator<Item = &str> + Clone> {
    let (list, ..) = LISTS.iter().find(|(list, ..)| *list == name)?;
    Some(self.value(list).and_then(Value::as_array).into_iter().flatten().filter_map(Value::as_str))
  }

  /// The model that a name stands for: itself, or the first of a list that answers now. With none the work goes on with the model of the session.
  pub(crate) fn real(&self, name: &str, ask: &impl Fn(&Kit, &Value) -> Value) -> String {
    let Some(mut list) = self.list(name) else { return name.to_owned() };
    let first = list.find(|model| self.takes(model).is_ok_and(|kit| self.ready(kit, Some(model), ask)));
    let own = || self.value("model").and_then(Value::as_str).filter(|model| self.list(model).is_none()).unwrap_or(MODEL);
    first.unwrap_or_else(own).to_owned()
  }

  /// Whether a kit answers now for a model of its own, or with none named for any of them.
  fn ready(&self, kit: &Kit, model: Option<&str>, ask: &impl Fn(&Kit, &Value) -> Value) -> bool {
    let all = self.offers(kit, ask);
    let is = |one: &&Value| model.is_none_or(|model| one.get("name").and_then(Value::as_str).is_some_and(|name| names(name, model)));
    // The first pattern that names a model says it.
    all.iter().filter(is).take(model.map_or(usize::MAX, |_| 1)).any(|one| one.get("ready") == Some(&json!(true)))
  }

  pub(crate) fn close(&self) -> f64 {
    self.value("close").and_then(Value::as_f64).unwrap_or(CLOSE)
  }

  pub(crate) fn memory(&self) -> f64 {
    self.value("memory").and_then(Value::as_f64).unwrap_or(HALF) / 100.0
  }

  pub(crate) fn windows(&self, taken: &BTreeSet<String>) -> impl Iterator<Item = (&str, PathBuf)> {
    let more = taken.iter().filter(|name| !self.runs(name)).filter_map(|name| self.wanted(name).ok());
    self.running().chain(more).map(|kit| (kit.name.as_str(), kit.folder.join("window.py")))
  }

  /// The setting that turns a kit on. Each reply and each turn looks here, so it makes no text of the key.
  fn turned(&self, kit: &str) -> Option<&Key> {
    self.keys.iter().find(|one| one.one.key.strip_prefix("kits.").and_then(|key| key.strip_suffix(".on")) == Some(kit))
  }

  pub(crate) fn runs(&self, kit: &str) -> bool {
    self.turned(kit).is_some_and(|key| *key.holds() == true)
  }

  pub(crate) fn kit(&self, name: &str) -> Option<&Kit> {
    self.kits.iter().find(|kit| kit.name == name)
  }

  pub(crate) fn running(&self) -> impl Iterator<Item = &Kit> {
    self.kits.iter().filter(|kit| self.runs(&kit.name))
  }

  /// The setting that a key names, by its whole name, or why there is none.
  fn setting(&self, key: &str) -> Outcome<Setting> {
    let find = |key: &str| self.key(key).map(|key| key.one.clone()).ok_or_else(|| self.unknown(key));
    let Some((pattern, plain)) = modeled(key) else { return find(key) };
    let models: Vec<String> = self.kits.iter().flat_map(|kit| self.answered(kit)).collect();
    if self.list(pattern).is_none() && !models.iter().any(|model| meets(pattern, model)) {
      return Err(format!("no kit answers for a model such as {}", other(pattern, &models)));
    }
    let one = find(plain)?;
    if !plain.starts_with("kits.") || self.kits.iter().any(|kit| on(&kit.name) == plain) {
      return Err(format!("{plain} counts for all models: only what a kit does can differ from one to another"));
    }
    Ok(Setting { key: format!("models.\"{pattern}\".{plain}"), ..one })
  }

  fn unknown(&self, key: &str) -> String {
    match self.waiting(key) {
      Some(name) => format!("the kit {name} came with this folder, and is as if it were not there until a person says yes to it: he types /config trust yes himself"),
      None => self.unnamed(key, ["", ""]),
    }
  }

  /// Why a key of the project counts for nothing, when a newer furb can know it. What begins the name of a setting is a table and holds no value.
  fn newer(&self, key: &str) -> Option<String> {
    let key = modeled(key).map_or(key, |(_, plain)| plain);
    let begins = |one: &Key| one.one.key.strip_prefix(key).is_some_and(|rest| rest.is_empty() || rest.starts_with('.'));
    let new = !["", "models", "project"].contains(&key) && self.waiting(key).is_none() && !self.keys.iter().any(begins);
    new.then(|| self.unnamed(key, [" of this furb", ", and a newer one may"]))
  }

  /// The kit of a key, when it waits for a yes.
  fn waiting<'a>(&self, key: &'a str) -> Option<&'a str> {
    kit_of(key).filter(|name| self.kit(name).is_none() && self.waits_for(&format!("kit {name}")))
  }

  fn unnamed(&self, key: &str, [here, more]: [&str; 2]) -> String {
    match kit_of(key).filter(|name| self.kit(name).is_none()) {
      Some(name) => format!("no kit{here} has the name {name}{more}{}", near(name, self.kits.iter().map(|kit| kit.name.as_str()))),
      None => format!("no setting{here} has the name {key}{more}{}", near(key, self.keys.iter().map(|one| one.one.key.as_str()))),
    }
  }

  /// The models that a kit answers for: those that its manifest names, and those of the services that its settings name.
  fn answered(&self, kit: &Kit) -> Vec<String> {
    let named = self.services(kit).map(|name| format!("{name}/*")).filter(|one| !kit.models.contains(one));
    kit.models.iter().cloned().chain(named).collect()
  }

  /// The services that the settings of a kit name.
  fn services(&self, kit: &Kit) -> impl Iterator<Item = &str> {
    self.value(&kit.names).and_then(Value::as_array).into_iter().flatten().filter_map(|one| one.get("name")?.as_str())
  }

  fn answers(&self, kit: &Kit, model: &str) -> bool {
    kit.models.iter().any(|one| names(one, model)) || self.services(kit).any(|name| model.strip_prefix(name).is_some_and(|rest| rest.starts_with('/')))
  }

  /// The first kit that is on and answers for a model, whatever its effort, or how one comes that does.
  fn answering(&self, model: &str) -> Outcome<&Kit> {
    self.running().find(|kit| self.answers(kit, model)).ok_or_else(|| {
      let models: Vec<String> = self.running().flat_map(|kit| self.answered(kit)).collect();
      let off = || self.kits.iter().filter(|kit| !self.runs(&kit.name) && !self.answered(kit).is_empty());
      if let Some((kit, (_, why))) = self.brought().find(|kit| self.answers(kit, model)).zip(self.waits()) {
        return format!("the kit {} answers for the model {model}, and it does not count yet: {why}", kit.name);
      }
      let one = off().find(|kit| self.answers(kit, model)).or_else(|| off().next().filter(|_| models.is_empty()));
      // Where one that is off has this very model, a list of the others hides what helps.
      let known = if one.is_some() || models.is_empty() { String::from(model) } else { other(model, &models) };
      let way = one.map_or(String::new(), |kit| {
        let key = on(&kit.name);
        format!(". Turn one on: /config {key} true, or `furb config {key} true` in a terminal")
      });
      format!("no kit that is on answers for the model {known}{way}")
    })
  }

  pub(crate) fn effort(&self, model: &str, level: &str) -> Outcome<String> {
    let kit = self.answering(model)?;
    let (name, _) = split(kit, model);
    if level == "default" { return Ok(name.to_owned()) }
    fits(kit, name, level).map(|()| format!("{name}/{level}"))
  }

  pub(crate) fn takes(&self, model: &str) -> Outcome<&Kit> {
    let kit = self.answering(model)?;
    let whole = |name: &str| self.answered(kit).iter().any(|one| one == name || one.ends_with('*') && names(one, name));
    match split(kit, model) {
      (name, Some(level)) => fits(kit, name, level)?,
      (name, None) if whole(name) => {}
      (name, None) => if let Some((name, level)) = name.rsplit_once('/') && !efforts(kit, name).is_empty() { fits(kit, name, level)? },
    }
    Ok(kit)
  }

  /// Why a kit cannot answer with this value of a setting.
  fn lacks(&self, Key { one, value, .. }: &Key) -> Option<String> {
    let word = |name: &str| value.get(name).and_then(Value::as_str);
    if value.is_null() {
      return Some(format!("{} has no value", one.key));
    }
    if let Some(name) = word("env").filter(|name| env::var_os(name).is_none_or(|value| value.is_empty())) {
      return Some(format!("{}: the variable {name} is not set", one.key));
    }
    word("file").filter(|path| !self.long(path).exists()).map(|path| format!("{}: no file stands at {path}", one.key))
  }

  pub(crate) fn models(&self, ask: impl Fn(&Kit, &Value) -> Value) -> Value {
    let all: Vec<Value> = self.running().flat_map(|kit| self.offers(kit, &ask)).collect();
    // A list is a name as each other one, and has the model for which it stands now.
    // A list reads what its kit just said, so no program is asked twice.
    let ask = |kit: &Kit, _: &Value| all.iter().filter(|one| one.get("kit").and_then(Value::as_str) == Some(&kit.name)).filter_map(|one| Some((one.get("name")?.as_str()?, one.clone()))).collect();
    let list = |(name, ..): &(&str, &str, &str)| self.list(name)?.next().map(|_| json!({"name": name, "kit": "furb", "efforts": [], "ready": true, "why": null, "who": null, "has": {self.real(name, &ask): 0}}));
    LISTS.iter().filter_map(list).chain(all.iter().cloned()).collect()
  }

  /// The models of one kit, each with whether it answers now.
  fn offers(&self, kit: &Kit, ask: &impl Fn(&Kit, &Value) -> Value) -> Vec<Value> {
    let (head, models) = (format!("kits.{}.", kit.name), self.answered(kit));
    let lacks = self.keys.iter().filter(|key| key.one.key.starts_with(&head)).find_map(|key| self.lacks(key));
    let about = || json!({"models": models, "settings": self.given(kit, "")});
    let asked = if kit.words.contains(&"who") && lacks.is_none() { ask(kit, &about()) } else { Value::Null };
    let one = |name: String| {
      let said = |what: &str| asked.get(&name)?.get(what)?.as_str();
      let why = lacks.as_deref().or_else(|| said("why"));
      let has = asked.get(&name).and_then(|one| one.get("has"));
      json!({"name": name, "kit": kit.name, "efforts": efforts(kit, &name), "ready": why.is_none(), "why": why, "who": said("who"), "has": has})
    };
    models.into_iter().map(one).collect()
  }

  pub(crate) fn wanted(&self, name: &str) -> Outcome<&Kit> {
    let kit = self.kit(name).ok_or_else(|| self.unknown(&on(name)))?;
    match self.turned(name) {
      Some(Key { turned: Some((Value::Bool(false), why)), .. }) => Err(format!("the kit {name} is {why}")),
      Some(Key { value: Value::Bool(false), from: Some((file, line)), turned: None, .. }) => Err(format!("the kit {name} is turned off in {file}:{line}")),
      _ => Ok(kit),
    }
  }

  /// A kit that an agent asks for, after all those that it needs.
  pub(crate) fn needed(&self, name: &str) -> Outcome<Vec<&Kit>> {
    let (mut kits, mut at) = (vec![self.wanted(name)?], 0);
    while let Some(kit) = kits.get(at).copied() {
      for need in &kit.needs {
        // One that others need too goes further to the front.
        let need = self.wanted(need)?;
        if !kits.iter().take(at + 1).any(|kit| kit.name == need.name) {
          kits.retain(|kit| kit.name != need.name);
          kits.push(need);
        }
      }
      at += 1;
    }
    kits.reverse();
    Ok(kits)
  }

  /// A kit in the folder of a session was made by an agent. It starts a program only once the person turned it on himself, in the part of his own
  /// file for this folder. One of the project is here only since he said yes to it.
  pub(crate) fn trusts(&self, name: &str) -> Outcome<&Kit> {
    let kit = self.wanted(name)?;
    let made = self.shipped.own.parent().is_some_and(|session| kit.folder.starts_with(session.join(".furb/kits")));
    if !made || self.turned(name).is_some_and(|key| matches!(key.rank, Layer::Part(_))) {
      return Ok(kit);
    }
    Err(format!("the kit {name} was made in this session, so it starts no program on your machine until you turn it on for this folder: /config kits.{name}.on true place=here"))
  }

  pub(crate) fn given(&self, kit: &Kit, model: &str) -> Value {
    let head = format!("kits.{}.", kit.name);
    let own = kit.settings.iter().skip(1).filter_map(|one| Some((one.key.strip_prefix(&head)?.to_owned(), self.holds(&one.key, model)?.value.clone())));
    own.chain([("folder".to_owned(), json!(kit.folder))]).collect::<Map<_, _>>().into()
  }

  /// What gives the value of a setting for a model: the last file that names it, and in that file the longest pattern that names the model.
  fn holds(&self, key: &str, model: &str) -> Option<&Key> {
    let listed = |pattern: &str| self.list(pattern).is_some_and(|mut all| all.any(|one| names(self.answering(one).map_or(one, |kit| split(kit, one).0), model)));
    let fits = |one: &Key| match modeled(&one.one.key) {
      Some((pattern, plain)) => (plain == key && (names(pattern, model) || listed(pattern))).then_some(pattern.len() + 1),
      None => (one.one.key == key).then_some(0),
    };
    self.keys.iter().filter_map(|one| Some(((one.rank, fits(one)?), one))).max_by_key(|(rank, _)| *rank).map(|(_, one)| one)
  }

  pub(crate) fn stale(&self) -> bool {
    self.stamps.iter().any(|(path, was)| stamp(path) != *was)
  }
}

/// Telling.
impl Config {
  /// Each setting that differs from what the log last said of it, as an event, with that value from now on.
  pub(crate) fn changes(&self, known: &mut Known) -> Vec<(String, Value)> {
    let mut changes = Vec::new();
    let machine = Value::from(self.machine.as_str());
    let was = known.insert("machine".to_owned(), (machine.clone(), None)).map_or(Value::Null, |(was, _)| was);
    if was != machine {
      changes.push(("machine".to_owned(), json!(["set", "machine", machine, was, null, null])));
    }
    for key @ Key { one, from, .. } in &self.keys {
      // What another kit made of it is no value of that line.
      let real = (one.key == "model").then(|| json!(self.model()));
      let (value, from) = (real.as_ref().unwrap_or_else(|| key.holds()), from.as_ref().filter(|_| key.turned.is_none()));
      let (was, old) = known.insert(one.key.clone(), (value.clone(), from.cloned())).unzip();
      let was = was.unwrap_or_else(|| if modeled(&one.key).is_some() { Value::Null } else { one.default.clone() });
      // One that moved to another file is told too, since that file can break before the next start.
      if was != *value || old.flatten().zip(from).is_some_and(|(old, from)| old.0 != from.0) {
        let (file, line) = from.cloned().unzip();
        changes.push((one.key.clone(), json!(["set", one.key, value, was, file, line])));
      }
    }
    known.retain(|key, (was, _)| {
      let stays = modeled(key).is_none() || self.key(key).is_some();
      changes.extend((!stays).then(|| (key.clone(), json!(["set", key, null, was, null, null]))));
      stays
    });
    changes
  }

  /// The kits that go when this one is turned off.
  fn with(&self, kit: &str) -> Vec<String> {
    let mut with = vec![kit.to_owned()];
    while let Some(more) = self.running().find(|one| !with.contains(&one.name) && one.needs.iter().any(|need| with.contains(need))) {
      with.push(more.name.clone());
    }
    with.split_off(1)
  }

  /// As the socket gives it.
  pub(crate) fn said(&self) -> Value {
    let keys = self.keys.iter().map(|key @ Key { one, from, turned, .. }| {
      let (file, line) = from.clone().unzip();
      let fields: Vec<Value> = one.fields.iter().map(|field| json!({"key": field.key, "type": field.kind, "about": field.about})).collect();
      let with = self.kits.iter().find(|kit| on(&kit.name) == one.key).map(|kit| self.with(&kit.name));
      json!({"key": one.key, "value": key.holds(), "default": one.default, "type": one.kind, "title": one.title, "words": one.words, "about": one.about, "file": file, "line": line,
        "fields": fields, "with": with, "why": turned.as_ref().map(|(_, why)| why)})
    });
    json!({"keys": keys.collect::<Vec<_>>(), "wrong": self.wrong, "waits": self.waits})
  }

  /// A JSON Schema of `furb.toml`, by which an editor completes and checks each key as `walk` does.
  pub(crate) fn schema(&self) -> Value {
    // What each kit can be set to: all, or all but whether it is on.
    let kits = |from: usize| -> Map<String, Value> {
      let about = |kit: &Kit| kit.settings.first().map_or_else(String::new, |on| on.about.clone());
      let one = |kit: &Kit| object(&schemas(kit.settings.iter().skip(from), &format!("kits.{}.", kit.name)), &json!(false), &about(kit));
      self.kits.iter().map(|kit| (kit.name.clone(), one(kit))).collect()
    };
    let whole = |others: &Value| {
      let some = object(&[("kits".to_owned(), object(&kits(1), others, ""))].into_iter().collect(), &json!(false), "");
      let mut all = schemas(self.keys.iter().map(|key| &key.one).filter(|one| !one.key.contains('.') && one.key != TRUST), "");
      all.insert("models".to_owned(), object(&Map::new(), &some, SOME));
      all.insert("kits".to_owned(), object(&kits(0), others, ""));
      all
    };
    // Another folder can hold kits that this one lacks, so its part takes any name of a kit.
    let mut part = whole(&json!({"type": "object"}));
    part.extend(self.key(TRUST).map(|key| (TRUST.to_owned(), key.one.schema())));
    let part = object(&part, &json!(false), "");
    let mut all = whole(&json!(false));
    all.insert("project".to_owned(), object(&Map::new(), &part, PARTS));
    json!({"$schema": "http://json-schema.org/draft-07/schema#", "title": TITLE, "type": "object", "properties": all, "additionalProperties": false})
  }

  /// Keep the schema that the file of the person names. That file serves each folder, so no kit of a project or of a session is in it. Only an editor
  /// needs it, so its loss is told and stops nothing. A file that furb did not make stays, and `read` tells it.
  pub(crate) fn kept(mut self) -> Self {
    for path in [self.shipped.mine.clone(), self.shared()] {
      let (whole, Ok(text)) = (self.whole(&path), fs::read_to_string(&path)) else { continue };
      if Document::parse(text.as_str()).is_err() || fs::read_to_string(&whole).is_ok_and(|old| old == text) { continue }
      let made = whole.parent().map_or(Ok(()), fs::create_dir_all);
      if let Err(why) = made.and_then(|()| files::replace(&whole, text.as_bytes())) {
        self.refuse((self.places.short(&whole), 0, Layer::Default), "", why.to_string());
      }
    }
    let nowhere = Places { folder: self.shipped.home.clone(), ..self.places.clone() };
    let schema = format!("{:#}\n", Self::read(Shipped { own: PathBuf::new(), ..self.shipped.clone() }, nowhere, None, &Known::new()).schema());
    let path = self.shipped.home.join(SCHEMA);
    let stands = !ours(&path) || fs::read_to_string(&path).is_ok_and(|old| old == schema);
    if !stands && let Err(why) = files::replace(&path, schema.as_bytes()) {
      self.refuse((self.places.short(&path), 0, Layer::Default), "", why.to_string());
    }
    self
  }

  /// Each setting for a person, or one of them, and what is wrong, a line for each.
  pub(crate) fn told(&self, which: &str) -> Outcome<String> {
    let mut told = String::new();
    let which = &self.setting(which).map_or_else(|_| which.to_owned(), |one| one.key);
    let within = |key: &str| which.is_empty() || key == which || key.strip_prefix(which.as_str()).is_some_and(|rest| rest.starts_with('.'));
    let some = |one: &&Key| within(&one.one.key) || modeled(&one.one.key).is_some_and(|(_, plain)| within(plain));
    for key @ Key { one, .. } in self.keys.iter().filter(some) {
      let value = key.holds();
      let about = if one.key == *which { one.about.as_str() } else { one.about.lines().next().unwrap_or_default() };
      let default = if one.default == *value { String::new() } else { format!(", by default {}", written(&one.default)) };
      let source = key.source().unwrap_or_else(|| "default".to_owned());
      let _written = writeln!(told, "{} = {}  ({source})\n    {about}\n    {}{default}", one.key, written(value), one.kind);
    }
    if told.is_empty() {
      return modeled(which).filter(|_| self.setting(which).is_ok()).map_or_else(|| Err(self.unknown(which)), |(_, plain)| self.told(plain));
    }
    if which == TRUST {
      told += &self.told_waits();
      told += "What a kit finds in this folder and would start, such as a server, is asked for in the session where that kit runs.\n";
    }
    for Wrong { file, line, key, why, .. } in &self.wrong {
      let _written = writeln!(told, "{}", trust::escaped(&format!("{file}:{line}: {key}{}{why}", if key.is_empty() { "" } else { ": " })));
    }
    Ok(told)
  }
}

/// Changing.
impl Config {
  /// What a person wants a setting to be, or why it cannot be that by the files as they are now. Nothing stands for the default.
  pub(crate) fn wants(&self, key: &str, said: &Value) -> Outcome<Option<Value>> {
    self.judged(key, said).or_else(|why| if self.stale() { self.again(&Known::new()).judged(key, said) } else { Err(why) })
  }

  fn judged(&self, key: &str, said: &Value) -> Outcome<Option<Value>> {
    let waiting = || self.brought().flat_map(|kit| &kit.settings).find(|one| one.key == key).cloned();
    let one = self.setting(key).or_else(|why| waiting().ok_or(why))?;
    if said.as_str().is_some_and(|text| text.trim() == "default") {
      return Ok(None);
    }
    if let Some(want) = said.as_str().filter(|_| key == TRUST).and_then(|word| self.meant(word.trim())) {
      return Ok((!want.is_empty()).then(|| json!(want)));
    }
    let value = said.as_str().map_or_else(|| said.clone(), |text| one.typed(text));
    one.fits(&value).map_err(|why| format!("{key}: {why}"))?;
    if key == "model" && let Some(model) = value.as_str().filter(|model| self.list(model).is_none()) { self.takes(model)?; }
    Ok(Some(value))
  }

  /// Write a setting into the file where it counts: the one that `place` names, else that of the session when it gives the value now, else
  /// yours, and there in the part of this folder when the project or that part gives the value now.
  pub(crate) fn set(&self, asked: &Wish) -> Outcome<String> {
    if asked.key == TRUST {
      return self.say(asked);
    }
    self.accept_kit(asked)?.as_ref().unwrap_or(self).place(asked)
  }

  fn place(&self, asked: &Wish) -> Outcome<String> {
    let (one, want) = (self.setting(&asked.key)?, self.wants(&asked.key, &asked.value)?);
    let (key, place, Shipped { mine, own, .. }) = (one.key.as_str(), asked.place.as_str(), &self.shipped);
    let (shared, plain) = (self.shared(), modeled(key).map_or(key, |(_, plain)| plain));
    // What gives the value now, or the value for all models while none stands for these.
    let from = [key, plain].into_iter().find_map(|key| self.key(key)?.from.as_ref()).map(|(file, _)| file.as_str());
    let path = match place {
      "" if from == Some(&self.places.short(own)) => own,
      "session" => own,
      "project" => &shared,
      "" | "mine" | "here" => mine,
      _ if place.starts_with(['~', '/']) => mine,
      _ => return Err(format!("a setting goes to mine, here, project, session or a folder such as ~/src, and not to {place}")),
    };
    let lock = self.lock()?;
    // The yes first: one to a value that stands nowhere changes nothing, and a value with no yes stands in the file of all.
    if *path == shared && let Some(value) = &want {
      self.accept_value(key, value)?;
    }
    self.change(path, |doc| {
      let parted = || doc.get("project").and_then(Item::as_table_like).into_iter().flat_map(|all| all.iter());
      let within = |item: &Item, key: &str| parts(key).iter().try_fold(item, |item, part| item.get(part)).is_some();
      let gives = |key: &str| parted().filter(|(_, item)| within(item, key)).filter_map(|(name, _)| Some((self.covers(name)?, name))).max().map(|(_, name)| name);
      let part = match place {
        "here" => Some(self.here(doc)),
        "" if path == mine => gives(key).or_else(|| gives(plain)).map(str::to_owned).or_else(|| (from == Some(&self.places.short(&shared))).then(|| self.here(doc))),
        _ => place.starts_with(['~', '/']).then(|| place.to_owned()),
      };
      put(doc, &way(part, key), want.as_ref())
    })?;
    drop(lock);
    let new = self.again(&Known::new()).kept();
    Ok(self.moved(&new, key, (want, &self.places.short(path))))
  }

  /// A furb that begins thinks with the model that the person knows. He has no file yet, so this makes it, and there he sees and changes it like each other setting.
  pub(crate) fn first(&self, ask: impl Fn(&Kit, &str, &Value) -> Value) -> Outcome<()> {
    let said = self.running().filter(|kit| kit.words.contains(&"first")).filter_map(|kit| {
      let said = ask(kit, "first", &Value::Null);
      Some((said.get("at")?.as_f64()?, kit, said))
    });
    let mut said: Vec<_> = said.collect();
    said.sort_by(|(one, ..), (other, ..)| other.total_cmp(one));
    let ready = |kit: &Kit, model: Option<&str>| self.ready(kit, model, &|kit: &Kit, about: &Value| ask(kit, "who", about));
    let model = |said: &Value| said.get("model")?.as_str().map(str::to_owned);
    // One with no model left it to that program, and then the default of furb is as good.
    let Some((model, of)) = said.iter().find(|(_, kit, said)| ready(kit, model(said).as_deref())).and_then(|(.., said)| Some((model(said)?, said.get("of")?.as_str()?))) else { return Ok(()) };
    let want = self.wants("model", &json!(model))?;
    let _lock = self.lock()?;
    let mine = &self.shipped.mine;
    if mine.try_exists().map_err(|why| format!("{}: {why}", mine.display()))? {
      return Ok(());
    }
    self.change(mine, |doc| {
      put(doc, &way(None, "model"), want.as_ref())?;
      if let Some(value) = doc.get_mut("model").and_then(Item::as_value_mut) {
        value.decor_mut().set_suffix(format!("  # as in {}", of.replace(char::is_control, " ")));
      }
      Ok(())
    })
  }

  /// The lock of all files of settings, which holds until the file that this gives is dropped.
  fn lock(&self) -> Outcome<fs::File> {
    let path = self.shipped.home.join("config.lock");
    let lock = fs::OpenOptions::new().create(true).truncate(false).write(true).open(&path);
    lock.and_then(|lock| lock.lock().map(|()| lock)).map_err(|why| format!("{}: {why}", path.display()))
  }

  /// Change a file of settings as it stands now. Hold the lock.
  fn change(&self, path: &Path, change: impl FnOnce(&mut DocumentMut) -> Outcome<()>) -> Outcome<()> {
    let fault = |why: io::Error| format!("{}: {why}", path.display());
    let (head, text) = match fs::read_to_string(path) {
      Err(why) if why.kind() == io::ErrorKind::NotFound => (if *path == self.shipped.mine { named(&self.shipped) } else { String::new() } + HEAD, String::new()),
      got => (String::new(), got.map_err(fault)?),
    };
    let mend = |(line, why)| format!("{}:{line}: mend this first: {why}", self.places.short(path));
    let mut doc: DocumentMut = text.parse().map_err(|why| mend(torn(&text, &why)))?;
    change(&mut doc).map_err(|why| format!("{}: {why}", self.places.short(path)))?;
    files::replace(path, format!("{head}{doc}").as_bytes()).map_err(fault)
  }

  /// The part of the file of the person for this folder, by the name that it has there.
  fn here(&self, doc: &DocumentMut) -> String {
    let folder = &self.places.folder;
    let parted = doc.get("project").and_then(Item::as_table_like).into_iter().flat_map(|all| all.iter());
    parted.map(|(name, _)| name).find(|name| self.long(name) == *folder).map_or_else(|| self.places.short(folder), str::to_owned)
  }

  /// The old value of a setting and the new one with its line, and each line that wins over the one that was written.
  fn moved(&self, new: &Self, key: &str, (want, file): (Option<Value>, &str)) -> String {
    let (pattern, plain) = modeled(key).unwrap_or(("", key));
    let told = |one: Option<&Key>| one.map_or_else(|| "nothing".to_owned(), |one| written(one.holds()));
    let now = new.key(key);
    let rest = if pattern.is_empty() { "the default" } else { "what counts for all models holds" };
    let source = now.and_then(Key::source).unwrap_or_else(|| format!("{rest}, as {file} no longer gives it"));
    let mut said = format!("{key} was {} and is {} ({source})", told(self.key(key)), told(now));
    if let (Some(want), Some(wins)) = (want, new.holds(plain, pattern.trim_end_matches('*'))) && want != *wins.holds() {
      let _written = write!(said, ". But {} holds, since {} wins over {file}", written(wins.holds()), wins.source().unwrap_or_default());
    }
    for one in new.keys.iter().filter(|one| pattern.is_empty() && now.is_some_and(|now| one.rank >= now.rank)) {
      if let Some((pattern, _)) = modeled(&one.one.key).filter(|(_, of)| *of == key) {
        let _written = write!(said, ". For {pattern} {} holds ({})", written(&one.value), one.source().unwrap_or_default());
      }
    }
    said
  }
}

/// Whether furb may write its schema at this path: nothing stands there, or a schema that furb made.
fn ours(path: &Path) -> bool {
  match fs::read_to_string(path) {
    Ok(text) => serde_json::from_str::<Value>(&text).is_ok_and(|schema| schema.get("title").and_then(Value::as_str) == Some(TITLE)),
    Err(why) => why.kind() == io::ErrorKind::NotFound && !path.is_symlink(),
  }
}

/// The comment by which an editor finds the schema. Its path goes from the file of the person to the home of furb, so it is the same on each
/// machine. A file that a project shares has none: no path leads from there to the home of each person who has it.
fn named(shipped: &Shipped) -> String {
  let schema = shipped.home.join(SCHEMA);
  let way = shipped.mine.ancestors().skip(1).enumerate().find_map(|(up, folder)| Some((up, schema.strip_prefix(folder).ok()?)));
  way.map_or_else(String::new, |(up, rest)| format!("#:schema {}{}\n", if up == 0 { "./".to_owned() } else { "../".repeat(up) }, rest.display()))
}

/// Put a value at its place in a file, or take it away. All else stays as it stands, each comment too.
fn put(doc: &mut DocumentMut, way: &[String], value: Option<&Value>) -> Outcome<()> {
  let Some((last, tables)) = way.split_last() else { return Ok(()) };
  let mut at: &mut dyn TableLike = doc.as_table_mut();
  for name in tables {
    if value.is_none() && !at.contains_key(name) {
      return Ok(());
    }
    let mut table = Table::new();
    table.set_implicit(true);
    at = at.entry(name).or_insert(Item::Table(table)).as_table_like_mut().ok_or_else(|| format!("{name} is no table there"))?;
  }
  let old = at.get(last).and_then(Item::as_value).map(|old| old.decor().clone());
  let Some(value) = value else { at.remove(last); return Ok(()) };
  let mut new = toml(value)?;
  if let Some(old) = old { *new.decor_mut() = old } else { at.remove(last); }
  at.insert(last, Item::Value(new));
  Ok(())
}
