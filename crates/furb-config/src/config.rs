//! config: each setting of furb and of its kits, its value, and the line that gives it. One function reads the files and gives a value, and
//! nothing else looks for a setting. A kit names its settings in its `kit.toml` in the form in which `CORE` names those of furb.
use crate::{Kit, Known, Mark, Shipped, Wish};
use furb_machine::files::{self, Outcome, Places};
use serde_json::{Map, Value, json};
use std::{collections::{BTreeMap, BTreeSet}, env, fmt::Write as _, fs, io, os::unix::fs::MetadataExt as _, path::{Path, PathBuf}};
use toml_edit::{Array, Document, DocumentMut, InlineTable, Item, Table, TableLike, Value as Toml};

const CORE: &str = r#"
[model]
type = "text"
default = "sonnet"
about = "The model that answers in a session, such as \"opus\" or \"opus/high\""

[order]
type = "list of texts"
default = []
about = "The kits that come before the others, such as when two of them answer for one model"
"#;
const HEAD: &str = "# Your settings of furb. `furb config` lists each key with what it does.\n";
/// The schema that furb keeps in its home for an editor.
const SCHEMA: &str = "furb.schema.json";
/// The title of that schema, by which furb knows a file that it made.
const TITLE: &str = "furb.toml";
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

/// A setting with its value of now.
#[derive(Clone, Debug)]
pub(crate) struct Key {
  one: Setting,
  value: Value,
  /// The file and the line that give the value, or nothing when the default holds.
  from: Option<(String, usize)>,
  /// The place of the table that gives it: a later one wins, also over one that names the model. 0 is the default.
  rank: usize,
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

type Stamp = (PathBuf, Mark);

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

/// The models and the setting that a key for some models alone names, such as `models."opus*".kits.clock.quiet`. The quotes can be left out.
fn modeled(key: &str) -> Option<(&str, &str)> {
  let rest = key.strip_prefix("models.")?;
  match rest.strip_prefix('"') {
    Some(rest) => rest.split_once("\"."),
    None => rest.find(".kits.").and_then(|at| Some((rest.get(..at)?, rest.get(at + 1..)?))),
  }
}

fn moded(pattern: &str, key: &str) -> String {
  format!("models.\"{pattern}\".{key}")
}

/// The parts of a key, as the tables of a file hold it.
fn parts(key: &str) -> Vec<&str> {
  modeled(key).map_or_else(|| key.split('.').collect(), |(pattern, key)| ["models", pattern].into_iter().chain(key.split('.')).collect())
}

/// Whether a pattern names a model: `opus` names it with each effort, and a star at the end stands for any rest.
pub(crate) fn names(pattern: &str, model: &str) -> bool {
  pattern.strip_suffix('*').map_or_else(|| model.strip_prefix(pattern).is_some_and(|rest| rest.is_empty() || rest.starts_with('/')), |head| model.starts_with(head))
}

/// Whether some model can fit two patterns.
fn meets(one: &str, two: &str) -> bool {
  let head = |pattern: &str| pattern.trim_end_matches('*').to_owned();
  names(one, &head(two)) || names(two, &head(one))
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
  fn of(key: &str, item: &Item) -> Outcome<Self> {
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
  fn fits(&self, value: &Value) -> Outcome<()> {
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

  /// What `fits` lets through, as a JSON Schema says it.
  fn schema(&self) -> Value {
    let list = |items: Value| json!({"type": "array", "items": items});
    let mut all = match self.kind.as_str() {
      "text" => json!({"type": "string"}),
      "number" => json!({"type": "number"}),
      "seconds" => json!({"type": "number", "minimum": 0}),
      "yes or no" => json!({"type": "boolean"}),
      "secret" => json!({
        "type": "object", "minProperties": 1, "maxProperties": 1, "additionalProperties": false,
        "properties": {"file": {"type": "string"}, "env": {"type": "string"}, "keychain": {"type": "string"}},
      }),
      "list of texts" => list(json!({"type": "string"})),
      "list of numbers" => list(json!({"type": "number"})),
      "list of tables" => list(json!({"type": "object", "properties": schemas(&self.fields, ""), "additionalProperties": false})),
      words => json!({"enum": words.split(" or ").collect::<Vec<_>>()}),
    };
    if let Some(all) = all.as_object_mut() {
      all.insert("description".to_owned(), json!(self.about));
      if !self.default.is_null() {
        all.insert("default".to_owned(), self.default.clone());
      }
    }
    all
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

/// The schema of each setting, by its name after `head`.
fn schemas<'a>(all: impl IntoIterator<Item = &'a Setting>, head: &str) -> Map<String, Value> {
  all.into_iter().map(|one| (one.key.strip_prefix(head).unwrap_or(&one.key).to_owned(), one.schema())).collect()
}

fn settings(all: &Item, head: &str) -> Outcome<Vec<Setting>> {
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
  fn of(name: &str, folder: PathBuf, source: &Source) -> Outcome<Self> {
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
      on: Setting { key: format!("kits.{name}.on"), kind: "yes or no".to_owned(), default: json!(item.get("default").and_then(Item::as_bool).unwrap_or(false)), about: text(item.get("about")), fields: Vec::new() },
      needs: texts(item.get("needs")),
      models: texts(provider.and_then(|one| one.get("models"))),
      fixed: texts(provider.and_then(|one| one.get("models"))),
      names: provider.and_then(|one| one.get("names")).and_then(Item::as_str).map_or_else(String::new, |one| format!("kits.{name}.{one}")),
      who: provider.and_then(|one| one.get("who")).and_then(Item::as_bool).unwrap_or(false),
      program: text(provider.and_then(|one| one.get("program"))),
      efforts: provider.and_then(|one| one.get("efforts")?.as_table_like()).into_iter().flat_map(|all| all.iter().map(|(pattern, levels)| (pattern.to_owned(), texts(Some(levels))))).collect(),
      settings,
    })
  }
}

pub(crate) fn answers(kit: &Kit, model: &str) -> bool {
  kit.models.iter().any(|one| names(one, model))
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

impl Config {
  /// Read all. `known` holds the last good values, which stay where a file says what cannot be.
  pub(crate) fn read(shipped: &Shipped, places: &Places, old: Option<&Self>, known: &Known) -> Self {
    let (home, folder) = (&places.home, &places.folder);
    let mut all = Self { keys: Vec::new(), kits: Vec::new(), wrong: Vec::new(), lost: BTreeSet::new(), stamps: Vec::new() };
    all.find([folder.join(".furb/kits"), shipped.home.join("kits"), shipped.root.join("kits")], home, old);
    let core = CORE.parse::<DocumentMut>().map_err(|why| why.to_string()).and_then(|doc| settings(doc.as_item(), ""));
    let core = core.unwrap_or_else(|why| { all.wrong.push(Wrong { file: "furb".to_owned(), line: 0, key: String::new(), why }); Vec::new() });
    let kits = all.kits.iter().flat_map(|kit| [kit.on.clone()].into_iter().chain(kit.settings.clone()));
    all.keys = core.into_iter().chain(kits).map(|one| Key { value: one.default.clone(), one, from: None, rank: 0, with: Vec::new(), why: None }).collect();
    all.name();
    let schema = shipped.home.join(SCHEMA);
    if !ours(&schema) {
      let why = "furb did not make this file, so it stays, and your editor cannot check furb.toml. Move it away, and furb writes its schema there".to_owned();
      all.wrong.push(Wrong { file: short(home, &schema), line: 0, key: String::new(), why });
      all.stamps.push((schema.clone(), stamp(&schema)));
    }

    let paths = [shipped.mine.clone(), folder.join(".furb/furb.toml"), shipped.own.clone()];
    let files = paths.each_ref().map(|path| short(home, path));
    let [mine, shared, own] = paths.map(|path| {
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
      all.walk(source, &table, ("", 1, ""));
    }
    if let Some(source) = &shared {
      all.walk(source, source.doc.as_table(), ("", 2, ""));
    }
    for (rank, (path, item)) in here.into_iter().enumerate() {
      if let (Some(source), Some(table)) = (&mine, item.as_table_like()) && folder.starts_with(long(home, path)) {
        all.walk(source, table, ("", 3 + rank, ""));
      }
    }
    if let (Some(model), Ok(one)) = (&shipped.model, all.setting("model")) {
      all.give(one, json!(model), (("--model".to_owned(), 0), usize::MAX - 1));
    }
    if let Some(source) = &own {
      all.walk(source, source.doc.as_table(), ("", usize::MAX, ""));
    }
    for (name, (value, from)) in known {
      let Some(from) = from.as_ref().filter(|from| [None, Some(name.clone())].into_iter().any(|which| all.lost.contains(&(from.0.clone(), which)))) else { continue };
      let rank = files.iter().position(|file| *file == from.0).map_or(1, |at| if at == 2 { usize::MAX } else { at + 1 });
      if let Ok(one) = all.setting(name) && one.fits(value).is_ok() {
        all.give(one, value.clone(), (from.clone(), rank));
      }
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

  /// Take each value that a table gives, over what the tables before it gave. `rank` is the place of that table among them, and `pattern`
  /// names the models that its part is for, or nothing.
  fn walk(&mut self, source: &Source, table: &dyn TableLike, (head, rank, pattern): (&str, usize, &str)) {
    // What is for some models comes last, since the same table can name the service that they are of.
    let (last, first): (Vec<_>, Vec<_>) = table.iter().partition(|(name, _)| *name == "models");
    for (name, item) in first.into_iter().chain(last) {
      let plainly = format!("{head}{name}");
      let key = if pattern.is_empty() { plainly.clone() } else { moded(pattern, &plainly) };
      let at = table.key(name).and_then(toml_edit::Key::span).or_else(|| item.span()).map_or(0, |span| span.start);
      let line = line(source.doc.raw(), at);
      let under = format!("{plainly}.");
      let within = item.as_table_like().filter(|_| self.key(&plainly).is_none());
      let why = if let Some(table) = within && key == "models" {
        for (pattern, item) in table.iter() {
          if let Some(table) = item.as_table_like() {
            self.walk(source, table, ("", rank, pattern));
          }
        }
        continue;
      } else if let Some(table) = within && self.keys.iter().any(|one| one.one.key.starts_with(&under)) {
        self.walk(source, table, (&under, rank, pattern));
        continue;
      } else {
        let value = plain(item);
        match self.setting(&key).and_then(|one| one.fits(&value).map(|()| one)) {
          Ok(one) => {
            self.give(one, value, ((source.file.clone(), line), rank));
            continue;
          }
          Err(why) => why,
        }
      };
      self.lost.insert((source.file.clone(), Some(key.clone())));
      self.wrong.push(Wrong { file: source.file.clone(), line, key, why });
    }
  }

  fn give(&mut self, one: Setting, value: Value, (from, rank): ((String, usize), usize)) {
    if let Some(key) = self.keys.iter_mut().find(|key| key.one.key == one.key) {
      (key.value, key.from, key.rank) = (value, Some(from), rank);
    } else {
      self.keys.push(Key { one, value, from: Some(from), rank, with: Vec::new(), why: None });
    }
    self.name();
  }

  /// Give each kit the models that its settings name.
  fn name(&mut self) {
    for kit in &mut self.kits {
      let given = self.keys.iter().find(|key| key.one.key == kit.names).and_then(|key| key.value.as_array());
      let more = given.into_iter().flatten().filter_map(|one| Some(format!("{}/*", one.get("name")?.as_str()?)));
      let more: Vec<String> = more.filter(|one| !kit.fixed.contains(one)).collect();
      kit.models = kit.fixed.iter().cloned().chain(more).collect();
    }
  }

  /// The setting that a key names, by its whole name, or why there is none.
  fn setting(&self, key: &str) -> Outcome<Setting> {
    let find = |key: &str| self.key(key).map(|key| key.one.clone()).ok_or_else(|| self.unknown(key));
    let Some((pattern, plain)) = modeled(key) else { return find(key) };
    let models = || self.kits.iter().flat_map(|kit| kit.models.iter().map(String::as_str));
    if !models().any(|model| meets(pattern, model)) {
      return Err(format!("no kit answers for a model such as {pattern}{}. They answer for {}", near(pattern, models()), models().collect::<Vec<_>>().join(", ")));
    }
    let one = find(plain)?;
    if !self.kits.iter().any(|kit| kit.settings.iter().any(|one| one.key == plain)) {
      return Err(format!("{plain} counts for all models: only what a kit does can differ from one to another"));
    }
    Ok(Setting { key: moded(pattern, plain), ..one })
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

  pub(crate) fn windows(&self, taken: &BTreeSet<String>) -> impl Iterator<Item = (&str, PathBuf)> {
    let more = taken.iter().filter(|name| !self.runs(name)).filter_map(|name| self.wanted(name).ok());
    self.running().chain(more).map(|kit| (kit.name.as_str(), kit.folder.join("window.py")))
  }

  /// Each model that a kit answers for, who answers for it as the program of the kit says it, and why it cannot be used now when it cannot.
  pub(crate) fn models(&self, home: &Path, ask: impl Fn(&Kit, &Value) -> Value) -> Value {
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
      let told = if kit.who && why.is_none() { ask(kit, &json!({"models": kit.models, "settings": self.given(kit, "")})) } else { Value::Null };
      models.extend(kit.models.iter().map(|name| {
        let said = |what: &str| told.get(name)?.get(what)?.as_str();
        let why = why.as_deref().or_else(|| said("why"));
        json!({"name": name, "kit": kit.name, "efforts": efforts(kit, name), "ready": why.is_none(), "why": why, "who": said("who")})
      }));
    }
    json!(models)
  }

  /// A model with another effort at the end of its name, or with none for `default`.
  pub(crate) fn effort(&self, model: &str, level: &str) -> Outcome<String> {
    let kit = self.running().find(|kit| kit.answers(model)).ok_or_else(|| format!("no kit that is on answers for the model {model}"))?;
    let (name, _) = split(kit, model);
    if level == "default" { return Ok(name.to_owned()) }
    fits(kit, name, level).map(|()| format!("{name}/{level}"))
  }

  /// Whether a kit that runs answers for a model with the effort in its name, or what they answer for.
  pub(crate) fn takes(&self, model: &str) -> Outcome<()> {
    let models = || self.running().flat_map(|kit| kit.models.iter().map(String::as_str));
    if let Some(kit) = self.running().find(|kit| kit.answers(model)) {
      let whole = |name: &str| kit.models.iter().any(|one| one == name || one.ends_with('*') && names(one, name));
      return match split(kit, model) {
        (name, Some(level)) => fits(kit, name, level),
        (name, None) if whole(name) => Ok(()),
        (name, None) => name.rsplit_once('/').map_or(Ok(()), |(name, level)| if efforts(kit, name).is_empty() { Ok(()) } else { fits(kit, name, level) }),
      };
    }
    Err(format!("no kit that is on answers for the model {model}{}. They answer for {}", near(model, models()), models().collect::<Vec<_>>().join(", ")))
  }

  /// A kit that an agent asks for by itself, unless a person turned it off.
  pub(crate) fn wanted(&self, name: &str) -> Outcome<&Kit> {
    let kit = self.kit(name).ok_or_else(|| self.unknown(&format!("kits.{name}")))?;
    match self.key(&format!("kits.{name}.on")) {
      Some(Key { value: Value::Bool(false), from: Some((file, line)), .. }) => Err(format!("the kit {name} is turned off in {file}:{line}")),
      Some(Key { value: Value::Bool(false), why: Some(why), .. }) => Err(format!("the kit {name} is {why}")),
      _ => Ok(kit),
    }
  }

  /// Whether a program of a kit may run beside the window of a person. A kit that came with a folder is not enough for that: he must have
  /// turned it on himself, in the part of his own file for that folder. Elsewhere in his file the name can be meant for another kit.
  pub(crate) fn trusts(&self, shipped: &Shipped, home: &Path, name: &str) -> Outcome<&Kit> {
    let kit = self.wanted(name)?;
    let mine = parsed(home, &shipped.mine).ok().flatten();
    let parts = mine.as_ref().and_then(|mine| mine.doc.get("project")?.as_table_like());
    let on = |part: &Item| part.get("kits").and_then(|kits| kits.get(name)?.get("on")?.as_bool()) == Some(true);
    let own = [&shipped.root, &shipped.home].into_iter().any(|place| kit.folder.starts_with(place.join("kits")));
    if own || parts.is_some_and(|all| all.iter().any(|(path, part)| kit.folder.starts_with(long(home, path)) && on(part))) {
      return Ok(kit);
    }
    Err(format!("the kit {name} came with this folder, so it starts no program on your machine until you turn it on for this folder: /config kits.{name}.on true place=here"))
  }

  /// Each setting of a kit, by its own name, as it holds for a model.
  pub(crate) fn given(&self, kit: &Kit, model: &str) -> Value {
    let head = format!("kits.{}.", kit.name);
    let folder = ("folder".to_owned(), json!(kit.folder.display().to_string()));
    kit.settings.iter().filter_map(|one| Some((one.key.strip_prefix(&head)?.to_owned(), self.holds(&one.key, model)?.value.clone()))).chain([folder]).collect::<Map<_, _>>().into()
  }

  /// What gives the value of a setting for a model: the last file that names it, and in that file the longest pattern that names the model.
  fn holds(&self, key: &str, model: &str) -> Option<&Key> {
    let fits = |one: &&Key| match modeled(&one.one.key) {
      Some((pattern, plain)) => plain == key && names(pattern, model),
      None => one.one.key == key,
    };
    self.keys.iter().filter(fits).max_by_key(|one| (one.rank, modeled(&one.one.key).map_or(0, |(pattern, _)| pattern.len() + 1)))
  }

  /// Whether a file or a folder changed since all was read.
  pub(crate) fn stale(&self) -> bool {
    self.stamps.iter().any(|(path, was)| stamp(path) != *was)
  }

  /// Each setting that differs from what the log last said of it, as an event, with that value from now on.
  pub(crate) fn changes(&self, known: &mut Known) -> Vec<(String, Value)> {
    let mut changes = Vec::new();
    for Key { one, value, from, .. } in &self.keys {
      let was = known.get(&one.key).map_or(if modeled(&one.key).is_some() { &Value::Null } else { &one.default }, |(value, _)| value);
      if was != value {
        changes.push((one.key.clone(), json!(["set", one.key, value, was, from.as_ref().map(|from| &from.0), from.as_ref().map(|from| from.1)])));
      }
      known.insert(one.key.clone(), (value.clone(), from.clone()));
    }
    let gone: Vec<String> = known.keys().filter(|key| modeled(key).is_some() && self.key(key).is_none()).cloned().collect();
    for key in gone {
      let was = known.remove(&key).map(|(value, _)| value);
      changes.push((key.clone(), json!(["set", key, null, was, null, null])));
    }
    changes
  }

  /// As the socket gives it.
  pub(crate) fn said(&self) -> Value {
    let fields = |one: &Setting| one.fields.iter().map(|field| json!({"key": field.key, "type": field.kind, "about": field.about})).collect::<Vec<_>>();
    let keys = self.keys.iter().map(|Key { one, value, from, with, why, .. }| {
      let mut said = json!({"key": one.key, "value": value, "default": one.default, "type": one.kind, "about": one.about, "file": from.as_ref().map(|from| &from.0), "line": from.as_ref().map(|from| from.1)});
      if let Some(said) = said.as_object_mut() {
        said.extend([("fields", json!(fields(one))), ("with", json!(with)), ("why", json!(why))].into_iter().filter(|(_, more)| more.as_array().map_or(!more.is_null(), |all| !all.is_empty())).map(|(name, more)| (name.to_owned(), more)));
      }
      said
    });
    json!({"keys": keys.collect::<Vec<_>>(), "wrong": self.wrong.iter().map(|one| json!({"file": one.file, "line": one.line, "key": one.key, "why": one.why})).collect::<Vec<_>>()})
  }

  /// A JSON Schema of `furb.toml`, by which an editor completes and checks each key as `walk` does.
  pub(crate) fn schema(&self) -> Value {
    let kits = self.kits.iter().map(|kit| {
      let all = schemas([&kit.on].into_iter().chain(&kit.settings), &format!("kits.{}.", kit.name));
      (kit.name.clone(), json!({"type": "object", "description": kit.on.about, "properties": all, "additionalProperties": false}))
    });
    let kits: Map<_, _> = kits.collect();
    let core = schemas(self.keys.iter().map(|key| &key.one).filter(|one| !one.key.starts_with("kits.") && modeled(&one.key).is_none()), "");
    let whole = |others: Value| {
      let mut all = core.clone();
      let some: Map<_, _> = self.kits.iter().filter(|kit| !kit.settings.is_empty()).map(|kit| {
        (kit.name.clone(), json!({"type": "object", "properties": schemas(&kit.settings, &format!("kits.{}.", kit.name)), "additionalProperties": false}))
      }).collect();
      let some = json!({"type": "object", "properties": {"kits": {"type": "object", "properties": some, "additionalProperties": others}}, "additionalProperties": false});
      all.insert("models".to_owned(), json!({"type": "object", "additionalProperties": some, "description": "What a kit does with some models alone, by their name or its start, such as [models.\"opus*\".kits.clock]"}));
      all.insert("kits".to_owned(), json!({"type": "object", "properties": kits, "additionalProperties": others}));
      all
    };
    // Another folder can hold kits that this one lacks, so its part takes any name of a kit.
    let part = json!({"type": "object", "properties": whole(json!({"type": "object"})), "additionalProperties": false});
    let mut all = whole(json!(false));
    all.insert("project".to_owned(), json!({"type": "object", "additionalProperties": part, "description": "What you alone want in one project, by its folder, such as [project.\"~/src/name\"]. It stands in your own file alone"}));
    json!({"$schema": "http://json-schema.org/draft-07/schema#", "title": TITLE, "type": "object", "properties": all, "additionalProperties": false})
  }

  /// Keep the schema that the file of the person names, under the lock of the settings. That file serves each folder, so no kit of a
  /// project is in it. A file that furb did not make stays, and `read` tells it.
  fn keep(shipped: &Shipped, places: &Places) -> Outcome<()> {
    let nowhere = Places { folder: shipped.home.clone(), ..places.clone() };
    let schema = format!("{:#}\n", Self::read(shipped, &nowhere, None, &Known::new()).schema());
    let path = shipped.home.join(SCHEMA);
    if !ours(&path) || fs::read_to_string(&path).is_ok_and(|old| old == schema) { Ok(()) } else { files::replace(&path, schema.as_bytes()).map_err(|why| format!("{}: {why}", path.display())) }
  }

  /// These settings, with the schema of the person kept beside them. Only an editor needs it, so its loss is told and stops nothing.
  pub(crate) fn kept(mut self, shipped: &Shipped, places: &Places) -> Self {
    let kept = locked(shipped).map_err(|why| why.to_string()).and_then(|_lock| Self::keep(shipped, places));
    if let Err(why) = kept {
      self.wrong.push(Wrong { file: short(&places.home, &shipped.home.join(SCHEMA)), line: 0, key: String::new(), why });
    }
    self
  }

  /// What is wrong, a line for each.
  pub(crate) fn faults(&self) -> String {
    self.wrong.iter().fold(String::new(), |mut all, one| {
      let _written = writeln!(all, "{}:{}: {}{}{}", one.file, one.line, one.key, if one.key.is_empty() { "" } else { ": " }, one.why);
      all
    })
  }

  /// Each setting for a person, or one of them.
  pub(crate) fn told(&self, which: &str) -> Outcome<String> {
    let mut told = String::new();
    let which = &self.setting(which).map_or_else(|_| which.to_owned(), |one| one.key);
    let within = |key: &str| key == which || key.starts_with(&format!("{which}."));
    let some: Vec<&Key> = self.keys.iter().filter(|one| which.is_empty() || within(&one.one.key) || modeled(&one.one.key).is_some_and(|(_, plain)| within(plain))).collect();
    if some.is_empty() {
      return modeled(which).filter(|_| self.setting(which).is_ok()).map_or_else(|| Err(self.unknown(which)), |(_, plain)| self.told(plain));
    }
    for Key { one, value, from, why, .. } in some {
      let from = from.as_ref().map_or_else(|| "default".to_owned(), |(file, line)| format!("{file}:{line}"));
      let about = if one.key == *which { one.about.as_str() } else { one.about.lines().next().unwrap_or_default() };
      let default = if one.default == *value { String::new() } else { format!(", by default {}", written(&one.default)) };
      let _written = writeln!(told, "{} = {}  ({})\n    {about}\n    {}{default}", one.key, written(value), why.as_ref().unwrap_or(&from), one.kind);
    }
    Ok(told + &self.faults())
  }

  /// What a person wants a setting to be, or why it cannot be that. Nothing stands for the default.
  pub(crate) fn wants(&self, key: &str, said: &Value) -> Outcome<Option<Value>> {
    let one = &self.setting(key)?;
    if said.as_str().is_some_and(|text| text.trim() == "default") {
      return Ok(None);
    }
    let value = said.as_str().map_or_else(|| said.clone(), |text| one.typed(text));
    one.fits(&value).map_err(|why| format!("{key}: {why}"))?;
    Ok(Some(value))
  }

  /// Write a setting into the file where it counts: the one that `place` names, else that of the session when it gives the value now, else
  /// yours, and there in the part of this folder when the project or that part gives the value now. It says the file, the line, the old value and the new one.
  pub(crate) fn set(&self, shipped: &Shipped, places: &Places, asked: &Wish) -> Outcome<String> {
    let one = self.setting(&asked.key)?;
    let (key, place) = (one.key.as_str(), asked.place.as_str());
    let want = self.wants(key, &asked.value)?;
    let (home, folder) = (&places.home, &places.folder);
    let shared = folder.join(".furb/furb.toml");
    let (pattern, plain) = modeled(key).unwrap_or(("", key));
    // What gives the value now, or the value for all models while none stands for these.
    let from = [key, plain].into_iter().find_map(|key| self.key(key)?.from.as_ref()).map(|(file, _)| file.as_str());
    let path = match place {
      "" if from == Some(&short(home, &shipped.own)) => &shipped.own,
      "" | "mine" | "here" => &shipped.mine,
      "project" => &shared,
      "session" => &shipped.own,
      other if other.starts_with(['~', '/']) => &shipped.mine,
      _ => return Err(format!("a setting goes to mine, here, project, session or a folder such as ~/src, and not to {place}")),
    };
    let fault = |why: io::Error| format!("{}: {why}", path.display());
    let _lock = locked(shipped).map_err(fault)?;
    let (head, text) = match fs::read_to_string(path) {
      Err(why) if why.kind() == io::ErrorKind::NotFound => (if *path == shipped.mine { named(shipped) } else { String::new() } + HEAD, String::new()),
      got => (String::new(), got.map_err(fault)?),
    };
    let mut doc: DocumentMut = text.parse().map_err(|why: toml_edit::TomlError| format!("{}:{}: mend this first: {}", short(home, path), line(&text, why.span().map_or(0, |span| span.start)), why.message().trim()))?;
    let within = |item: &Item, key: &str| parts(key).iter().try_fold(item, |item, part| item.get(part)).is_some();
    let parted = || doc.get("project").and_then(Item::as_table_like).into_iter().flat_map(|all| all.iter());
    let gives = |key: &str| parted().filter(|(name, item)| folder.starts_with(long(home, name)) && within(item, key)).max_by_key(|(name, _)| name.len());
    let own = parted().find(|(name, _)| long(home, name) == *folder);
    let common = from == Some(&short(home, &shared));
    let part = match place {
      "" if *path == shipped.mine => gives(key).or_else(|| gives(plain)).or(own.filter(|_| common)).map(|(name, _)| name.to_owned()).or_else(|| common.then(|| short(home, folder))),
      other if other.starts_with(['~', '/']) => Some(other.to_owned()),
      "here" => Some(own.map_or_else(|| short(home, folder), |(name, _)| name.to_owned())),
      _ => None,
    };
    let mut way: Vec<String> = part.map_or_else(Vec::new, |part| vec!["project".to_owned(), part]);
    way.extend(parts(key).into_iter().map(str::to_owned));
    put(&mut doc, &way, want.as_ref()).map_err(|why| format!("{}: {why}", short(home, path)))?;
    Self::keep(shipped, places)?;
    files::replace(path, format!("{head}{doc}").as_bytes()).map_err(fault)?;
    let new = Self::read(shipped, places, Some(self), &Known::new());
    let told = |one: Option<&Key>| one.map_or_else(|| "nothing".to_owned(), |one| written(&one.value));
    let source = |one: &Key| one.why.clone().or_else(|| one.from.as_ref().map(|(file, line)| format!("{file}:{line}")));
    let (was, now) = (self.key(key), new.key(key));
    let source_now = now.and_then(source).unwrap_or_else(|| format!("{}, as {} no longer gives it", if pattern.is_empty() { "the default" } else { "what counts for all models holds" }, short(home, path)));
    let mut said = format!("{key} was {} and is {} ({source_now})", told(was), told(now));
    let wins = new.holds(plain, pattern.trim_end_matches('*'));
    if let (Some(want), Some(wins)) = (&want, wins) && *want != wins.value {
      let _written = write!(said, ". But {} holds, since {} wins over {}", written(&wins.value), source(wins).unwrap_or_default(), short(home, path));
    }
    for one in new.keys.iter().filter(|one| pattern.is_empty() && now.is_some_and(|now| one.rank >= now.rank)) {
      if let Some((pattern, _)) = modeled(&one.one.key).filter(|(_, of)| *of == key) {
        let _written = write!(said, ". For {pattern} {} holds ({})", written(&one.value), source(one).unwrap_or_default());
      }
    }
    Ok(said)
  }
}

/// Whether furb may write its schema at this path: nothing stands there, or a schema that furb made.
fn ours(path: &Path) -> bool {
  match fs::read_to_string(path) {
    Ok(text) => serde_json::from_str::<Value>(&text).is_ok_and(|schema| schema.get("title").and_then(Value::as_str) == Some(TITLE)),
    Err(why) => why.kind() == io::ErrorKind::NotFound && !path.is_symlink(),
  }
}

/// The lock of all that furb writes of its settings, until it is dropped.
fn locked(shipped: &Shipped) -> io::Result<fs::File> {
  let lock = fs::OpenOptions::new().create(true).truncate(false).write(true).open(shipped.home.join("config.lock"))?;
  lock.lock()?;
  Ok(lock)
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
