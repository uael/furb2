//! counts: what one step of an agent takes from the global allocator, through the real loop, the real interpreter and a real client.
use super::*;
use crate::count;
use furb_machine::files::replace;
use compio::runtime::Runtime;
use std::{env, process, io::{Read as _, Write as _}, os::unix::net::UnixStream as Socket, path::Path};

/// What a message of a person takes at most, of which 19 are of `rusqlite`, `wasmtime`, `compio` and `serde_json`.
const MESSAGE: u64 = 29;
/// What a step with a call takes at most, of which 39 are of those crates.
const CALL: u64 = 63;

struct Room<F> {
  host: Host,
  client: Socket,
  work: Pool<F>,
  run: fn(Job) -> F,
  heard: Box<[u8]>,
  /// How a line begins that the client waits for, and how many of these it read.
  mark: &'static [u8],
  entries: usize,
}

fn interpreter() -> Rc<Interpreter> {
  let home = PathBuf::from(env::var("HOME").unwrap()).join(".cache/furb-v2");
  Rc::new(Interpreter::new(&home.join("interpreter"), &home).unwrap())
}

impl<F: Future<Output = Came>> Room<F> {
  async fn open(folder: &Path, interpreter: Rc<Interpreter>, run: fn(Job) -> F) -> Self {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    fs::create_dir_all(folder.join("w")).unwrap();
    replace(&folder.join("w/a.txt"), b"one line\n").unwrap();
    let places = Places { folder: folder.join("w"), home: folder.to_path_buf(), furb: root.clone() };
    let shipped = Shipped { root, home: folder.join("h"), mine: folder.join("h/furb.toml"), model: None };
    let host = Host::new(folder.join("s"), places, shipped, interpreter).unwrap();
    let socket = folder.join("s/socket");
    drop(fs::remove_file(&socket));
    let listener = UnixListener::bind(&socket).await.unwrap();
    let mut work = Pool::new();
    work.push(run(Job::Accept(Rc::new(listener))));
    let client = Socket::connect(&socket).unwrap();
    client.set_nonblocking(true).unwrap();
    Self { host, client, work, run, heard: vec![0; 1 << 20].into(), mark: b"{\"entry\":", entries: 0 }
  }

  /// Turn the loop as `live` does, until the client read so many entries more.
  async fn until(&mut self, more: usize) {
    let want = self.entries + more;
    self.turn(|room| room.entries >= want).await;
  }

  async fn turn(&mut self, over: impl Fn(&Self) -> bool) {
    while !over(self) {
      for job in self.host.due().unwrap() {
        self.work.push((self.run)(job));
      }
      let done = select_biased! {
        done = self.work.next().fuse() => Some(done),
        () = sleep(self.host.rest()).fuse() => None,
      };
      if let Some(done) = done {
        self.host.came(done).unwrap();
      }
      while let Ok(size) = self.client.read(&mut self.heard) && size > 0 {
        self.entries += self.heard[..size].windows(self.mark.len()).filter(|part| *part == self.mark).count();
      }
    }
  }
}

/// Run so many rounds twice, first to fill what is kept, and bound what a round of the second time takes.
fn measured(name: &str, (rounds, mark, entries, bound): (usize, &'static [u8], usize, u64), begin: &str, one: impl Fn(usize) -> String) {
  let folder = Path::new("/tmp").join(format!("furb-count-{name}-{}", process::id()));
  Runtime::new().unwrap().block_on(async {
    let mut room = Room::open(&folder, interpreter(), run).await;
    room.mark = mark;
    room.client.write_all(begin.as_bytes()).unwrap();
    room.until(1).await;
    let lines: Vec<String> = (0..2 * rounds).map(one).collect();
    for line in &lines[..rounds] {
      room.client.write_all(line.as_bytes()).unwrap();
      room.until(entries).await;
    }
    count::trace();
    let (before, first) = (count::now(), room.entries);
    for line in &lines[rounds..] {
      room.client.write_all(line.as_bytes()).unwrap();
      room.until(entries).await;
    }
    let took = before.since();
    let rounds = (room.entries - first) as u64 / entries as u64;
    count::told(name, rounds);
    println!("{name}: {} calls and {} bytes a round, over {rounds} rounds", took.calls / rounds, took.bytes / rounds);
    count::held(name, took.calls / rounds, bound);
  });
  fs::remove_dir_all(&folder).unwrap();
}

#[test]
fn a_message() {
  // A kit can say something at the start, so a round waits for the answer to its own line, and never for an entry that came late.
  let first = "{\"who\":\"ada\",\"entries\":{}}\n{\"key\":\"first\",\"to\":\"\",\"for\":\"@people\",\"say\":\"hello\"}\n";
  measured("message", (64, b"{\"kept\":", 1, MESSAGE), first, |n| format!("{{\"key\":\"k{n}\",\"to\":\"\",\"for\":\"@people\",\"say\":\"thing {n} of many\"}}\n"));
}

#[test]
fn a_step_with_an_call() {
  let task = json!({"key": "task", "to": "", "ask": "work", "first_programs": ["while True: await read('a.txt')"]});
  // Each round is the end of one read and the call of the next one.
  measured("call", (128, b"{\"entry\":", 2, CALL), &format!("{{\"who\":\"ada\",\"entries\":{{}}}}\n{task}\n"), |_| String::new());
}

/// What an open takes: the first of a session, one that plays so many events again, and one from saved pages.
#[test]
fn an_open() {
  let folder = Path::new("/tmp").join(format!("furb-count-open-{}", process::id()));
  Runtime::new().unwrap().block_on(async {
    let interpreter = interpreter();
    let mut said = 0;
    for more in [0, 1, 15, 14, 24, 0] {
      if said > 50 {
        count::trace();
      }
      let before = count::now();
      let mut room = Room::open(&folder, Rc::clone(&interpreter), run).await;
      if let Some(main) = room.host.agents.get_mut(MAIN).filter(|main| main.born.is_some()) {
        main.wake().unwrap();  // it opens at its first event otherwise
      }
      room.turn(|room| room.host.agents.values().all(|session| session.born.is_some() && session.rests())).await;
      let took = before.since();
      let since = Memory::load(&folder.join(MAIN).join("log"), interpreter.name()).unwrap().1.len();
      count::told("open", 1);
      println!("open: {} calls and {} bytes, after {said} messages, with {since} events since the pages", took.calls, took.bytes);
      room.client.write_all(b"{\"who\":\"ada\",\"entries\":{}}\n").unwrap();
      room.until(said + 1).await;
      for n in said..said + more {
        room.client.write_all(format!("{{\"key\":\"k{n}\",\"to\":\"\",\"for\":\"@people\",\"say\":\"thing {n} of many\"}}\n").as_bytes()).unwrap();
        room.until(1).await;
      }
      said += more;
      room.turn(|room| room.host.agents.values().all(|session| !session.saves)).await;  // the next room writes the same file
    }
  });
  fs::remove_dir_all(&folder).unwrap();
}
