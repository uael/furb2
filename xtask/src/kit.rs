//! kit: the start of a kit, in three files that hold each check from their first line.
use anyhow::{Context as _, Result};
use std::{fs, path::Path};

const FILES: [(&str, &str); 3] = [("kit.toml", include_str!("kit/kit.toml")), ("agent.py", include_str!("kit/agent.py")), ("check.py", include_str!("kit/check.py"))];

/// The name of a kit, which Python takes as that of a function.
pub(crate) fn named(name: &str) -> Result<String, &'static str> {
  let fits = !name.is_empty() && name.chars().all(|letter| letter.is_ascii_lowercase() || letter == '_');
  fits.then(|| name.to_owned()).ok_or("take small letters and _, since Python takes it as the name of a function")
}

pub(crate) fn new(root: &Path, name: &str) -> Result<bool> {
  let folder = root.join("kits").join(name);
  let made = fs::create_dir(&folder).and_then(|()| FILES.iter().try_for_each(|(file, text)| fs::write(folder.join(file), text.replace("NAME", name))));
  made.with_context(|| folder.display().to_string())?;
  println!("{} holds the kit. Write what an agent calls in agent.py, then: cargo xtask check", folder.display());
  Ok(true)
}
