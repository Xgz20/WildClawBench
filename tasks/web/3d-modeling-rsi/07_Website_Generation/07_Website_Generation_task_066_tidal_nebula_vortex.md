---
id: 07_Website_Generation_task_066_tidal_nebula_vortex
name: 引力潮汐星云漩涡盒
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／引力粒子漩涡
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 引力潮汐星云漩涡盒

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一个悬浮在深空透明展示框里的 3D 引力潮汐星云装置，支持自由旋转缩放观察。框内默认有两颗互绕发光核心与星尘旋臂，离核心越近、越快的星尘泛蓝白强光，外围越慢的呈暖橙到暗红色。交互需包含：在空间中拖拽移动或新增引力点，实时拉扯出潮汐尘桥并重组旋臂；滑动调节双星转速与星尘密度；按住蓄力再松开，释放球形超新星冲击波把星尘向外推散，随后再缓缓坍缩聚回，并可一键重置恢复。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 从常规角度和距离可观察透明框、双核互绕、旋臂和清楚的近快冷亮、外慢暖暗分布 (key: binary_nebula, primary: intent, secondary: subject_and_content_presentation, weight: 0.16)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：请做一个悬浮在深空透明展示框里的 3D 引力潮汐星云装置，支持自由旋转缩放观察。框内默认有两颗互绕发光核心与星尘旋臂，离核心越近、越快的星尘泛蓝白强光，外围越慢的呈暖橙到暗红色。

操作与观察：保留默认全景，手动绕看和缩放，录框内两颗星核互绕，跟踪近核与外缘星尘的速度与色阶。

Score 1.0: 从常规角度和距离可观察透明框、双核互绕、旋臂和清楚的近快冷亮、外慢暖暗分布。

Score 0.5: 各要素和手动操作均成立；近处蓝白、外缘橙红且近快外慢，但中间的速度或色彩过渡较粗。

Score 0.0: 缺少悬浮透明框、互绕的双核、星尘旋臂、按距离和速度区分的指定色谱，或旋转与缩放任一不能做。

### Criterion 2: 改引力点即时拉出尘桥并重组旋臂 (key: tidal_controls, primary: intent, secondary: particles_and_optical_effects, weight: 0.24)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：在空间中拖拽移动或新增引力点，实时拉扯出潮汐尘桥并重组旋臂；滑动调节双星转速与星尘密度；按住蓄力再松开，释放球形超新星冲击波把星尘向外推散，随后再缓缓坍缩聚回，并可一键重置恢复。

操作与观察：先录一段不操作的星尘轨迹，再改变引力点位置或新增引力点，跟踪尘桥与旋臂相对引力点的位置；分别调转速与密度。录短按对照长按后松手，跟踪冲击波、外散、回聚，最后一键重置截初末对照。

Score 1.0: 改引力点即时拉出尘桥并重组旋臂，两滑动参数各自有效，蓄力释放后有立体球形波及可追踪的外散、慢回聚，一键回到初始状态。

Score 0.5: 所有调节与冲击、复位均成立，但尘桥连接短暂或回聚团形较松而仍可清楚确认。

Score 0.0: 既不能拖拽移动引力点，也不能新增引力点，或尘桥和旋臂任一无对应变化，或双星转速/星尘密度任一不可调，或蓄力松开、球形波、星尘外散再回聚、一键恢复任一缺失。

### Criterion 3: 双核和旋臂由有节奏的团簇与细尘组织 (key: stellar_silhouettes, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：对照默认旋臂和受拉伸时的尘桥，观察尘带与两个核心的形状组织。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 双核和旋臂由有节奏的团簇与细尘组织，拉伸时仍有清楚的形态重点。

Score 0.5: 中心与旋臂造型有分层，一处尘带稀密生硬。

Score 0.0: 尘带呈无组织的大片同质噪点。

### Criterion 4: 亮暗与暖冷交界层次克制 (key: nebula_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截蓝白近核与橙红外围，比较亮度梯度、光晕边界和深空暗部。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 亮暗与暖冷交界层次克制，既托出核心也留住外围细节。

Score 0.5: 冷暖结构成立，某些位置色阶较少或光晕偏重。

Score 0.0: 高光大片夹白，或外围被压暗到丢失明显细节。

### Criterion 5: 展示框和双核焦点明确 (key: shockwave_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：拍默认取景和球形波充分扩展的画面，检查展示范围内的主体与传播空间。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 展示框和双核焦点明确，冲击展开有恰当留幅。

Score 0.5: 全景基本成立，波峰扩大时取景略挤。

Score 0.0: 默认裁去大块主体或取景妨碍读出波形。

### Criterion 6: 透明框比例和边沿相接可信 (key: frame_and_volume, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：正常环绕时抓边框、尘带高度、双核轨道与边框的相对位置。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 透明框比例和边沿相接可信，双核与尘带分布在框内的体量清楚。

Score 0.5: 框和星云的空间位置可读，局部衔接略生硬。

Score 0.0: 展示框边角严重错接或尘带空间比例散乱。

### Criterion 7: 透明框与处于前后的星尘、核心和波峰排序稳定 (key: nebula_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：在尘桥生成和球波扩展时观察尘粒、框面、星核前后关系，录换角过程。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 透明框与处于前后的星尘、核心和波峰排序稳定。

Score 0.5: 正常视角可辨前后，峰值局部层次跳变。

Score 0.0: 透明面频繁错误挡住尘带、严重闪烁或裁面露空。

### Criterion 8: 引力点操作和视角操作易区分 (key: nebula_controls, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：实际找旋转、缩放、引力点输入、两个滑动参数、蓄力和复位；区分拖场景与拖引力点，查亮核背景上的提示。

Score 1.0: 引力点操作和视角操作易区分，调节和蓄力反馈可读。

Score 0.5: 入口可辨，但蓄力或当前参数提示略弱。

Score 0.0: 已实现的关键入口隐蔽或拖动经常错投对象。

### Criterion 9: 改参数、冲击与复位均无影响体验的停滞 (key: nebula_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。提高密度后连续移动引力点或新增引力点、触发球波并重置，录交互响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 改参数、冲击与复位均无影响体验的停滞。

Score 0.5: 可完成调节与球波，峰值可感顿挫。

Score 0.0: 作品可开但高密度下持续冻结或局部资源错误阻断体验。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_066_tidal_nebula_vortex

## Skills

## Env

## Warmup
