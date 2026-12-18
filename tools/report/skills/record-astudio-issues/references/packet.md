# 记录格式和证据包

飞书正文按“本轮影响与核查范围 → 功能现象分组 → 逐题记录和紧邻截图 → 研发排查与证据入口”组织。历史参考文档 [Round2 AStudio 异常记录（70 题）](https://yf2ljykclb.xfchat.iflytek.com/docx/doxrzAxteWjiBuDCOHxcpFQj86g) 只用于版式。不能把示例轮次、账号、分数或地址用作用户默认输入或写入目标。

## 准备材料

在代码仓库外新建可控目录，保存原件的只读位置和哈希，再为每个案例建立独立子目录，放入审阅后的副本。所有路径均相对案例目录，汇总附录只放在清单同级的 `index/`。每个案例须有 `source.json`，从平台执行回执或原生会话独立提取 `round_id`、`unit_id`、`task_id`、`attempt_id`、`version` 五个字符串，另附本次实际预处理步骤名数组 `changes` 和内核来源 `kernel_origin`。没有平台尝试 ID 时用有证据的原生会话标识，写清来源，不能虚构 ID。若无法绑定，先列为待取证线索，不计入已核实案例。

- **题目**　保留原题、实际发送的题面、必要输入或可授权定位的来源。不要附评测器私有答案、密钥、完整系统指令、无关的历史对话或整个用户目录。
- **产物**　按原相对路径复制并核验实际文件和终稿。把待审查的可执行代码作为静态文本并注明原名，禁止运行。附件应明确是完整产物还是节选。大型、敏感或无法安全分发的原件留在原位置，附带经过权限核查的定位方式与原因。
- **日志**　优先保留原始错误、前后调用和是否恢复。结构化脱敏日志保留原文件 SHA-256、原行号、带时区时间、事件类型和关联 ID，注明删减范围。操作系统用户名、登录信息、临时链接、请求头、内部思考内容及无关文件不进入分享包。截图需检查昵称、凭证、个人与客户信息。自动扫描仅辅助，不能代替人工检查。
- **图片**　先对照原始目录盘点所有相关图片，包含错误页、当时弹窗、任务终屏和必要的前后对照。每张相关现场截图在正文出现一次，放在该题之后。说明采集时刻或缺失、来源、可见内容和无法证明的内容。终屏上没有报错时用日志定位，不得伪造或找别题截图替代。补拍要关联原线程并注明日期。纯日志问题缺截图时明确原因。
- **研发定位**　按一个时区列异常时刻、控制器收口与恢复时间，保留 UTC 原值。同批次对照按相同用例或相同事件切片。可补同因事件波次、可复算的成功反例、影响范围、建议负责模块、跟踪单号、确认状态和下一版验收条件。

## 最小清单

下面的文本是格式示意，实际数据须从对应回执核对。每个 case key 在清单内唯一，保持相同分组连续。文件名用可移植的相对路径。脚本接受 UTF-8 文本、JSON、JSONL、CSV、Markdown、日志、PNG 和 JPEG。二进制原件按授权另存，附哈希和证据入口。

```json
{
  "title": "轮次与评测集 · AStudio 功能异常记录",
  "round_id": "sample-round",
  "intro": "> 一句影响结论。\n\n给出真实版本、完整单元、分母、已覆盖与未覆盖范围。",
  "units": {
    "unit-A": {
      "round_id": "sample-round",
      "name": "模型@AStudio 版本和单元条件",
      "environment": "sandbox",
      "kernel": "stock",
      "changes": [],
      "proof": "模板来源及实际内核证据定位"
    }
  },
  "records": [{
    "key": "sample-001",
    "group": "一、执行中断",
    "title": "题号｜题目名称",
    "unit_id": "unit-A",
    "task_id": "sample-task",
    "attempt_id": "sample-attempt",
    "version": "v1",
    "issue_type": "执行中断",
    "classification": "待核验",
    "question": "用一句话说明期望交付。",
    "observed": "北京时间、异常阶段、原始错误文案及当时的用户操作。",
    "outcome": "当次未生成终稿。重跑后有完成事件，附新版本与时间。",
    "impact": "用户需要重新提交，已写入的文件仍在。",
    "evidence": "原始文件、行号、关键错误及反例。",
    "boundary": "环境干扰和待证原因。",
    "next": "研发复现方法及验收条件。",
    "locator": "thread、turn、请求 ID 或缺失说明",
    "prompt": ["question.md"],
    "outputs": ["results/partial.md"],
    "logs": ["trace.jsonl"],
    "screens": [{"path":"scene.png","source":"异常现场","caption":"采集时间与画面可见内容"}]
  }],
  "supplements": ["index/events.csv"],
  "closing": "## 研发排查与证据入口\n\n优先定位的模块、可执行验收和附件说明。"
}
```

对应的 `sample-001/source.json` 应有以下字段。按实际回执补充模板、环境、内核版本、主会话、时间和原始文件指纹。

```json
{
  "round_id": "sample-round",
  "unit_id": "unit-A",
  "task_id": "sample-task",
  "attempt_id": "sample-attempt",
  "version": "v1",
  "kernel_origin": "stock",
  "changes": []
}
```

- `environment` 取 `desktop` 或 `sandbox`。`kernel` 与回执中的 `kernel_origin` 一致，取 `stock`（原装）、`replaced`（已替换）或 `unknown`（待核）。列明版本证据的层次，如替换已执行、运行时已回读、发题前失败未回读。不可仅凭标签推断。
- `changes` 按实际顺序填步骤名，例如 `[]`、`["upload_files","acode"]`、`["astudio_login"]` 或组合。包含换号的单元填写 `account_control` 交代对照条件和复验缺口。原装、换号、替换内核和组合单元可以并列。若同一平台单元内不同版本配置不同，按实际配置在 `units` 中分设条目，用 `unit_ref` 指向条目键。配置条目、逐题记录和回执中的 `unit_id` 都写同一个平台真实 ID。
- `issue_type` 只取“执行中断、模型重连、界面报错、启动或登录失败、功能阻塞、状态不一致、交付链路故障、其他功能故障”。`classification` 取“已确认、部分确认、待核验”，说明确认的是现象还是根因。`outcome` 和 `impact` 分别写恢复情况和用户影响。没有独立功能证据的性能、低分或回复质量问题不能借“其他功能故障”入选。不在清单、日志投影、补充索引或附件中混入评分分析。
- 截图来源取“异常现场、执行终屏、原会话补拍、独立复现”。无题面、产物、日志或图片时分别提供 `prompt_gap`、`outputs_gap`、`logs_gap`、`screens_gap`。无截图说明不能代替已知现场图。发题前失败时把准备文本和实际发送区分开。重跑前后的图分开标注版本、时刻与用途。
- 总览按当前轮次统计中断、完成、待核验，历史已恢复和同轮恢复单列。一个单元没有符合条件的故障时，也在分母和核查范围中保留。更新告警等次要现象与主故障共用一张图时只贴一次。补充索引列出检索范围、缺图记录和可复算的成功对照。

## 发布与回读

1. 在 Skill 目录运行 `python3 scripts/build_packet.py /path/manifest.json --out /path/new-output`。检查 `preview.md`、`plan.json` 和 `AStudio-evidence.zip`。核对每条记录的附件和 `SHA256.csv`。脚本不联网。
2. 仅有用户写入授权时使用 `lark-doc`。读取当前版本的创建、更新和插图指引。按 `plan.json` 中 `steps` 顺序串行处理，第一段创建新文档或写入已确认的目标范围。后续 markdown 追加、image 在该题下插入本地原图及图注，最后插入 file。图片不能仅写本地路径、网盘链接或 ZIP。
3. 保留每步写回的块 ID 和素材标识。重试前先读远端，按现有内容续写，不重复建文档、贴图或覆盖别人新增的内容。意外权限错误时保留本地包并明确未发布部分。
4. 回读文档和底层块列表（遍历分页）。核对标题、题号、ID、证据数字、异常数量、每题图片数量、顺序、图注、附件文件块。Markdown 回读有时不返回图片或文件。下载附件复核 SHA-256 和 ZIP 完整性，检查未混入其他轮次和旧附件。发布成功后给出链接。

同类现场较多时，可在该组首项写 `group_note` 说明选样和分母，补充案例标记 `related: true`。仅材料齐全且有截图时精简正文，ZIP 的 `CASE.md` 保留完整问题卡。不能用批次默认值掩盖逐题覆盖。

保存 `lark-cli api GET /open-apis/docx/v1/documents/{doc_id}/blocks` 的完整回读结果为 `blocks.json`，有分页时合并为块数组。把每次上传回执整理成 `receipts.json`，键为计划中 image 或 file 的相对路径，值为该次返回的 `file_token`。在私有目录保留这些回执，不放进共享 ZIP。将下载件按计划文件名保存，使用以下命令回验。

```bash
python3 scripts/verify_feishu.py <输出目录> --blocks blocks.json --receipts receipts.json --downloaded downloaded/AStudio-evidence.zip
```

脚本按文档根块的 children 顺序，校验当前计划的每张图片在预期三级标题下、图注和素材一致，文件块唯一且下载件完整。它不核对计划外的旧内容、图片中的语义或截图采集时间，这些仍须人工复核。
