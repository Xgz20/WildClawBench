---
id: 07_Website_Generation_task_034_flip_business_card
name: 磁吸翻转金属桌面名片座
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 个人空间与创意名片／翻转式个人名片座
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 磁吸翻转金属桌面名片座

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个摆在桌面上的立体磁吸金属翻转名片座，可自由环绕观赏拉丝金属与磨砂玻璃质感。主名片正面写着“林序 · 独立交互设计师”，轻点卡片会绕中轴利落翻转 180° 露出背面的代表作清单（《潮汐时钟》《声波花园》）与联系方式；点击底座侧边旋钮还能磁吸滑出隐藏的技能铭牌抽片，并切换哑光银与曜石黑两种材质配色。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 可换角看整个卡座 (key: metal_card_identity_and_flip, primary: intent, secondary: subject_and_content_presentation, weight: 0.20)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：做一个摆在桌面上的立体磁吸金属翻转名片座，可自由环绕观赏拉丝金属与磨砂玻璃质感。主名片正面写着“林序 · 独立交互设计师”，轻点卡片会绕中轴利落翻转 180° 露出背面的代表作清单（《潮汐时钟》《声波花园》）与联系方式

操作与观察：先从桌面全景环绕拉丝金属、磨砂玻璃和名片座，截正面题字；点击卡片或对应辅助入口录实物绕中轴 180° 翻转，读背面两项目与联系方式。若支持翻回，可继续翻回取证。轴可水平或垂直。

Score 1.0: 可换角看整个卡座；点卡片或等价入口会绕中轴利落翻到另一面，正背题定文字按位置出现。

Score 0.5: 座体与指定质感、环绕、正背面内容和 180° 翻转齐备，可读两面，仅轴向运动收尾略生硬。

Score 0.0: 无立体桌面磁吸座、金属与磨砂玻璃两种材质区分或主动环绕，正面指定身份、背面任一项目或联系方式缺失，或点选不能把主卡实物翻 180° 至背面。

### Criterion 2: 点侧旋钮可从底座滑出实际技能铭牌并呈现磁吸就位 (key: magnetic_skill_slide_and_finish, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：点击底座侧边旋钮还能磁吸滑出隐藏的技能铭牌抽片，并切换哑光银与曜石黑两种材质配色。

操作与观察：先截隐藏状态，点击底座侧边旋钮录铭牌沿底座滑出并就位，读技能部分；切哑光银、曜石黑并截图比较，核对在两种状态都能查看或滑出同一技能铭牌。换色时允许自动收回再查看，复位形式不限；磁吸可表现为短促吸合或止点就位动作。

Score 1.0: 点侧旋钮可从底座滑出实际技能铭牌并呈现磁吸就位，两种材质配色作用于卡座且均能查看或滑出抽片。

Score 0.5: 侧旋钮能滑出技能抽片且有吸合或止点反馈，哑光银及曜石黑均可切，在两种状态都可查看铭牌；个别配色或就位动作变化细微。

Score 0.0: 侧旋钮或隐藏技能铭牌缺失，点旋钮不能滑出并就位、只有文字无实物抽片，或哑光银与曜石黑任一风格不可切换。

### Criterion 3: 拉丝面、磨砂件与金属底座形色协调 (key: card_materials_and_edge_design, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：拍卡片正面和翻转中斜侧，观察拉丝条纹、磨砂透光和哑光银/曜黑表面处理，题面的身份文字匹配另评。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 拉丝面、磨砂件与金属底座形色协调，刃边与翻转体量视觉读得出。

Score 0.5: 已有拉丝和磨砂观感，局部轮廓或表面反差较单调。

Score 0.0: 全部材质近似无层次的同色平面，卡边、底座和铭牌难区分。

### Criterion 4: 两种材质在桌面环境中均有清楚轮廓 (key: card_and_drawout_framing, primary: visual, secondary: composition_and_clarity, weight: 0.13)

验收分类：视觉表现／构图与画面清晰度

操作与观察：取合拢、卡背和抽出状态，比较主体剪影、主辅卡片和桌面光色的分离；文字排版易读另评。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 两种材质在桌面环境中均有清楚轮廓，翻转和抽片动作保留观看空间。

Score 0.5: 主要区域能看，暗色材质下局部边线层次偏平。

Score 0.0: 座体大面积融入背景或抽片结尾严重出画。

### Criterion 5: 中轴、旋钮与抽拉方向可沿结构理解 (key: card_axis_and_drawer_seating, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：用侧面或背面查看卡中轴、座体接触桌面、旋钮和抽片定位，保存合拢与抽片就位截图。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 中轴、旋钮与抽拉方向可沿结构理解，桌面支撑、座体和卡片尺度协调。

Score 0.5: 装配关系成立，局部抽片收边或旋钮接缝略宽。

Score 0.0: 卡片中轴与座体明显脱节，旋钮或抽片没有可信几何支撑。

### Criterion 6: 两个活动过程前后层稳定 (key: card_flip_and_slide_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录翻至中途、抽出就位、往回翻及旋转观察，检查磨砂件透明排序、贴面和活动件之间的空间清理。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 两个活动过程前后层稳定，卡片、抽片与座体无影响阅读的穿插和重面。

Score 0.5: 整体遮挡正确，薄卡边缘或磨砂件个别视面轻闪。

Score 0.0: 翻动或抽出阶段大面积穿入实物，透明件前后反转或闪面明显。

### Criterion 7: 卡片交互和旋钮易发现 (key: card_interaction_and_copy_readability, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：在正反、展开和两配色下从实际画面读字，观察卡片、侧旋钮、换色入口与状态提示；检查抽片文字在暗色模式是否可读。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 卡片交互和旋钮易发现，正背与技能内容在亮暗配色均易读，反馈明白。

Score 0.5: 入口能找到，某个侧滑状态或一类配色的文字对比弱。

Score 0.0: 已有换色或侧旋钮几乎无法识别，正背文案在正常视图读不到。

### Criterion 8: 卡面纹样与字体离线完整 (key: card_flip_local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线冷载后连续翻卡、抽出和换配色，并检查过程中拖动绕看与资源加载是否阻塞。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 卡面纹样与字体离线完整，连续视角和翻转、抽出和换色无明显运行阻碍。

Score 0.5: 可读且可玩，但翻卡和换材质偶有明显顿挫。

Score 0.0: 可打开但反复长冻结、缺失本地资源影响名片体验。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_034_flip_business_card

## Skills

## Env

## Warmup
