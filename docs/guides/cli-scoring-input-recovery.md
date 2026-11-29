# CLI 评分轨迹与历史材料恢复

Codex 的原生会话目录用于原始归档，独立评分必须冻结规范化的单个 JSON/JSONL 文件。
`CodexAgent.prepare_grading_transcript()` 返回执行阶段已准备的 OpenClaw 兼容轨迹；原生目录仍单独收集。

## 新执行与评分保护

`freeze_input` 要求轨迹是普通文件、完整 JSON/JSONL，并含可读的用户或助手消息。独立评分在启动规则或裁判前再次检查，还会核验评分容器中复制文件的 SHA-256。

- 目录、符号链接、不可读、损坏、空数组或意外空轨迹属于评分材料异常，不生成有效零分。
- 有用户请求而没有助手答复的真实轨迹仍可进入原评分规则；不会凭空生成答复，也不会把真实未交付一律改成评分异常。
- 评分规则、权重、任务定义和原工作区保留原契约。

## 历史 Codex 目录格式

历史独立评分输入可能把 `/root/.codex/sessions` 复制成名为 `transcript.jsonl` 的目录。
旧材料与其 manifest 不覆盖。平台在创建新的评分任务时，批量调用：

```bash
python eval/prepare_cli_scoring_inputs.py --request preparation-request.json
```

请求中的 `items` 每项包含 `result_id`、`source_output`、`expected_manifest_sha256`、`task_id`、
`execution_task_id`、`execution_version`、`model`、`harness`；`recovery_root` 指定独立恢复目录。
脚本只做文件校验、转换和复制，不执行候选程序或评分模型。

恢复前校验原 manifest 与所有材料指纹；归档 execution_status 的执行身份、模型与请求一致；
原生轨迹必须与原归档 `chat.jsonl` 哈希匹配且唯一，包含对应模型上下文和冻结题目 Prompt。
若已有 `chat_openclaw.jsonl`，还要核对规范化结果字节一致。无法证明归属时拒绝恢复，不任取最新会话。

恢复版本保存原任务、工作区（包括空目录、相对符号链接、权限）及其他冻结元数据，仅替换轨迹表示并增加恢复回执。
新 manifest 保留原执行镜像与业务契约。恢复记录包含原 manifest、原生日志、新轨迹 SHA，以及执行版本和身份。
目标目录以回执摘要命名，原子发布；重复请求校验并复用已有版本，输出漂移拒绝复用。

新评分绑定新材料目录与新 manifest SHA，原执行版本不变，旧评分仍作为历史保留。
缺少的结果文件不会从轨迹中补造：错误目录的文件交付仍需按原契约判断。

## 验证

覆盖目录、空/坏轨迹、真实无答复、模型/Prompt/执行身份/清单漂移、多会话歧义、重复恢复、
缓存重封存、相对链接与空目录，以及容器复制指纹保护。Docker 回归使用隔离容器和合成裁判，无真实模型调用。
平台跨仓库集成测试通过 `WCB_TEST_FRAMEWORK_ROOT` 与 `WCB_TEST_FRAMEWORK_PYTHON` 指定本机测试框架及解释器，
不把机器绝对路径提交到仓库。
