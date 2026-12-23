//! A heap through its public door: it goes on from its image, and a program that never ends is cut.

#![expect(clippy::unwrap_used, reason = "a test fails by a panic")]

use compio::runtime::Runtime;
use furb_agent::{Guest, Stopped};
use std::{env, fs, path::Path};

/// Enough for a step of this test, and soon used up by a loop.
const FUEL: u64 = 1_000_000_000;

fn texts() -> String {
  let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
  let text = |name: &str| fs::read_to_string(root.join(name)).unwrap();
  serde_json::to_string(&(text("guest/kernel.py"), text("text/engine.py"), Vec::<(String, String)>::new())).unwrap()
}

const ASKED: &str = r#"["prompt","prompt2","int","How many?",[]]"#;

#[test]
fn a_heap_goes_on_from_its_image_and_a_loop_is_cut_with_its_name() {
  Runtime::new().unwrap().block_on(async {
    let home = Path::new(&env::var("HOME").unwrap()).join(".cache/furb-v2");
    let guest = Guest::new(&home.join("guest"), &home).unwrap();
    let born = guest.boot(&texts()).await.unwrap();

    let mut one = guest.wake(&born, 0).await.unwrap().with_fuel(FUEL);
    one.step(1.0, 1, r#"["born","mind1","script"]"#.as_bytes()).await.unwrap();
    let image = one.memory().to_vec();
    let answer = r#"["done","reply3",["close(1 + 1)",10],null]"#;
    one.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
    assert!(one.said().unwrap().acts.get().starts_with(r#"[["reply", "prompt2""#), "{:?}", one.said());
    one.step(3.0, 4, answer.as_bytes()).await.unwrap();
    assert!(one.said().unwrap().acts.get().contains(r#"["close", "prompt2", "prompt2", 2]"#), "{:?}", one.said());

    let mut two = guest.wake(&image, 0).await.unwrap().with_fuel(FUEL);
    two.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
    two.step(3.0, 4, answer.as_bytes()).await.unwrap();
    assert!(one.memory() == two.memory(), "the same events gave another memory");

    let mut late = guest.wake(&image, 0).await.unwrap().with_fuel(FUEL);
    late.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
    late.step(3.5, 4, answer.as_bytes()).await.unwrap();
    assert!(one.memory() != late.memory(), "another time gave the same memory, so the comparison proves nothing");

    let mut cut = guest.wake(&image, 0).await.unwrap().with_fuel(FUEL);
    cut.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
    let why = cut.step(3.0, 4, r#"["done","reply3",["while True: pass",10],null]"#.as_bytes()).await.unwrap_err();
    assert!(matches!(&why, Stopped::Cut { program, .. } if program == "reply3"), "{why:?}");
  });
}
