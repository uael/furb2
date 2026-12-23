//! Files that a kill leaves whole.
//!
//! furb can be killed at any moment, also in the middle of a write. What it keeps on the disk is therefore never changed in place:
//! [`replace`] is the one way to write a file that something reads later.

use std::{io, path::Path};

mod whole;

/// Puts `text` in the place of the file at `path`. A kill or a loss of power leaves the old text or the new one, never a part of it.
///
/// Once this returns, the new text is on the disk. Missing folders are made, a link is followed to the file that it names, and that
/// file keeps its permissions.
///
/// Two writes of the same path in one process must not overlap, since both would use the same file beside it.
pub fn replace(path: &Path, text: &[u8]) -> io::Result<()> {
  whole::replace(path, text)
}
