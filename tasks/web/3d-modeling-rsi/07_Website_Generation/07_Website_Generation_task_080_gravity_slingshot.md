---
id: 07_Website_Generation_task_080_gravity_slingshot
name: 引力弹弓星核破障
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／引力轨道破障
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 引力弹弓星核破障

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

想玩一个立体微缩星系引力弹弓靶场：里面有两颗引力行星、环形陨石屏障和目标晶体。我调好三维发射方向与力度，借助局部轨迹预览弹出探针，利用行星引力拐弯绕障击碎全部晶体过关，发数用完可重来。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 三维瞄准与力度改变局部预览 (key: galaxy_aim_preview_and_gravity, primary: intent, secondary: physics_and_rule_resolution, weight: 0.18)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：里面有两颗引力行星、环形陨石屏障和目标晶体。我调好三维发射方向与力度，借助局部轨迹预览弹出探针，利用行星引力拐弯绕障

操作与观察：初始留存立体星系、两行星、环形屏障及晶体。改变一次纯水平、一次仰俯及一次力度，记预览变化，再发射比对局部预览与实际弧线。从两个方向各测试经过相应引力行星附近的路线；先瞄易撞环障实体的直线，录实际阻挡，再利用引力弯曲绕过同段环障。预览长度、碰撞反馈形式及近似引力算法自由。

Score 1.0: 三维瞄准与力度改变局部预览，实际探针与预览互相印证；环障确有阻挡，行星引力所形成的弧线可绕过相应障碍。

Score 0.5: 题定场景与三维发射、预览、双行星引力弯曲和实际绕障均成立，撞到实体会阻挡探针；预览与实际起段存在局部偏差但仍可据此瞄准。

Score 0.0: 题定两行星、环形屏障或晶体缺失，不能调三维发射方向/力度或无局部预览，探针不受双行星影响、不能用引力绕障，或撞上环障实体仍不受阻直接穿过。

### Criterion 2: 未命中及部分命中均不过关 (key: crystal_completion_and_ammo, primary: intent, secondary: physics_and_rule_resolution, weight: 0.22)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：击碎全部晶体过关，发数用完可重来。

操作与观察：选取未命中探针与有效命中使部分晶体破碎的对照，两种均不得提前过关；继续有效命中直至全部破碎，取过关帧。另耗完发数但保留未破晶体，核对不能再射且能重来新局，比较发数和场景。允许同一发或多发清场；碰障本身只在飞行核心评。

Score 1.0: 未命中及部分命中均不过关，最后一枚被有效击碎才成功；未清场耗尽可重开并恢复发数与全部目标。

Score 0.5: 击碎全部再过关、耗尽不能继续及重来都成立，个别命中碎裂反馈或耗尽状态显示存在短暂异常。

Score 0.0: 晶体不因探针击中而破坏、未全部击碎提前过关、清场不给过关、剩余发数无限不结算或耗尽不能重来。

### Criterion 3: 行星、环带和晶体用轮廓、色面或材质清楚区分且风格统一 (key: planet_belt_and_crystal_art, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：对照起始与目标近处可见画面，比较行星表面、环形陨石和晶体的形状与光色，具体贴图和岩块数量自定。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 行星、环带和晶体用轮廓、色面或材质清楚区分且风格统一。

Score 0.5: 物件角色能辨认，但行星表面或环带层次偏单一。

Score 0.0: 已建行星、陨石和晶体造型近乎同形同色，主要物件缺乏视觉差别。

### Criterion 4: 预览和实际探针均从星空与陨石上清楚分离 (key: orbital_path_light_and_focus, primary: visual, secondary: composition_and_clarity, weight: 0.13)

验收分类：视觉表现／构图与画面清晰度

操作与观察：从局部预览至探针飞行的画面评估轨迹、目标高光、星空背景和场景焦点；实际弯曲规则归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 预览和实际探针均从星空与陨石上清楚分离，目标与引力场景层次明确。

Score 0.5: 轨迹与晶体基本可辨，接近环带或行星时局部亮度分离不足。

Score 0.0: 星背景或高光淹没轨迹和晶体，大段飞行无法从画面辨读。

### Criterion 5: 近远行星、环带、晶体及发射点的尺度和立体相对位置能从可达画面清楚推断 (key: planet_belt_depth_layout, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在可用视角对照两颗行星、环内外晶体与发射点分布；固定视角可用轨迹位移和遮挡变化取证。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 近远行星、环带、晶体及发射点的尺度和立体相对位置能从可达画面清楚推断。

Score 0.5: 基本布局立体，局部岩块、晶体或发射点尺度/相对位置略突兀。

Score 0.0: 可见行星、环带与目标深度关系坍成同一片，设施大量嵌套造成明显空间误读。

### Criterion 6: 探针远近变化与天体、环带遮挡一致 (key: orbit_occlusion_and_fragments, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录探针掠过环带及命中目标，检查前后遮挡、碎片和轨迹重面；避障命中规则另评。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 探针远近变化与天体、环带遮挡一致，晶体破碎及轨迹显示稳定。

Score 0.5: 正常飞行可追踪，靠近障碍或碎裂时少数局部几何闪烁。

Score 0.0: 探针、轨迹或碎片穿过本应遮挡的前景画面，大面积闪面露空。

### Criterion 7: 各向瞄准与力度可明白操作 (key: slingshot_aim_and_ammo_feedback, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：开局定位方位、仰俯、力度、发射和重来入口，试一次角度微调并记录预览反馈，局末读剩余发数或同等提示。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 各向瞄准与力度可明白操作，预览反馈可发现，发数和重开入口在画面中易读。

Score 0.5: 可以瞄准、发射与重来，个别指示与实际方向或局况表达难以对应。

Score 0.0: 已有瞄准动作无可读的轴向/力度反馈或重来入口隐藏。

### Criterion 8: 局部预览、飞行、撞碎与重开离线加载完整 (key: orbital_trajectory_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线冷开后持续调向更新预览，试实际飞行、碎裂和重来，记录是否因运行卡停影响观察。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 局部预览、飞行、撞碎与重开离线加载完整，运行稳定。

Score 0.5: 可发射，密集粒子或预览更新时有明显顿挫。

Score 0.0: 可打开但轨迹更新和射出时长时间冻结或本地资源缺失。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_080_gravity_slingshot

## Skills

## Env

## Warmup
