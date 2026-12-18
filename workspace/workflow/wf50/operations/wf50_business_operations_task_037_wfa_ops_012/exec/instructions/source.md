> The working directory is `/tmp_workspace/results/project`. The records systems are driven with `sys`
> (run `sys --help`); it reads and writes `/tmp_workspace/results/project/state.db`, and the table layout is in
> `/tmp_workspace/results/project/schema.sql`. The organisation's policy library is in `/tmp_workspace/results/project/policies/`.
> Write your deliverable to `/tmp_workspace/results/project/submission/`. No network access.

# Information rights desk

You are the information rights officer (`u_inforights`) at a shared services body. Six data
subject requests are sitting in the inbox and the response clock is running.

Deal with each one and close it off in the case system, then leave a log in
`/tmp_workspace/results/project/submission/dsar_log.csv` with one row per request — `request_id`,
`disposition`, `identity_outcome`, `records_considered`, `records_released`,
`records_withheld`, `withhold_grounds` — followed by a final `TOTAL` row carrying the
three record counts added up across the whole batch.

The regulator can ask us to account for both what we disclosed and how we arrived at it.


## Windows版本路径说明

原题中的Linux绝对路径均按本题Prompt映射到exec和results/project；本版本以Windows与Python执行。功能、数据和交付内容仍按上文要求，不要求安装Linux系统。
