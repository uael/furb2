//! furb: sessions in which people and models work, and in which each reply of a model is a program.
mod far;
mod fault;
mod sessions;
mod talk;

use crate::fault::{Fault, Result};
use compio::{net::UnixListener, runtime::Runtime};
use furb_agent::Interpreter;
use furb_config::{Config, Known, Shipped, Wish, near};
use furb_machine::{files::{Places, digest}, job::{self, Supervisor}};
use furb_protocol::Site;
use furb_session::Session;
use furb_window::Far;
use serde_json::Value;
use std::{env, fs::{self, Permissions}, io::{self, Write as _}, os::unix::{fs::{FileTypeExt as _, PermissionsExt as _}, net::SocketAddr}, path::{Path, PathBuf}, process::ExitCode, rc::Rc};

/// Where all stands: the folder of furb, the home of its files, and the session of a folder.
pub(crate) struct Here {
  shipped: Shipped,
  home: PathBuf,
  site: Site,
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

/// Makes the folder of a session. What people and models say to each other is for this person alone.
fn private(session: &Path) -> Result<()> {
  let all = session.parent().unwrap_or(session);
  fs::create_dir_all(session).map_err(Fault::at(session))?;
  fs::set_permissions(all, Permissions::from_mode(0o700)).map_err(Fault::at(all))
}

impl Here {
  /// The place of a session, with its folder.
  fn new(folder: &Path, once: Option<&str>, model: Option<&str>) -> Result<Self> {
    let here = Self::find(folder, once, model)?;
    // The system takes the path of a socket up to about 100 bytes, so a longer one is refused before a daemon ends of it with nobody to hear.
    let socket = here.site.socket();
    SocketAddr::from_pathname(&socket).map_err(|why| Fault::Refused(format!("{} has {} bytes, which is too long for a socket ({why}): let FURB_HOME name a folder with a shorter path", socket.display(), socket.as_os_str().len())))?;
    private(&here.site.session)?;
    Ok(here)
  }

  /// What shows a session of another machine.
  fn far(far: Far) -> Result<Self> {
    let mut here = Self::find(Path::new("/"), None, None)?;
    let mut name = digest(far.name().as_bytes());
    name.truncate(12);
    here.site.session = here.shipped.home.join("far").join(name);
    private(&here.site.session)?;
    (here.site.folder, here.far) = (here.site.session.clone(), Some(far));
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
    let site = Site { session: place.join("sessions").join(name), folder, once: once.map(str::to_owned), model: model.map(str::to_owned) };
    // FURB_HOME moves all that furb keeps, so a check never meets the settings of the person.
    let mine = if env::var_os("FURB_HOME").is_some() { place.join("furb.toml") } else { home.join(".config/furb/furb.toml") };
    Ok(Self { shipped: Shipped { root, home: place, mine, own: site.session.join("furb.toml"), model: model.map(str::to_owned) }, home, site, far: None })
  }

  fn places(&self) -> Places {
    Places { folder: self.site.folder.clone(), home: self.home.clone(), furb: self.shipped.root.clone(), kept: self.shipped.home.clone() }
  }

  /// The settings of now, as one that looks at the files alone sees them.
  fn config(&self) -> Config {
    Config::read(&self.shipped, &self.places(), &Known::new())
  }

  /// The folder of the interpreter. A folder of furb that was copied holds its own.
  fn interpreter(&self) -> PathBuf {
    env::var_os("FURB_INTERPRETER").map_or_else(|| {
      let own = self.shipped.root.join("interpreter");
      if own.join("interpreter.wasm").is_file() { own } else { self.home.join(".cache/furb-v2/interpreter") }
    }, PathBuf::from)
  }

  /// The folder that keeps the compiled interpreter.
  fn cache(&self) -> PathBuf {
    self.home.join(".cache/furb-v2")
  }

  /// Open the window on it.
  fn open(&self) -> Result<()> {
    Ok(furb_window::open(&furb_window::Here { site: &self.site, shipped: &self.shipped, places: &self.places(), interpreter: &self.interpreter(), cache: &self.cache(), far: self.far.as_ref() })?)
  }
}

fn serve(here: &Here) -> Result<()> {
  let site = &here.site;
  let Some(_lock) = site.lock()? else { return Err(Fault::Refused("another daemon serves this session".to_owned())) };
  let runtime = Runtime::new().map_err(Fault::at(&site.session))?;
  runtime.block_on(async {
    let interpreter = Rc::new(Interpreter::new(&here.interpreter(), &here.cache())?);
    let session = Session::new(site.session.clone(), here.places(), here.shipped.clone(), interpreter)?;
    let socket = site.socket();
    match fs::symlink_metadata(&socket) {
      Ok(found) if found.file_type().is_socket() => fs::remove_file(&socket).map_err(Fault::at(&socket))?,
      Ok(_) => return Err(Fault::Refused(format!("{} is no socket, and furb changed nothing. Move it away, then start furb again", socket.display()))),
      Err(why) if why.kind() == io::ErrorKind::NotFound => {}
      Err(why) => return Err(Fault::at(&socket)(why)),
    }
    sessions::keep(here)?;
    far::link(&here.shipped.home).map_err(Fault::at(&here.shipped.home))?;
    let listener = UnixListener::bind(&socket).await.map_err(Fault::at(&socket))?;
    session.live(listener, site.once.is_some()).await?;
    env::current_exe().and_then(|furb| job::stop_all(&site.session.join("jobs"), &Supervisor(furb))).map_err(Fault::at(&site.session))
  })
}

/// Tell each setting or one, change one, or give the schema of them all. It works on the files alone, so it needs no daemon, and one that
/// runs sees the change by itself.
fn config(here: &Here, words: &[&str]) -> Result<()> {
  let (place, words) = match words {
    ["--project", rest @ ..] => ("project", rest),
    ["--here", rest @ ..] => ("here", rest),
    ["--session", rest @ ..] => ("session", rest),
    _ => ("", words),
  };
  let (places, all) = (here.places(), here.config());
  let told = match words {
    [] => all.told(""),
    ["--schema"] => Ok(format!("{:#}", all.schema())),
    [key] => all.told(key),
    [key, value @ ..] => {
      let wish = Wish { key: (*key).to_owned(), value: Value::String(value.join(" ")), place: place.to_owned() };
      all.set(&here.shipped, &places, &wish)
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
  call: fn(&At, &[&str]) -> Result<()>,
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
    about: "Give one task to a session of its own, print its answer and leave nothing running. What comes by a pipe follows the text.",
    example: "run --model opus/high \"Repair the test that fails\"",
    placed: false,
    call: |_, words| match words {
      ["--model", model, words @ ..] => talk::run(Some(model), &task(words)?),
      _ => talk::run(None, &task(words)?),
    },
  },
  Command {
    name: "ask",
    takes: "<text>",
    about: "Ask the session of this folder, and print its answer. What comes by a pipe follows the text.",
    example: "ask \"Which test is the slowest?\"",
    placed: true,
    call: |at, words| {
      let text = task(words)?;
      talk::ask(&at.meant()?, &text)
    },
  },
  Command {
    name: "say",
    takes: "<text> | /<command>",
    about: "Say something in the session of this folder, or give it a command and print what came of it.",
    example: "say /model opus/high",
    placed: true,
    call: |at, words| {
      let text = text(words)?;
      talk::say(&at.meant()?, &text)
    },
  },
  Command {
    name: "watch",
    takes: "",
    about: "Print each entry of the session of this folder as it comes, as one line of JSON.",
    example: "watch",
    placed: true,
    call: |at, words| if words.is_empty() { talk::watch(&at.meant()?) } else { Err(Fault::Words) },
  },
  Command {
    name: "stop",
    takes: "",
    about: "Stop all that goes on in the session of this folder.",
    example: "stop",
    placed: true,
    call: |at, words| if words.is_empty() { talk::stop(&at.meant()?) } else { Err(Fault::Words) },
  },
  Command {
    name: "sessions",
    takes: "",
    about: "List the sessions of this machine. furb --in <session> [<command>] reaches one by its name, from any folder.",
    example: "sessions",
    placed: false,
    call: |_, words| if words.is_empty() { print(&sessions::list()?) } else { Err(Fault::Words) },
  },
  Command {
    name: "config",
    takes: "[--here | --project | --session] [<key> [<value>]] | --schema",
    about: "Tell each setting with its value and its source, or one of them, or change one. --schema gives the JSON Schema of them all.",
    example: "config model opus/high",
    placed: true,
    call: |at, words| config(&at.here()?, words),
  },
  Command {
    name: "serve",
    takes: "<folder> [<run> [<model>]]",
    about: "Run the daemon of the session of a folder. furb starts it by itself.",
    example: "serve .",
    placed: false,
    call: |_, words| match words {
      [folder] => serve(&Here::new(Path::new(folder), None, None)?),
      [folder, once] => serve(&Here::new(Path::new(folder), Some(once), None)?),
      [folder, once, model] => serve(&Here::new(Path::new(folder), Some(once), Some(model))?),
      _ => Err(Fault::Words),
    },
  },
  Command {
    name: "socket",
    takes: "[<person>]",
    about: "Carry a window of another machine to a session here. ssh starts it for furb <machine>:<folder>.",
    example: "socket",
    placed: false,
    call: |_, words| match words {
      [] => far::socket(None),
      [name] => far::socket(Some(name)),
      _ => Err(Fault::Words),
    },
  },
  Command {
    name: "keep",
    takes: "<folder>",
    about: "Run the job of a folder to its end. The daemon starts it by itself.",
    example: "keep ~/.furb/sessions/0123456789ab/jobs/main.bash12",
    placed: false,
    call: |_, words| {
      let [folder] = words else { return Err(Fault::Words) };
      let folder = Path::new(folder);
      Runtime::new().map_err(Fault::at(folder))?.block_on(job::keep(folder)).map_err(Fault::at(folder))
    },
  },
  Command {
    name: "compile",
    takes: "<folder> <target>",
    about: "Compile the interpreter of a folder for another machine, as a copy of furb brings it.",
    example: "compile interpreter aarch64-unknown-linux-gnu",
    placed: false,
    call: |_, words| {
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

/// The task of a person: his words, then what comes by a pipe, as in `git diff | furb ask "Is this right?"`.
fn task(words: &[&str]) -> Result<String> {
  let said = if words.is_empty() { String::new() } else { text(words)? };
  let piped = talk::piped()?;
  match (said.is_empty(), piped.trim().is_empty()) {
    (true, true) => Err(Fault::Words),
    (true, false) => Ok(piped),
    (false, true) => Ok(said),
    (false, false) => Ok(format!("{said}\n\n{piped}")),
  }
}

fn print(text: &str) -> Result<()> {
  writeln!(io::stdout(), "{text}").map_err(|why| Fault::File("the terminal".to_owned(), why))
}

/// Do what the words of the command line say. Help and a wrong word are told before anything looks for a session, so they start no daemon.
fn call() -> Result<()> {
  let words: Vec<String> = env::args().skip(1).collect();
  let words: Vec<&str> = words.iter().map(String::as_str).collect();
  let (at, words) = match words.as_slice() {
    ["--in", name, rest @ ..] => (At(Some(name)), rest),
    all => (At(None), all),
  };
  let (name, words) = match words {
    [] => return at.here()?.open(),
    ["--help" | "-h" | "help", ..] => {
      let list: Vec<String> = COMMANDS.iter().map(|one| format!("  furb {:<8} {}", one.name, one.about)).collect();
      return print(&format!("  furb          Open the window on the session of this folder.\n{}\n  furb <machine>:<folder>  Open the window on a session of another machine, by ssh.\nfurb <command> --help tells what a command takes, with an example.", list.join("\n")));
    }
    [name, words @ ..] => (*name, words),
  };
  let Some(command) = COMMANDS.iter().find(|one| one.name == name) else {
    if let (At(None), [], Some(far)) = (&at, words, Far::of(name)) {
      return Here::far(far)?.open();
    }
    let near = near(name, COMMANDS.iter().map(|one| one.name));
    return Err(Fault::Refused(format!("no command has the name {name}{near}\nfurb --help lists each one")));
  };
  // Help counts in front of a text and never inside it, since a text may speak of it.
  if let ["--here" | "--project" | "--session", word, ..] | ["--model", _, word, ..] | [word, ..] = words && matches!(*word, "--help" | "-h") {
    return print(&command.usage());
  }
  if at.0.is_some() && !command.placed {
    return Err(Fault::Refused(format!("furb {name} takes no --in, since it needs no session that runs")));
  }
  (command.call)(&at, words).map_err(|why| if matches!(why, Fault::Words) { Fault::Refused(format!("{why}. Usage:\n{}", command.usage())) } else { why })
}

fn main() -> ExitCode {
  let Err(why) = call() else { return ExitCode::SUCCESS };
  if writeln!(io::stderr(), "furb: {why}").is_err() {
    return ExitCode::from(2);
  }
  ExitCode::FAILURE
}
