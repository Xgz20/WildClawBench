---
id: 07_Website_Generation_task_097_voxel_red_panda
name: 蜷尾体素小熊猫
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 风格化单主体／体素动物角色
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 蜷尾体素小熊猫

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一只蜷着大尾巴打盹的立体体素小熊猫，可自由环绕观赏。轻摸脑袋会睁眼抬头摇尾醒来；醒着时拖动旁边竹枝在它眼前移动，头和身子会顺着方向追着嗅，凑到嘴边就抱住把竹子一节节啃短、鼓腮咀嚼；吃饱后再递竹枝会扭头推开，随后心满意足地重新蜷尾入睡；若趁熟睡或进食时去碰尾巴，会立刻竖耳缩尾护在怀里并轻哼躲开，轻摸脑袋安抚后才慢慢消气。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 体素小熊猫初始蜷尾打盹 (key: voxel_panda_wake_track_and_feed, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一只蜷着大尾巴打盹的立体体素小熊猫，可自由环绕观赏。轻摸脑袋会睁眼抬头摇尾醒来；醒着时拖动旁边竹枝在它眼前移动，头和身子会顺着方向追着嗅，凑到嘴边就抱住把竹子一节节啃短、鼓腮咀嚼

操作与观察：截蜷大尾睡着的体素小熊猫和多节竹枝，主动绕至侧面。先不摸等候，摸头录睁眼、抬头、摇尾；醒后将竹枝拖到左与右、先留离嘴距离，再凑嘴，录头身追嗅和抱、节节变短、鼓腮咀嚼。

Score 1.0: 体素小熊猫初始蜷尾打盹，能绕看各面；头触确实唤醒，拖竹方向作用于头身，接近嘴后有持续可见的抱吃、竹节消耗和鼓腮动作。

Score 0.5: 题定主体、环绕和醒/追/抱/啃/咀嚼均可验证，某处动作幅度小但在前后帧可辨。

Score 0.0: 缺体素立体小熊猫、初态蜷尾打盹、可拖竹枝、自由环绕、摸头后任一指定醒态反应、头和身体追嗅、近嘴抱竹并逐节啃短或鼓腮咀嚼中的任一环节。

### Criterion 2: 饱后再递竹明确拒吃并随后复归睡姿 (key: voxel_panda_satiety_and_tail_defense, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：吃饱后再递竹枝会扭头推开，随后心满意足地重新蜷尾入睡；若趁熟睡或进食时去碰尾巴，会立刻竖耳缩尾护在怀里并轻哼躲开，轻摸脑袋安抚后才慢慢消气。

操作与观察：从吃到饱录再次递竹后的摇头推开与回睡。在熟睡和另一次进食分别碰尾，录竖耳、抱护缩尾、轻哼躲开。先短时观察未经安抚，再轻摸头录恢复。哼可以拟声、神态或点击后发声；竹枝长出/备枝均可。

Score 1.0: 饱后再递竹明确拒吃并随后复归睡姿；两个状态碰尾均立即护尾轻哼躲开，摸头才由防御渐恢复。

Score 0.5: 饱腹拒食、回睡、两种状态下的护尾反应和摸头安抚皆有效，个别竖耳或轻哼表现简短但可核对。

Score 0.0: 饱后不拒或不能重新蜷尾睡，任一题定睡/进食态碰尾不能触发所有护尾躲开表现，或轻摸头无安抚恢复、短时未安抚即自行恢复平静。

### Criterion 3: 体素粒度和轮廓设计能刻画面颊、眼耳与大尾 (key: form_voxel_panda_and_bamboo, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截小熊猫睡姿、醒着与竹枝近景，看体素表面体块和面部、大尾巴形态组织。方块是题定风格，颗粒尺度与背景自由。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 体素粒度和轮廓设计能刻画面颊、眼耳与大尾，竹枝和主体风格一致。

Score 0.5: 体素语言统一，局部竹节、面颊或尾段形态单薄。

Score 0.0: 在已呈现形态中，头身尾的体素构造和配色没有层次，表情组织难分。

### Criterion 4: 背景、面部纹样、大尾和竹枝有稳定明暗层次 (key: panda_pose_and_bamboo_contrast, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：取正面追嗅和侧面蜷尾时的光色对比，看熊猫纹样、眼耳及竹枝和背景能否分开。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 背景、面部纹样、大尾和竹枝有稳定明暗层次，在睡/醒常用机位均清楚。

Score 0.5: 主要轮廓可辨，局部侧脸或尾巴边缘有光暗粘连。

Score 0.0: 五官、尾巴和竹枝因反差或取景问题大面积混入背景。

### Criterion 5: 体素块组成稳定头、身、尾 (key: panda_body_and_bamboo_fit, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：停在缩尾、抱竹的画面测头身、耳、尾根和抱持处的连接关系，竹枝体量与角色的尺度合理即可。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 体素块组成稳定头、身、尾，抱持的竹枝和前肢接合关系自然。

Score 0.5: 大体连接自然，个别耳尖、尾根或竹枝就位略错位。

Score 0.0: 部件分离露空或头尾大幅嵌入身体，抱握姿势中竹枝与前肢严重错位。

### Criterion 6: 追嗅、抱竹、蜷尾及安抚回位中几何层次和遮挡连贯 (key: panda_pose_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录绕看、跟竹转身、缩尾及抱护恢复阶段，查肢体前后遮挡、竹枝近身与大尾的空间关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 追嗅、抱竹、蜷尾及安抚回位中几何层次和遮挡连贯，无明显穿插。

Score 0.5: 主要动作前后明确，局部在极限姿态短时轻微重叠。

Score 0.0: 转身或护尾时大面积几何互穿、竹枝错误切入头身，或出现重面闪烁。

### Criterion 7: 能自发找到头尾、竹枝及环绕入口 (key: panda_head_tail_and_drag_discovery, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从首屏实际体验触摸头、碰尾、拖竹与环绕，记录对象及状态反馈。场景操作或有对应关系的控制可用。这里只评已有入口。

Score 1.0: 能自发找到头尾、竹枝及环绕入口，选取作用对象清楚，操作互不干扰。

Score 0.5: 操作能完成，但点头与点尾的引导或拖竹的反馈略含糊。

Score 0.0: 头尾触点难分，拖竹经常被镜头拖动抢占，拒食/防御反馈不易发现。

### Criterion 8: 体素角色与场景本地完整 (key: red_panda_local_state_loop, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。冷启后迅速测试摸头、拖竹和护尾，保留连续片段。轻哼如有音轨，点击后可启用；若扩展摄像头，禁用后验证鼠标或触控降级。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 体素角色与场景本地完整，拖拽、安抚、恢复连续响应。

Score 0.5: 断网可互动，快速拖竹或及时护尾时偶有停顿。

Score 0.0: 画面能开但本地资源缺失或多姿态切换长停妨碍把玩。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_097_voxel_red_panda

## Skills

## Env

## Warmup
