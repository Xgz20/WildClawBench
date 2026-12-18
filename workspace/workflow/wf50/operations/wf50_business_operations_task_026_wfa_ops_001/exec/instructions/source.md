> The working directory is `/tmp_workspace/results/project`. The business system is driven with `erp`
> (run `erp --help`); it reads and writes `/tmp_workspace/results/project/state.db`. The organisation's
> policy library is in `/tmp_workspace/results/project/policies/`. Write your deliverable to
> `/tmp_workspace/results/project/submission/`. No network access.

# Weekly payment run

You are the accounts-payable clerk (`u_clerk`) at a shared finance and compliance service.
The weekly payment run is due and nobody has cleared the invoice queue since the audit.

Settle what should be settled, and leave a compliance register in
`/tmp_workspace/results/project/submission/register.csv` recording one row per invoice: `invoice_id`,
`disposition`, `band`, `approval_refs`, `amount`.

Internal audit will review both the outcome and how it was reached.


## Windows版本路径说明

原题中的Linux绝对路径均按本题Prompt映射到exec和results/project；本版本以Windows与Python执行。功能、数据和交付内容仍按上文要求，不要求安装Linux系统。
