---
id: 07_Website_Generation_task_062_canal_staircase_locks
name: 阶梯船闸运河工程切块
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／船闸水位调度
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 阶梯船闸运河工程切块

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请还原一座有明显上下游落差的立体阶梯船闸运河切块，支持环绕观看。切块内包含上游高水航道、两级混凝土闸室、人字金属闸门、侧壁输水涵洞阀、标着“青江二号闸”的控制塔，以及印有“通达轮”的集装箱货轮。操控须严格按水压联锁进行：依次启闭各级注水、泄水涵洞阀与人字闸门，实时看到涵洞水流涌动、闸室水位升降及货轮随水浮沉；水位未齐平时强行开闸会触发控制塔亮红灯告警并阻断动作（提示音可开关），调平水位后方可护送货轮逐级过闸。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 上下游和两闸室沿完整航道清楚展现 (key: stepped_locks_and_passage, primary: intent, secondary: mechanism_morph_and_character, weight: 0.22)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：请还原一座有明显上下游落差的立体阶梯船闸运河切块，支持环绕观看。切块内包含上游高水航道、两级混凝土闸室、人字金属闸门、侧壁输水涵洞阀、标着“青江二号闸”的控制塔，以及印有“通达轮”的集装箱货轮。操控须严格按水压联锁进行：依次启闭各级注水、泄水涵洞阀与人字闸门，实时看到涵洞水流涌动、闸室水位升降及货轮随水浮沉

操作与观察：自由环看截落差、两级闸室和题定各件及“青江二号闸”“通达轮”标字。由起始航道依次调各级注/泄阀及闸门，录像涵洞涌水、水位和船体随水线升降，录水位各次调平后货轮逐级驶过。单方向全部过闸即可。

Score 1.0: 上下游和两闸室沿完整航道清楚展现，控阀和水面、船体升降可对照，每级调平过闸可连续验证。

Score 0.5: 各类构件和环视、两级水流、水位和轮船浮沉/通过均成立，水流或落差反馈偏弱。

Score 0.0: 不能环看、落差或主体任一缺失，或“青江二号闸”“通达轮”标字缺失或错误，注水/泄水、闸门不可控，缺涵洞流或水位/货轮浮沉对应，或货轮不能逐级过两闸。

### Criterion 2: 每级不齐时门确保持闭合且红灯和已启用提示声响应 (key: unequal_water_interlock, primary: intent, secondary: physics_and_rule_resolution, weight: 0.18)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：水位未齐平时强行开闸会触发控制塔亮红灯告警并阻断动作（提示音可开关）

操作与观察：对两级闸各试一次未齐平强开；固定镜头录水位、塔灯、门面是否仍闭。点击启用声音再试，静音重试；调平后再用同一动作核对阻断确由水位触发；正常开启与船通过的失败只计过闸项。合理的小容差由设备显示或画面核实。

Score 1.0: 每级不齐时门确保持闭合且红灯和已启用提示声响应。

Score 0.5: 两级不齐时均阻断且有题定声光告警，部分告警或临界区别需图示对照。

Score 0.0: 水位不齐可开闸、阻断无红灯、没有点击激活且可关的提示声。

### Criterion 3: 工程构件与货轮、涵洞各有统一尺度和清楚形面辨识 (key: canal_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截闸壁、控制塔、门叶和货轮外壳，检查混凝土、金属和箱货形面。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 工程构件与货轮、涵洞各有统一尺度和清楚形面辨识。

Score 0.5: 整体风格一致，涵洞或船边表面细节较单薄。

Score 0.0: 闸门、塔与船皆停留在凌乱粗件，表面处理无区分。

### Criterion 4: 不同高度水面、闸室及控制塔在光影下有清楚层次 (key: canal_light_and_water, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截注水时的墙面与高低水区同框，评水、混凝土、闸门和红灯的光色主次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 不同高度水面、闸室及控制塔在光影下有清楚层次。

Score 0.5: 水线可见，水色或墙面明暗略平。

Score 0.0: 水与闸壁色光混成一片或大块溢亮，落差视图不可读。

### Criterion 5: 两级闸室排列在可读的上下游路径之中 (key: lock_chain_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：首屏及进第二闸取图，查主航道上下游、两级位置及观察区空间。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 两级闸室排列在可读的上下游路径之中，常规取景观察方便。

Score 0.5: 整体可览，某级闸位或上游画面偏挤。

Score 0.0: 持续裁切关键闸或控制塔，或大面板遮住船位。

### Criterion 6: 门叶和铰轴、管洞与闸壁贴合 (key: canal_wall_fit, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：转到切块断面及人字门端头，查门轴、涵洞开口、闸壁接缝和船的通行净宽。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 门叶和铰轴、管洞与闸壁贴合，轮船尺度与闸室协调。

Score 0.5: 闸室和闸门基本贴合，少量边缘有不自然缝隙。

Score 0.0: 闸门不连墙、涵洞明显浮空或货轮尺寸无法经过闸室。

### Criterion 7: 进泄水、开门和走船时遮挡与深度连贯 (key: lock_motion_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录进水与门开的途中，留意水层封边、门扇运动和船转移时的重面/穿插。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 进泄水、开门和走船时遮挡与深度连贯，无明显硬穿和闪面。

Score 0.5: 主要动线清楚，闸边或水面局部轻微穿面或闪动。

Score 0.0: 船明显穿门或闸壁，水面大片闪面/露空。

### Criterion 8: 各级门阀映射直观 (key: canal_controls_and_levels, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：由首屏找到两级各自的阀和门控制，试未齐平及齐平，截图状态和声音的可读性。

Score 1.0: 各级门阀映射直观，当前水位/告警易读，静音不影响操作。

Score 0.5: 可完成过程，局部水位或关开状态需要试探才看清。

Score 0.0: 门阀对应关系难辨，压差反馈或入口被遮蔽。

### Criterion 9: 离线加载完整 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；点击启音后试告警、切静音并连续调水，在船行时转视角核资源及响应。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 离线加载完整；交替调水、行船及改变已实现的声音状态时运行稳定，输入不因音频报错阻塞。

Score 0.5: 流程可做，流水与开门同时发生时偶尔卡顿。

Score 0.0: 页面仍可体验，但水流或告警启用后长停顿、输入阻断或关键资源不载。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_062_canal_staircase_locks

## Skills

## Env

## Warmup
