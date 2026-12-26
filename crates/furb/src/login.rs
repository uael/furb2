//! `furb login`: a sign-in at a provider from a terminal.

use furb_machine::{Fault, Result};
use furb_protocol::{Ears, Line, Mouth, Told, What, key};
use std::{io, process::{Command, Stdio}, thread};

pub(crate) fn login((mut mouth, mut ears): (Mouth, Ears), service: String, name: String) -> Result<()> {
  let line = |what| Line { key: key(), session: String::new(), by: String::new(), from: None, what };
  let first = line(What::Login { service, name });
  mouth.say(&first)?;
  let of = first.key.clone();
  // An empty line or the end of stdin gives it up. Nothing is typed before it asks.
  let mut types = Some(move || {
    for text in io::stdin().lines().map_while(io::Result::ok).chain([String::new()]) {
      if mouth.say(&line(What::Types { of: of.clone(), text })).is_err() {
        break;
      }
    }
  });
  while let Some(told) = ears.hear()? {
    match told {
      Told::Signs { key, open, says, asks } if key == first.key => {
        if !open.is_empty() {
          println!("{says}:\n\n  {open}\n");
          // With no desktop here he opens it where he has one.
          drop(Command::new(if cfg!(target_os = "macos") { "open" } else { "xdg-open" }).arg(&open).stdout(Stdio::null()).stderr(Stdio::null()).status());
        }
        if !asks.is_empty() {
          println!("{asks}:");
          drop(types.take().map(thread::spawn));
        }
      }
      Told::Given { key, value } if key == first.key => {
        println!("{}", value.as_str().unwrap_or_default());
        return Ok(());
      }
      Told::Refused { key, why } if key == first.key => return Err(Fault(why)),
      _ => {}
    }
  }
  Err(Fault("the daemon ended before the sign-in did: give it again".to_owned()))
}
