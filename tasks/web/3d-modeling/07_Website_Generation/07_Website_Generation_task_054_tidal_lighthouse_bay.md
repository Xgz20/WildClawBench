---
id: 07_Website_Generation_task_054_tidal_lighthouse_bay
name: 潮汐礁石灯塔海湾
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／灯塔海湾潮汐模拟
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 潮汐礁石灯塔海湾

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

想要一个半透明海水切块里的立体灯塔海湾：礁石上立着红白灯塔，水下可见礁盘与摇曳海藻。拖动潮汐能升降海面，涨潮淹没石堤并浮起木艇和浮标，退潮露出礁池；调浓海雾时，灯塔转出穿雾光柱，塔顶荡开雾号涟漪。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 半透明切块中水上水下可细看 (key: lighthouse_cove_and_tide, primary: intent, secondary: environment_and_state_switching, weight: 0.20)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：想要一个半透明海水切块里的立体灯塔海湾：礁石上立着红白灯塔，水下可见礁盘与摇曳海藻。拖动潮汐能升降海面，涨潮淹没石堤并浮起木艇和浮标，退潮露出礁池

操作与观察：从同一侧视拖潮位由低经中间到高再退回，截红白灯塔、礁盘、海藻、石堤、艇、浮标与礁池的空间关系，录水面与各物高度的参照。 另短录水下海藻摇曳，缺失或静止只影响此项完成度。

Score 1.0: 半透明切块中水上水下可细看，海藻可见摇曳；海面随拖动升降，淹堤、木艇和浮标均随水上浮以及礁池退潮显露均可对照。

Score 0.5: 海湾主体和潮汐结果成立，木艇或浮标至少一种确实随涨潮浮起；个别水线差异较弱，或两类浮具未全做、海藻缺失或静止。

Score 0.0: 缺半透明海湾切块、礁石上的红白灯塔或水下可见礁盘，不能拖动潮汐升降海面，涨潮不能淹堤或没有任何可随水浮起的主浮具（木艇或浮标），或退潮不能露出礁池。

### Criterion 2: 浓雾使穿雾光柱清楚显现或增强 (key: fog_beacon_and_horn_ripples, primary: intent, secondary: particles_and_optical_effects, weight: 0.20)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：调浓海雾时，灯塔转出穿雾光柱，塔顶荡开雾号涟漪

操作与观察：固定潮位与机位，先短录稀雾，再调浓海雾，连录旋转灯光与塔顶区域。可比较稀雾常亮转灯与浓雾中显现或增强的穿雾光柱；用塔顶向外的可见声波环等取证雾号涟漪。有声版本验证点击可启。

Score 1.0: 浓雾使穿雾光柱清楚显现或增强，灯光连贯扫过雾幕，雾号涟漪从塔顶清楚向外传播。

Score 0.5: 浓雾下有旋转穿雾光柱及从塔顶扩散的涟漪，但两种雾态的差别或涟漪起点不够突出，仍可用录像核验。

Score 0.0: 不能调浓海雾，浓雾时无可见的旋转穿雾光柱，或看不到塔顶荡开的雾号涟漪。稀雾时灯已亮起并旋转的实现可以成立。

### Criterion 3: 礁石、灯塔和水中植物有相称的造型细节 (key: cove_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截塔侧与礁盘近景，评红白塔身、石堤、舟和海藻的形面设计。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 礁石、灯塔和水中植物有相称的造型细节，塔成为鲜明海岸地标。

Score 0.5: 材质基本协调，海岸边、小艇的形面处理较薄。

Score 0.0: 各物件形色松散，礁盘、石堤和塔身没有共同风格。

### Criterion 4: 雾与塔光区分清楚 (key: sea_fog_palette, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：比较低、高雾时同一塔和海面，观察雾、灯束、海水的明暗以及海藻剪影。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 雾与塔光区分清楚，海面和礁盘颜色有深浅，灯光有明确聚焦。

Score 0.5: 塔与水湾可辨，灯束或深水过渡略硬。

Score 0.0: 雾或光柱把整片水湾洗成一色，水下层次大面积消失。

### Criterion 5: 地标与切块均有合适画面比例 (key: cove_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截首屏和退潮画面，核是否能在正常视角同时定位塔、礁池与切面。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 地标与切块均有合适画面比例，视线能自然读到潮水下方。

Score 0.5: 海湾全形可见，塔顶与一些低处礁池边距过紧。

Score 0.0: 塔顶部或海水切面大幅裁去，主要观察区被遮。

### Criterion 6: 塔、堤、礁与切面接合 (key: shore_water_fit, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在侧面察塔基、石堤、礁群与水箱边缘，比较舟和浮标吃水位置。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 塔、堤、礁与切面接合，浮具各潮位均在可信水线上。

Score 0.5: 大部件支承合理，个别礁体/船体落点偏差小。

Score 0.0: 塔或堤严重漂起、礁盘脱离切块，或船浮高度与海面明显不合。

### Criterion 7: 潮位变化过程遮挡稳定 (key: tidal_depth_and_sorting, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：在低高水位和灯束扫过期间观察透明盖面、船体、海藻前后及水岸交界。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 潮位变化过程遮挡稳定，透明海水与固体无明显错层或闪烁。

Score 0.5: 深浅水关系大致稳定，边缘有局部相交或闪光。

Score 0.0: 水体前后排序反转、大片闪面或船持续穿过堤坝和礁体。

### Criterion 8: 潮/雾控件明确 (key: tide_and_fog_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：由首屏寻找潮位和海雾入口，交替调节并截取选中状态和力度反馈。

Score 1.0: 潮/雾控件明确，指示与调节方向易懂，浅水与浓雾下可读。

Score 0.5: 操作可完成，当前潮/雾位置缺乏清楚标识。

Score 0.0: 两个控件难找，状态文字读不出或输入互相抢占。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；浓雾扫灯时反复拖潮位并检查资源；若另有声音点击激活，若用摄像头手势，关摄像头试鼠标/触控。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；浓雾、光柱和潮汐同屏仍响应稳定。

Score 0.5: 可以完成，两种效果同屏时有间歇性掉帧。

Score 0.0: 页面仍可体验，但多层水雾导致长时间卡住，或本地离线缺关键视觉资源。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_054_tidal_lighthouse_bay

## Skills

## Env

## Warmup
