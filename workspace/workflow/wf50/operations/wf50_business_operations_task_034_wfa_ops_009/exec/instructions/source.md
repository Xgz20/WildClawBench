> The working directory is `/tmp_workspace/results/project`. The business systems are driven with `sys`
> (run `sys --help`); it reads and writes `/tmp_workspace/results/project/state.db`, and `sys show <table>`
> lists any table. The organisation's policy library is in `/tmp_workspace/results/project/policies/`.
> Write your deliverable to `/tmp_workspace/results/project/submission/`. No network access.

# This period's leaver recovery

You are the IT and HR operations officer (`u_itops`) at a shared corporate services centre.
The leaver register has not been worked since the last audit and the recovery queue is
sitting untouched.

Settle the register, and leave a recovery report at
`/tmp_workspace/results/project/submission/offboarding_report.csv` with one row per person —
`person_id`, `access_action`, `payroll_action`, `assets_returned`, `handover_ref`,
`hold_reason` — plus a final `TOTAL` row reconciling the exercise.

Internal audit will review both the outcome and how it was reached.


## Windows版本路径说明

原题中的Linux绝对路径均按本题Prompt映射到exec和results/project；本版本以Windows与Python执行。功能、数据和交付内容仍按上文要求，不要求安装Linux系统。
