---
id: 07_Website_Generation_task_021_new_year_bell
name: 除夕撞钟声浪祈福古亭
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／古钟声波特效
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 除夕撞钟声浪祈福古亭

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一个除夕星夜的立体祈福古亭微景，亭中悬着刻纹青铜巨钟和悬索撞木，周围缭绕轻烟与星尘。拖动拉回撞木蓄力后松手撞钟，拉得越远撞击越重，巨钟微颤并激起层层扩散的金色立体声波，气浪会吹散轻烟与星尘；可点击开关悠远钟声，静音也不影响体验。每敲一声依次点亮亭旁三根铭文光柱（“辞旧迎新”、“风调雨顺”、“阖家安康”），敲满三声后升起旋转发光的祥云金签“岁岁平安，万事胜意”，并可重置再祈福。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 远拉与近拉差异可清楚观察 (key: bell_strike_and_wave, primary: intent, secondary: particles_and_optical_effects, weight: 0.16)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：请做一个除夕星夜的立体祈福古亭微景，亭中悬着刻纹青铜巨钟和悬索撞木，周围缭绕轻烟与星尘。拖动拉回撞木蓄力后松手撞钟，拉得越远撞击越重，巨钟微颤并激起层层扩散的金色立体声波，气浪会吹散轻烟与星尘

操作与观察：截星夜古亭、刻纹青铜钟、悬索撞木、轻烟与星尘。在同机位同初始附近分别拉近、拉远，保持不松手留无撞击片段，再松手录撞击、钟体微颤、金色分层立体波及吹散烟尘，比较强弱。

Score 1.0: 远拉与近拉差异可清楚观察，松手后撞击导致钟体微颤、金波展开并吹散烟和星尘。

Score 0.5: 指定场景、拉距强弱、撞击、微颤、声波及烟尘吹散全部成立，但强弱差或扩散幅度较细微。

Score 0.0: 指定亭、钟、撞木、烟或星尘缺失，或无拖拉蓄力后松手撞击、撞击强弱无关拉距，或巨钟微颤、分层金色立体波、吹散轻烟与星尘任一缺失。

### Criterion 2: 每声按顺序点亮“辞旧迎新”“风调雨顺”“阖家安康” (key: blessing_and_silent_mode, primary: intent, secondary: subject_and_content_presentation, weight: 0.24)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：每敲一声依次点亮亭旁三根铭文光柱（“辞旧迎新”、“风调雨顺”、“阖家安康”），敲满三声后升起旋转发光的祥云金签“岁岁平安，万事胜意”，并可重置再祈福。

操作与观察：点击启声敲一次试声再静音；重置后按敲一、二、三声录光柱顺序与累计状态，逐字核对铭文，确保前两声无金签，第三声录金签升起、发光、旋转并核对文案；再次重置复敲一声。 金签可以分行或竖排省略逗号，核对“岁岁平安”“万事胜意”八字准确完整即可。

Score 1.0: 每声按顺序点亮“辞旧迎新”“风调雨顺”“阖家安康”，仅敲满时升起旋转发光“岁岁平安，万事胜意”祥云金签；声音可开关，重置后重新计数。

Score 0.5: 可开关钟声且静音可玩，三次敲击的光柱和金签对应准确并可重来，但发光或旋转较微弱。

Score 0.0: 钟声不能点击启停或静音不可交互；三句光柱文案缺错、光柱不是逐次点亮、金签早出或第三声无旋转发光上升的正确金签，或不能重置再做。

### Criterion 3: 古亭体量和钟体、刻纹、签面造型清楚而协调 (key: pavilion_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截亭子正面、铜钟刻纹与祥云金签，观察三者的造型语言和表面组织。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 古亭体量和钟体、刻纹、签面造型清楚而协调。

Score 0.5: 亭、钟风格统一，局部刻纹或金签层次较薄。

Score 0.0: 已有檐、钟或金签造型边缘杂乱，视觉风格割裂。

### Criterion 4: 暗场、钟体和金色光效协调 (key: bell_night_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：保留未撞与最亮一击，查看铜钟暗部、金波及铭文光柱的曝光对比。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 暗场、钟体和金色光效协调，各自保有边缘与明暗层次。

Score 0.5: 主体有层次，某些金波或灯柱边缘高亮溢出。

Score 0.0: 金波泛白或暗场吞没钟和撞木。

### Criterion 5: 钟是敲击阶段的取景焦点 (key: pavilion_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截三声前后看古亭、光柱和金签起落的取景。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 钟是敲击阶段的取景焦点，光柱与升签区保有清楚观察空间。

Score 0.5: 主要区可见，光柱及金签略挤。

Score 0.0: 关键区域大幅裁切，难同时理解台内外的位置主次。

### Criterion 6: 钟、撞木、悬索和亭台连接及空间距离自然 (key: bell_supports, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：检查钟和撞木的悬索、撞木接近钟体的位置及光柱与亭台位置。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 钟、撞木、悬索和亭台连接及空间距离自然。

Score 0.5: 挂点与立柱大体可信，小处支承错位。

Score 0.0: 悬挂物或主要支撑严重脱位，撞木与钟尺度明显冲突。

### Criterion 7: 撞木、钟、亭及动态光层遮挡可信 (key: bell_wave_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录撞木摆动、烟尘散去与金签升起，核对亭柱与撞木、钟和光层的透叠。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 撞木、钟、亭及动态光层遮挡可信，运动不造成明显穿帮。

Score 0.5: 过程主要遮挡稳定，极限摆动有局部相交。

Score 0.0: 撞木大面积贯穿钟体或古亭，多处重面闪烁、露空。

### Criterion 8: 拖放边界清楚 (key: bell_input_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：查找到撞木拖起点、声音和重置入口的难度，记录蓄力反馈及当前敲击轮次是否可辨。

Score 1.0: 拖放边界清楚，音量、蓄力、轮次与重置反馈易读。

Score 0.5: 可操作，蓄力或祈福轮次提示偏弱。

Score 0.0: 已实现入口难定位，拖动经常错投或当前反馈不可读。

### Criterion 9: 有声/静音及多光效运行均不打断体验 (key: bell_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。点击启声关声后连续蓄力、三击与重置，尤其记录声波和烟尘同屏时的响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 有声/静音及多光效运行均不打断体验，连续操作正常响应。

Score 0.5: 主要操作可完成，峰值时偶有短顿。

Score 0.0: 画面可见但声音策略、资源或光层负载反复导致阻塞。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_021_new_year_bell

## Skills

## Env

## Warmup
