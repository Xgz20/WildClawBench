---
id: 07_Website_Generation_task_052_alpine_cable_station
name: 雪山索道木屋站
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／缆车车站模拟
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 雪山索道木屋站

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

帮我做一块高低错落的雪山索道微缩山坡，山下缆车站和山顶木屋靠架空钢索相连，坡上有冷杉、雪道和冒烟小屋。能调索道速度和山风雪势：吊厢会往返进站减速开门并随侧风摇摆，积雪厚度、探照灯光束和炊烟偏折也会跟着变。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 山脚与山顶的高差及坡上雪道清楚 (key: alpine_span_and_drive, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：帮我做一块高低错落的雪山索道微缩山坡，山下缆车站和山顶木屋靠架空钢索相连，坡上有冷杉、雪道和冒烟小屋。能调索道速度和山风雪势：吊厢会往返进站减速开门

操作与观察：首帧找两端站点、架空索、冷杉、雪道和冒烟小屋；高低两个速度设置录吊厢同一段往返与到站，重点截进站前与门开启。

Score 1.0: 山脚与山顶的高差及坡上雪道清楚；钢索跨坡相连，吊厢按设定变速往返，可见进站减速和开门。

Score 0.5: 核心场景齐备，吊厢可调速、往返并在进站时减速开门；雪道缺失或难以区分，或站内动作较弱但可辨。

Score 0.0: 缺少有高差的雪坡、山下缆车站、山顶木屋、架空钢索、吊厢、冷杉或冒烟小屋，或吊厢不能调速、往返、进站减速或开门。

### Criterion 2: 风雪变化时吊厢侧摆、雪厚、探照灯束和烟向均与设定明显对应 (key: crosswind_and_snow, primary: intent, secondary: environment_and_state_switching, weight: 0.20)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：随侧风摇摆，积雪厚度、探照灯光束和炊烟偏折也会跟着变。

操作与观察：索速固定在可观察区间，先从弱风雪录吊厢和屋顶，再调强风雪录同一跨距与山坡，逐处看摇摆、积雪、灯束、烟偏；可用合并控件或分控，灯束可变亮/切换或雾中可见度变。

Score 1.0: 风雪变化时吊厢侧摆、雪厚、探照灯束和烟向均与设定明显对应。

Score 0.5: 四类变化俱全，其中一至两处对比小但可辨。

Score 0.0: 不能调风雪，或摇摆、积雪厚度、探照灯光束、炊烟偏折任一没有对应变化。

### Criterion 3: 房顶、索具和树形有明确识别细节 (key: alpine_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：对比山脚站和坡顶木屋的外轮廓，观察钢索构件、雪坡起伏和针叶塑形。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 房顶、索具和树形有明确识别细节，风格统一。

Score 0.5: 地形与站房统一，吊厢、树或小屋处理较薄。

Score 0.0: 房、索和地形造型粗疏，形成无规律拼接。

### Criterion 4: 灯束、烟和雪在各自亮度层次中可区分 (key: winter_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：固定取山脊和坡脚各一张风雪图，观察灯束和雪面明暗层次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 灯束、烟和雪在各自亮度层次中可区分，山脊轮廓清楚。

Score 0.5: 雪地有高低明暗，强雪状态偏灰或灯束边缘生硬。

Score 0.0: 雪地与天空亮成平面，灯束溢出盖住主要山形。

### Criterion 5: 主视图用完整线路串起坡脚到山顶 (key: span_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截默认画面和另一处可达观景角度，检查两端及高差是否能读出。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 主视图用完整线路串起坡脚到山顶，吊厢在背景上醒目。

Score 0.5: 能看见两站，但中间路径或纵向高差展现局促。

Score 0.0: 两端或大段索线被裁掉，无法理解线路构图。

### Criterion 6: 两端承托与吊具连续贴合 (key: suspension_alignment, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：近看吊厢吊具、钢索进站与站房落坡处；对比两端接驳。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 两端承托与吊具连续贴合，站台和吊厢尺度相称。

Score 0.5: 基本对齐，索头、吊架或站台有局部缝隙。

Score 0.0: 吊厢不悬在索下或索到不了站房，主体脱节。

### Criterion 7: 吊厢在风摆和进出站时始终有可信净空 (key: cable_path_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：连录强风时吊厢在索中段和进站口经过，观察吊厢与坡面、树和站口外壳间距。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 吊厢在风摆和进出站时始终有可信净空，雪层和坡面无明显重叠闪烁。

Score 0.5: 全程可追踪，站口或摆幅极端处轻微穿面。

Score 0.0: 吊厢大范围穿坡、穿站台或索面剧烈闪烁。

### Criterion 8: 索速、风雪入口清楚 (key: alpine_controls, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：看初次操作时能否区分索速与风雪入口，调完留存控件位置和设定反馈。

Score 1.0: 索速、风雪入口清楚，每次设定有易读反馈。

Score 0.5: 能辨入口，但当前档或调节方向提示偏弱。

Score 0.0: 索速与天气控制混淆且无法从界面识别，或需反复误触才可用。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；在最大风雪下连续调索速，录吊厢进站并留意响应。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；高风雪下连续操作仍能跟随输入，页面无需在线资源。

Score 0.5: 动作可完成，密雪时有短暂掉帧。

Score 0.0: 页面仍可体验，但雪与灯束同开造成连续长卡，或运行依赖缺失严重影响场景。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_052_alpine_cable_station

## Skills

## Env

## Warmup
