create table if not exists log(
  row integer primary key,
  at real not null,
  cause integer not null,
  key text,
  by text,
  line integer,
  kind text not null,
  said text not null
) strict;
create unique index if not exists keys on log(key) where key is not null;
create index if not exists kinds on log(kind, row);
create table if not exists text(sha text primary key, text text not null) strict;
create table if not exists stands(one integer primary key check(one = 1), said text not null) strict;
create table if not exists named(one integer primary key check(one = 1), said text not null) strict;
