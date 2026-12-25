//! config: each setting of furb and of its kits, its value, and the line that gives it. One function reads the files and gives a value, and
//! nothing else looks for a setting. A kit names its settings in its `kit.toml`, and furb names its own six in `Config::read`.
use crate::{Kit, Known, Mark, Shipped, Stamp, TRUST, Wish};
use furb_machine::files::{self, Outcome, Places};
use serde::{Deserialize as _, Serialize, de::{DeserializeOwned, IntoDeserializer as _}};
use serde_json::{Map, Value, json};
use std::{collections::{BTreeMap, BTreeSet}, env, fmt::Write as _, fs, io, os::unix::fs::MetadataExt as _, path::{Path, PathBuf}, slice, time::Duration};
use toml_edit::{Document, DocumentMut, Item, Table, TableLike, TomlError, Value as Toml, ser::ValueSerializer};
use trust::{ELSEWHERE, Thing, Trust, way};

mod trust;

const HEAD: &str = "# Your settings of furb. `furb config` lists each key with what it does.\n";
const SECRET: &str = "the place of a secret and never the secret: { file = \"~/a.key\" }, { env = \"NAME\" } or { keychain = \"service\" }";
const KINDS: &str = "text, model, number, percent, seconds, secret, yes or no, words with \" or \" between them, or list of texts, models, numbers or tables";
/// The models by what they are for. Where a model is named, the name of such a list stands for the first one of it that answers now.
const LISTS: [(&str, &str, &str); 2] = [
  ("cheap", "Models for simple tasks", "The models for small work, such as [\"haiku/low\", \"codex/gpt-6-luna\"]. Where a model is named, cheap stands for the first of them that answers now, with its effort. By default the one that each provider names"),
  ("strong", "Models for complex tasks", "The models for hard work, such as [\"opus/xhigh\"]. Where a model is named, strong stands for the first of them that answers now, with its effort. By default the one that each provider names"),
];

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
  /// The place of the table that gives it.
  rank: Layer,
}

/// Where a value stands. They are read in this order and the last one wins, and of the parts of the file of the person that are for this folder the one with the longer path.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Layer { Default, Mine, Project, Part, Own }

/// What a file says that cannot be, for one key or, with none, as a whole. Each other line of it holds.
#[derive(Clone, Debug, Serialize)]
struct Wrong {
  file: String,
  line: usize,
  key: String,
  why: String,
  /// Whether it is no mistake: a project names what this furb does not know, and a newer one may.
  unknown: bool,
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
  pub(crate) stamps: Vec<Stamp>,
  machine: String,
  /// The folder that this one is a worktree of. What the person set for that one counts here too.
  origin: Option<PathBuf>,
  trust: Trust,
  /// Whether a built program stands beside the texts of furb, or stood there before: a newer one comes in a folder of its own, so nobody changes these.
  built: bool,
  /// The `kit.toml` of each kit of the build that went while furb ran, until it is back.
  gone: Vec<PathBuf>,
  waits: BTreeMap<String, Thing>,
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

/// That of the whole workspace, which `furb --version` says too.
const VERSION: &str = env!("CARGO_PKG_VERSION");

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

/// Keep a text at a place, whole.
fn kept(path: &Path, text: &[u8]) -> Outcome<()> {
  path.parent().map_or(Ok(()), fs::create_dir_all).and_then(|()| files::replace(path, text)).map_err(|why| format!("{}: {why}", path.display()))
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

fn on(kit: &str) -> String { format!("kits.{kit}.on") }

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

pub(crate) fn lists(name: &str) -> bool { LISTS.iter().any(|(list, ..)| *list == name) }

pub(crate) fn names(pattern: &str, model: &str) -> bool {
  pattern.strip_suffix('*').map_or_else(|| model.strip_prefix(pattern).is_some_and(|rest| rest.is_empty() || rest.starts_with('/')), |head| model.starts_with(head))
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
    let known = ["text", "model", "number", "percent", "seconds", "secret", "list of texts", "list of models", "list of numbers", "list of tables"];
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
      ("text" | "model", Value::String(_)) | ("yes or no", Value::Bool(_)) => return Ok(()),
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
      ("list of texts" | "list of models", _) => ", such as [\"one\", \"two\"]",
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

  /// A value as a person types it: one of its words, a text as it stands, and all else as TOML or JSON.
  fn typed(&self, said: &str) -> Value {
    let means = |(value, words): &(&String, &String)| *value != "*" && *words == said.trim();
    let said = self.words.iter().find(means).map_or(said.trim(), |(value, _)| value);
    match (self.kind.as_str(), said) {
      ("yes or no", "yes" | "on") => json!(true),
      ("yes or no", "no" | "off") => json!(false),
      (kind, _) if !said.starts_with('"') && (matches!(kind, "text" | "model") || kind != "yes or no" && kind.contains(" or ")) => json!(said),
      _ => {
        let read = said.parse::<Toml>().ok().and_then(|one| given(Some(&Item::Value(one))).ok());
        read.or_else(|| serde_json::from_str(said).ok()).unwrap_or_else(|| json!(said))
      }
    }
  }
}

impl Key {
  /// The line that gives the value, or that the default holds.
  fn source(&self) -> String { self.from.as_ref().map_or_else(|| "default".to_owned(), |(file, line)| format!("{file}:{line}")) }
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
    if let Some(needs) = newer(file)? {
      return Err(format!("it needs furb {needs}, and this is furb {VERSION}: https://github.com/uael/furb2#install says how to get a newer one"));
    }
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
      models: given(provider("models"))?,
      names: format!("kits.{name}.{}", given::<String>(provider("names"))?),
      words: ["who", "first"].into_iter().map(|word| Ok(given::<bool>(provider(word))?.then_some(word))).filter_map(Outcome::transpose).collect::<Outcome<_>>()?,
      program,
      lists: LISTS.map(|(list, ..)| given(provider(list))).into_iter().collect::<Outcome<_>>()?,
      verbs: Vec::new(),
      efforts: provider("efforts").and_then(Item::as_table_like).into_iter().flat_map(|all| all.iter()).map(|(pattern, levels)| Ok((pattern.to_owned(), given(Some(levels))?))).collect::<Outcome<_>>()?,
      settings,
    })
  }
}

/// The furb that a kit needs, when it is newer than this one. It is asked before all else, since this one may not know what such a kit declares.
fn newer(file: &Item) -> Outcome<Option<&str>> {
  let Some(needs) = file.get("furb") else { return Ok(None) };
  let numbers = |version: &str| version.split('.').map(|one| one.parse().ok()).collect::<Option<Vec<u32>>>().filter(|all| all.len() < 4);
  let least = needs.as_str().filter(|needs| numbers(needs).is_some()).ok_or_else(|| format!("furb = {} is no version such as \"0.6\"", needs.to_string().trim()))?;
  Ok((numbers(VERSION) < numbers(least)).then_some(least))
}

/// The commands that the code of a kit gives: each function with no `_` in front, and each older name, which `COMMANDS` leads to that of now.
fn verbs(code: &str) -> Vec<String> {
  let name = |line: &str| Some(line.strip_prefix("async ").unwrap_or(line).strip_prefix("def ")?.split_once('(')?.0.to_owned());
  let own = code.lines().filter_map(name).filter(|name| !name.starts_with('_'));
  let line = code.lines().find(|line| line.starts_with("COMMANDS = ")).unwrap_or_default();
  let older = line.match_indices("\": \"/").filter_map(|(at, _)| Some(line.get(..at)?.rsplit('"').next()?.to_owned()));
  own.chain(older).collect()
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
  /// Read all. While a file is torn its last whole text counts, and while a `kit.toml` is, that kit as it stood in `old`.
  pub(crate) fn read(shipped: Shipped, places: Places, old: Option<&Self>) -> Self {
    let (origin, machine) = (origin(&places.folder), machine(&places));
    let mut all = Self { shipped, places, origin, keys: Vec::new(), kits: Vec::new(), wrong: Vec::new(), trust: Trust::default(), waits: BTreeMap::new(), gone: Vec::new(), built: old.is_some_and(|old| old.built), stamps: vec![(PathBuf::from(ZONE), stamp(Path::new(ZONE)))], machine };
    all.stamps.push((all.program(), stamp(&all.program())));
    all.built |= all.stands();
    let mine = all.parsed(&all.shipped.mine.clone(), true);
    all.trusted(mine.as_ref());
    all.find(old);
    let model = "The model that answers in a session, such as \"opus\" or \"opus/high\"".to_owned();
    let order = "The kits that come before the others, such as when two of them answer for one model".to_owned();
    let trust = "What you said yes to of all that this folder brings, each with its digest. Say yes, all or no".to_owned();
    let memory = "How much of the memory of the machine, in percent, one command may hold with all that it started, before furb ends it. A third of that while the machine is critically short".to_owned();
    let core = [("model", "Model", "model", json!(MODEL), model), ("order", "Load order of kits", "list of texts", json!([]), order), ("memory", "Memory limit per command", "percent", json!(HALF), memory), (TRUST, "Trusted project files", "list of texts", json!([]), trust)];
    let close = "How many minutes the process of a session stays once nothing runs in it, no window looks on, no timer is set and no question waits for you. Nothing is lost: your next word or window begins it again. -1 lets it stay".to_owned();
    let words = [("-1", "never"), ("0", "at once"), ("*", "* minutes")].map(|(value, word)| (value.to_owned(), word.to_owned()));
    let close = Setting { title: "Close an idle session after".to_owned(), least: -1.0, words: words.into_iter().collect(), ..Setting::new("close".to_owned(), "number", json!(CLOSE), close) };
    let lists = LISTS.map(|(key, title, about)| (key, title, "list of models", json!([]), about.to_owned()));
    let core = core.into_iter().chain(lists).map(|(key, title, kind, default, about)| Setting { title: title.to_owned(), ..Setting::new(key.to_owned(), kind, default, about) });
    let each = core.chain([close]).chain(all.kits.iter().flat_map(|kit| kit.settings.clone()));
    all.keys = each.map(|one| Key { value: one.default.clone(), one, from: None, rank: Layer::Default }).collect();

    let shared = if all.counts() { all.parsed(&all.shared(), true) } else { all.before() };
    let own = all.parsed(&all.shipped.own.clone(), true);
    if let Some(mine) = &mine { all.walk(mine, mine.doc.as_table(), ("", Layer::Mine)); }
    if let Some(shared) = &shared { all.walk(shared, shared.doc.as_table(), ("", Layer::Project)); }
    if let Some((mine, all_parts)) = mine.as_ref().and_then(|mine| Some((mine, mine.doc.get("project")?.as_table_like()?))) {
      for (path, _) in all_parts.iter().filter(|(_, part)| !part.is_table_like()) {
        all.refuse((mine.file.clone(), mine.line(all_parts, path)), "project", format!("what counts in {path} alone is a table"));
      }
      let mut here: Vec<_> = all_parts.iter().filter_map(|(path, part)| Some((all.covers(path)?, path, part.as_table_like()?))).collect();
      here.sort_by_key(|(near, ..)| *near);
      for (_, path, table) in here {
        if table.contains_key(TRUST) && !all.exact(path) {
          all.refuse((mine.file.clone(), mine.line(table, TRUST)), TRUST, ELSEWHERE.to_owned());
        }
        all.walk(mine, table, ("", Layer::Part));
      }
    }
    if let Some(own) = &own { all.walk(own, own.doc.as_table(), ("", Layer::Own)); }
    if let (Some(from), Ok(one)) = (all.trust.from.clone(), all.setting(TRUST)) {
      all.give(one, all.trust.value(), (from, Layer::Part));
    }
    if let Some((_, why)) = all.waits() {
      all.refuse((all.places.short(&all.places.folder), 0), TRUST, why);
    }
    all.order();
    all
  }

  /// Put the kits in the order of the person, which is also that of the models that they name for each list.
  fn order(&mut self) {
    let order: Vec<String> = self.value("order").and_then(|order| Vec::deserialize(order).ok()).unwrap_or_default();
    self.kits.sort_by_key(|kit| order.iter().position(|name| *name == kit.name).unwrap_or(usize::MAX));
    for (at, (list, ..)) in LISTS.iter().enumerate() {
      let named = self.running().filter_map(|kit| kit.lists.get(at)).filter(|model| !model.is_empty()).cloned().collect::<Value>();
      if let Some(key) = self.keys.iter_mut().find(|key| key.one.key == *list) {
        if key.from.is_none() { key.value.clone_from(&named) }
        key.one.default = named;
      }
    }
  }

  pub(crate) fn again(&self) -> Self { Self::read(self.shipped.clone(), self.places.clone(), Some(self)) }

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
  fn shared(&self) -> PathBuf { self.places.folder.join(".furb/furb.toml") }

  fn refuse(&mut self, (file, line): (String, usize), key: &str, why: String) {
    // What else was wrong in the last whole text of a torn file stands at other lines by now.
    if self.wrong.iter().any(|one| one.key.is_empty() && one.file == file) { return }
    let unknown = !["", TRUST].contains(&key) && file == self.places.short(&self.shared()) && self.key(key).is_none();
    self.wrong.push(Wrong { file, line, key: key.to_owned(), why, unknown });
  }

  /// What a file says, or nothing when it is absent. While it cannot be read its last whole text counts, where `keeps` has the home of furb keep
  /// one: a session can begin at that moment, and must know the rules that hold its agents. What is wrong names the file.
  fn parsed(&mut self, path: &Path, keeps: bool) -> Option<Source> {
    self.stamps.push((path.to_owned(), stamp(path)));
    let file = self.places.short(path);
    let copy = keeps.then(|| self.whole(path));
    let whole = copy.as_ref().and_then(|copy| fs::read_to_string(copy).ok());
    let (line, why) = match fs::read_to_string(path) {
      // A person deleted it, so nothing of it comes back.
      Err(why) if why.kind() == io::ErrorKind::NotFound => return copy.and_then(|copy| fs::remove_file(copy).err()).and(None),
      Err(why) => (0, why.to_string()),
      Ok(text) if text.is_empty() && whole.as_ref().is_some_and(|whole| !whole.is_empty()) => (0, "it is empty, as a full disk leaves it, so its settings of before hold. Delete it to have none".to_owned()),
      Ok(text) => match Document::parse(text.clone()) {
        Ok(doc) => {
          if let Some(copy) = copy && whole.as_ref() != Some(&text) && let Err(why) = kept(&copy, text.as_bytes()) {
            self.refuse((file.clone(), 0), "", why);
          }
          return Some(Source { file, doc });
        }
        Err(why) => torn(&text, &why),
      },
    };
    let why = if line == 0 { why } else { format!("this is no TOML, so until it is one its settings of before hold: {why}") };
    self.refuse((file.clone(), line), "", why);
    Some(Source { file, doc: Document::parse(whole?).ok()? })
  }

  /// Where the last whole text of a file of settings stands.
  fn whole(&self, path: &Path) -> PathBuf { self.shipped.home.join("whole").join(files::digest(path.as_os_str().as_encoded_bytes())) }

  fn program(&self) -> PathBuf { self.shipped.root.join("furb") }

  fn stands(&self) -> bool { self.program().is_file() }

  /// Find each kit. One whose `kit.toml` is wrong stays as it was.
  fn find(&mut self, old: Option<&Self>) {
    let mut kits = BTreeMap::new();
    // The folder of an agent has its name, so `kits` alone would be that of an agent, and a kit `log` right below would be taken for a log.
    let session = self.shipped.own.parent().map(|folder| folder.join(".furb/kits"));
    let shared = self.counts().then(|| self.places.folder.join(".furb/kits"));
    for place in session.into_iter().chain(shared).chain([self.shipped.home.join("kits"), self.shipped.root.join("kits")]) {
      self.stamps.push((place.clone(), stamp(&place)));
      let before: Vec<&Kit> = old.into_iter().flat_map(|old| &old.kits).filter(|kit| kit.folder.parent() == Some(&place)).collect();
      // A person takes away kits of his own. Those of furb go with the folder of its build, which is no wish of anybody.
      let lost = !before.is_empty() && place == self.shipped.root.join("kits");
      // Who deletes that folder takes one file after the other, so once its program is gone no part of it counts.
      let all = match if lost && self.built && !self.stands() { Err(io::ErrorKind::NotFound.into()) } else { fs::read_dir(&place) } {
        Err(why) if lost || why.kind() != io::ErrorKind::NotFound => {
          self.refuse((self.places.short(&place), 0), "", format!("no kit in it can be found, so those of before stay: {why}"));
          for kit in &before {
            kits.entry(kit.name.clone()).or_insert_with(|| (*kit).clone());
          }
          None
        }
        all => all.ok(),
      };
      if let Some(old) = old.filter(|_| all.is_some() && place == self.shipped.root.join("kits")) {
        // Nobody turned it off, and what an agent does with it fails.
        for path in before.iter().map(|kit| kit.folder.join("kit.toml")).chain(old.gone.iter().cloned()).filter(|path| !path.exists()) {
          let name = path.parent().and_then(Path::file_name).unwrap_or_default().display();
          self.refuse((self.places.short(&path), 0), "", format!("it is gone, so the kit {name} is off. It comes back with this file"));
          self.gone.push(path);
        }
      }
      for one in all.into_iter().flatten().flatten() {
        let (folder, Ok(name)) = (one.path(), one.file_name().into_string()) else { continue };
        let path = folder.join("kit.toml");
        // Beside the kits stand files that are none, such as an AGENTS.md.
        if kits.contains_key(&name) || folder.is_file() {
          continue;
        }
        let of = |source: &Source| Kit::of(&name, &folder, source.doc.as_item());
        let source = self.parsed(&path, false);
        // The code beside it is for that furb too, so what stood here before does not go on with it.
        let late = source.as_ref().is_some_and(|source| matches!(newer(source.doc.as_item()), Ok(Some(_))));
        let read = source.map(|source| of(&source).map_err(|why| (source.file, why)));
        let kit = read.and_then(|kit| kit.map_err(|(file, why)| self.refuse((file, 1), "", why)).ok());
        let kit = kit.or_else(|| old.filter(|_| path.exists() && !late)?.kits.iter().find(|kit| kit.folder == folder).cloned());
        let code = folder.join("agent.py");
        if kit.is_none() && path.exists() && let Some(last) = self.wrong.last_mut() {
          last.why = format!("{}. The kit {name} is left out until then", last.why);
        } else if kit.is_none() && !lost && code.exists() {
          self.refuse((self.places.short(&path), 0), "", format!("it is not there, so {name} is no kit yet. A line such as `about = \"What it gives\"` makes it one"));
        }
        let text = fs::read_to_string(&code);
        if kit.is_some() && text.is_err() { self.stamps.push((code.clone(), stamp(&code))) }
        // Another kit can read what one declares, so a kit of settings alone does something.
        if let Some(kit) = &kit && kit.program.is_empty() && kit.settings.len() == 1 && ["agent.py", "window.py", "skills"].iter().all(|one| !folder.join(one).exists()) {
          self.refuse((self.places.short(&code), 0), "", format!("it is not there, so the kit {name} does nothing until it is"));
        }
        if kit.is_some() && let Err(why) = &text && why.kind() != io::ErrorKind::NotFound {
          self.refuse((self.places.short(&code), 0), "", format!("the kit {name} is left out until this file can be read: {why}"));
          continue;
        }
        kits.extend(kit.map(|kit| (name, Kit { verbs: verbs(&text.unwrap_or_default()), ..kit })));
      }
    }
    self.kits = kits.into_values().collect();
  }

  /// Take each value that a table gives. `head` is the start of its keys, and `rank` its place among the tables.
  fn walk(&mut self, source: &Source, table: &dyn TableLike, (head, rank): (&str, Layer)) {
    let apart = |name: &str| (head, rank, name) == ("", Layer::Mine, "project");
    for (name, item) in table.iter().filter(|(name, one)| !apart(name) || !one.is_table_like()) {
      let key = format!("{head}{name}");
      let under = format!("{key}.");
      let more = self.keys.iter().any(|one| one.one.key.starts_with(&under));
      if let Some(table) = item.as_table_like().filter(|table| more || table.is_empty()) {
        self.walk(source, table, (&under, rank));
        continue;
      }
      let (line, value) = (source.line(table, name), given::<Value>(Some(item)));
      if key == TRUST {
        // His parts are read before all else, and tell there what is wrong.
        if rank != Layer::Part {
          self.refuse((source.file.clone(), line), TRUST, ELSEWHERE.to_owned());
        }
        continue;
      }
      let fits = |one: Setting| value.and_then(|value| one.fits(&value).map(|()| (one, value)));
      match self.setting(&key).and_then(fits) {
        Ok((one, value)) => self.give(one, value, ((source.file.clone(), line), rank)),
        Err(why) => self.refuse((source.file.clone(), line), &key, why),
      }
    }
  }

  fn give(&mut self, one: Setting, value: Value, (from, rank): ((String, usize), Layer)) {
    let key = Key { one, value, from: Some(from), rank };
    if let Some(old) = self.keys.iter_mut().find(|old| old.one.key == key.one.key) { *old = key }
  }
}

/// Asking.
impl Config {
  fn key(&self, key: &str) -> Option<&Key> { self.keys.iter().find(|one| one.one.key == key) }

  fn value(&self, key: &str) -> Option<&Value> { self.key(key).map(|one| &one.value) }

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
  fn turns(&self, kit: &str) -> Option<&Key> {
    self.keys.iter().find(|one| one.one.key.strip_prefix("kits.").and_then(|key| key.strip_suffix(".on")) == Some(kit))
  }

  pub(crate) fn runs(&self, kit: &str) -> bool { self.turns(kit).is_some_and(|key| key.value == true) }

  pub(crate) fn kit(&self, name: &str) -> Option<&Kit> { self.kits.iter().find(|kit| kit.name == name) }

  pub(crate) fn asleep(&self, command: &str) -> Option<&str> {
    let (of, verb) = command.split_once(':').map_or((None, command), |(of, verb)| (Some(of), verb));
    let gives = |kit: &&Kit| !self.runs(&kit.name) && of.is_none_or(|of| of == kit.name) && kit.verbs.iter().any(|one| one == verb);
    self.kits.iter().find(gives).map(|kit| kit.name.as_str())
  }

  pub(crate) fn running(&self) -> impl Iterator<Item = &Kit> {
    self.kits.iter().filter(|kit| self.runs(&kit.name))
  }

  /// The setting that a key names, by its whole name, or why there is none.
  fn setting(&self, key: &str) -> Outcome<Setting> {
    self.key(key).map(|key| key.one.clone()).ok_or_else(|| self.unknown(key))
  }

  fn unknown(&self, key: &str) -> String {
    match (self.waiting(key), kit_of(key).filter(|name| self.kit(name).is_none())) {
      (Some(name), _) => format!("the kit {name} came with this folder, and is as if it were not there until a person says yes to it: he types /config trust yes himself"),
      (None, Some(name)) => format!("no kit has the name {name}{}", near(name, self.kits.iter().map(|kit| kit.name.as_str()))),
      (None, None) => format!("no setting has the name {key}{}", near(key, self.keys.iter().map(|one| one.one.key.as_str()))),
    }
  }

  /// The kit of a key, when it waits for a yes.
  fn waiting<'a>(&self, key: &'a str) -> Option<&'a str> {
    kit_of(key).filter(|name| !self.counts() && self.kit(name).is_none() && self.places.folder.join(".furb/kits").join(name).exists())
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
      let one = off().find(|kit| self.answers(kit, model)).or_else(|| off().next().filter(|_| models.is_empty()));
      // Where one that is off has this very model, a list of the others hides what helps.
      let known = if one.is_some() || models.is_empty() { String::from(model) } else { other(model, &models) };
      let turn = |key| format!(". Turn one on: /config {key} true, or `furb config {key} true` in a terminal");
      let way = one.map(|kit| on(&kit.name)).map_or_else(String::new, turn);
      let waits = if self.counts() { "" } else { ". This folder brings settings or kits of its own, which count once you say yes: `furb config trust` shows them, and `furb config trust yes` takes them" };
      format!("no kit that is on answers for the model {known}{way}{waits}")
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
    if value.is_null() { return Some(format!("{} has no value", one.key)); }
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
    let about = || json!({"models": models, "settings": self.given(kit)});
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
    match self.turns(name) {
      Some(Key { value: Value::Bool(false), from: Some((file, line)), .. }) => Err(format!("the kit {name} is turned off in {file}:{line}")),
      _ => Ok(kit),
    }
  }

  /// A kit in the folder of a session was made by an agent. It starts a program only once the person turned it on himself, in the part of his own
  /// file for this folder. One of the project is here only since he said yes to it.
  pub(crate) fn trusts(&self, name: &str) -> Outcome<&Kit> {
    let kit = self.wanted(name)?;
    let made = self.shipped.own.parent().is_some_and(|session| kit.folder.starts_with(session.join(".furb/kits")));
    if !made || self.turns(name).is_some_and(|key| key.rank == Layer::Part) {
      return Ok(kit);
    }
    Err(format!("the kit {name} was made in this session, so it starts no program on your machine until you turn it on for this folder: /config kits.{name}.on true place=here"))
  }

  pub(crate) fn given(&self, kit: &Kit) -> Value {
    let head = format!("kits.{}.", kit.name);
    let own = kit.settings.iter().skip(1).filter_map(|one| Some((one.key.strip_prefix(&head)?.to_owned(), self.key(&one.key)?.value.clone())));
    own.chain([("folder".to_owned(), json!(kit.folder))]).collect::<Map<_, _>>().into()
  }

  pub(crate) fn stale(&self) -> bool { self.changed(&self.stamps, Duration::ZERO) }

  pub(crate) fn stands_on(&self) -> impl Iterator<Item = &Path> { self.stamps.iter().map(|(path, _)| path.as_path()) }

  pub(crate) fn changed(&self, stamps: &[Stamp], stood: Duration) -> bool {
    let (still, program) = (self.stands(), self.program()); // its own mark tells that the link to its folder leads elsewhere, or that it was away
    let young = |path: &Path| fs::metadata(path).and_then(|one| one.modified()).is_ok_and(|at| at.elapsed().is_ok_and(|age| age < stood));
    stamps.iter().any(|(path, was)| !(still && *path != program && path.starts_with(&self.shipped.root)) && stamp(path) != *was && !young(path))
  }
}

/// Telling.
impl Config {
  /// Each setting that differs from what the log last said of it, as an event, with that value from now on.
  pub(crate) fn changes(&self, known: &mut Known) -> Vec<(String, Value)> {
    let real = |key: &Key| if key.one.key == "model" { json!(self.model()) } else { key.value.clone() };
    let keys = self.keys.iter().map(|key| (key.one.key.as_str(), real(key), &key.one.default, key.from.clone()));
    let own = [("machine", json!(self.machine)), ("places", json!([self.places.folder, self.places.home]))];
    let change = |(key, value, default, from): (&str, Value, &Value, Option<(String, usize)>)| {
      let was = known.insert(key.to_owned(), value.clone()).unwrap_or_else(|| default.clone());
      let (file, line) = from.unzip();
      (was != value).then(|| (key.to_owned(), json!(["set", key, value, was, file, line])))
    };
    own.into_iter().map(|(key, value)| (key, value, &Value::Null, None)).chain(keys).filter_map(change).collect()
  }

  /// As the socket gives it.
  pub(crate) fn said(&self) -> Value {
    let keys = self.keys.iter().map(|Key { one, value, from, .. }| {
      let (file, line) = from.clone().unzip();
      let fields: Vec<Value> = one.fields.iter().map(|field| json!({"key": field.key, "type": field.kind, "about": field.about})).collect();
      let off = kit_of(&one.key).filter(|name| *value == false && one.key == on(name)).and_then(|name| self.kit(name));
      json!({"key": one.key, "value": value, "default": one.default, "type": one.kind, "title": one.title, "words": one.words, "about": one.about, "file": file, "line": line, "fields": fields, "commands": off.map(|kit| &kit.verbs)})
    });
    json!({"keys": keys.collect::<Vec<_>>(), "wrong": self.wrong, "waits": self.waits})
  }

  /// Each setting for a person, or one of them, and what is wrong, a line for each.
  pub(crate) fn told(&self, which: &str) -> Outcome<String> {
    let mut told = String::new();
    let which = &self.setting(which).map_or_else(|_| which.to_owned(), |one| one.key);
    let within = |key: &str| which.is_empty() || key == which || key.strip_prefix(which.as_str()).is_some_and(|rest| rest.starts_with('.'));
    for key @ Key { one, value, .. } in self.keys.iter().filter(|one| within(&one.one.key)) {
      let about = if one.key == *which { one.about.as_str() } else { one.about.lines().next().unwrap_or_default() };
      let default = if one.default == *value { String::new() } else { format!(", by default {}", written(&one.default)) };
      let source = key.source();
      let _written = writeln!(told, "{} = {}  ({source})\n    {about}\n    {}{default}", one.key, written(value), one.kind);
    }
    if told.is_empty() {
      return Err(self.unknown(which));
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
    self.judged(key, said).or_else(|why| if self.stale() { self.again().judged(key, said) } else { Err(why) })
  }

  fn judged(&self, key: &str, said: &Value) -> Outcome<Option<Value>> {
    let waits = || self.waiting(key).filter(|name| on(name) == key).map(|_| Setting::new(key.to_owned(), "yes or no", Value::Null, String::new()));
    let one = self.setting(key).or_else(|why| waits().ok_or(why))?;
    if said.as_str().is_some_and(|text| text.trim() == "default") { return Ok(None); }
    if let Some(want) = said.as_str().filter(|_| key == TRUST).and_then(|word| self.meant(word.trim())) {
      return Ok((!want.is_empty()).then(|| json!(want)));
    }
    let value = said.as_str().map_or_else(|| said.clone(), |text| one.typed(text));
    one.fits(&value).map_err(|why| format!("{key}: {why}"))?;
    let (had, all) = (self.value(key).and_then(Value::as_array), value.as_array().map_or(slice::from_ref(&value), Vec::as_slice));
    for model in all.iter().filter(|it| one.kind.contains("model") && **it != one.default).filter_map(Value::as_str) {
      // One that stands there already can be of a kit that is off by now, and stops no other change of the list.
      if !(had.is_some_and(|had| had.iter().any(|one| one == model)) || one.kind == "model" && lists(model)) { self.takes(model)?; }
    }
    Ok(Some(value))
  }

  /// Write a setting into the file where it counts: the one that `place` names, else that of the session when it gives the value now, else
  /// yours, and there in the part of this folder when the project or that part gives the value now.
  pub(crate) fn set(&self, asked: &Wish) -> Outcome<String> {
    if asked.key == TRUST { return self.say(asked); }
    // To turn a kit on that waits, for this folder or for all who have it, takes what the folder brings as it is now.
    if self.waiting(&asked.key).is_some() && matches!(asked.place.as_str(), "here" | "project") && self.wants(&asked.key, &asked.value)? == Some(json!(true)) {
      let lock = self.lock()?;
      self.accept_own()?;
      drop(lock);
      return self.again().place(asked);
    }
    self.place(asked)
  }

  fn place(&self, asked: &Wish) -> Outcome<String> {
    let (one, want) = (self.setting(&asked.key)?, self.wants(&asked.key, &asked.value)?);
    let (key, place, Shipped { mine, own, .. }) = (one.key.as_str(), asked.place.as_str(), &self.shipped);
    let shared = self.shared();
    let from = self.key(key).and_then(|one| one.from.as_ref()).map(|(file, _)| file.as_str());
    let path = match place {
      "" if from == Some(&self.places.short(own)) => own,
      "session" => own,
      "project" => &shared,
      "" | "mine" | "here" => mine,
      _ if place.starts_with(['~', '/']) => mine,
      _ => return Err(format!("a setting goes to mine, here, project, session or a folder such as ~/src, and not to {place}")),
    };
    let lock = self.lock()?;
    if *path == shared {
      // What he never said yes to can stand beside it at this moment.
      if !self.again().counts() { return Err("what stands in .furb of this folder waits for a yes, so say that first: /config trust shows it, and /config trust yes takes it".to_owned()) }
      self.change(mine, |_| Ok(()))?; // it takes the new digest after this, so one that cannot be written refuses the change before anything moved
    }
    self.change(path, |doc| {
      let parted = || doc.get("project").and_then(Item::as_table_like).into_iter().flat_map(|all| all.iter());
      let gives = || parted().filter(|(_, item)| key.split('.').try_fold(*item, |item, part| item.get(part)).is_some()).filter_map(|(name, _)| Some((self.covers(name)?, name))).max().map(|(_, name)| name);
      let part = match place {
        "here" => Some(self.here(doc)),
        "" if path == mine => gives().map(str::to_owned).or_else(|| (from == Some(&self.places.short(&shared))).then(|| self.here(doc))),
        _ => place.starts_with(['~', '/']).then(|| place.to_owned()),
      };
      put(doc, &way(part, key), want.as_ref())
    })?;
    if *path == shared {
      self.accept_own()?;
    }
    drop(lock);
    let new = self.again();
    let told = |all: &Self| all.value(key).map_or_else(String::new, written);
    Ok(format!("{key} was {} and is {} ({})", told(self), told(&new), new.key(key).map_or_else(String::new, Key::source)))
  }

  /// A furb that begins thinks with the model that the person knows. He has no file yet, so this makes it, and there he sees and changes it like each other setting.
  pub(crate) fn first(&self, ask: impl Fn(&Kit, &str, &Value) -> Value) -> Outcome<()> {
    let mut said: Vec<_> = self.running().filter(|kit| kit.words.contains(&"first")).filter_map(|kit| {
      let said = ask(kit, "first", &Value::Null);
      Some((said.get("at")?.as_f64()?, kit, said))
    }).collect();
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
    let (head, text) = match fs::read_to_string(path) {
      Err(why) if why.kind() == io::ErrorKind::NotFound => (HEAD, String::new()),
      // The settings of before hold, so the change goes into those.
      Ok(text) if text.is_empty() => ("", fs::read_to_string(self.whole(path)).unwrap_or_default()),
      got => ("", got.map_err(|why| format!("{}: {why}", path.display()))?),
    };
    let mend = |(line, why)| format!("{}:{line}: mend this first: {why}", self.places.short(path));
    let mut doc: DocumentMut = text.parse().map_err(|why| mend(torn(&text, &why)))?;
    change(&mut doc).map_err(|why| format!("{}: {why}", self.places.short(path)))?;
    let text = format!("{head}{}", commented(&text, doc.to_string()));
    kept(path, if text.is_empty() { b"\n" } else { text.as_bytes() }) // an empty file counts as torn
  }

  /// The part of the file of the person for this folder, by the name that it has there.
  fn here(&self, doc: &DocumentMut) -> String {
    let folder = &self.places.folder;
    let parted = doc.get("project").and_then(Item::as_table_like).into_iter().flat_map(|all| all.iter());
    parted.map(|(name, _)| name).find(|name| self.long(name) == *folder).map_or_else(|| self.places.short(folder), str::to_owned)
  }
}

/// Put a value at its place in a file, or take it away. All else stays as it stands.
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
  if let Some(value) = value { return set(at, last, value) }
  at.remove(last);
  Ok(())
}

/// Give a key its value. A list keeps the form in which he wrote it, and each entry of it that stays keeps its comments.
fn set(at: &mut dyn TableLike, name: &str, value: &Value) -> Outcome<()> {
  let all = value.as_array().map_or_default(Vec::as_slice);
  let rows: Option<Vec<&Map<String, Value>>> = all.iter().map(Value::as_object).collect();
  if let (Some(Item::ArrayOfTables(tables)), Some(rows @ [_, ..])) = (at.get_mut(name), rows.as_deref()) {
    let first = tables.iter().find_map(Table::position);
    let left = tables.iter().map(|one| (given(Some(&Item::Table(one.clone()))).unwrap_or_default(), one.clone())).collect();
    tables.clear();
    for (row, old) in rows.iter().zip(kin(left, all)) {
      let mut table = old.unwrap_or_default();
      table.retain(|name, _| row.contains_key(name));
      for (name, value) in *row {
        set(&mut table, name, value)?;
      }
      loose(&mut table);
      if tables.is_empty() { table.set_position(first) }
      tables.push(table);
    }
    return Ok(());
  }
  let mut new = toml(value)?;
  let old = at.get(name).and_then(Item::as_value);
  if let (Some(Toml::Array(old)), Toml::Array(new)) = (old, &mut new) {
    let left = old.iter().map(|one| (given(Some(&Item::Value(one.clone()))).unwrap_or_default(), one.decor().clone())).collect();
    for (one, decor) in new.iter_mut().zip(kin(left, all)) {
      if let Some(decor) = decor { *one.decor_mut() = decor }
    }
    new.set_trailing(old.trailing().clone());
    new.set_trailing_comma(old.trailing_comma());
  }
  // insert() would take the comments above the key along.
  if let Some(Item::Value(old)) = at.get_mut(name) {
    *new.decor_mut() = old.decor().clone();
    *old = new;
  } else {
    at.remove(name);
    at.insert(name, Item::Value(new));
  }
  Ok(())
}

/// What stood in a list for each of its new values: the entry that is equal, else the one that has the most in common with it.
fn kin<T>(mut left: Vec<(Value, T)>, new: &[Value]) -> Vec<Option<T>> {
  let same = |old: &Value, new: &Value| old.as_object().zip(new.as_object()).map_or(0, |(old, new)| new.iter().filter(|(name, value)| old.get(*name) == Some(*value)).count());
  let mut all: Vec<Option<T>> = new.iter().map(|one| left.iter().position(|(old, _)| old == one).map(|at| left.remove(at).1)).collect();
  for (one, new) in all.iter_mut().zip(new).filter(|(one, _)| one.is_none()) {
    let best = left.iter().enumerate().map(|(at, (old, _))| (same(old, new), at)).filter(|(same, _)| *same > 0).max_by_key(|(same, _)| *same);
    *one = best.map(|(_, at)| left.remove(at).1);
  }
  all
}

/// Let a table and those in it stand after what comes before them, since each still knows its old place in the file.
fn loose(table: &mut Table) {
  table.set_position(None);
  for (_, item) in table.iter_mut() {
    if let Item::Table(one) = item { loose(one) }
  }
}

/// The new text of a file with each line of comment of the old one. One that went with a key stands before the next line that is still there.
fn commented(old: &str, new: String) -> String {
  let (old, mut lines): (Vec<&str>, Vec<&str>) = (old.lines().collect(), new.lines().collect());
  let had = lines.len();
  for (at, line) in old.iter().enumerate().filter(|(_, line)| line.trim_start().starts_with('#')) {
    let before = old.iter().take(at + 1).filter(|one| *one == line).count();
    if lines.iter().filter(|one| *one == line).count() >= before { continue }
    let next = old.iter().skip(at + 1).filter(|one| !one.trim().is_empty()).find_map(|one| lines.iter().position(|new| new == one));
    let to = lines.iter().take(next.unwrap_or(lines.len())).rposition(|one| !one.trim().is_empty()).map_or(0, |at| at + 1);
    lines.insert(to, line);
  }
  if lines.len() > had { lines.join("\n") + "\n" } else { new }
}
