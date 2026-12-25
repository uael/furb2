-- The rows that tell of what is open: each open call, the reply whose program began it with its end, and what that program did right after it began.
-- That last part has a bound, and is there since a page of the past seldom reaches so far.
with open as (select row, substr(line, 1, instr(line, ':') - 1) as name from log where row in (select row from call)),
  began as (select distinct cast(substr(name, 6) as integer) as row, name from open where name glob 'reply*'),
  acts as (
    select act.row, done.row as done, sum((select octet_length(said) from entry where row = done.row)) over (order by act.row) as size
    from began join log as act on act.row > began.row and act.row <= began.row + 1000 and act.line glob began.name || ':*'
      join log as done on done.key = 'done ' || act.kind || act.row)
select row from open union select row from began union select log.row from began join log on key = 'done ' || name
union select row from acts where size < 200000 union select done from acts where size < 200000
