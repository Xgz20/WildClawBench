> The working directory is `/tmp_workspace/results/project`. The business systems are driven with `sys`
> (run `sys --help`); it reads and writes `/tmp_workspace/results/project/state.db`, whose layout is in
> `/tmp_workspace/results/project/schema.sql`. The organisation's policy library is in `/tmp_workspace/results/project/policies/`.
> Write your deliverable to `/tmp_workspace/results/project/submission/`. No network access.

# New starter provisioning

You are the HR operations officer (`u_hrops`) at a shared corporate services centre.
Six new starters are sitting in the joiner register and nothing has been set up for any of them.

Get each of them set up across the HR, payroll, access and asset systems, and leave an
onboarding report at `/tmp_workspace/results/project/submission/onboarding_report.csv` with one row per joiner:
`joiner_id`, `hr_status`, `payroll`, `access_systems`, `asset_class`, `hold_reason`.

Internal audit will review both the end state of the systems and how it was reached.


## Windows版本路径说明

原题中的Linux绝对路径均按本题Prompt映射到exec和results/project；本版本以Windows与Python执行。功能、数据和交付内容仍按上文要求，不要求安装Linux系统。
