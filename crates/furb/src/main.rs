//! furb: sessions in which people and models work, and in which each reply of a model is a program.
mod act;
mod config;
mod door;
mod far;
mod fault;
mod files;
mod guest;
mod job;
mod keys;
mod log;
mod look;
mod people;
mod session;
mod sessions;
mod shipped;
mod talk;
mod window;

use crate::{config::{Config, Known}, far::Far, fault::{Fault, Result}, files::Places, guest::Guest, session::Session, shipped::Shipped};
use compio::{net::UnixListener, runtime::Runtime};
use serde_json::json;
use std::{env, fs, io::{self, Write as _}, path::{Path, PathBuf}, process::ExitCode, rc::Rc};

/// Where all stands: the folder of furb, the home of its files, and the session of a folder.
pub(crate) struct Here {
  shipped: Shipped,
  home: PathBuf,
  folder: PathBuf,
  session: PathBuf,
  /// What names the session of one run, whose daemon ends with the process that started it.
  once: Option<String>,
  /// The session on another machine that this one only shows. Its folder here holds what a window keeps, and no log.
  far: Option<Far>,
}

/// The folder of this furb: the nearest one above its program that holds `text/engine.py`. That is the repository for a build in it,
/// and the folder of the program for a folder that was copied anywhere.
fn own() -> Result<PathBuf> {
  // A link to furb, such as one in a folder of the PATH, stands for the furb that it names.
  let program = env::current_exe().and_then(fs::canonicalize).map_err(Fault::at(Path::new("furb")))?;
  let folder = program.ancestors().find(|folder| folder.join("text/engine.py").is_file()).map(Path::to_path_buf);
  folder.ok_or_else(|| Fault::Refused(format!("no folder above {} holds text/engine.py: keep furb in its folder, or name that folder in FURB_ROOT", program.display())))
}

impl Here {
  /// The place of a session, with its folder.
  fn new(folder: &Path, once: Option<&str>, model: Option<&str>) -> Result<Self> {
    let here = Self::find(folder, once, model)?;
    fs::create_dir_all(&here.session).map_err(Fault::at(&here.session))?;
    Ok(here)
  }

  /// What shows a session of another machine.
  fn far(far: Far) -> Result<Self> {
    let mut here = Self::find(Path::new("/"), None, None)?;
    let mut name = log::digest(far.name().as_bytes());
    name.truncate(12);
    here.session = here.shipped.home.join("far").join(name);
    fs::create_dir_all(&here.session).map_err(Fault::at(&here.session))?;
    (here.folder, here.far) = (here.session.clone(), Some(far));
    Ok(here)
  }

  /// The place of a session, whether one stands there or not. It makes nothing.
  fn find(folder: &Path, once: Option<&str>, model: Option<&str>) -> Result<Self> {
    let home = PathBuf::from(env::var_os("HOME").ok_or_else(|| Fault::Refused("HOME names no folder".to_owned()))?);
    let place = env::var_os("FURB_HOME").map_or_else(|| home.join(".furb"), PathBuf::from);
    let root = match env::var_os("FURB_ROOT") {
      Some(root) => PathBuf::from(root),
      None => own()?,
    };
    let folder = fs::canonicalize(folder).map_err(Fault::at(folder))?;
    let mut name = log::digest(folder.as_os_str().as_encoded_bytes());
    name.truncate(12);
    if let Some(once) = once {
      name = format!("{name}-{once}");
    }
    let session = place.join("sessions").join(name);
    // FURB_HOME moves all that furb keeps, so a check never meets the settings of the person.
    let mine = if env::var_os("FURB_HOME").is_some() { place.join("furb.toml") } else { home.join(".config/furb/furb.toml") };
    Ok(Self { shipped: Shipped { root, home: place, mine, model: model.map(str::to_owned) }, home, folder, session, once: once.map(str::to_owned), far: None })
  }

  fn places(&self) -> Places {
    Places { folder: self.folder.clone(), home: self.home.clone(), furb: self.shipped.root.clone() }
  }

  /// The settings of now, as one that looks at the files alone sees them.
  fn config(&self) -> Config {
    Config::read(&self.shipped, &self.places(), None, &Known::new())
  }

  fn guest(&self) -> Result<Guest> {
    // A folder of furb that was copied holds its own guest.
    let folder = env::var_os("FURB_GUEST").map_or_else(|| {
      let own = self.shipped.root.join("guest");
      if own.join("guest.wasm").is_file() { own } else { self.home.join(".cache/furb-v2/guest") }
    }, PathBuf::from);
    Guest::new(&folder, &self.home.join(".cache/furb-v2"))
  }

  pub(crate) fn door(&self) -> PathBuf {
    self.session.join("door")
  }
}

fn serve(here: &Here) -> Result<()> {
  let path = here.session.join("lock");
  let lock = fs::OpenOptions::new().read(true).write(true).create(true).truncate(false).open(&path).map_err(Fault::at(&path))?;
  if lock.try_lock().is_err() {
    return Err(Fault::Refused("another daemon serves this session".to_owned()));
  }
  let runtime = Runtime::new().map_err(Fault::at(&here.session))?;
  runtime.block_on(async {
    let guest = Rc::new(here.guest()?);
    let session = Session::new(here.session.clone(), here.places(), here.shipped.clone(), guest)?;
    let door = here.door();
    if door.exists() {
      fs::remove_file(&door).map_err(Fault::at(&door))?;
    }
    sessions::keep(here)?;
    keys::link(&here.shipped.home).map_err(Fault::at(&here.shipped.home))?;
    let listener = UnixListener::bind(&door).await.map_err(Fault::at(&door))?;
    session::live(session, listener, here.once.is_some()).await?;
    job::quit(&here.session.join("jobs")).map_err(Fault::at(&here.session))
  })
}

/// Tell each setting or one, change one, or give the schema of them all. It works on the files alone, so it needs no daemon, and one that
/// runs sees the change by itself.
fn config(here: &Here, words: &[&str]) -> Result<()> {
  let (place, words) = match words {
    ["--project", rest @ ..] => ("project", rest),
    ["--here", rest @ ..] => ("here", rest),
    _ => ("", words),
  };
  let (places, all) = (here.places(), here.config());
  let told = match words {
    [] => all.told(""),
    ["--schema"] => Ok(format!("{:#}", all.schema())),
    [key] => all.told(key),
    [key, value @ ..] => {
      let asked = serde_json::from_value(json!(["config", null, key, value.join(" "), place]))?;
      all.set(&here.shipped, &places, &asked)
    }
  };
  writeln!(io::stdout(), "{}", told.map_err(Fault::Refused)?.trim_end()).map_err(|why| Fault::File("the terminal".to_owned(), why))
}

const USAGE: &str = "furb                                  open the window of the session of this folder
furb <machine>:<folder>               open one on another machine, by ssh
furb ask <text>                       ask, and print the answer
furb say <text>, furb say /<command>  say something, or give a command
furb watch                            print each fact as it comes
furb stop                             stop all that goes on
furb sessions                         list the sessions of this machine
furb --in <session> [...]             the same with a session of that name, from any folder
furb run [--model <model>] <text>     do one task in a session of its own, and print its answer
furb config [--here | --project] [<key> [<value>]]
furb config --schema                  print the schema of furb.toml, for an editor
furb serve <folder>";

fn act() -> Result<()> {
  let words: Vec<String> = env::args().skip(1).collect();
  let words: Vec<&str> = words.iter().map(String::as_str).collect();
  let (named, words) = match words.as_slice() {
    ["--in", name, rest @ ..] => (Some(*name), rest),
    all => (None, all),
  };
  // What is said without a name goes to the session of this folder, and says when that is not the only one.
  let meant = || named.map_or_else(sessions::meant, sessions::named);
  let here = || named.map_or_else(|| Here::new(Path::new("."), None, None), sessions::named);
  match words {
    [] => window::open(&here()?),
    ["ask", text @ ..] if !text.is_empty() => talk::ask(&meant()?, &text.join(" ")),
    ["say", text @ ..] if !text.is_empty() => talk::say(&meant()?, &text.join(" ")),
    ["watch"] => talk::watch(&meant()?),
    ["stop"] => talk::stop(&meant()?),
    ["config", words @ ..] => config(&here()?, words),
    _ if named.is_some() => Err(Fault::Refused(USAGE.to_owned())),
    ["sessions"] => writeln!(io::stdout(), "{}", sessions::list()?).map_err(|why| Fault::File("the terminal".to_owned(), why)),
    ["door"] => far::door(None),
    ["door", name] => far::door(Some(name)),
    ["keep", folder] => {
      let folder = Path::new(folder);
      Runtime::new().map_err(Fault::at(folder))?.block_on(job::keep(folder)).map_err(Fault::at(folder))
    }
    ["compile", folder, target] => guest::compile(Path::new(folder), target),
    ["serve", folder] => serve(&Here::new(Path::new(folder), None, None)?),
    ["serve", folder, once] => serve(&Here::new(Path::new(folder), Some(once), None)?),
    ["serve", folder, once, model] => serve(&Here::new(Path::new(folder), Some(once), Some(model))?),
    ["run", "--model", model, text @ ..] if !text.is_empty() => talk::run(Some(model), &text.join(" ")),
    ["run", text @ ..] if text.first().is_some_and(|word| !word.starts_with("--")) => talk::run(None, &text.join(" ")),
    [place] if let Some(far) = Far::of(place) => window::open(&Here::far(far)?),
    _ => Err(Fault::Refused(USAGE.to_owned())),
  }
}

fn main() -> ExitCode {
  let Err(why) = act() else { return ExitCode::SUCCESS };
  if writeln!(io::stderr(), "furb: {why}").is_err() {
    return ExitCode::from(2);
  }
  ExitCode::FAILURE
}
