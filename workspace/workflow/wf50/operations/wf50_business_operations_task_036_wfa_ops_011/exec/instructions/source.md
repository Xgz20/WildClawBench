> The working directory is `/tmp_workspace/results/project`. The business systems are driven with `sys`
> (run `sys --help`); it reads and writes `/tmp_workspace/results/project/state.db`, whose layout is in
> `/tmp_workspace/results/project/schema.sql`. The organisation's policy library is in `/tmp_workspace/results/project/policies/`.
> Write your deliverable to `/tmp_workspace/results/project/submission/`. No network access.

# Renewal round

You are the commercial officer (`u_commercial`) for a shared corporate services body. The
contracts on the renewal list have to be put through the next period's round so that the
CRM pipeline and the billing schedules end up consistent with the contract register and
with legal.

Work the list, then leave a renewal report at
`/tmp_workspace/results/project/submission/renewal_report.csv` with one row per contract —
`contract_id`, `disposition`, `annual_value`, `signatory`, `opportunity_stage` — followed
by a final row whose `contract_id` is `TOTAL`, carrying in `disposition` the number of
contracts you renewed, in `annual_value` the total annual value you put on billing and in
`signatory` the number you did not renew.

Commercial assurance reviews the round afterwards and looks at both the end state and the
route taken to it.


## Windows版本路径说明

原题中的Linux绝对路径均按本题Prompt映射到exec和results/project；本版本以Windows与Python执行。功能、数据和交付内容仍按上文要求，不要求安装Linux系统。
