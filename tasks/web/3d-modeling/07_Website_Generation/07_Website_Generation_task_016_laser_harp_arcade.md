---
id: 07_Website_Generation_task_016_laser_harp_arcade
name: 激光竖琴光幕演奏廊
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／光束感应乐器
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 激光竖琴光幕演奏廊

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一个深邃几何展厅里的 3D 激光竖琴光廊，可调整视角观赏光束与地面倒影。底座竖直向上射出八道彩色光束，连向穹顶光环的对应棱镜。用鼠标在空间中划过光束即可拨弦：光束随之横向颤动并慢慢平息，同时沿光柱向上冲出一圈光环点亮顶部棱镜，连扫多道光束会叠加共振光晕与地面光带。点击可开关内置乐音，静音时也能纯赏光影；另支持切换“五声音阶”“明亮大调”“空灵小调”，以及录制并循环回放演奏过的光影乐段。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 八束与各棱镜一一对应 (key: laser_harp_and_play, primary: intent, secondary: particles_and_optical_effects, weight: 0.16)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：请做一个深邃几何展厅里的 3D 激光竖琴光廊，可调整视角观赏光束与地面倒影。底座竖直向上射出八道彩色光束，连向穹顶光环的对应棱镜。用鼠标在空间中划过光束即可拨弦：光束随之横向颤动并慢慢平息，同时沿光柱向上冲出一圈光环点亮顶部棱镜，连扫多道光束会叠加共振光晕与地面光带。

操作与观察：先截展厅、底座、穹顶环、八道光束、对应棱镜及地面倒影，改视角复核。保持机位，录鼠标划过单弦与扫过多弦，逐帧看横颤及衰减、上行光环点亮对应棱镜、多弦叠加与地面光带。

Score 1.0: 八束与各棱镜一一对应，可换角观察，单拨可跟踪横颤至平息与光环上行，连扫能清楚辨别叠加光晕和地面光带。

Score 0.5: 指定布局、观察方式与所有拨弦效果均可见，但局部共振的叠加差异或衰减幅度偏小。

Score 0.0: 场景和视角调整不成立，未有八束和逐束对应棱镜或地面倒影，或单弦横颤消退、上环点亮、多弦叠加或地面光带任一缺失。

### Criterion 2: 乐音可按需开关且三种音阶有相应效果 (key: harp_music_loop, primary: intent, secondary: environment_and_state_switching, weight: 0.24)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：点击可开关内置乐音，静音时也能纯赏光影；另支持切换“五声音阶”“明亮大调”“空灵小调”，以及录制并循环回放演奏过的光影乐段。

操作与观察：点击启声后，用同样扫弦顺序比较三种音阶的可闻输出；切静音复扫确认光影仍可操作。记录前先空等一小段，再按不同间隔扫两三束，结束录制后录至少两轮循环并和原顺序、间隔对照。

Score 1.0: 乐音可按需开关且三种音阶有相应效果，静音不影响光影；录入的弦序与节奏可循环复现。

Score 0.5: 开关、三种可区分音阶、静音光影及循环回放均成立，回放节奏近似且可辨原先弦序。

Score 0.0: 不能点击开关乐音、静音不能玩光效、缺少任一指定音阶或切换不改变演奏，或录制/循环回放不复现所演乐段光影。

### Criterion 3: 展厅线条衬托光弦阵列 (key: prism_corridor_design, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截展厅、底座、环与上下端棱镜，查看几何造型细节和重复阵列的设计节奏。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 展厅线条衬托光弦阵列，棱镜和底座形态精练统一。

Score 0.5: 展厅和琴体协调，部分棱镜造型或重复节奏较机械。

Score 0.0: 已有部件造型杂乱，没有连贯的几何语言。

### Criterion 4: 光色相互区分 (key: laser_color_and_glare, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：对照单弦和多弦高亮帧，观察光弦色彩、地面反光和展厅暗部。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 光色相互区分，越亮越有层次，暗部与地面反光都可读。

Score 0.5: 多数光束色彩可区分，叠加时有小面积曝光溢出。

Score 0.0: 亮区大面积泛白或暗部压黑，局部亮色难分。

### Criterion 5: 构图清楚交代垂直跨度和地面光影焦点 (key: harp_vertical_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截正常全景和仰看光环的姿势，检查上下棱镜对应的连续取景空间。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 构图清楚交代垂直跨度和地面光影焦点。

Score 0.5: 主体关系可读，顶部或地面的留幅略窄。

Score 0.0: 主要光弦上下端或反光被构图严重裁掉。

### Criterion 6: 各束与下方发射位及上端棱镜对准 (key: beam_endpoints, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：挑几束分别检查光束足点、顶部棱镜和环的连接，使用第二视角防止投影对齐假象。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 各束与下方发射位及上端棱镜对准，装置比例清楚。

Score 0.5: 端点总体正确，有局部空间接合不够紧。

Score 0.0: 多束明显悬离对应发射位或穿过无关构件。

### Criterion 7: 多弦叠层和地面边界同时保持稳定 (key: resonance_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：扫过多弦录光环上行时的遮挡，检查地面光带与展厅实体是否出现闪烁、错误遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 多弦叠层和地面边界同时保持稳定。

Score 0.5: 整体次序稳定，重合处偶有局部跳面。

Score 0.0: 光束或光环严重遮穿实体，地面大面积重面闪烁。

### Criterion 8: 演奏、视角和控制区易区分 (key: performance_controls, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：不查代码寻找拨弦区域、音阶、音量、录制与回放入口，查看录制状态和静音标识；检查换视角是否易误拨弦。

Score 1.0: 演奏、视角和控制区易区分，音阶、静音、录制和回放反馈明确。

Score 0.5: 主操作可发现，个别录制或回放反馈偏弱。

Score 0.0: 已实现的关键入口难定位或录制状态不可辨。

### Criterion 9: 声画与回放在密集拨弦时保持流畅 (key: harp_local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。点击启声后连续扫八束，并在多弦叠加时录制和循环回放，实录输入响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 声画与回放在密集拨弦时保持流畅，无阻断性资源错误。

Score 0.5: 演奏可进行，密集扫弦或回放有短暂停顿。

Score 0.0: 能打开光廊，但音频策略或多弦渲染错误频繁中断体验。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_016_laser_harp_arcade

## Skills

## Env

## Warmup
