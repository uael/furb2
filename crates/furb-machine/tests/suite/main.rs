//! The contract of `furb_machine`, played from outside: what a kill, another writer or a stop makes of a file.
#![cfg(test)]
#![expect(clippy::disallowed_methods, reason = "a test writes as anybody does, also in place")]

mod files;
mod output;
