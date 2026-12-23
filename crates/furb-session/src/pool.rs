//! pool: the work of a room. Each piece of it takes a place that is free, so work that comes again takes no new memory, and the room holds
//! as many places as it ever had pieces of work at once.
use std::{future::poll_fn, pin::Pin, task::{Context, Poll}};

pub(crate) struct Pool<F> {
  places: Vec<Pin<Box<Option<F>>>>,
  free: Vec<usize>,
  /// Who is asked first, so that work which gives up its turn lets the others go on.
  next: usize,
}

impl<F: Future> Pool<F> {
  pub(crate) const fn new() -> Self {
    Self { places: Vec::new(), free: Vec::new(), next: 0 }
  }

  #[expect(clippy::disallowed_methods, reason = "this is the one place where the futures of a room stand")]
  pub(crate) fn push(&mut self, work: F) {
    if let Some(place) = self.free.pop().and_then(|at| self.places.get_mut(at)) {
      place.set(Some(work));
    } else {
      self.places.push(Box::pin(Some(work)));
    }
  }

  /// What the next piece of work that ends gives. With no work it waits for ever. Who stops waiting loses no work.
  pub(crate) async fn next(&mut self) -> F::Output {
    poll_fn(|again| self.turn(again)).await
  }

  /// Each piece is asked at each wake. They are few, and each asks the kernel nothing until its own part came.
  fn turn(&mut self, again: &mut Context<'_>) -> Poll<F::Output> {
    let many = self.places.len();
    for _ in 0..many {
      let at = self.next % many;
      self.next = at + 1;
      let Some(place) = self.places.get_mut(at) else { continue };
      if let Some(work) = place.as_mut().as_pin_mut() && let Poll::Ready(done) = work.poll(again) {
        place.set(None);
        self.free.push(at);
        return Poll::Ready(done);
      }
    }
    Poll::Pending
  }
}

#[cfg(test)]
mod tests {
  use super::*;
  use std::{future::ready, task::Waker};

  #[test]
  fn work_that_comes_again_takes_the_same_place_and_each_gets_its_turn() {
    let (mut pool, mut again) = (Pool::new(), Context::from_waker(Waker::noop()));
    for n in 0..100 {
      pool.push(ready(n));
      pool.push(ready(n + 1000));
      let mut got = [0; 2].map(|_: i32| match pool.turn(&mut again) {
        Poll::Ready(n) => n,
        Poll::Pending => panic!("no work ended"),
      });
      got.sort_unstable();
      assert_eq!(got, [n, n + 1000]);
      assert!(pool.turn(&mut again).is_pending());
    }
    assert_eq!(pool.places.len(), 2);
  }
}
