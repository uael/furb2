//! counts: what one step of an agent takes from the global allocator, through the real loop, the real interpreter and a real client.
#![cfg(test)]
use super::*;
use crate::count;
use furb_machine::files::replace;
use compio::runtime::Runtime;
use rustix::net::sockopt::{set_socket_recv_buffer_size, set_socket_send_buffer_size};
use std::{env, process, io::{Read as _, Write as _}, os::unix::net::UnixStream as Socket, path::Path};

/// What a message of a person takes at most, of which 26 are of `rusqlite`, `wasmtime`, `compio` and `serde_json`. Some 7 of them hand its full
/// sync to another thread, so that no word waits for the disk.
const MESSAGE: u64 = 39;
/// What a step with a call takes at most, of which 50 are of those crates, and 7 are for its sync.
const CALL: u64 = 69;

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
    let places = Places { folder: folder.join("w"), home: folder.to_path_buf(), furb: root.clone(), kept: folder.join("h"), own: None };
    let shipped = Shipped { root, home: folder.join("h"), mine: folder.join("h/furb.toml"), own: folder.join("s/furb.toml") };
    let place = folder.join("s");
    fs::create_dir_all(&place).unwrap();
    let build = Build::begin(&place, &shipped.root).unwrap();
    let host = Host::new(places, shipped, interpreter, build).unwrap();
    let socket = folder.join("s/socket");
    drop(fs::remove_file(&socket));
    let listener = UnixListener::bind(&socket).await.unwrap();
    // This client reads only between two turns of the loop, so all that the first line brings must fit, or each 8 KB of it waits for the next look at the files.
    set_socket_send_buffer_size(&listener, 1 << 20).unwrap();
    let mut work = Pool::new();
    work.push(run(accepts(Rc::new(listener))));
    let client = Socket::connect(&socket).unwrap();
    client.set_nonblocking(true).unwrap();
    set_socket_recv_buffer_size(&client, 1 << 20).unwrap();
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
    // What the start began ends first, and no look at the files comes between: how many of these fall into the rounds is the load of the machine.
    room.turn(|room| room.host.agents.values().all(|session| session.open.len() < entries)).await;
    room.host.looked = f64::INFINITY;
    let (before, first) = (count::begin(true), room.entries);
    for line in &lines[rounds..] {
      room.client.write_all(line.as_bytes()).unwrap();
      room.until(entries).await;
    }
    count::held(name, before.told(name, (room.entries - first) as u64 / entries as u64), bound);
  });
  fs::remove_dir_all(&folder).unwrap();
}

#[test]
fn a_message() {
  // A kit can say something at the start, so a round waits for the answer to its own line, and never for an entry that came late.
  let first = "{\"entries\":{}}\n{\"key\":\"first\",\"to\":\"\",\"for\":\"@people\",\"say\":\"hello\"}\n";
  measured("message", (64, b"{\"kept\":", 1, MESSAGE), first, |n| format!("{{\"key\":\"k{n}\",\"to\":\"\",\"for\":\"@people\",\"say\":\"thing {n} of many\"}}\n"));
}

#[test]
fn a_step_with_an_call() {
  let task = json!({"key": "task", "to": "", "ask": "work", "first_programs": ["while True: await read('a.txt')"]});
  // Each round is the end of one read and the call of the next one.
  measured("call", (128, b"{\"entry\":", 2, CALL), &format!("{{\"entries\":{{}}}}\n{task}\n"), |_| String::new());
}

/// What an open takes: the first of a session, one that plays so many events again, and one from saved pages.
#[test]
fn an_open() {
  let folder = Path::new("/tmp").join(format!("furb-count-open-{}", process::id()));
  Runtime::new().unwrap().block_on(async {
    let interpreter = interpreter();
    let mut said = 0;
    for more in [0, 1, 15, 14, 24, 0] {
      let before = count::begin(said > 50);
      let mut room = Room::open(&folder, Rc::clone(&interpreter), run).await;
      if let Some(main) = room.host.agents.get_mut(MAIN).filter(|main| main.born.is_some()) {
        main.wake(None).unwrap();  // it opens at its first event otherwise
      }
      room.turn(|room| room.host.agents.values().all(|session| session.born.is_some() && session.rests())).await;
      before.told("open", 1);
      let since = Memory::load(&room.host.folder.join(MAIN).join("log"), interpreter.name(), None).unwrap().1.len();
      println!("  open: that was after {said} messages, with {since} events since the pages");
      room.client.write_all(b"{\"entries\":{}}\n").unwrap();
      room.until(said + 1).await;
      for n in said..said + more {
        room.client.write_all(format!("{{\"key\":\"k{n}\",\"to\":\"\",\"for\":\"@people\",\"say\":\"thing {n} of many\"}}\n").as_bytes()).unwrap();
        room.until(1).await;
      }
      said += more;
      room.turn(|room| room.host.agents.values().all(|session| !session.saves && session.ripe().is_none())).await;  // the next room writes the same file
    }
  });
  fs::remove_dir_all(&folder).unwrap();
}

/// Each round of the loop asked the disk how long each output is that somebody reads along, 12 of 100 seconds of a busy session. Now a round between two looks
/// asks nothing, and the loop wakes for the next look, which finds what the round left out.
#[test]
fn an_output_is_looked_at_only_when_a_look_is_due() {
  let folder = Path::new("/tmp").join(format!("furb-count-flow-{}", process::id()));
  Runtime::new().unwrap().block_on(async {
    let mut room = Room::open(&folder, interpreter(), run).await;
    room.client.write_all(b"{\"entries\":{}}\n").unwrap();
    room.until(1).await;
    let main = room.host.agents.get_mut(MAIN).unwrap();
    let out = main.job("bash9").join("out");
    fs::create_dir_all(out.parent().unwrap()).unwrap();
    replace(&out, b"one").unwrap();
    main.open.insert("bash9".to_owned(), r#"["bash",null,"a test"]"#.to_owned());
    for (looked, flowed, more, given) in [(0.0, 0.0, "", None), (f64::INFINITY, f64::INFINITY, " two", None), (f64::INFINITY, 0.0, "", Some((" two".to_owned(), 7)))] {
      File::options().append(true).open(&out).unwrap().write_all(more.as_bytes()).unwrap();
      (room.host.looked, room.host.flowed) = (looked, flowed);
      assert!(flowed > 0.0 || room.host.rest().is_zero(), "the loop sleeps while a look is due");
      drop(room.host.due().unwrap());
      assert_eq!(room.host.agents[MAIN].flow("bash9", 3), given);
    }
  });
  fs::remove_dir_all(&folder).unwrap();
}

/// The loop sleeps by the very answer by which it acts, in each state of an agent. A word that came after the steps of a turn waited for up to a minute, and
/// a moment on which no turn may act made the loop turn for ever, so it heard nobody.
#[test]
fn the_loop_wakes_at_once_exactly_when_it_acts() {
  let folder = Path::new("/tmp").join(format!("furb-count-next-{}", process::id()));
  Runtime::new().unwrap().block_on(async {
    let mut room = Room::open(&folder, interpreter(), run).await;
    room.client.write_all(b"{\"entries\":{}}\n").unwrap();
    room.until(1).await;
    let mut acted = 0;
    for state in 0..32 {
      let [word, halted, late, full, old] = [1, 2, 4, 8, 16].map(|bit| state & bit > 0);
      // It rests with an open sandbox and has heard all, and from here on no look at the files comes between.
      let main = room.host.agents.get_mut(MAIN).unwrap();
      main.rouse().unwrap();
      main.at = now();
      // No look at an output is due either: one that comes in a tenth of a second is late on a slow machine.
      (room.host.looked, room.host.flowed) = (f64::INFINITY, f64::INFINITY);
      loop {
        room.turn(|room| room.host.agents.values().all(|main| main.late.is_none() && main.rests() && !main.saves)).await;
        let jobs: Vec<Job> = room.host.due().unwrap().collect();
        if jobs.is_empty() {
          break;
        }
        for job in jobs {
          room.work.push((room.run)(job));
        }
      }
      let main = room.host.agents.get_mut(MAIN).unwrap();
      if word {
        main.hear(Event { key: Some(format!("word {state}")), said: r#"["message","@people","","","hello"]"#.to_owned(), ..Event::default() }, None).unwrap();
      }
      main.halted = halted.then(|| "a test".to_owned());
      main.late = late.then(Vec::new);
      main.at = if old { 0.0 } else { now() };
      room.host.full = full.then(|| "a test".to_owned());
      let at_once = room.host.rest().is_zero();
      let mut acts = false;
      for job in room.host.due().unwrap() {
        acts |= matches!(job, Job::Of(..));
        room.work.push((room.run)(job));
      }
      acts |= !room.host.agents[MAIN].wakes();
      assert_eq!((at_once, room.host.rest().is_zero()), (acts, false), "it wakes at once, and once more after it, with word {word}, halted {halted}, late {late}, full {full}, old {old}");
      acted += usize::from(acts);
      let main = room.host.agents.get_mut(MAIN).unwrap();
      (main.halted, main.late, main.at, room.host.full) = (None, None, now(), None);
    }
    assert_eq!(acted, 5, "a word that a free agent hears, and the place that an old one leaves");
  });
  fs::remove_dir_all(&folder).unwrap();
}
