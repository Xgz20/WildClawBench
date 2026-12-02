---
id: 07_Website_Generation_task_064_opera_stage_machinery
name: 歌剧院舞台机械切片
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／剧场舞台机械剖面
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 歌剧院舞台机械切片

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请设计一座纵横剖开的巴洛克立体歌剧院舞台切片，可自由环绕查看。前部呈现带“星晖歌剧院”金匾的台口、天鹅绒大幕、乐池与弧形包厢；后部透明露出多层吊杆配重滑轮、中央旋转升降转台与侧台景片轨道。配备机械总控台，可操控大幕开合、独立升降“迷雾森林”“鎏金宫殿”“星夜回廊”三组吊杆布景片、360°旋转转台换景，并联动追光灯角度、舞台光色与乐池节奏律动（音乐可开关），支持分步排演或一键切换三幕。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 前后场所及机件清楚 (key: opera_cutaway_and_control, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：请设计一座纵横剖开的巴洛克立体歌剧院舞台切片，可自由环绕查看。前部呈现带“星晖歌剧院”金匾的台口、天鹅绒大幕、乐池与弧形包厢；后部透明露出多层吊杆配重滑轮、中央旋转升降转台与侧台景片轨道。配备机械总控台，可操控大幕开合、独立升降“迷雾森林”“鎏金宫殿”“星夜回廊”三组吊杆布景片、360°旋转转台换景

操作与观察：环看并截巴洛克台口金匾、幕、乐池、弧厢及透明剖开所露后场三类机械。操作总控，大幕开合；对三个指定布景各录一次单独升降及另外两组状态；换景时录像转台一整周及上下位移，升降可独立控制或与换景联动。

Score 1.0: 前后场所及机件清楚，环视可见总控分别驱动大幕、三组具题定主题的景片以及转台完整一周旋转及升降换景。

Score 0.5: 题定前后空间、环视和三组机械操作均成立，含转台旋转升降，部分动作或部件可辨但较粗略。

Score 0.0: 巴洛克剧院、纵横剖面、从透明后场看到规定机构、任一前后部题定构件缺失，或“星晖歌剧院”金匾缺失或字样错误，不能自由环看或用总控开合大幕、独立升降三组指定布景、让转台 360° 旋转及真实升降换景有任一不成立。

### Criterion 2: 三幕状态连续可切换 (key: cue_lighting_and_act_sequence, primary: intent, secondary: environment_and_state_switching, weight: 0.20)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：并联动追光灯角度、舞台光色与乐池节奏律动（音乐可开关），支持分步排演或一键切换三幕

操作与观察：在现有排演入口里按序呈现迷雾森林、鎏金宫殿、星夜回廊；分步排演或一键切幕均可，固定机位分别录追光角度、舞台光色及乐池节奏表现，例如乐手动作或池中光脉冲；另点击激活音乐并静音复试。

Score 1.0: 三幕状态连续可切换，追光角度、舞台光色与乐池律动各自随舞台状态变化，音乐可由用户启闭。

Score 0.5: 三幕及三种联动和可关音乐均成立，某幕光角或节奏辨识度较弱。

Score 0.0: 三幕不能经至少一种合法排演入口呈现，追光角度、光色或乐池律动任一完全不随舞台状态变化，或音乐不能点击打开及关闭。

### Criterion 3: 台口、包厢、帷布和主题景片具有各自清楚的造型 (key: baroque_stage_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截包厢、台口、帷幕和三种布景近处，观察巴洛克细部与机械道具之间的造型统一。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 台口、包厢、帷布和主题景片具有各自清楚的造型，和前后场整体统一。

Score 0.5: 舞台有统一样式，景片或后台机械细节偏薄。

Score 0.0: 舞台、包厢和布景像无组织拼装，形体材质没有层次。

### Criterion 4: 三幕各有清楚照明主次 (key: theater_light_mix, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：同角度对照三幕，查追光、背景色与乐池暗部的层次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 三幕各有清楚照明主次，乐池、包厢、景片在变化中仍有层次。

Score 0.5: 三幕视觉可辨，一幕的灯色与场面明暗略扁平。

Score 0.0: 大幕附近过曝或后台黑成一片，幕与布景轮廓被吞没。

### Criterion 5: 前舞台与剖切机械既能在全景读出 (key: theater_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：首屏与常用侧后视截图，查舞台、配重与转台在取景中的比例与遮盖。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 前舞台与剖切机械既能在全景读出，也可在常规视点关注正在排演的动作。

Score 0.5: 两区能看，部分后台景片靠边较局促。

Score 0.0: 大片舞台/机械被裁或面板覆盖。

### Criterion 6: 幕布、吊杆、转台与轨道各有相称的承托和空间占位 (key: rigging_support, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：近看幕横吊点、多层配重与滑轮、转台边及侧轨支承，检查静止位置的尺度和连接。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 幕布、吊杆、转台与轨道各有相称的承托和空间占位。

Score 0.5: 主要安装可信，零星挂点或轨缘有轻微缝隙。

Score 0.0: 主吊杆、转台或轨道明显悬空脱节，尺度不可用于所示景片。

### Criterion 7: 前后台动作各具净空 (key: scenery_motion_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录大幕开合、吊杆升降和转台换景过程，检查幕、配重、景片、转台与上下层的穿插/闪面。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 前后台动作各具净空，剖视层次与运动片段连续稳定。

Score 0.5: 主动作深度清楚，个别极值处有轻微叠过。

Score 0.0: 布景与吊杆大幅穿相邻结构，转台穿台板或透明后壁大片闪动。

### Criterion 8: 幕、吊杆和转台等入口直观 (key: stage_console_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：由首屏找总控，试分别选景片与切换音乐，截幕名、选中态和暗处控制文字。

Score 1.0: 幕、吊杆和转台等入口直观，当前状态及声音反馈在暗背景下可读。

Score 0.5: 入口可用，个别选中状态或音乐提示较弱。

Score 0.0: 景片映射难认、总控入口被挡或夜景文字不可读。

### Criterion 9: 本地加载完整 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；点击启用音乐后在换幕时反复转台、开合幕和环看，记录加载和明显停顿。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地加载完整，换幕、环看与已实现的音频同时运行时仍响应稳定。

Score 0.5: 静态入口可用，换幕密集时偶有掉帧。

Score 0.0: 页面仍可体验，但设备动作叠加时输入持续冻结、声播放拦截阻塞或缺关键资源。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_064_opera_stage_machinery

## Skills

## Env

## Warmup
