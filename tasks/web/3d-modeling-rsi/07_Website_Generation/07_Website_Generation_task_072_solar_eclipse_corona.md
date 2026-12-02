---
id: 07_Website_Generation_task_072_solar_eclipse_corona
name: 日全食钻石环与日冕奇观台
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／日食光效模拟
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 日全食钻石环与日冕奇观台

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一个建在山巅观星台上的立体日全食奇观场景，支持环绕观看。拖动进度或直接沿立体轨道推动月球滑过太阳，连续呈现偏食、边缘闪烁的贝利珠、耀眼钻石环，直到全食阶段绽放流动的立体日冕羽流与日珥火舌。随着月球遮挡加深，四周天穹同步渐暗，地平线浮现一圈暮色霞光，夜空慢慢亮起繁星与银河；观星台上的小孔投影板也要把阳光投成会随食分实时变窄成弯月、全食隐去再复圆的光斑阵列，并支持自动播放或手动慢放细看。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 可连续追踪偏食至全食 (key: eclipse_phases, primary: intent, secondary: particles_and_optical_effects, weight: 0.16)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：请做一个建在山巅观星台上的立体日全食奇观场景，支持环绕观看。拖动进度或直接沿立体轨道推动月球滑过太阳，连续呈现偏食、边缘闪烁的贝利珠、耀眼钻石环，直到全食阶段绽放流动的立体日冕羽流与日珥火舌。随着月球遮挡加深，四周天穹同步渐暗，地平线浮现一圈暮色霞光，夜空慢慢亮起繁星与银河；观星台上的小孔投影板也要把阳光投成会随食分实时变窄成弯月、全食隐去再复圆的光斑阵列，并支持自动播放或手动慢放细看。

操作与观察：截山巅观星台、太阳与沿路径滑行的月球，环绕到另一处普通观景位。拖进度或直接推月球，连录偏食、贝利珠、钻石环和全食。从观星台常规仰视机位观察全食，录日冕羽流和日珥火舌的持续流动及层次。动态着色器、多层透明片等均可，无须画实体轨道线或靠近太阳。验证自动播放或手动慢放，精细拖动慢看也可。

Score 1.0: 可连续追踪偏食至全食，各瞬态阶段与遮挡对应。日冕羽流及日珥的流动与立体层次在常规仰视下清楚可见，且可自动播放或手动慢看。

Score 0.5: 环绕、手动推进及至少一种慢看方式成立，偏食、贝利珠、钻石环均可辨，全食可见流动的羽流与火舌；个别阶段较短或日冕立体层次偏弱。

Score 0.0: 缺山巅观星台立体场景或不能环绕，既不能拖进度也不能推月球，偏食、贝利珠、钻石环任一缺失，全食日冕羽流或日珥火舌任一缺失或完全静止，或自动播放和手动慢看均不可用。

### Criterion 2: 天光与地平线、银河随遮挡各有清楚的渐变 (key: sky_and_pinhole_array, primary: intent, secondary: particles_and_optical_effects, weight: 0.24)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：随着月球遮挡加深，四周天穹同步渐暗，地平线浮现一圈暮色霞光，夜空慢慢亮起繁星与银河；观星台上的小孔投影板也要把阳光投成会随食分实时变窄成弯月、全食隐去再复圆的光斑阵列

操作与观察：固定能同时观察天边或投影板的通常机位，录食前、偏食、全食和退食。逐段对照天光、地平线暮色、繁星与银河；镜头对准小孔投影区域，逐帧核对圆斑、弯月、全食隐去、复圆。

Score 1.0: 天光与地平线、银河随遮挡各有清楚的渐变，投影板上的阵列按食分连续变月牙、全食消失及退食复圆。

Score 0.5: 天光与投影两组变化完整可核验，整体同步成立，但某些暗部或光斑的渐变幅度较弱。

Score 0.0: 天穹不随食分渐暗，或无暮光、繁星、银河之一；无小孔投影板及阵列，或光斑不能随食分变窄成弯月、全食隐去再复圆。

### Criterion 3: 台、山际和日食图景的轮廓有清楚主次 (key: observatory_forms, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截观星台和全食羽流，评台的造型、日珥曲线及山巅轮廓的视觉组织。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 台、山际和日食图景的轮廓有清楚主次，造型语言连贯。

Score 0.5: 台与山形协调，日珥或羽流形面较单薄。

Score 0.0: 已有山巅、台与日珥线条杂乱，视觉风格断裂。

### Criterion 4: 日冕与钻石环亮而可读 (key: totality_exposure, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：对照偏食或全食，查看钻石环/日冕附近高光、地平线和银河的明暗层次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 日冕与钻石环亮而可读，天穹及暮色仍保持层次。

Score 0.5: 强光与暗处可分，某个阶段局部层次少。

Score 0.0: 高光大片泛白或夜色压死，已有天体和地景成一团。

### Criterion 5: 观星台及天象焦点清楚 (key: sky_and_platform_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截默认及看投影板的作品正常视图，观察天空奇观、投影区和平台的观看留幅。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 观星台及天象焦点清楚，仰看天象、俯看投影板时各自取景完整，允许分别观看。

Score 0.5: 两部分都可看，个别姿态取景局促。

Score 0.0: 常用视角严重截断主要天象或投影区。

### Criterion 6: 台与山脊、板与台面的支承关系自然 (key: observatory_grounding, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从不同正常角度查看台基、小孔板与山脊的承托和比例。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 台与山脊、板与台面的支承关系自然，空间尺度可信。

Score 0.5: 主体支撑成立，个别角落略浮或嵌入。

Score 0.0: 台体或投影板明显脱节、悬浮，山面交界大幅错位。

### Criterion 7: 由偏食至全食的遮挡空间关系稳定 (key: celestial_occlusion_stability, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录月亮跨越太阳、日冕绕边及环绕山台，看前后遮挡、投影贴面是否重闪、露空。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 由偏食至全食的遮挡空间关系稳定，台面和光斑的几何次序可信。

Score 0.5: 主要层次成立，边界过渡局部闪动。

Score 0.0: 太阳月球前后经常翻面，或投影平面严重闪烁穿出。

### Criterion 8: 观察与推进互不抢操作 (key: eclipse_input_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：查看环绕、进度或推月球、播放或慢速观察入口，截日食暗态察看状态和操作标识。

Score 1.0: 观察与推进互不抢操作，当前阶段与控制状态易读。

Score 0.5: 可操作，慢看或进度反馈略弱。

Score 0.0: 已实现的环绕与推月容易冲突或进度状态不可辨。

### Criterion 9: 连续调整进度及环绕时本地运行稳定 (key: eclipse_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。在全食附近连续快慢调整位置并绕看，记录羽流与投影同时更新的响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 连续调整进度及环绕时本地运行稳定，无影响体验的暂停。

Score 0.5: 各阶段可看，日冕和天光变化同时有短暂停顿。

Score 0.0: 场景显示但全食特效频繁冻结或离线资源缺损。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_072_solar_eclipse_corona

## Skills

## Env

## Warmup
