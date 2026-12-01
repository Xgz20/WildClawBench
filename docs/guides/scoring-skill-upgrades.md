# 旧批次使用新评分运行时

评分镜像、评分读取器和单题评分 Skill 分别冻结。更新前两者不会自动替换历史批次中的 Skill。晓法批次 #12 的评分 #167 已使用读取器 `9b0f7823` 和 `wildclawbench-e2e-scorer:v0.5-amd64`，29 个可评分工作区仍携带批次冻结的 `0.29.9`；两道视频题因该 Skill 没有视频探针而在裁判启动前失败。

平台现在为**新建的 CLI 评分**绑定所选读取器发布的 `score-general-e2e`，记录版本和源目录 inventory 摘要。框架将该源目录构建为包含全部 vendor 依赖的独立 Skill，再封存单题完整工作区摘要。题目、候选、参考、Rubric 和权重仍来自原批次。显式指定的评分 Skill、个人用例评分、API 评分和沙箱桌面评分保留原路由。

同一评分记录的重跑保留其冻结 profile。要采用升级后的默认 Skill，应新建评分记录；不要修改旧批次或历史 attempt。已有失败结果不会因发布代码而自动变为成功。

## 语义响应提交

`0.29.11` 提供 `check-semantics`。裁判把草稿写到 attempt 内的新文件，例如 `judge-response-input.json`，先执行：

```sh
python scripts/score_general_e2e.py check-semantics \
  --attempt-root <attempt> --response <attempt>/judge-response-input.json
```

该命令重放正式导入的校验，不写语义终态或分数。失败时继续按实际查询证据修正草稿；通过后再执行 `record-semantics`、`finalize` 和 `verify-score`。正式导入仍重新校验全部锁和查询。

`semantic/response.json` 是导入器发布的保留文件，不能作为草稿路径。已经存在终态响应、audit 或 component 的 attempt 仍不能重新提交，预检也不能绕过该保护。不得删除这些文件重置评分。

## 发布与验证

需要同时发布平台的新建评分绑定逻辑和框架的 Skill 打包、CLI 指令及预检实现。`v0.5-amd64` 的媒体环境可继续使用，不需要覆盖镜像或修改旧镜像。镜像内置 Skill 不会覆盖任务挂载的 Skill。

先在新评分记录中验证两道视频题和一题语义评分，核对 `profile.score_skill_version=0.29.11`、inventory 摘要及单题 `preparation.json`。视频探针应通过，语义草稿预检与正式验分应通过。此后再对其余异常题建立正式评分。账号并发限流需另外确认服务配额；延长超时不会修复 Skill 缺失、保留路径或证据引用错误。

2026-12-01 的离线回归覆盖本地框架 45 项，并在服务器现有 v0.5 Linux AMD64 镜像中验证 33 项运行时测试，包含独立打包后的真实 CLI 预检、错误草稿可修复性、终态保护和视频探针。容器禁网且未传入模型凭据；这不代表已完成新的模型评分。
