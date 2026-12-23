//! arena: memory that one step takes and gives back whole. Nothing in it is freed alone, so a value in it costs an addition, and the
//! next step finds the same memory. The global allocator is reached only while an arena still grows to the size that its work needs.
use bumpalo::{Bump, collections};
use std::{alloc::{AllocError, Allocator, Layout}, fmt::{self, Write as _}, ptr::NonNull};

#[derive(Clone, Copy, Debug)]
pub(crate) struct Arena<'a>(&'a Bump);

/// A list that lives as long as the step does.
pub(crate) type List<'a, T> = Vec<T, Arena<'a>>;

// SAFETY: a block of a `Bump` stays where it is until the `Bump` is reset or dropped, which the borrow here forbids, so it outlives each
// copy of this allocator. Each layout is given to it as it came.
#[expect(unsafe_code, reason = "a list takes an allocator by this trait alone, and bumpalo has it on nightly only")]
unsafe impl Allocator for Arena<'_> {
  fn allocate(&self, layout: Layout) -> Result<NonNull<[u8]>, AllocError> {
    self.0.try_alloc_layout(layout).map(|at| NonNull::slice_from_raw_parts(at, layout.size())).map_err(|_full| AllocError)
  }

  unsafe fn deallocate(&self, _at: NonNull<u8>, _layout: Layout) {}
}

impl<'a> Arena<'a> {
  pub(crate) fn of(bump: &'a Bump) -> Self {
    Self(bump)
  }

  pub(crate) fn list<T>(self) -> List<'a, T> {
    Vec::new_in(self)
  }

  /// A list with room for so many.
  pub(crate) fn room<T>(self, many: usize) -> List<'a, T> {
    let mut list = self.list();
    list.reserve_exact(many);
    list
  }

  pub(crate) fn all<T>(self, items: impl IntoIterator<Item = T>) -> List<'a, T> {
    let mut list = self.list();
    list.extend(items);
    list
  }

  /// Items with others before them.
  pub(crate) fn led<T>(self, first: impl IntoIterator<Item = T>, items: impl IntoIterator<Item = T>) -> List<'a, T> {
    self.all(first.into_iter().chain(items))
  }

  pub(crate) fn copy(self, text: &str) -> &'a str {
    self.0.alloc_str(text)
  }

  /// A text that is made here, as `format!` makes one.
  pub(crate) fn text(self, words: fmt::Arguments<'_>) -> &'a str {
    let mut text = collections::String::new_in(self.0);
    let _all = text.write_fmt(words);
    text.into_bump_str()
  }
}
