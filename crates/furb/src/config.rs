//! config: each setting of furb and of its kits, its value, and the line that gives it. One function reads the files and gives a value, and
//! nothing else looks for a setting. A kit names its settings in its `kit.toml` in the form in which `CORE` names those of furb.
use crate::{act, files::{self, Answer, Places}, shipped::Shipped};
use serde_json::{Map, Value, json};
use std::{collections::{BTreeMap, BTreeSet}, env, fmt::Write as _, fs, io, os::unix::fs::MetadataExt as _, path::{Path, PathBuf}};
use toml_edit::{Array, Document, DocumentMut, InlineTable, Item, Table, TableLike, Value as Toml};

const CORE: &str = r#"
[model]
type = "text"
default = "haiku"
about = "The model that answers in a session, such as \"opus\" or \"opus/high\""

[order]
type = "list of texts"
default = []
about = "The kits that come before the others, such as when two of them answer for one model"
"#;
const HEAD: &str = "# Your settings of furb. `furb config` lists each key with what it does.\n";
const SECRET: &str = "the place of the secret and never the secret itself: { file = \"~/a.key\" }, { env = \"NAME\" } or { keychain = \"service\" }";

/// A setting as furb or a kit names it.
#[derive(Clone, Debug)]
pub(crate) struct Setting {
  key: String,
  kind: String,
  default: Value,
  about: String,
  /// What each table holds, in a list of tables.
  fields: Vec<Self>,
}

#[derive(Clone, Debug)]
pub(crate) struct Kit {
  pub(crate) name: String,
  pub(crate) folder: PathBuf,
  pub(crate) needs: Vec<String>,
  pub(crate) models: Vec<String>,
  pub(crate) program: String,
  about: String,
  default: bool,
  settings: Vec<Setting>,
}

/// A setting with its value of now.
#[derive(Clone, Debug)]
pub(crate) struct Key {
  one: Setting,
  value: Value,
  /// The file and the line that give the value, or nothing when the default holds.
  from: Option<(String, usize)>,
  /// The kits that go when this one is turned off.
  with: Vec<String>,
  /// Why another kit turned this one on or off.
  why: Option<String>,
}

/// What a file says that cannot be. Each other line of it holds.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct Wrong {
  file: String,
  line: usize,
  key: String,
  why: String,
}

/// The value of each key that is no default, as the log last said it, with its file and its line.
pub(crate) type Known = BTreeMap<String, (Value, Option<(String, usize)>)>;

/// What tells a file from the same one after a change, or nothing when none stands there.
type Mark = Option<(i64, i64, u64, u64)>;
pub(crate) type Stamp = (PathBuf, Mark);

#[derive(Clone, Debug)]
pub(crate) struct Config {
  keys: Vec<Key>,
  /// Each kit once: that of the project before that of the person, and both before that of furb.
  kits: Vec<Kit>,
  pub(crate) wrong: Vec<Wrong>,
  /// Each file that gives less than it did, whole or in one key.
  lost: BTreeSet<(String, Option<String>)>,
  /// Each file and folder that was read, as it stood.
  stamps: Vec<Stamp>,
}

/// A file as it was read, by the name that a person gives it.
struct Source {
  file: String,
  doc: Document<String>,
}

pub(crate) fn stamp(path: &Path) -> Mark {
  fs::metadata(path).ok().map(|one| (one.mtime(), one.mtime_nsec(), one.size(), one.ino()))
}

fn short(home: &Path, path: &Path) -> String {
  path.strip_prefix(home).map_or_else(|_| path.display().to_string(), |rest| format!("~/{}", rest.display()))
}

fn long(home: &Path, path: &str) -> PathBuf {
  if path == "~" { home.to_path_buf() } else { path.strip_prefix("~/").map_or_else(|| PathBuf::from(path), |rest| home.join(rest)) }
}

/// A value of TOML as the rest of furb holds it.
fn plain(item: &Item) -> Value {
  match item {
    Item::None => Value::Null,
    Item::Value(one) => simple(one),
    Item::Table(all) => all.iter().map(|(key, one)| (key.to_owned(), plain(one))).collect::<Map<_, _>>().into(),
    Item::ArrayOfTables(all) => all.iter().map(|one| one.iter().map(|(key, one)| (key.to_owned(), plain(one))).collect::<Map<_, _>>()).collect(),
  }
}

fn simple(one: &Toml) -> Value {
  match one {
    Toml::String(text) => json!(text.value()),
    Toml::Integer(number) => json!(number.value()),
    Toml::Float(number) => json!(number.value()),
    Toml::Boolean(yes) => json!(yes.value()),
    Toml::Datetime(time) => json!(time.value().to_string()),
    Toml::Array(all) => all.iter().map(simple).collect(),
    Toml::InlineTable(all) => all.iter().map(|(key, one)| (key.to_owned(), simple(one))).collect::<Map<_, _>>().into(),
  }
}

/// A value as TOML writes it.
fn toml(value: &Value) -> Toml {
  match value {
    Value::Null => Toml::from(""),
    Value::Bool(yes) => Toml::from(*yes),
    Value::Number(number) => number.as_i64().map_or_else(|| Toml::from(number.as_f64().unwrap_or(0.0)), Toml::from),
    Value::String(text) => Toml::from(text),
    Value::Array(all) => Toml::Array(all.iter().map(toml).collect::<Array>()),
    Value::Object(all) => Toml::InlineTable(all.iter().map(|(key, one)| (key.as_str(), toml(one))).collect::<InlineTable>()),
  }
}

fn written(value: &Value) -> String {
  if value.is_null() { "nothing".to_owned() } else { toml(value).to_string().trim().to_owned() }
}

fn steps(one: &str, two: &str) -> usize {
  let two: Vec<char> = two.chars().collect();
  let mut row: Vec<usize> = (0..=two.len()).collect();
  for (at, a) in one.chars().enumerate() {
    let mut next = vec![at + 1];
    for ((b, pair), left) in two.iter().zip(row.windows(2)).zip(at + 1..) {
      let [skew, up] = pair else { continue };
      let left = next.last().copied().unwrap_or(left);
      next.push((skew + usize::from(a != *b)).min(up + 1).min(left + 1));
    }
    row = next;
  }
  row.last().copied().unwrap_or(0)
}

/// What a wrong name may have meant, as the end of a sentence.
pub(crate) fn near<'a>(name: &str, known: impl Iterator<Item = &'a str>) -> String {
  let last = |one: &str| one.rsplit('.').next().unwrap_or_default().to_owned();
  let far = |one: &str| if one.contains(name) || last(one) == last(name) { 1 } else { steps(name, one) };
  let mut near: Vec<(usize, &str)> = known.map(|one| (far(one), one)).filter(|(far, _)| *far <= 2.max(name.len() / 4)).collect();
  near.sort_unstable();
  let best = near.first().map_or(0, |(far, _)| *far);
  near.retain(|(far, _)| *far <= best + 1);
  let near: Vec<&str> = near.into_iter().map(|(_, one)| one).take(3).collect();
  if near.is_empty() { String::new() } else { format!(". Did you mean {}?", near.join(" or ")) }
}

impl Setting {
  fn of(key: &str, item: &Item) -> Answer<Self> {
    let text = |name: &str| item.get(name).and_then(Item::as_str).map(str::to_owned);
    let kind = text("type").ok_or_else(|| format!("{key} names no type"))?;
    let fields = item.get("fields").map_or_else(|| Ok(Vec::new()), |all| settings(all, ""))?;
    let one = Self { key: key.to_owned(), kind, default: item.get("default").map_or(Value::Null, plain), about: text("about").unwrap_or_default(), fields };
    if !matches!(one.kind.as_str(), "text" | "number" | "seconds" | "secret" | "list of texts" | "list of numbers" | "list of tables") && !one.kind.contains(" or ") {
      return Err(format!("{key} has the type {}, and a type is text, number, seconds, secret, yes or no, words with \" or \" between them, or list of texts, numbers or tables", one.kind));
    }
    if one.kind == "list of tables" && one.fields.is_empty() {
      return Err(format!("{key} is a list of tables and names no fields"));
    }
    if one.default.is_null() { Ok(()) } else { one.fits(&one.default).map_err(|why| format!("the default of {key}: {why}")) }?;
    Ok(one)
  }

  /// Whether a value fits, or what would. A secret that stands where its place should is never said again.
  fn fits(&self, value: &Value) -> Answer<()> {
    let one = |kind: &str| Self { kind: kind.to_owned(), ..self.clone() };
    let fits = match (self.kind.as_str(), value) {
      ("text", Value::String(_)) | ("number", Value::Number(_)) | ("yes or no", Value::Bool(_)) => true,
      ("seconds", Value::Number(number)) => number.as_f64().is_some_and(|number| number >= 0.0),
      ("secret", place) => {
        let fits = place.as_object().is_some_and(|all| all.len() == 1 && all.iter().all(|(key, one)| matches!(key.as_str(), "file" | "env" | "keychain") && one.is_string()));
        return if fits { Ok(()) } else { Err(format!("it takes {SECRET}")) };
      }
      ("list of tables", Value::Array(all)) => {
        for (key, one) in all.iter().filter_map(Value::as_object).flatten() {
          let field = self.fields.iter().find(|field| field.key == *key);
          let field = field.ok_or_else(|| format!("nothing in it has the name {key}{}", near(key, self.fields.iter().map(|field| field.key.as_str()))))?;
          field.fits(one).map_err(|why| format!("{key}: {why}"))?;
        }
        if all.iter().all(Value::is_object) {
          return Ok(());
        }
        return Err("it takes a list of tables, such as [{ name = \"work\" }]".to_owned());
      }
      ("list of texts", Value::Array(all)) => all.iter().all(|value| one("text").fits(value).is_ok()),
      ("list of numbers", Value::Array(all)) => all.iter().all(|value| one("number").fits(value).is_ok()),
      ("yes or no", _) => false,
      (kind, Value::String(text)) => kind.contains(" or ") && kind.split(" or ").any(|word| word == text),
      _ => false,
    };
    let such = match self.kind.as_str() {
      "yes or no" => ", as true or false",
      "seconds" => ", such as 30",
      "list of texts" => ", such as [\"one\", \"two\"]",
      _ => "",
    };
    if fits { Ok(()) } else { Err(format!("it takes {}{such}, and not {:.80}", self.kind, written(value))) }
  }

  /// A value as a person types it: a text as it stands, and all else as TOML or JSON.
  fn typed(&self, said: &str) -> Value {
    let said = said.trim();
    match (self.kind.as_str(), said) {
      ("yes or no", "yes" | "on") => return json!(true),
      ("yes or no", "no" | "off") => return json!(false),
      _ => {}
    }
    let texts = self.kind == "text" || self.kind != "yes or no" && self.kind.contains(" or ");
    if texts && !said.starts_with('"') {
      return json!(said);
    }
    said.parse::<Toml>().map(|one| simple(&one)).ok().or_else(|| serde_json::from_str(said).ok()).unwrap_or_else(|| json!(said))
  }
}

fn settings(all: &Item, head: &str) -> Answer<Vec<Setting>> {
  let all = all.as_table_like().ok_or("settings are a table")?;
  all.iter().map(|(key, one)| Setting::of(&format!("{head}{key}"), one)).collect()
}

fn line(text: &str, at: usize) -> usize {
  text.bytes().take(at).filter(|byte| *byte == b'\n').count() + 1
}

fn parsed(home: &Path, path: &Path) -> Result<Option<Source>, Wrong> {
  let file = short(home, path);
  let wrong = |line, why: String| Wrong { file: file.clone(), line, key: String::new(), why };
  match fs::read_to_string(path) {
    Err(why) if why.kind() == io::ErrorKind::NotFound => Ok(None),
    Err(why) => Err(wrong(0, why.to_string())),
    Ok(text) => match Document::parse(text.clone()) {
      Ok(doc) => Ok(Some(Source { file, doc })),
      Err(why) => Err(wrong(line(&text, why.span().map_or(0, |span| span.start)), format!("this is no TOML, so all that this file gave before stays: {}", why.message().trim().replace('\n', ", ")))),
    },
  }
}

impl Kit {
  fn of(name: &str, folder: PathBuf, source: &Source) -> Answer<Self> {
    let item = source.doc.as_item();
    let text = |item: Option<&Item>| item.and_then(Item::as_str).unwrap_or_default().to_owned();
    let texts = |item: Option<&Item>| -> Vec<String> { item.and_then(Item::as_array).into_iter().flatten().filter_map(Toml::as_str).map(str::to_owned).collect() };
    let settings = item.get("settings").map_or_else(|| Ok(Vec::new()), |all| settings(all, &format!("kits.{name}.")))?;
    if settings.iter().any(|one| one.key == format!("kits.{name}.on")) {
      return Err("a setting named on: that name turns the kit on and off".to_owned());
    }
    let provider = item.get("provider");
    Ok(Self {
      name: name.to_owned(),
      folder,
      about: text(item.get("about")),
      default: item.get("default").and_then(Item::as_bool).unwrap_or(false),
      needs: texts(item.get("needs")),
      models: texts(provider.and_then(|one| one.get("models"))),
      program: text(provider.and_then(|one| one.get("program"))),
      settings,
    })
  }

  pub(crate) fn answers(&self, model: &str) -> bool {
    let name = model.split('/').next().unwrap_or(model);
    self.models.iter().any(|one| one.strip_suffix('*').map_or(one == name || one == model, |head| model.starts_with(head)))
  }

  fn on(&self) -> Setting {
    Setting { key: format!("kits.{}.on", self.name), kind: "yes or no".to_owned(), default: json!(self.default), about: self.about.clone(), fields: Vec::new() }
  }
}

impl Config {
  /// Read all. `known` holds the last good values, which stay where a file says what cannot be.
  pub(crate) fn read(shipped: &Shipped, places: &Places, old: Option<&Self>, known: &Known) -> Self {
    let (home, folder) = (&places.home, &places.folder);
    let mut all = Self { keys: Vec::new(), kits: Vec::new(), wrong: Vec::new(), lost: BTreeSet::new(), stamps: Vec::new() };
    all.find([folder.join(".furb/kits"), shipped.home.join("kits"), shipped.root.join("kits")], home, old);
    let core = CORE.parse::<DocumentMut>().map_err(|why| why.to_string()).and_then(|doc| settings(doc.as_item(), ""));
    let core = core.unwrap_or_else(|why| { all.wrong.push(Wrong { file: "furb".to_owned(), line: 0, key: String::new(), why }); Vec::new() });
    let kits = all.kits.iter().flat_map(|kit| [kit.on()].into_iter().chain(kit.settings.clone()));
    all.keys = core.into_iter().chain(kits).map(|one| Key { value: one.default.clone(), one, from: None, with: Vec::new(), why: None }).collect();

    let paths = [shipped.mine.clone(), folder.join(".furb/furb.toml")];
    let [mine, shared] = paths.map(|path| {
      let got = parsed(home, &path);
      all.stamps.push((path.clone(), stamp(&path)));
      got.unwrap_or_else(|why| {
        all.lost.insert((why.file.clone(), None));
        all.wrong.push(why);
        None
      })
    });
    let mut here = Vec::new();
    if let Some(source) = &mine {
      let mut table = source.doc.as_table().clone();
      if let Some(projects) = source.doc.get("project").and_then(Item::as_table_like) {
        table.remove("project");
        here = projects.iter().collect();
        here.sort_by_key(|(path, _)| path.len());
      }
      all.walk(source, &table, "");
    }
    if let Some(source) = &shared {
      all.walk(source, source.doc.as_table(), "");
    }
    for (path, item) in here {
      if let (Some(source), Some(table)) = (&mine, item.as_table_like()) && folder.starts_with(long(home, path)) {
        all.walk(source, table, "");
      }
    }
    for key in &mut all.keys {
      if let Some((value, Some(from))) = known.get(&key.one.key) && [None, Some(key.one.key.clone())].into_iter().any(|which| all.lost.contains(&(from.0.clone(), which))) && key.one.fits(value).is_ok() {
        (key.value, key.from) = (value.clone(), Some(from.clone()));
      }
    }
    if let (Some(model), Some(key)) = (&shipped.model, all.keys.iter_mut().find(|key| key.one.key == "model")) {
      (key.value, key.from) = (Value::String(model.clone()), Some(("--model".to_owned(), 0)));
    }
    all.join();
    let order: Vec<String> = all.value("order").and_then(Value::as_array).into_iter().flatten().filter_map(Value::as_str).map(str::to_owned).collect();
    all.kits.sort_by_key(|kit| order.iter().position(|name| *name == kit.name).unwrap_or(usize::MAX));
    all
  }

  fn find(&mut self, places: [PathBuf; 3], home: &Path, old: Option<&Self>) {
    let mut kits = BTreeMap::new();
    for place in places {
      for one in fs::read_dir(&place).into_iter().flatten().flatten() {
        let (folder, Ok(name)) = (one.path(), one.file_name().into_string()) else { continue };
        let path = folder.join("kit.toml");
        if kits.contains_key(&name) {
          continue;
        }
        let got = parsed(home, &path).and_then(|source| source.map(|source| Kit::of(&name, folder.clone(), &source).map_err(|why| Wrong { file: source.file.clone(), line: 1, key: String::new(), why })).transpose());
        self.stamps.push((path.clone(), stamp(&path)));
        match got {
          Ok(Some(kit)) => { kits.insert(name, kit); }
          Ok(None) => {}
          Err(why) => {
            self.wrong.push(why);
            if let Some(kit) = old.and_then(|old| old.kits.iter().find(|kit| kit.folder == folder)) {
              kits.insert(name, kit.clone());
            }
          }
        }
      }
      self.stamps.push((place.clone(), stamp(&place)));
    }
    self.kits = kits.into_values().collect();
  }

  /// Take each value that a table gives, over what the tables before it gave.
  fn walk(&mut self, source: &Source, table: &dyn TableLike, head: &str) {
    for (name, item) in table.iter() {
      let key = format!("{head}{name}");
      let at = table.key(name).and_then(toml_edit::Key::span).or_else(|| item.span()).map_or(0, |span| span.start);
      let line = line(source.doc.raw(), at);
      let under = format!("{key}.");
      let why = if let Some(one) = self.keys.iter_mut().find(|one| one.one.key == key) {
        let value = plain(item);
        match one.one.fits(&value) {
          Ok(()) => {
            (one.value, one.from) = (value, Some((source.file.clone(), line)));
            continue;
          }
          Err(why) => why,
        }
      } else if let Some(table) = item.as_table_like() && self.keys.iter().any(|one| one.one.key.starts_with(&under)) {
        self.walk(source, table, &under);
        continue;
      } else {
        self.unknown(&key)
      };
      self.lost.insert((source.file.clone(), Some(key.clone())));
      self.wrong.push(Wrong { file: source.file.clone(), line, key, why });
    }
  }

  fn unknown(&self, key: &str) -> String {
    let kit = key.strip_prefix("kits.").map(|rest| rest.split('.').next().unwrap_or(rest)).filter(|name| self.kit(name).is_none());
    kit.map_or_else(
      || format!("no setting has the name {key}{}", near(key, self.keys.iter().map(|one| one.one.key.as_str()))),
      |name| format!("no kit has the name {name}{}", near(name, self.kits.iter().map(|kit| kit.name.as_str()))),
    )
  }

  /// A kit and those that it needs go together: what a person turned off stays off, and all else that is needed comes.
  fn join(&mut self) {
    let kits: Vec<(String, Vec<String>)> = self.kits.iter().map(|kit| (kit.name.clone(), kit.needs.clone())).collect();
    let mut moved = true;
    while moved {
      moved = false;
      for (name, need) in kits.iter().flat_map(|(name, needs)| needs.iter().map(move |need| (name, need))) {
        if !self.runs(name) || self.runs(need) {
          continue;
        }
        let stays = self.key(&format!("kits.{need}.on")).is_none_or(|key| key.from.is_some() || key.why.is_some());
        let (which, on, why) = if stays { (name, false, format!("off, since it needs {need}, which is {}", if self.kit(need).is_some() { "off" } else { "not there" })) } else { (need, true, format!("on, since {name} needs it")) };
        if let Some(key) = self.keys.iter_mut().find(|key| key.one.key == format!("kits.{which}.on")) {
          (key.value, key.why, moved) = (json!(on), Some(why), true);
        }
      }
    }
    for (name, _) in &kits {
      let mut with = vec![name.clone()];
      while let Some((more, _)) = kits.iter().find(|(one, needs)| !with.contains(one) && self.runs(one) && needs.iter().any(|need| with.contains(need))) {
        with.push(more.clone());
      }
      if let Some(key) = self.keys.iter_mut().find(|key| key.one.key == format!("kits.{name}.on")) {
        key.with = with.split_off(1);
      }
    }
  }

  fn key(&self, key: &str) -> Option<&Key> {
    self.keys.iter().find(|one| one.one.key == key)
  }

  fn value(&self, key: &str) -> Option<&Value> {
    self.key(key).map(|one| &one.value)
  }

  pub(crate) fn text(&self, key: &str) -> &str {
    self.value(key).and_then(Value::as_str).unwrap_or_default()
  }

  pub(crate) fn runs(&self, kit: &str) -> bool {
    self.value(&format!("kits.{kit}.on")).and_then(Value::as_bool).unwrap_or(false)
  }

  pub(crate) fn kit(&self, name: &str) -> Option<&Kit> {
    self.kits.iter().find(|kit| kit.name == name)
  }

  /// The kits that run, in their order.
  pub(crate) fn running(&self) -> impl Iterator<Item = &Kit> {
    self.kits.iter().filter(|kit| self.runs(&kit.name))
  }

  /// Each model that a kit answers for, and why it cannot be used now when it cannot.
  pub(crate) fn models(&self, home: &Path) -> Value {
    let lacks = |key: &Key| {
      let word = |name: &str| key.value.get(name).and_then(Value::as_str);
      if let Some(name) = word("env") && env::var_os(name).is_none_or(|value| value.is_empty()) {
        return Some(format!("{}: the variable {name} is not set", key.one.key));
      }
      if key.value.is_null() {
        return Some(format!("{} has no value", key.one.key));
      }
      let path = word("file")?;
      (!long(home, path).exists()).then(|| format!("{}: no file stands at {path}", key.one.key))
    };
    let mut models = Vec::new();
    for kit in self.running() {
      let head = format!("kits.{}.", kit.name);
      let why = self.keys.iter().filter(|key| key.one.key.starts_with(&head)).find_map(lacks);
      models.extend(kit.models.iter().map(|name| json!({"name": name, "kit": kit.name, "ready": why.is_none(), "why": why})));
    }
    json!(models)
  }

  /// A kit that a mind asks for by itself, unless a person turned it off.
  pub(crate) fn wanted(&self, name: &str) -> Answer<&Kit> {
    let kit = self.kit(name).ok_or_else(|| self.unknown(&format!("kits.{name}")))?;
    match self.key(&format!("kits.{name}.on")) {
      Some(Key { value: Value::Bool(false), from: Some((file, line)), .. }) => Err(format!("the kit {name} is turned off in {file}:{line}")),
      Some(Key { value: Value::Bool(false), why: Some(why), .. }) => Err(format!("the kit {name} is {why}")),
      _ => Ok(kit),
    }
  }

  /// Each setting of a kit, by its own name.
  pub(crate) fn given(&self, kit: &Kit) -> Value {
    let head = format!("kits.{}.", kit.name);
    kit.settings.iter().filter_map(|one| Some((one.key.strip_prefix(&head)?.to_owned(), self.value(&one.key)?.clone()))).collect::<Map<_, _>>().into()
  }

  /// Whether a file or a folder changed since all was read.
  pub(crate) fn stale(&self) -> bool {
    self.stamps.iter().any(|(path, was)| stamp(path) != *was)
  }

  /// Each setting that differs from what the log last said of it, as an event, with that value from now on.
  pub(crate) fn changes(&self, known: &mut Known) -> Vec<(String, Value)> {
    let mut changes = Vec::new();
    for Key { one, value, from, .. } in &self.keys {
      let was = known.get(&one.key).map_or(&one.default, |(value, _)| value);
      if was != value {
        changes.push((one.key.clone(), json!(["set", one.key, value, was, from.as_ref().map(|from| &from.0), from.as_ref().map(|from| from.1)])));
      }
      known.insert(one.key.clone(), (value.clone(), from.clone()));
    }
    changes
  }

  /// As the door gives it.
  pub(crate) fn said(&self) -> Value {
    let fields = |one: &Setting| one.fields.iter().map(|field| json!({"key": field.key, "type": field.kind, "about": field.about})).collect::<Vec<_>>();
    let keys = self.keys.iter().map(|Key { one, value, from, with, why }| {
      let mut said = json!({"key": one.key, "value": value, "default": one.default, "type": one.kind, "about": one.about, "file": from.as_ref().map(|from| &from.0), "line": from.as_ref().map(|from| from.1)});
      if let Some(said) = said.as_object_mut() {
        said.extend([("fields", json!(fields(one))), ("with", json!(with)), ("why", json!(why))].into_iter().filter(|(_, more)| more.as_array().map_or(!more.is_null(), |all| !all.is_empty())).map(|(name, more)| (name.to_owned(), more)));
      }
      said
    });
    json!({"keys": keys.collect::<Vec<_>>(), "wrong": self.wrong.iter().map(|one| json!({"file": one.file, "line": one.line, "key": one.key, "why": one.why})).collect::<Vec<_>>()})
  }

  /// What is wrong, a line for each.
  pub(crate) fn faults(&self) -> String {
    self.wrong.iter().fold(String::new(), |mut all, one| {
      let _written = writeln!(all, "{}:{}: {}{}{}", one.file, one.line, one.key, if one.key.is_empty() { "" } else { ": " }, one.why);
      all
    })
  }

  /// Each setting for a person, or one of them.
  pub(crate) fn told(&self, which: &str) -> Answer<String> {
    let mut told = String::new();
    let some: Vec<&Key> = self.keys.iter().filter(|one| which.is_empty() || one.one.key == which || one.one.key.starts_with(&format!("{which}."))).collect();
    if some.is_empty() {
      return Err(self.unknown(which));
    }
    for Key { one, value, from, why, .. } in some {
      let from = from.as_ref().map_or_else(|| "default".to_owned(), |(file, line)| format!("{file}:{line}"));
      let about = if one.key == which { one.about.as_str() } else { one.about.lines().next().unwrap_or_default() };
      let default = if one.default == *value { String::new() } else { format!(", by default {}", written(&one.default)) };
      let _written = writeln!(told, "{} = {}  ({})\n    {about}\n    {}{default}", one.key, written(value), why.as_ref().unwrap_or(&from), one.kind);
    }
    Ok(told + &self.faults())
  }

  /// What a person wants a setting to be, or why it cannot be that. Nothing stands for the default.
  pub(crate) fn wants(&self, key: &str, said: &Value) -> Answer<Option<Value>> {
    let one = &self.key(key).ok_or_else(|| self.unknown(key))?.one;
    if said.as_str().is_some_and(|text| text.trim() == "default") {
      return Ok(None);
    }
    let value = said.as_str().map_or_else(|| said.clone(), |text| one.typed(text));
    one.fits(&value).map_err(|why| format!("{key}: {why}"))?;
    Ok(Some(value))
  }

  /// Write a setting into the file where it counts: that of the project when `place` says so, else yours, and there in the part of this
  /// folder when the project or that part gives the value now. It says the file, the line, the old value and the new one.
  pub(crate) fn set(&self, shipped: &Shipped, places: &Places, asked: &act::Setting) -> Answer<String> {
    let (key, place) = (asked.key.as_str(), asked.place.as_str());
    let want = self.wants(key, &asked.value)?;
    let (home, folder) = (&places.home, &places.folder);
    let shared = folder.join(".furb/furb.toml");
    let path = match place {
      "" | "mine" | "here" => &shipped.mine,
      "project" => &shared,
      _ => return Err(format!("a setting goes to mine, here or project, and not to {place}")),
    };
    let fault = |why: io::Error| format!("{}: {why}", path.display());
    let lock = fs::OpenOptions::new().create(true).truncate(false).write(true).open(shipped.home.join("config.lock")).map_err(fault)?;
    lock.lock().map_err(fault)?;
    let (head, text) = match fs::read_to_string(path) {
      Err(why) if why.kind() == io::ErrorKind::NotFound => (HEAD, String::new()),
      got => ("", got.map_err(fault)?),
    };
    let mut doc: DocumentMut = text.parse().map_err(|why: toml_edit::TomlError| format!("{}:{}: mend this first: {}", short(home, path), line(&text, why.span().map_or(0, |span| span.start)), why.message().trim()))?;
    let parts: Vec<&str> = key.split('.').collect();
    let within = |item: Option<&Item>| item.and_then(|item| parts.iter().try_fold(item, |item, part| item.get(part))).is_some();
    let parted = || doc.get("project").and_then(Item::as_table_like).into_iter().flat_map(|all| all.iter());
    let gives = parted().filter(|(name, item)| folder.starts_with(long(home, name)) && within(Some(*item))).max_by_key(|(name, _)| name.len());
    let own = parted().find(|(name, _)| long(home, name) == *folder);
    let common = self.key(key).and_then(|one| one.from.as_ref()).is_some_and(|(from, _)| *from == short(home, &shared));
    let part = match place {
      "" => gives.or(own.filter(|_| common)).map(|(name, _)| name.to_owned()).or_else(|| common.then(|| short(home, folder))),
      "here" => Some(own.map_or_else(|| short(home, folder), |(name, _)| name.to_owned())),
      _ => None,
    };
    let mut way: Vec<String> = part.map_or_else(Vec::new, |part| vec!["project".to_owned(), part]);
    way.extend(parts.iter().map(|part| (*part).to_owned()));
    put(&mut doc, &way, want.as_ref()).map_err(|why| format!("{}: {why}", short(home, path)))?;
    files::replace(path, format!("{head}{doc}").as_bytes()).map_err(fault)?;
    let new = Self::read(shipped, places, Some(self), &Known::new());
    let (Some(old), Some(now)) = (self.key(key), new.key(key)) else { return Err(self.unknown(key)) };
    let from = now.from.as_ref().map_or_else(|| format!("the default, as {} no longer gives it", short(home, path)), |(file, line)| format!("{file}:{line}"));
    let holds = if want.as_ref().is_some_and(|want| *want != now.value) { format!(". But this value holds, since {} wins over {}", now.why.as_ref().unwrap_or(&from), short(home, path)) } else { String::new() };
    Ok(format!("{key} was {} and is {} ({from}){holds}", written(&old.value), written(&now.value)))
  }
}

/// Put a value at its place in a file, or take it away. All else stays as it stands, each comment too.
fn put(doc: &mut DocumentMut, way: &[String], value: Option<&Value>) -> Answer<()> {
  let Some((last, tables)) = way.split_last() else { return Ok(()) };
  let mut at: &mut dyn TableLike = doc.as_table_mut();
  for name in tables {
    if value.is_none() && !at.contains_key(name) {
      return Ok(());
    }
    let item = at.entry(name).or_insert_with(|| {
      let mut table = Table::new();
      table.set_implicit(true);
      Item::Table(table)
    });
    at = item.as_table_like_mut().ok_or_else(|| format!("{name} is no table there"))?;
  }
  match (value, at.get_mut(last)) {
    (None, _) => { at.remove(last); }
    (Some(value), Some(Item::Value(old))) => {
      let mut new = toml(value);
      new.decor_mut().clone_from(old.decor());
      *old = new;
    }
    (Some(value), _) => {
      at.remove(last);
      at.insert(last, Item::Value(toml(value)));
    }
  }
  Ok(())
}
