# CLI 原生任务耗时

`src/utils/task_timing.py` 提供只读、纯标准库解析入口 `read_task_timing(run_dir, harness)`。
执行器原来的 elapsed_time 包含准备开销，不能用来代替任务耗时。

- Codex/AstronCode：严格绑定唯一的 task_started/task_complete，采用原生 duration_ms；缺失不按日志时间差推算。
- ClaudeCode：主会话唯一原生 result 的 duration_ms，不使用 duration_api_ms。
- OpenCode：主会话用户输入到最终回复完成的原生消息时间，包含首响应等待；复制数据库与 WAL 后再读取，不修改原 SQLite/SHM。
- DSH：同一主会话、同一 turn 的 start/end；忽略子会话，未知或不完整记录不提供数值。

返回 `wildclawbench.cli-task-timing/v1`：observed 或 unavailable、秒数、口径、任务/会话身份及来源文件相对路径和 SHA256。拒绝链接越界、过大原生文件、重复/混杂身份及非法数值，真实零保留。

CLI save_usage 在收集完成后附加 task_duration_seconds 和 task_timing，保留 elapsed_time；usage.json 通过原子替换发布。平台展示与历史回填使用相同解析器，不重写原始证据。
