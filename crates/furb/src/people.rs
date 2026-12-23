//! people: what each person may do in a session, and who is there. The log holds both in rows of no mind, so no heap is asked and no model
//! wakes: a right counts from the moment at which its row stands, also while a mind computes or cannot go on.
use crate::{config::near, fault::{Fault, Result}};
use furb_machine::files::Answer;
use serde_json::{Value, json};
use std::{borrow::Cow, collections::{BTreeMap, BTreeSet}, fmt::Write as _, path::Path, process::Command};

/// How long a person whose last window closed still counts as here, in seconds: a link that comes back at once is no news.
const GRACE: f64 = 10.0;

/// What a person may do. Each right holds those before it.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub(crate) enum May {
  Nothing,
  Read,
  Speak,
  Command,
}

impl May {
  pub(crate) fn of(word: &str) -> Answer<Self> {
    let known = [Self::Nothing, Self::Read, Self::Speak, Self::Command].into_iter().find(|may| may.word() == word);
    known.ok_or_else(|| format!("a person may read, speak or command, each with those before it, or nothing, and not {word:?}"))
  }

  pub(crate) const fn word(self) -> &'static str {
    match self {
      Self::Nothing => "nothing",
      Self::Read => "read",
      Self::Speak => "speak",
      Self::Command => "command",
    }
  }

  /// What an event of a person takes.
  pub(crate) fn needed(kind: &str, said: &str) -> Self {
    match kind {
      "say" | "answer" | "stop" => Self::Speak,
      "prompt" => serde_json::from_str::<Vec<Value>>(said).map_or(Self::Command, |words| {
        Self::asking(words.get(2).and_then(Value::as_str).unwrap_or_default(), words.get(4).and_then(Value::as_array).is_some_and(|craft| !craft.is_empty()))
      }),
      _ => Self::Command,
    }
  }

  /// What a prompt takes. Its first programs run as they stand, and so does a shape that calls something, with no model between.
  pub(crate) fn asking(shape: &str, crafted: bool) -> Self {
    if crafted || shape.contains('(') { Self::Command } else { Self::Speak }
  }
}

/// An event as a mind hears it. The row of a prompt names the person who asked in a sixth word, and here the text names him, so an engine
/// that an older build gave to a mind takes it as it is.
pub(crate) fn spoken(said: &str) -> Cow<'_, str> {
  match serde_json::from_str::<(String, String, String, String, Value, String)>(said) {
    Ok((kind, id, shape, text, craft, who)) if kind == "prompt" => Cow::Owned(json!([kind, id, shape, format!("{text}\n[{who} asks]"), craft]).to_string()),
    _ => Cow::Borrowed(said),
  }
}

/// Where a person is, as the log says it.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Place {
  Never,
  Here,
  Gone(f64),
}

#[derive(Debug)]
struct Person {
  may: May,
  place: Place,
  /// When a window of his was last open.
  seen: f64,
}

#[derive(Debug)]
pub(crate) struct People {
  owner: String,
  all: BTreeMap<String, Person>,
  /// When this daemon began, since each window needs a moment to find it.
  began: f64,
  /// It grows with each change, so a client is told each one once.
  pub(crate) changed: u64,
}

/// The name of the account that this process runs as. The system gives it, and no variable that a client can set.
#[expect(clippy::disallowed_methods, reason = "it ends at once, and it runs once before the session begins")]
pub(crate) fn account() -> Result<String> {
  let done = Command::new("id").arg("-un").output().map_err(Fault::at(Path::new("id")))?;
  let name = String::from_utf8_lossy(&done.stdout).trim().to_owned();
  if name.is_empty() { Err(Fault::Refused("this account has no name: id -un gives none".to_owned())) } else { Ok(format!("@{name}")) }
}

/// The name of a person as a session writes it, or why it is none.
pub(crate) fn name(word: &str) -> Answer<String> {
  let plain = word.strip_prefix('@').unwrap_or(word);
  let fits = plain.starts_with(|sign: char| sign.is_ascii_alphanumeric()) && plain.chars().all(|sign| sign.is_ascii_alphanumeric() || "._-".contains(sign));
  if !fits || plain == "people" {
    return Err(format!("{word:?} is no name of a person: take letters, numbers, dots and dashes, as bob"));
  }
  Ok(format!("@{plain}"))
}

pub(crate) fn ago(seconds: f64) -> String {
  match seconds {
    s if s < 60.0 => format!("{s:.0} s"),
    s if s < 3600.0 => format!("{:.0} min", s / 60.0),
    s if s < 172_800.0 => format!("{:.0} h", s / 3600.0),
    s => format!("{:.0} days", s / 86400.0),
  }
}

/// Somebody of whom the log says nothing yet.
const NEW: Person = Person { may: May::Nothing, place: Place::Never, seen: 0.0 };

impl People {
  /// The people of a session from the rows that the log holds. Who was there when the last daemon ended has until the end of the grace to come
  /// back, and else he is gone since the last thing that the log heard.
  pub(crate) fn new(owner: String, rows: &[String], last: f64, now: f64) -> Result<Self> {
    let mut all = Self { all: BTreeMap::new(), owner: owner.clone(), began: now, changed: 1 };
    for row in rows {
      all.heard(row)?;
    }
    all.all.entry(owner).or_insert(NEW).may = May::Command;
    for one in all.all.values_mut() {
      one.seen = last;
    }
    Ok(all)
  }

  /// Take a row that stands in the log. Nothing else changes a right or a place.
  pub(crate) fn heard(&mut self, said: &str) -> Result<()> {
    let row: Vec<Value> = serde_json::from_str(said)?;
    let word = |at: usize| row.get(at).and_then(Value::as_str).unwrap_or_default();
    let one = self.all.entry(word(1).to_owned()).or_insert(NEW);
    match word(0) {
      "right" => one.may = May::of(word(2)).unwrap_or(May::Nothing),
      "came" => one.place = Place::Here,
      "gone" => one.place = Place::Gone(row.get(2).and_then(Value::as_f64).unwrap_or(0.0)),
      _ => {}
    }
    self.changed += 1;
    Ok(())
  }

  pub(crate) fn owner(&self) -> &str {
    &self.owner
  }

  /// The right of a person. The owner of the machine holds every one, since the files of the session are his.
  pub(crate) fn may(&self, who: &str) -> May {
    if who == self.owner { May::Command } else { self.all.get(who).map_or(May::Nothing, |one| one.may) }
  }

  /// Who gets which right, when `by` may give it. A mind does what each speaker asks of it, so it takes rights and gives none: a speaker
  /// would get more than he has by asking for it.
  pub(crate) fn gives(&self, by: &str, who: &str, may: &str) -> Answer<(String, May)> {
    let (who, may) = (name(who)?, May::of(may)?);
    let person = by.starts_with('@');
    if who == self.owner {
      Err(format!("{who} owns this machine and all that stands on it, so nobody gives or takes his rights"))
    } else if person && self.may(by) < May::Command {
      Err(format!("{by} may not change who takes part here"))
    } else if !person && may > self.may(&who) {
      Err(format!("only a person gives a right: he types /allow {} {} himself", who.trim_start_matches('@'), may.word()))
    } else {
      Ok((who, may))
    }
  }

  /// Whether somebody of this name takes part, or who may have been meant.
  pub(crate) fn known(&self, who: &str) -> Answer<()> {
    if self.may(who) > May::Nothing {
      return Ok(());
    }
    let here: Vec<&str> = self.all.iter().filter(|(name, _)| self.may(name) > May::Nothing).map(|(name, _)| name.as_str()).collect();
    Err(format!("nobody here has the name {who}{}. Here are {}", near(who, here.iter().copied()), here.join(", ")))
  }

  /// The rows that say who came and who is gone, when `here` names each one with an open window.
  pub(crate) fn look(&mut self, here: &BTreeSet<String>, now: f64) -> Vec<Value> {
    let mut rows = Vec::new();
    for (name, one) in &mut self.all {
      if here.contains(name) {
        one.seen = now;
        if one.place != Place::Here {
          rows.push(json!(["came", name]));
        }
      } else if one.place == Place::Here && now >= one.seen.max(self.began) + GRACE {
        rows.push(json!(["gone", name, one.seen]));
      }
    }
    rows
  }

  /// When somebody next counts as gone.
  pub(crate) fn due(&self) -> f64 {
    self.all.values().filter(|one| one.place == Place::Here).map(|one| one.seen.max(self.began) + GRACE).fold(f64::INFINITY, f64::min)
  }

  /// What a client is told: who he is, what he may do, and who else takes part.
  pub(crate) fn told(&self, who: &str) -> Value {
    let all = self.all.iter().filter(|(name, _)| self.may(name) > May::Nothing).map(|(name, one)| {
      let gone = if let Place::Gone(at) = one.place { Some(at) } else { None };
      json!({"name": name, "may": self.may(name).word(), "owner": *name == self.owner, "here": one.place == Place::Here, "gone": gone})
    });
    json!({"you": who, "may": self.may(who).word(), "people": all.collect::<Vec<_>>()})
  }

  /// The same as a text.
  pub(crate) fn list(&self, now: f64) -> String {
    let mut told = String::new();
    for (name, one) in self.all.iter().filter(|(name, _)| self.may(name) > May::Nothing) {
      let place = match one.place {
        Place::Never => "never came".to_owned(),
        Place::Here => "is here".to_owned(),
        Place::Gone(at) => format!("is gone for {}", ago(now - at)),
      };
      let _written = writeln!(told, "{name} {place}, and may {}{}", self.may(name).word(), if *name == self.owner { ", as the owner of this machine" } else { "" });
    }
    told.trim_end().to_owned()
  }
}

#[cfg(test)]
mod tests {
  use super::*;

  fn people(rows: &[&str]) -> People {
    People::new("@ada".to_owned(), &rows.iter().map(|row| (*row).to_owned()).collect::<Vec<_>>(), 50.0, 100.0).unwrap()
  }

  #[test]
  fn a_mind_reads_who_asked() {
    let row = r#"["prompt","prompt2","str","lunch?",[],"@bob"]"#;
    assert_eq!(spoken(row), r#"["prompt","prompt2","str","lunch?\n[@bob asks]",[]]"#);
    for same in [r#"["prompt","main.prompt2","str","lunch?",[]]"#, r#"["say","@bob","","","lunch?"]"#] {
      assert_eq!(spoken(same), same);
    }
  }

  #[test]
  fn a_right_is_the_last_one_of_the_log_and_that_of_the_owner_never_changes() {
    let all = people(&[r#"["right","@bob","command","@ada"]"#, r#"["right","@bob","read","@ada"]"#, r#"["right","@ada","nothing","@bob"]"#]);
    assert_eq!([all.may("@ada"), all.may("@bob"), all.may("@eve")], [May::Command, May::Read, May::Nothing]);
  }

  #[test]
  fn who_comes_back_within_the_grace_was_never_gone_and_a_start_after_a_kill_knows_who_left() {
    let mut all = people(&[r#"["right","@bob","read","@ada"]"#, r#"["came","@bob"]"#]);
    let (none, bob) = (BTreeSet::new(), BTreeSet::from(["@bob".to_owned()]));
    assert_eq!(all.look(&none, 109.0), [Value::Null; 0]);
    assert_eq!(all.look(&bob, 109.5), [Value::Null; 0]);
    assert_eq!(all.look(&none, 119.0), [Value::Null; 0]);
    assert_eq!(all.due(), 119.5);
    assert_eq!(all.look(&none, 119.5), [json!(["gone", "@bob", 109.5])]);
    let mut late = people(&[r#"["came","@ada"]"#]);
    assert_eq!(late.look(&none, 110.0), [json!(["gone", "@ada", 50.0])]);
  }

  #[test]
  fn a_mind_takes_rights_and_gives_none() {
    let all = people(&[r#"["right","@bob","speak","@ada"]"#]);
    assert_eq!(all.gives("main", "bob", "read"), Ok(("@bob".to_owned(), May::Read)));
    assert!(all.gives("main", "bob", "command").unwrap_err().contains("only a person gives a right"));
    assert!(all.gives("@bob", "bob", "command").is_err() && all.gives("@ada", "eve", "speak").is_ok() && all.gives("@ada", "ada", "read").is_err());
  }

  #[test]
  fn a_prompt_that_runs_code_takes_the_right_of_a_command() {
    let needs = |shape: &str, craft: Value| May::needed("prompt", &json!(["prompt", null, shape, "text", craft, "@bob"]).to_string());
    assert_eq!(needs("list[str]", json!([])), May::Speak);
    assert_eq!([needs("str", json!(["close(1)"])), needs("print(1)", json!([])), May::needed("prompt", "no JSON")], [May::Command; 3]);
  }

  #[test]
  fn a_name_holds_nothing_that_a_shell_or_a_file_of_keys_reads() {
    assert_eq!(name("@bob.b-2"), Ok("@bob.b-2".to_owned()));
    for bad in ["", "@", "people", "a b", "a\"b", "a'b", "-a", "a\nb", "$a"] {
      assert!(name(bad).is_err(), "{bad:?}");
    }
  }
}
