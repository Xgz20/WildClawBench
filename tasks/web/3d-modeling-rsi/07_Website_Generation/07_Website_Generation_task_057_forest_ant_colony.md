---
id: 07_Website_Generation_task_057_forest_ant_colony
name: 林地蚁穴与根系剖面箱庭
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／地下蚁穴剖面
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 林地蚁穴与根系剖面箱庭

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

帮我做个方形林地蚁穴剖面立体微缩世界：上面是苔藓树桩、野蘑菇和落叶坡，下面透明土层露出树根、潜水面和连通巢室。地面投食能让工蚁列队搬进储粮室，调大降雨水位上涨，工蚁就会把卵紧急迁往高处。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 地上物件与透明地下视图完整 (key: woodland_section_and_food, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：帮我做个方形林地蚁穴剖面立体微缩世界：上面是苔藓树桩、野蘑菇和落叶坡，下面透明土层露出树根、潜水面和连通巢室。地面投食能让工蚁列队搬进储粮室

操作与观察：截方形箱体的地表和可看透的地下剖面，核树桩、蘑菇、落叶坡、树根、水位和巢室通道。对照未投食片段，从地表投一次，连续录工蚁成队走通道将粮搬到储粮室；可用直点或按钮。

Score 1.0: 地上物件与透明地下视图完整，工蚁对用户投食作出清楚、连贯的列队搬运，食物抵达储粮室。

Score 0.5: 林地和地下剖面清楚且连通，工蚁确实在投食后列队搬粮至储粮室，但部分地表点缀（如野蘑菇或落叶坡）缺失，或搬运衔接较简略。

Score 0.0: 方形林地地表或透明地下剖面缺失，树根、潜水面或连通巢室（含储粮室）缺失，或投食不能让工蚁列队把食物送到储粮室。

### Criterion 2: 调大降雨后水位明显上升并触发工蚁携卵从原巢室沿通道迁往更高处 (key: water_rise_and_egg_evacuation, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：调大降雨水位上涨，工蚁就会把卵紧急迁往高处

操作与观察：从低雨量、卵在相对低层起步，拍迁卵前的水线和原巢室；调大降雨，录水位上升、工蚁携卵沿通道转移及高处新落点。固定路径或行为模拟均可。

Score 1.0: 调大降雨后水位明显上升并触发工蚁携卵从原巢室沿通道迁往更高处，录像能核对原位置和新落点。水位上升和迁卵可以同步开始。

Score 0.5: 上涨和由工蚁往高层避险均成立，但触发与转移的连续性较弱。

Score 0.0: 调雨没有使水位上升、没有工蚁搬卵过程，或蚁卵没有转移到更高层。

### Criterion 3: 树桩、叶层、根系和蚁巢具有统一风格与各自形貌 (key: woodland_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：分别截树桩地表和地下根网，比较蘑菇、落叶、蚁体和土层造型。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 树桩、叶层、根系和蚁巢具有统一风格与各自形貌。

Score 0.5: 地表植物与根土基本协调，巢内细节偏单薄。

Score 0.0: 各物件以无差异粗模堆砌，地表与地底形态散乱。

### Criterion 4: 根、土、水下和巢室保持清楚的色调和层次 (key: section_contrast, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截低/高水位时相同巢室，观察地下用色、透明土层和蚁体的明暗区分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 根、土、水下和巢室保持清楚的色调和层次，蚁卵等小物易在复杂场景中辨认。

Score 0.5: 关键空间可见，但水线与土层的明暗厚度偏平。

Score 0.0: 透明土壤、水色或反光大规模掩盖蚁道。

### Criterion 5: 首景空间比例均衡 (key: surface_section_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截未操作首景与地下活动视图，核对地表—地底两块在构图上的比例。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 首景空间比例均衡，地表线和地下主要通道成为自然阅读路径。

Score 0.5: 两部可读，地下活动区偏小或边距较紧。

Score 0.0: 主要巢室或地表明显裁切，常驻界面挡住搬运路径。

### Criterion 6: 地表根基、根网和巢道关系自然 (key: root_cell_contacts, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从可达侧视看树桩与土坡接合、根系分入土层、通道入口和储粮、育卵室之间的尺度。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 地表根基、根网和巢道关系自然，巢室相对蚁体和土层尺度协调。

Score 0.5: 主要关系成立，小段根道有错位或漂浮。

Score 0.0: 树桩浮离、层体脱开或蚁道尺度严重不合蚁体。

### Criterion 7: 两类搬运的运动遮挡稳定 (key: burrow_motion_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录蚁由地表进入下层、再带卵经过弯道，检查蚁、卵、水位与层体的遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 两类搬运的运动遮挡稳定，透明土层和水线无明显闪面。

Score 0.5: 主要行进空间清楚，转弯或水线贴面有轻微穿插。

Score 0.0: 蚁群频繁穿土或卵漂出剖面，透明层大面积闪动。

### Criterion 8: 投食和调雨提示明确 (key: food_and_rain_controls, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：首次找到投食及降雨入口，点投一次并增雨，核落点、当下雨量及状态反馈是否易读。

Score 1.0: 投食和调雨提示明确，落点或状态反馈可读，不阻挡剖面。

Score 0.5: 能完成，雨量刻度或选中投放区不显眼。

Score 0.0: 投放区或雨量入口很难定位或常误触。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；在工蚁搬粮时提高降雨，观察水层和迁卵图像及连续输入；如有额外音效或手势，验证点击发声及无摄像头鼠标/触控。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；本地资源能完整加载，工蚁、水面和页面输入同时工作稳定。

Score 0.5: 完整可用，蚁群聚集时偶有可见掉帧。

Score 0.0: 页面仍可体验，但雨和多蚁同屏时有长卡死、输入冻结或大片资源缺损。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_057_forest_ant_colony

## Skills

## Env

## Warmup
