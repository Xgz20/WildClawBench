---
id: 07_Website_Generation_task_058_floating_watermill_island
name: 云海瀑布风车浮空岛
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／浮空岛水利联动
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 云海瀑布风车浮空岛

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

帮我造一座悬在云海上的立体浮空岛：底下垂着岩锥、树根和飘浮碎石，岛上有石砌风车、高架水渠和悬崖瀑布。能调风向风速让风车迎风变速，带动水轮抽水改变瀑布水量和雾气，调浮力还能让整座岛与碎石缓缓起伏。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 岛上水利场景与下垂根岩、浮石有清楚分层 (key: floating_island_and_lift, primary: intent, secondary: subject_and_content_presentation, weight: 0.20)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：帮我造一座悬在云海上的立体浮空岛：底下垂着岩锥、树根和飘浮碎石，岛上有石砌风车、高架水渠和悬崖瀑布。能调风向风速让风车迎风变速，带动水轮抽水改变瀑布水量和雾气，调浮力还能让整座岛与碎石缓缓起伏。

操作与观察：截岛顶和可达下部轮廓，核云海、悬浮关系、岩锥、树根、碎石、风车、水轮、水渠、瀑布。固定镜头与风，比较两种浮力录岛及外围碎石相对背景的高低变化。

Score 1.0: 岛上水利场景与下垂根岩、浮石有清楚分层，调浮力后整岛和碎石都作运行中可辨的缓升缓降。

Score 0.5: 云海、浮岛与水利布局可辨，岛体和碎石确会随浮力调整而起伏，但底垂树根等次要细节缺失，或位移较弱但可对照。

Score 0.0: 缺云海中的立体悬浮岛或石砌风车、高架水渠、悬崖瀑布构成的水利场景，或无法调浮力带动整岛和外围碎石缓缓升降起伏。

### Criterion 2: 改风向能看到风车对风 (key: windmill_water_chain, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：能调风向风速让风车迎风变速，带动水轮抽水改变瀑布水量和雾气

操作与观察：固定浮力，先保持风速只调风向，截风车迎风的前后图；保持风向取两种风速，连录叶片、水轮、瀑布和下方雾气。高架渠可作固定导流，若有流量特效可作为旁证。可用合并罗盘或分控。

Score 1.0: 改风向能看到风车对风，调风速能跟踪叶片和水轮抽水变化，瀑水与底雾响应清楚；水渠可作为固定导流结构。

Score 0.5: 风向与风速可调并驱动迎风变速，水轮抽水及瀑布水量和雾气均有响应，部分变化较弱但可对照。

Score 0.0: 风向或风速不可调、风车不迎风或不变速，或水轮抽水、瀑布水量和雾气任一无对应变化。

### Criterion 3: 石砌风车、架渠、悬根及岩锥层次鲜明并统一 (key: floating_island_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截风车房体、架渠支架与浮岛底面，对比石、木根、碎石和天空造型语言。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 石砌风车、架渠、悬根及岩锥层次鲜明并统一。

Score 0.5: 岩体与建筑风格协调，根须或架渠表面较粗略。

Score 0.0: 岩体散乱，风车和水渠是无细节的独立粗块。

### Criterion 4: 瀑布水带、底雾和云海各有色阶 (key: cascade_and_cloud_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：把瀑布和云海同框，取水量小和大时的两个画面比水、雾、底岩的明暗。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 瀑布水带、底雾和云海各有色阶，岛体上下都可辨出层次。

Score 0.5: 主体可读，水、雾和云之间色阶略少。

Score 0.0: 瀑布融入背景云层，岛下完全看不清。

### Criterion 5: 岛顶、底根和坠水形成清楚纵向构图 (key: island_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截图默认全景以及浮力抬到高位的常见视图，检查上下悬挂轮廓与留白。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 岛顶、底根和坠水形成清楚纵向构图，高位也保留足够空间。

Score 0.5: 全形可见，瀑布与云海留白偏紧。

Score 0.0: 首屏或常态高位裁掉岛冠、瀑布或底岩的大部分。

### Criterion 6: 风车与水轮安装明确 (key: island_machine_mounts, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在可用视角查风车轴及基座、渠到崖口连接、水轮容纳关系和根部锚点，浮岛与浮礁本就悬浮。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 风车与水轮安装明确，架渠、崖缘和根岩接合连贯。

Score 0.5: 主要安装可信，小部件接点略浮或嵌入。

Score 0.0: 渠出口和瀑布源头脱离，风车/水轮轴或根部大幅断开。

### Criterion 7: 运行期间各物净空和遮挡稳定 (key: island_motion_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录风车转向和起伏升降期间的叶缘、渠壁、瀑布与底雾和浮石，核遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 运行期间各物净空和遮挡稳定，无影响场景的几何穿插。

Score 0.5: 多数层次清楚，极端位置小处相交或闪面。

Score 0.0: 叶片常穿屋、水明显穿过无出水口的岩壁或动态浮石大幅穿岛。

### Criterion 8: 风向、风速和浮力入口与反馈均清楚 (key: wind_and_lift_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：初次进场找到两个风参数和浮力入口，尝试两次调整，留截图核方向及当前设定。

Score 1.0: 风向、风速和浮力入口与反馈均清楚，云天背景下可读。

Score 0.5: 操作可做，风向参照或浮力反馈偏弱。

Score 0.0: 风指向或浮力入口无法定位，调整容易误触另一个参数。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；风速高时反复推浮力和转风向，检查瀑布、雾和碎石并行响应；有附加声/手势则查点击与普通输入路径。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；断网下加载可用，多种连续变化操作保持响应稳定。

Score 0.5: 流程完成，瀑雾最密时偶尔掉帧。

Score 0.0: 页面仍可体验，但持续响应冻结或多效同开后显著丢失关键渲染资源。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_058_floating_watermill_island

## Skills

## Env

## Warmup
