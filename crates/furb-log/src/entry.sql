create view entry as
  select row, cause, at, kind, key, undone, line, iif(log.long is null, log.said, coalesce(log.said, '') || long.said) as said from log left join long on long.digest = log.long
