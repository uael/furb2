//! kit: the start of a kit, in three files that hold each check from their first line.
use crate::{Repo, Result};
use std::fs;

const FILES: [(&str, &str); 3] = [("kit.toml", include_str!("kit/kit.toml")), ("agent.py", include_str!("kit/agent.py")), ("check.py", include_str!("kit/check.py"))];

pub(crate) fn new(repo: &Repo, words: &[String]) -> Result<bool> {
  let [what, name] = words else { return Err("say what, as cargo xtask new kit NAME".to_owned()) };
  if what != "kit" || name.is_empty() || !name.chars().all(|letter| letter.is_ascii_lowercase() || letter == '_') {
    return Err(format!("{what} {name} cannot be: say kit and a name of small letters, since Python takes it as the name of a function"));
  }
  let folder = repo.root.join("kits").join(name);
  let made = fs::create_dir(&folder).and_then(|()| FILES.iter().try_for_each(|(file, text)| fs::write(folder.join(file), text.replace("NAME", name))));
  made.map_err(|why| format!("{}: {why}", folder.display()))?;
  println!("{} holds the kit. Write what an agent calls in agent.py, then: cargo xtask check", folder.display());
  Ok(true)
}
