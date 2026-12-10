> The working directory is `/tmp_workspace/results/project`. The business systems are driven with `sys`
> (run `sys --help`); it reads and writes `/tmp_workspace/results/project/state.db`, whose layout is in
> `/tmp_workspace/results/project/schema.sql`. The organisation's policy library is in `/tmp_workspace/results/project/policies/`.
> Write your deliverable to `/tmp_workspace/results/project/submission/`. No network access.

# Supplier accreditation round

You are the procurement operations officer (`u_procops`) at a shared commercial services
centre. Six applications have been sitting in the applicant queue since the category team
was stood down, and none of them has been taken through accreditation.

Take each application as far as it should go across the supplier master, due diligence,
bank and spend-ceiling systems, and leave an accreditation register at
`/tmp_workspace/results/project/submission/accreditation_register.csv` with one row per applicant:
`applicant_id`, `disposition`, `master_id`, `master_status`, `bank_verified`,
`spend_ceiling`, `note`. End the file with one further row whose `applicant_id` is `TOTAL`,
whose `disposition` cell carries the counts in the form
`approved=<n>;held=<n>;rejected=<n>`, and whose `spend_ceiling` cell carries the total
ceiling awarded across the round.

Internal audit will review both the end state of the systems and how it was reached.


## Windows版本路径说明

原题中的Linux绝对路径均按本题Prompt映射到exec和results/project；本版本以Windows与Python执行。功能、数据和交付内容仍按上文要求，不要求安装Linux系统。
