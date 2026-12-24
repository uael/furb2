//! clear: how an agent begins anew. It goes back to before the first word that somebody said to it, so nothing is deleted, and each past that it left
//! can come back. No kit is asked, so it holds with none, and for an agent that cannot go on.
use super::{Session, Want, back::Way, said};
use crate::{Result, call::{self, Call}};
use furb_log::{Event, Left};
use furb_machine::now;
use furb_protocol::MAIN;
use serde_json::{json, value::RawValue};
use std::collections::BTreeMap;

/// What a person reads of the command.
pub(super) const ABOUT: &str = "Begin anew. `/clear back` brings the past again, `/clear stop` also ends what runs, `/clear list` tells the places";

impl Session {
  /// Do what `/clear` with these words says. What it cannot do is told, and changes nothing.
  pub(super) fn clear(&mut self, words: &str, event: Event) -> Result<()> {
    let own = |word: &&str| *word != "stop";
    let (all, stops) = (words.split_whitespace().filter(own).collect::<Vec<_>>(), !words.split_whitespace().all(|word| own(&word)));
    let to = match all.as_slice() {
      _ if *self.name == *MAIN && !event.key.as_ref().is_some_and(|key| key.starts_with('@')) => Err("only a person can clear main".to_owned()),
      ["list"] => return self.lists(&event),
      [] => self.log.heard_since_birth(None)?.map(|said| said.row).ok_or_else(|| format!("nothing was said to {} yet", self.name)),
      ["back"] => self.log.left_whole()?.first().map(|left| left.row).ok_or_else(|| format!("{} has no earlier context", self.name)),
      ["back", row] => row.parse().map_err(|_not_a_number| format!("{row} is not in the list of /clear list, which names each place to go back to")),
      _ => Err("say /clear, /clear stop, /clear back or /clear list".to_owned()),
    };
    let busy = if stops { Vec::new() } else { self.under_way()? };
    match to {
      Ok(row) if busy.is_empty() => {
        if self.asleep.is_some() {
          self.dozes(None)?;
        }
        let model = self.named().into_owned();
        self.leads(Way { to: row, model: Some(model), event, ..Way::default() })
      }
      Ok(_) => {
        self.tell(&event, Err(format!("{} is still working, so nothing changed. /clear{} stop stops this first: {}", self.name, words.trim_end(), busy.join(", "))));
        Ok(())
      }
      Err(why) => {
        self.tell(&event, Err(why));
        Ok(())
      }
    }
  }

  /// What would end with this past, in words. What a kit does for itself is none of it.
  fn under_way(&self) -> Result<Vec<String>> {
    let brief = |text: &str| text.lines().next().unwrap_or_default().chars().take(60).collect::<String>();
    let mut all = Vec::new();
    for ask in serde_json::from_str::<BTreeMap<String, &RawValue>>(&self.waits.now)?.keys() {
      all.extend(self.log.heard(ask)?.filter(|(_, who)| **who != *self.name).map(|(text, who)| format!("{ask} of {who} `{}`", brief(&text))));
    }
    all.extend(self.open.iter().filter(|(_, said)| call::by(said).is_some()).filter_map(|(name, said)| match Call::of(said) {
      Ok(Call::Reply(_)) => Some(format!("{name}, which it writes")),
      Ok(Call::Bash(one)) => Some(format!("{name} `{}`", brief(&one.command))),
      Ok(Call::Ask(one)) if *one.to != *self.name => Some(format!("{name} to {}", one.to)),
      _ => None,
    }));
    Ok(all)
  }

  /// Tell each past that the agent left to begin anew.
  fn lists(&mut self, event: &Event) -> Result<()> {
    let all = self.log.left_whole()?;
    let one = |left: &Left| format!("/clear back {}: {} said, left {:.0} min ago, the first: {:.60}", left.row, left.said.many, (now() - left.at) / 60.0, left.said.text.lines().next().unwrap_or_default());
    let text = if all.is_empty() { format!("{} has no earlier context", self.name) } else { all.iter().map(one).collect::<Vec<_>>().join("\n") };
    self.wants.extend(event.client.as_ref().map(|(client, key)| Want::Tell(*client, json!({"kept": key, "text": text}).to_string())));
    Ok(())
  }

  /// When the last thing that the agent heard is that it came back by the word of somebody, people read who said it and the way to undo it. The log
  /// alone says whether that is still to be told, so a kill between the two loses nothing.
  pub(super) fn tells_way(&mut self) -> Result<()> {
    let Some((row, key)) = self.log.returned()? else { return Ok(()) };
    let (who, name) = (key.split(' ').next().unwrap_or_default(), &self.name);
    let text = match self.log.heard_since_birth(Some(row))? {
      Some(left) if self.log.heard_since_birth(None)?.is_none() => format!("{who} began {name} anew. What was said before, {} in all, is set aside and not deleted: /clear back {row} brings it back.", left.many),
      _ => format!("{who} brought an earlier past of {name} back. /clear back {row} undoes it."),
    };
    self.queue.push_front((Event { key: Some(format!("clear {row}")), ..said(&("message", "furb", "@people", format!("/clear back {row}"), text)) }, 0));
    if self.life.is_none() && self.halted.is_none() { self.wake(None) } else { Ok(()) }
  }
}
