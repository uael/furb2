//! people: what each person may do in a session, and who is there. The log holds both in rows of no mind, so no heap is asked and no model
//! wakes: a right counts from the moment at which its row stands, also while a mind computes or cannot go on.
use crate::{config::near, fault::Result};
use furb_machine::files::Answer;
use serde_json::{Value, json};
use std::{borrow::Cow, collections::{BTreeMap, BTreeSet}, fmt::Write as _};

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
    match word {
      "nothing" => Ok(Self::Nothing),
      "read" => Ok(Self::Read),
      "speak" => Ok(Self::Speak),
      "command" => Ok(Self::Command),
      _ => Err(format!("a person may read, speak or command, each with those before it, or nothing, and not {word:?}")),
    }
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
}

/// When the last window of a person closed, and from when on he counts as gone.
#[derive(Debug)]
struct Left {
  at: f64,
  until: f64,
}

#[derive(Debug)]
pub(crate) struct People {
  owner: String,
  all: BTreeMap<String, Person>,
  left: BTreeMap<String, Left>,
  /// It grows with each change, so a client is told each one once.
  pub(crate) changed: u64,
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

impl People {
  /// The people of a session from the rows that the log holds. Who was there when the last daemon ended has until the end of the grace to come
  /// back, and else he is gone since the last thing that the log heard.
  pub(crate) fn new(owner: String, rows: &[String], last: f64, now: f64) -> Result<Self> {
    let mut all = Self { all: BTreeMap::from([(owner.clone(), Person { may: May::Command, place: Place::Never })]), owner, left: BTreeMap::new(), changed: 1 };
    for row in rows {
      all.heard(row)?;
    }
    let here = all.all.iter().filter(|(_, one)| one.place == Place::Here);
    all.left = here.map(|(name, _)| (name.clone(), Left { at: last, until: now + GRACE })).collect();
    Ok(all)
  }

  /// Take a row that stands in the log. Nothing else changes a right or a place.
  pub(crate) fn heard(&mut self, said: &str) -> Result<()> {
    let row: Vec<Value> = serde_json::from_str(said)?;
    let word = |at: usize| row.get(at).and_then(Value::as_str).unwrap_or_default();
    let one = self.all.entry(word(1).to_owned()).or_insert(Person { may: May::Nothing, place: Place::Never });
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

  /// Why somebody cannot get another right, when he cannot.
  pub(crate) fn fixed(&self, who: &str) -> Answer<()> {
    if who == self.owner { Err(format!("{who} owns this machine and all that stands on it, so nobody gives or takes his rights")) } else { Ok(()) }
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
    for (name, one) in &self.all {
      if here.contains(name) {
        self.left.remove(name);
        if one.place != Place::Here {
          rows.push(json!(["came", name]));
        }
      } else if one.place == Place::Here {
        let left = self.left.entry(name.clone()).or_insert(Left { at: now, until: now + GRACE });
        if left.until <= now {
          rows.push(json!(["gone", name, left.at]));
          self.left.remove(name);
        }
      }
    }
    rows
  }

  /// When somebody next counts as gone.
  pub(crate) fn due(&self) -> f64 {
    self.left.values().map(|left| left.until).fold(f64::INFINITY, f64::min)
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
    assert_eq!(all.look(&none, 120.0), [Value::Null; 0]);
    assert_eq!(all.due(), 130.0);
    assert_eq!(all.look(&none, 130.0), [json!(["gone", "@bob", 120.0])]);
    let mut late = people(&[r#"["came","@ada"]"#]);
    assert_eq!(late.look(&none, 110.0), [json!(["gone", "@ada", 50.0])]);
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
