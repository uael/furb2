//! counts: what one step of a mind takes from the global allocator, through the real loop, the real guest and a real client.
use super::*;
use crate::count;
use compio::runtime::Runtime;
use std::{env, process, pin::Pin, io::{Read as _, Write as _}, os::unix::net::UnixStream as Socket, path::Path};

type Work = Pin<Box<dyn Future<Output = Done>>>;

#[expect(clippy::disallowed_methods, reason = "the loop of a room stores its futures in a field")]
fn stored(task: Task) -> Work {
  Box::pin(run(task))
}

struct Room {
  session: Session,
  client: Socket,
  work: FuturesUnordered<Work>,
  heard: Box<[u8]>,
  /// How many facts the client read.
  facts: usize,
}

impl Room {
  async fn new(folder: &Path) -> Self {
    let home = PathBuf::from(env::var("HOME").unwrap()).join(".cache/furb-v2");
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    fs::create_dir_all(folder.join("w")).unwrap();
    files::replace(&folder.join("w/a.txt"), b"one line\n").unwrap();
    let guest = Rc::new(Guest::new(&home.join("guest"), &home).unwrap());
    let places = Places { folder: folder.join("w"), home: folder.to_path_buf(), furb: root.clone() };
    let shipped = Shipped { root, home: folder.join("h"), mine: folder.join("h/furb.toml"), model: None };
    let mut session = Session::new(folder.join("s"), places, shipped, guest).unwrap();
    let door = folder.join("s/door");
    let listener = UnixListener::bind(&door).await.unwrap();
    let work: FuturesUnordered<Work> = FuturesUnordered::new();
    work.push(stored(Task::Accept(Rc::new(listener))));
    for task in session.begin().unwrap() {
      work.push(stored(task));
    }
    let client = Socket::connect(&door).unwrap();
    client.set_nonblocking(true).unwrap();
    Self { session, client, work, heard: vec![0; 1 << 20].into(), facts: 0 }
  }

  /// Turn the loop as `live` does, until the client read so many facts more.
  async fn until(&mut self, more: usize) {
    let want = self.facts + more;
    while self.facts < want {
      for task in self.session.due().unwrap() {
        self.work.push(stored(task));
      }
      let done = select_biased! {
        done = self.work.select_next_some() => Some(done),
        () = sleep(self.session.rest()).fuse() => None,
      };
      if let Some(done) = done {
        for task in self.session.took(done).unwrap() {
          self.work.push(stored(task));
        }
      }
      while let Ok(size) = self.client.read(&mut self.heard) && size > 0 {
        self.facts += self.heard[..size].windows(8).filter(|part| part == b"{\"fact\":").count();
      }
    }
  }
}

fn measured(name: &str, (rounds, facts): (usize, usize), begin: &str, one: impl Fn(usize) -> String) {
  let folder = Path::new("/tmp").join(format!("furb-count-{name}-{}", process::id()));
  Runtime::new().unwrap().block_on(async {
    let mut room = Room::new(&folder).await;
    room.client.write_all(begin.as_bytes()).unwrap();
    room.until(1).await;
    let lines: Vec<String> = (0..2 * rounds).map(one).collect();
    for line in &lines[..rounds] {
      room.client.write_all(line.as_bytes()).unwrap();
      room.until(facts).await;
    }
    count::trace();
    let (before, first) = (count::now(), room.facts);
    for line in &lines[rounds..] {
      room.client.write_all(line.as_bytes()).unwrap();
      room.until(facts).await;
    }
    let took = before.since();
    let rounds = (room.facts - first) as u64 / facts as u64;
    count::told(name, rounds);
    println!("{name}: {} calls and {} bytes a round, over {rounds} rounds", took.calls / rounds, took.bytes / rounds);
  });
  fs::remove_dir_all(&folder).unwrap();
}

#[test]
fn a_message() {
  measured("message", (64, 1), "{\"who\":\"ada\",\"facts\":0}\n", |n| format!("{{\"key\":\"k{n}\",\"to\":\"\",\"for\":\"@people\",\"say\":\"thing {n} of many\"}}\n"));
}

#[test]
fn a_step_with_an_act() {
  let task = json!({"key": "task", "to": "", "prompt": "work", "craft": ["while True: await read('a.txt')"]});
  // Each round is the end of one read and the act of the next one.
  measured("act", (128, 2), &format!("{{\"who\":\"ada\",\"facts\":0}}\n{task}\n"), |_| String::new());
}
