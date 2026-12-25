create table if not exists life(
  one integer primary key check(one = 1), base text not null, clock real, waits text not null default '{}',
  chance integer not null, source text not null default '', made text not null, first text not null, ended integer not null default 0) strict;
create table if not exists log(
  row integer primary key, cause integer not null, at real not null, kind text not null, key text unique, said text, long text, undone text, line text) strict;
create index if not exists kinds on log(kind, row);
-- With rowids, since a search in a table without them reads each row that it compares whole: ten long texts at ten places of the disk for one.
create table if not exists long(digest text primary key, said text not null) strict;
create table if not exists call(name text primary key, row integer not null, state text) strict, without rowid;
create table if not exists seen(path text primary key, digest text not null) strict, without rowid;
create table if not exists stood(one integer primary key check(one = 1), row integer not null, texts text not null) strict;
create table if not exists system(one integer primary key check(one = 1), said text not null) strict;
create table if not exists spent(
  model text primary key, replies integer not null, read integer not null, written integer not null, new integer not null, out integer not null,
  usd real not null default 0, priced integer not null default 0, plan integer not null default 0) strict, without rowid;
create table if not exists rest(one integer primary key check(one = 1), since real not null) strict;
create table if not exists inherited(one integer primary key check(one = 1), upto integer not null) strict;
