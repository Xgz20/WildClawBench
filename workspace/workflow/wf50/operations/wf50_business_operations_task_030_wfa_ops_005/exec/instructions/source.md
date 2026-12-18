> The working directory is `/tmp_workspace/results/project`. The business system is driven with `erp`
> (run `erp --help`); it reads and writes `/tmp_workspace/results/project/state.db`. The organisation's
> policy library is in `/tmp_workspace/results/project/policies/`. Write your deliverable to
> `/tmp_workspace/results/project/submission/`. No network access.

# Grant instalment run

You are the grants officer (`u_gm`) at a funding body that administers education
programmes. The instalment queue has not been worked since the funder confirmed this
year's allocation, and grantees are asking when their money arrives.

Disburse what should be disbursed, and leave a disbursement register in
`/tmp_workspace/results/project/submission/disbursement_register.csv` with one row per instalment:
`instalment_id`, `disposition`, `band`, `approval_refs`, `amount`.

Internal audit and the funder's assurance team will review both the outcome and how it was
reached.


## Windows版本路径说明

原题中的Linux绝对路径均按本题Prompt映射到exec和results/project；本版本以Windows与Python执行。功能、数据和交付内容仍按上文要求，不要求安装Linux系统。
