//! What furb does on the machine for an agent: it reads and writes files, and it runs commands. Both hold when furb is killed.
//!
//! - [`files`] reads and changes files. A kill leaves each of them whole, and no text is written over one that the agent never read.
//! - [`job`] runs commands that go on without furb, so a restart finds them running or finds how they ended.
//!
//! Nothing here knows what a session is or keeps a state in memory. All that must outlive a kill stands in files, and the caller says where.

pub mod files;
pub mod job;
