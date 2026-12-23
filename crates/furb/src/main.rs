//! furb: sessions in which people and models work, and in which each reply of a model is a program.
mod act;
mod config;
mod door;
mod far;
mod fault;
mod look;
mod people;
mod session;
mod sessions;
mod shipped;
mod talk;
mod window;

use crate::{config::{Config, Known, near}, far::Far, fault::{Fault, Result}, session::Session, shipped::Shipped};
use compio::{net::UnixListener, runtime::Runtime};
use furb_agent::Guest;
use furb_machine::{files::{Places, digest}, job::{self, Keeper}};
use serde_json::json;
use std::{env, fs, io::{self, Write as _}, os::unix::net::SocketAddr, path::{Path, PathBuf}, process::ExitCode, rc::Rc};

const DOOR: &str = "door";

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
    // The system takes the path of a socket up to about 100 bytes, so a longer one is refused before a daemon ends of it with nobody to hear.
    let door = here.door();
    SocketAddr::from_pathname(&door).map_err(|why| Fault::Refused(format!("{} has {} bytes, which is too long for a socket ({why}): let FURB_HOME name a folder with a shorter path", door.display(), door.as_os_str().len())))?;
    fs::create_dir_all(&here.session).map_err(Fault::at(&here.session))?;
    Ok(here)
  }

  /// What shows a session of another machine.
  fn far(far: Far) -> Result<Self> {
    let mut here = Self::find(Path::new("/"), None, None)?;
    let mut name = digest(far.name().as_bytes());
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
    let mut name = digest(folder.as_os_str().as_encoded_bytes());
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
    Ok(Guest::new(&folder, &self.home.join(".cache/furb-v2"))?)
  }

  pub(crate) fn door(&self) -> PathBuf {
    self.session.join(DOOR)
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
    far::link(&here.shipped.home).map_err(Fault::at(&here.shipped.home))?;
    let listener = UnixListener::bind(&door).await.map_err(Fault::at(&door))?;
    session::live(session, listener, here.once.is_some()).await?;
    env::current_exe().and_then(|furb| job::stop_all(&here.session.join("jobs"), &Keeper(furb))).map_err(Fault::at(&here.session))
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
  print(told.map_err(Fault::Refused)?.trim_end())
}

/// A command of furb. One that this table lacks cannot be called, so `furb --help` lists each one.
struct Command {
  name: &'static str,
  takes: &'static str,
  about: &'static str,
  example: &'static str,
  /// Whether `--in` can name its session.
  placed: bool,
  act: fn(&At, &[&str]) -> Result<()>,
}

/// The session that a command means: the one that `--in` names, else that of this folder.
struct At<'a>(Option<&'a str>);

impl At<'_> {
  fn here(&self) -> Result<Here> {
    self.0.map_or_else(|| Here::new(Path::new("."), None, None), sessions::named)
  }

  /// The one that hears what a person says. With no name it is that of this folder, and he is told when others run there.
  fn meant(&self) -> Result<Here> {
    self.0.map_or_else(sessions::meant, sessions::named)
  }
}

const COMMANDS: &[Command] = &[
  Command {
    name: "run",
    takes: "[--model <model>] <text>",
    about: "Give one task to a session of its own, print its answer and leave nothing running.",
    example: "run --model opus/high \"Repair the test that fails\"",
    placed: false,
    act: |_, words| match words {
      ["--model", model, words @ ..] => talk::run(Some(model), &text(words)?),
      _ => talk::run(None, &text(words)?),
    },
  },
  Command {
    name: "ask",
    takes: "<text>",
    about: "Ask the session of this folder, and print its answer.",
    example: "ask \"Which test is the slowest?\"",
    placed: true,
    act: |at, words| {
      let text = text(words)?;
      talk::ask(&at.meant()?, &text)
    },
  },
  Command {
    name: "say",
    takes: "<text> | /<command>",
    about: "Say something in the session of this folder, or give it a command and print what came of it.",
    example: "say /model opus/high",
    placed: true,
    act: |at, words| {
      let text = text(words)?;
      talk::say(&at.meant()?, &text)
    },
  },
  Command {
    name: "watch",
    takes: "",
    about: "Print each fact of the session of this folder as it comes, as one line of JSON.",
    example: "watch",
    placed: true,
    act: |at, words| if words.is_empty() { talk::watch(&at.meant()?) } else { Err(Fault::Words) },
  },
  Command {
    name: "stop",
    takes: "",
    about: "Stop all that goes on in the session of this folder.",
    example: "stop",
    placed: true,
    act: |at, words| if words.is_empty() { talk::stop(&at.meant()?) } else { Err(Fault::Words) },
  },
  Command {
    name: "sessions",
    takes: "",
    about: "List the sessions of this machine. furb --in <session> [<command>] reaches one by its name, from any folder.",
    example: "sessions",
    placed: false,
    act: |_, words| if words.is_empty() { print(&sessions::list()?) } else { Err(Fault::Words) },
  },
  Command {
    name: "config",
    takes: "[--here | --project] [<key> [<value>]] | --schema",
    about: "Tell each setting with its value and its source, or one of them, or change one. --schema gives the JSON Schema of them all.",
    example: "config model opus/high",
    placed: true,
    act: |at, words| config(&at.here()?, words),
  },
  Command {
    name: "serve",
    takes: "<folder> [<run> [<model>]]",
    about: "Run the daemon of the session of a folder. furb starts it by itself.",
    example: "serve .",
    placed: false,
    act: |_, words| match words {
      [folder] => serve(&Here::new(Path::new(folder), None, None)?),
      [folder, once] => serve(&Here::new(Path::new(folder), Some(once), None)?),
      [folder, once, model] => serve(&Here::new(Path::new(folder), Some(once), Some(model))?),
      _ => Err(Fault::Words),
    },
  },
  Command {
    name: "door",
    takes: "[<person>]",
    about: "Carry a window of another machine to a session here. ssh starts it for furb <machine>:<folder>.",
    example: "door",
    placed: false,
    act: |_, words| match words {
      [] => far::door(None),
      [name] => far::door(Some(name)),
      _ => Err(Fault::Words),
    },
  },
  Command {
    name: "keep",
    takes: "<folder>",
    about: "Run the job of a folder to its end. The daemon starts it by itself.",
    example: "keep ~/.furb/sessions/0123456789ab/jobs/main.bash12",
    placed: false,
    act: |_, words| {
      let [folder] = words else { return Err(Fault::Words) };
      let folder = Path::new(folder);
      Runtime::new().map_err(Fault::at(folder))?.block_on(job::keep(folder)).map_err(Fault::at(folder))
    },
  },
  Command {
    name: "compile",
    takes: "<folder> <target>",
    about: "Compile the guest of a folder for another machine, as a copy of furb brings it.",
    example: "compile guest aarch64-unknown-linux-gnu",
    placed: false,
    act: |_, words| {
      let [folder, target] = words else { return Err(Fault::Words) };
      Ok(furb_agent::compile(Path::new(folder), target)?)
    },
  },
];

impl Command {
  fn usage(&self) -> String {
    format!("{}\n{}\nExample: furb {}", format!("furb {} {}", self.name, self.takes).trim_end(), self.about, self.example)
  }
}

/// The words of a person as one text. None at all is no text, and neither is an option, such as a mistyped one, which no model must read.
fn text(words: &[&str]) -> Result<String> {
  let text = words.join(" ");
  let option = words.first().is_some_and(|word| word.starts_with("--") && !word.contains(char::is_whitespace));
  if option || text.trim().is_empty() { Err(Fault::Words) } else { Ok(text) }
}

fn print(text: &str) -> Result<()> {
  writeln!(io::stdout(), "{text}").map_err(|why| Fault::File("the terminal".to_owned(), why))
}

/// Do what the words of the command line say. Help and a wrong word are told before anything looks for a session, so they start no daemon.
fn act() -> Result<()> {
  let words: Vec<String> = env::args().skip(1).collect();
  let words: Vec<&str> = words.iter().map(String::as_str).collect();
  let (at, words) = match words.as_slice() {
    ["--in", name, rest @ ..] => (At(Some(name)), rest),
    all => (At(None), all),
  };
  let (name, words) = match words {
    [] => return window::open(&at.here()?),
    ["--help" | "-h" | "help", ..] => {
      let list: Vec<String> = COMMANDS.iter().map(|one| format!("  furb {:<8} {}", one.name, one.about)).collect();
      return print(&format!("  furb          Open the window on the session of this folder.\n{}\n  furb <machine>:<folder>  Open the window on a session of another machine, by ssh.\nfurb <command> --help tells what a command takes, with an example.", list.join("\n")));
    }
    [name, words @ ..] => (*name, words),
  };
  let Some(command) = COMMANDS.iter().find(|one| one.name == name) else {
    if let (At(None), [], Some(far)) = (&at, words, Far::of(name)) {
      return window::open(&Here::far(far)?);
    }
    let near = near(name, COMMANDS.iter().map(|one| one.name));
    return Err(Fault::Refused(format!("no command has the name {name}{near}\nfurb --help lists each one")));
  };
  // Help counts in front of a text and never inside it, since a text may speak of it.
  if let ["--here" | "--project", word, ..] | ["--model", _, word, ..] | [word, ..] = words && matches!(*word, "--help" | "-h") {
    return print(&command.usage());
  }
  if at.0.is_some() && !command.placed {
    return Err(Fault::Refused(format!("furb {name} takes no --in, since it needs no session that runs")));
  }
  (command.act)(&at, words).map_err(|why| if matches!(why, Fault::Words) { Fault::Refused(format!("{why}. Usage:\n{}", command.usage())) } else { why })
}

fn main() -> ExitCode {
  let Err(why) = act() else { return ExitCode::SUCCESS };
  if writeln!(io::stderr(), "furb: {why}").is_err() {
    return ExitCode::from(2);
  }
  ExitCode::FAILURE
}
