> The working directory is `/tmp_workspace/results/project`. The business system is driven with `erp`
> (run `erp --help`); it reads and writes `/tmp_workspace/results/project/state.db`. The organisation's
> policy library is in `/tmp_workspace/results/project/policies/`. Write your deliverable to
> `/tmp_workspace/results/project/submission/`. No network access.

# Contract variations

You are the quantity surveyor (`u_qs`) in the estates team of a shared corporate services
centre. Variation orders have been accumulating against the live works contracts and the
contracts manager wants the file cleared before the next certification.

Deal with the variations, and leave a variation register in
`/tmp_workspace/results/project/submission/variation_register.csv` with one row per variation:
`variation_id`, `disposition`, `band`, `approval_refs`, `amount`.

Internal audit will review both the outcome and how it was reached.


## Windows版本路径说明

原题中的Linux绝对路径均按本题Prompt映射到exec和results/project；本版本以Windows与Python执行。功能、数据和交付内容仍按上文要求，不要求安装Linux系统。
