---
id: 07_Website_Generation_task_059_sahara_caravan_station
name: 撒哈拉绿洲驼队驿站
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／沙漠驼队驿站
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 撒哈拉绿洲驼队驿站

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

想看一块沙丘环抱的立体沙漠绿洲地台，有清泉、椰枣树、泥砖风塔驿站、帐篷和驼队。调大风速会刮起风沙，帐篷收拢、驼队躲去风塔背风侧；把时辰从正午滑到星夜，泉面映出星辉，营地篝火与风塔随之亮起。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 沙丘围合绿洲 (key: oasis_and_sandstorm, primary: intent, secondary: environment_and_state_switching, weight: 0.20)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：想看一块沙丘环抱的立体沙漠绿洲地台，有清泉、椰枣树、泥砖风塔驿站、帐篷和驼队。调大风速会刮起风沙，帐篷收拢、驼队躲去风塔背风侧

操作与观察：保存弱风全景核地台、清泉、椰枣树、泥砖站、帐篷和驼队。时辰固定，依次低/高风速录沙、营帐收拢和驼队从原位去背风侧；可借沙粒方向或场景风向判参照。

Score 1.0: 沙丘围合绿洲，泥砖驿站、椰枣树与营地可辨，强风实际刮沙、收篷并使驼队清楚迁往风塔背风一侧。

Score 0.5: 各核心地貌和物件及三项风沙结果可核验，背风移动线路或收篷差异略弱。 仅缺椰枣树也可记半分。

Score 0.0: 沙丘绿洲地台、清泉、泥砖风塔驿站、帐篷或驼队缺失，不能调风，或风沙、帐篷收拢和驼队改往背风侧任一不成立。

### Criterion 2: 天空和泉面清楚过渡到星夜 (key: midday_to_starry_camp, primary: intent, secondary: environment_and_state_switching, weight: 0.20)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：把时辰从正午滑到星夜，泉面映出星辉，营地篝火与风塔随之亮起

操作与观察：先调到弱风或低沙尘并保持风速，固定朝向泉面的视角，将时辰从正午拖经中间到星夜，记录天空、泉面星辉、篝火和风塔照明。使用真实或模拟水面反光均可。

Score 1.0: 天空和泉面清楚过渡到星夜，当晚篝火与风塔分别亮起，泉面星辉与夜色自然对应。

Score 0.5: 午至夜的过渡和泉面星辉、营地与风塔点亮均成立，有场景输出较弱但可辨。

Score 0.0: 不能从正午滑到星夜、泉面无星辉效果，或篝火/风塔任一不随星夜亮起。

### Criterion 3: 土垒、风塔、驼队与营具的形面各有重点 (key: oasis_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截风塔侧面和驼队附近，查看泥砖、篷布和椰枣树冠的塑形与表面细节。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 土垒、风塔、驼队与营具的形面各有重点，沙漠微缩风格统一。

Score 0.5: 风格大体一致，篷布或树冠细节偏薄。

Score 0.0: 地貌、植物与驿站像临时粗模拼接，材质处理混乱。

### Criterion 4: 日光、沙色与夜间局部暖光分层清楚 (key: noon_and_camp_lighting, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截正午、星夜和大风的泉边同一画面，评沙尘遮蔽、泉色、夜景局部暖光层次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 日光、沙色与夜间局部暖光分层清楚，泉和沙丘轮廓易读。

Score 0.5: 主体可读，沙雾或夜景阴影有些平。

Score 0.0: 沙尘或黑场遮住主要环境，面光过曝。

### Criterion 5: 清泉与风塔形成明确焦点 (key: oasis_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：从首景和驼队绕到背风侧后取图，查风塔、沙丘与泉的构图关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 清泉与风塔形成明确焦点，沙丘环抱关系和驼队路线可读。

Score 0.5: 范围可读，水源和活动路线布局有些挤。

Score 0.0: 初景大幅裁掉绿洲或常驻面板掩住风塔旁。

### Criterion 6: 驿站、帐篷和驼队的接地可信 (key: camp_grounding, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从可达侧视看风塔基底、帐篷和驼脚落点以及泉岸与地台的连接。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 驿站、帐篷和驼队的接地可信，水缘与沙地接合自然。

Score 0.5: 主构件成立，局部坡脚或驼足略错位。

Score 0.0: 风塔明显悬空、篷脚或驼队大幅陷入地面。

### Criterion 7: 收篷和行进时前后遮挡稳定 (key: caravan_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录风沙中收篷和驼队绕驿站，观察驼与房、篷面之间的几何净空及泉面闪动。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 收篷和行进时前后遮挡稳定，场景没有持续穿模或闪面。

Score 0.5: 移动空间基本清楚，偶有短段穿面。

Score 0.0: 驼队常穿墙、篷件大幅交叉或水面大片闪烁。

### Criterion 8: 风速与时辰容易区分、起止设置可读 (key: oasis_mode_controls, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：第一次查风速和时辰入口，调两处后截当前状态以及暗背景上的指示。

Score 1.0: 风速与时辰容易区分、起止设置可读，不互相抢占操作。

Score 0.5: 能操作，但夜景下外观标识或选中反馈较弱。

Score 0.0: 两控制难找，当前风强或时辰难判读。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；让星夜和最大沙尘并存再动时辰，查输入响应与资源；附加声/手势查点击和普通输入。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；风沙和夜灯叠加时操作仍持续响应，离线资源完整。

Score 0.5: 流程可验，粒子密集时表现有小顿。

Score 0.0: 页面仍可体验，但沙尘与星夜同开时长期卡死或缺关键场景资源。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_059_sahara_caravan_station

## Skills

## Env

## Warmup
