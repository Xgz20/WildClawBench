# v0.5评分镜像服务器构建验收

完成时间：2026-11-30 21:01:59，北京时间。服务器：172.31.101.44，Linux AMD64。
本次只推送修复分支、构建镜像并离线验收，CICD由用户手动发布。

- 镜像：`wildclawbench-e2e-scorer:v0.5-amd64`
- Image ID：`sha256:c5106f78dc50988a67e97f4fcf970cef1ec0a21a339f461638be6c1fa696a846`
- 构建源码：`1981a1f8117f4e09b11eb3d90e31dd0df3885f65`，评分Skill 0.29.10。
- 父镜像：v0.4-amd64，ID `sha256:3798a15285795624643c8599ae0436dbf7f9d964644b1faac0fd7184fcc3c47b`，构建后保持不变。
- 构建根：`/data1/astron/claw/astronclaw-eval/image-builds/scorer-v0.5-amd64-20261130-1981a1f8`

## 已通过

| 检查 | 结果 |
|---|---|
| 托管Python及评分运行时 | Python 3.11.9，PASS |
| 三种CLI实际版本 | Codex 0.172.0、DSH 0.2.2-rc.5、ClaudeCode 2.1.330，PASS |
| 原生Office | Word/Excel/PPTX转PDF、中文字体、公式42及原件SHA，PASS |
| 浏览器 | Chromium离线HTML、键盘操作、窄屏、降低动态效果及请求阻断，PASS |
| 媒体探针 | 合成MP4/H.264/MPEG4实际解码及红色像素核验，PASS |
| 晓法原始视频 | 直播、聊天各完整解码160帧，原始SHA不变，PASS |

最终镜像的验证容器使用`--network none`，没有调用裁判模型。镜像构建期间安装媒体依赖使用了配置的软件源。
平台三套应用容器的ID、镜像和启动时间均与构建前相同，平台健康接口正常。
既有评测、分数、数据库记录及评分默认用途未改变。已从当前WCB backend实际配置的Docker context回读同一v0.5 Image ID。

## 手工发布交接

两仓修复分支为`codex/legal-b12-diagnosis-20261130`。框架按现有配置同步公司Git/GitHub，平台推送公司Git。
框架代码修复提交1981a1f8，平台代码修复提交47440ff；后续提交只补构建记录。

用户后续通过CICD发布独立评测框架、WCB backend和eval-web，再在CLI评分镜像目录登记、核验和发布上述镜像。
本次没有触发CICD，没有登记或切换默认评分镜像，也没有执行新的模型评分。
新建评分记录选择v0.5，先以并发1验证原视频题和限流异常题；旧评分128内部重跑仍沿用其冻结v0.4配置。
供应商限流和Windows执行沙箱的离线扫码依赖需要分别处理，不能用镜像构建通过替代这些条件的实机验证。

[结构化构建回执](evidence/scorer-v05-server-build-20261130.json)。

服务器原始回执：构建根下`delivery-receipt.json`、`context/runtime-validation.json`、
`original-media-validation.json`、`build.log`及`context/build-manifest.json`。
本地副本：`~/EvalDebugWorkspace/legal-eval-20261130-batch12/diagnosis-20261130/server-build/`。
