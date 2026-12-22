//! furb: sessions in which people and models work, and in which each reply of a model is a program.
mod act;
mod door;
mod fault;
mod files;
mod guest;
mod job;
mod log;
mod look;
mod session;
mod shipped;
mod talk;
mod window;

use crate::{fault::{Fault, Result}, files::Places, guest::Guest, session::Session, shipped::Shipped};
use compio::{net::UnixListener, runtime::Runtime};
use std::{env, fs, io::{self, Write as _}, path::{Path, PathBuf}, process::ExitCode, rc::Rc};

/// Where all stands: the folder of furb, the home of its files, and the session of a folder.
pub(crate) struct Here {
  shipped: Shipped,
  home: PathBuf,
  folder: PathBuf,
  session: PathBuf,
}

impl Here {
  fn new(folder: &Path) -> Result<Self> {
    let home = PathBuf::from(env::var_os("HOME").ok_or_else(|| Fault::Refused("HOME names no folder".to_owned()))?);
    let place = env::var_os("FURB_HOME").map_or_else(|| home.join(".furb"), PathBuf::from);
    let root = env::var_os("FURB_ROOT").map_or_else(|| Path::new(env!("CARGO_MANIFEST_DIR")).join("../.."), PathBuf::from);
    let folder = fs::canonicalize(folder).map_err(Fault::at(folder))?;
    let mut name = log::digest(folder.as_os_str().as_encoded_bytes());
    name.truncate(12);
    let session = place.join("sessions").join(name);
    fs::create_dir_all(&session).map_err(Fault::at(&session))?;
    Ok(Self { shipped: Shipped { root, home: place }, home, folder, session })
  }

  fn guest(&self) -> Result<Guest> {
    let folder = env::var_os("FURB_GUEST").map_or_else(|| self.home.join(".cache/furb-v2/guest"), PathBuf::from);
    Guest::new(&folder, &self.home.join(".cache/furb-v2"))
  }

  pub(crate) fn door(&self) -> PathBuf {
    self.session.join("door")
  }
}

fn serve(here: &Here, model: &str) -> Result<()> {
  let path = here.session.join("lock");
  let lock = fs::OpenOptions::new().read(true).write(true).create(true).truncate(false).open(&path).map_err(Fault::at(&path))?;
  if lock.try_lock().is_err() {
    return Err(Fault::Refused("another daemon serves this session".to_owned()));
  }
  let runtime = Runtime::new().map_err(Fault::at(&here.session))?;
  runtime.block_on(async {
    let guest = Rc::new(here.guest()?);
    let places = Places { folder: here.folder.clone(), home: here.home.clone(), furb: here.shipped.root.clone() };
    let session = Session::new(here.session.clone(), places, here.shipped.clone(), guest)?;
    let door = here.door();
    if door.exists() {
      fs::remove_file(&door).map_err(Fault::at(&door))?;
    }
    let listener = UnixListener::bind(&door).await.map_err(Fault::at(&door))?;
    session::live(session, listener, model).await
  })
}

fn act() -> Result<()> {
  let words: Vec<String> = env::args().skip(1).collect();
  let words: Vec<&str> = words.iter().map(String::as_str).collect();
  match words.as_slice() {
    [] => window::open(&Here::new(Path::new("."))?),
    ["keep", folder] => {
      let folder = Path::new(folder);
      Runtime::new().map_err(Fault::at(folder))?.block_on(job::keep(folder)).map_err(Fault::at(folder))
    }
    ["serve", folder, model] => serve(&Here::new(Path::new(folder))?, model),
    ["ask", text @ ..] => talk::ask(&Here::new(Path::new("."))?, &text.join(" ")),
    ["say", text @ ..] => talk::say(&Here::new(Path::new("."))?, &text.join(" ")),
    ["watch"] => talk::watch(&Here::new(Path::new("."))?),
    _ => Err(Fault::Refused("furb | furb ask <text> | furb say <text> | furb watch | furb serve <folder> <model>".to_owned())),
  }
}

fn main() -> ExitCode {
  let Err(why) = act() else { return ExitCode::SUCCESS };
  if writeln!(io::stderr(), "furb: {why}").is_err() {
    return ExitCode::from(2);
  }
  ExitCode::FAILURE
}
