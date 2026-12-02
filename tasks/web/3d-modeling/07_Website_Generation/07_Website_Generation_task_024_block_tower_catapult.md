---
id: 07_Website_Generation_task_024_block_tower_catapult
name: 投石车拆积木塔
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／积木塔抛射游戏
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 投石车拆积木塔

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个户外 3D 投石车拆积木塔小游戏。可以左右调整瞄准方向、拉臂蓄力发射石球，砸中对面多层木塔看积木哗啦连锁倒塌，在限定石球内推倒足够多就算过关，还能随时重建再来一局。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 瞄向和拉距可靠影响球路 (key: catapult_launch_and_chain, primary: intent, secondary: physics_and_rule_resolution, weight: 0.16)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：做一个户外 3D 投石车拆积木塔小游戏。可以左右调整瞄准方向、拉臂蓄力发射石球，砸中对面多层木塔看积木哗啦连锁倒塌

操作与观察：从户外全景核立体投石车、发射臂、石球、对面多层木塔。先瞄旁边脱靶，再用不同蓄力程度瞄同一方位，录蓄力发射、飞行落点、命中后木块依次被碰倒。 可用拖拽、键盘长按或滑块等方式蓄力，固定方向比较力度或射程。

Score 1.0: 瞄向和拉距可靠影响球路，脱靶与命中结果不同，命中后可追踪木块连续倒塌。

Score 0.5: 指定场景和两类控制、命中与连锁倒塌均成立，投射力度差或相邻积木传递较弱但可对照。

Score 0.0: 缺立体投石车、户外空间、球或多层木塔，或无左右瞄准与拉臂蓄力发射，或石球命中不引起积木连锁倒塌。 蓄力强弱完全不影响发射力度或射程也判零。

### Criterion 2: 发射计入有限的石球数 (key: shot_limit_and_rebuild, primary: intent, secondary: physics_and_rule_resolution, weight: 0.24)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：在限定石球内推倒足够多就算过关，还能随时重建再来一局。

操作与观察：开局确认目标与球数。故意逐次脱靶或低于倒塌条件，截每次实际倒塌数量或比例与对应进度，直到余球耗尽；验证不能再发，该局清楚结束为未达标。重建后在限额内达到真实倒塌目标，录过关；进行中再重建并截塔和计数重置。

Score 1.0: 发射计入有限的石球数，倒塌目标依据木块实际倒下的数量或比例；限额内达标才胜，耗尽未达时明确结束为失败（文字、状态或其他等效反馈均可），重建同步恢复全塔和进度。

Score 0.5: 石球限额和实际倒塌目标都起作用，耗尽未达时可辨败局结束，达到条件可过关并能随时复位，状态反馈较简略。

Score 0.0: 没有石球限额，倒塌进度与实际倒下的木块无关，未达标提前过关，限额内达标不判过关，耗尽仍能发射或未达标不能辨认败局结束，或不能随时重建并重新计数。

### Criterion 3: 车、塔各有清晰形体 (key: catapult_tower_design, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截投石车与塔身的安静状态，观察车架、发射臂与积木轮廓和户外地景的造型。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 车、塔各有清晰形体，户外风格统一并衬托主体。

Score 0.5: 造型基本协调，木块或车架表面较简。

Score 0.0: 已有车、塔和地景造型杂乱，主体缺乏视觉层次。

### Criterion 4: 木塔、投石车及散落块在环境明暗中层次清楚 (key: tower_surface_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：对照发射前后阴影下的塔层及散落木块，评木质色阶、球与背景分离。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 木塔、投石车及散落块在环境明暗中层次清楚。

Score 0.5: 主要木块可辨，局部色调扁平。

Score 0.0: 地面和木块高光/阴影糊成一片。

### Criterion 5: 发射与目标位置都清楚 (key: catapult_play_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截默认和飞行/倒塌时画面，核对车、木塔、球路在通常取景。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 发射与目标位置都清楚，飞行和倒塌均有可读画幅。

Score 0.5: 流程关键区域在画内，球路留幅较紧。

Score 0.0: 主要发射或命中区长时间严重出画。

### Criterion 6: 车架、轴、木塔与地面结构尺度协调、支承明确 (key: tower_grounding, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：截未打塔的木块支承、车架接地及臂轴位置，核查比例与接合。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 车架、轴、木塔与地面结构尺度协调、支承明确。

Score 0.5: 整体接地具备，个别木块或支点有小缝。

Score 0.0: 主要木层悬空或车架臂轴明显脱节。

### Criterion 7: 常规倒塌画面空间稳定 (key: tower_collapse_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录命中之后块体前后遮挡与近地停止，检查大面积可见几何嵌入，仅在题意判命中/连锁规则。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 常规倒塌画面空间稳定，地面和塔块无明显穿面。

Score 0.5: 主要前后关系可信，成堆处局部交叠。

Score 0.0: 倒塌块频繁叠出严重穿插、露空或地面闪烁。

### Criterion 8: 发射输入自然可辨 (key: catapult_input_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从首屏找瞄向、拉臂、剩余与目标及重建入口，检查作品采用的拖动、键盘或滑块的输入边界和计数读数是否易辨。

Score 1.0: 发射输入自然可辨，条件、当前球数与重建入口清楚。

Score 0.5: 控制可用，一处蓄力或目标指示较弱。

Score 0.0: 已实现的输入难发现或瞄向与拉臂冲突严重，状态不可读。

### Criterion 9: 密集倒塌与重建期间运行稳定 (key: catapult_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。连续发射、等倒塔并在可用状态重建，录木块最多活动时输入响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 密集倒塌与重建期间运行稳定，无影响体验的资源错误。

Score 0.5: 可完成游戏，倒塌密集出现短暂停顿。

Score 0.0: 局部仍可见，但块体更新或加载错误频繁卡死。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_024_block_tower_catapult

## Skills

## Env

## Warmup
