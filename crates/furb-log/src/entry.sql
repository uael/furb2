create view entry as
  select row, cause, at, kind, iif(key glob 'done *' or row > coalesce((select upto from inherited), 0), key, null) as key, undone, line, iif(log.long is null, log.said, coalesce(log.said, '') || long.said) as said from log left join long on long.digest = log.long
