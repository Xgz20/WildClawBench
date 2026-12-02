---
id: 07_Website_Generation_task_095_hand_cranked_marble_lift
name: 手摇齿轮弹珠阶梯滚道
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 桌面玩具与机械／手摇滚珠提升机构
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 手摇齿轮弹珠阶梯滚道

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一座木质框架配黄铜导轨的桌面手摇弹珠阶梯滚道机，能多角度观察机关运转。摇动侧面曲柄或切到发条自动驱动时，凸轮连杆带动交错阶梯上下往复，把金属弹珠逐级顶到顶部，再沿立体螺旋滑轨滚向分叉道岔。拨动道岔可实时切换路线：一路撞击悬挂铜铃后回到底部集珠槽，另一路进入配重跷跷板翻斗，接满两颗弹珠才失衡翻转释放并复位。支持增减弹珠、启停和快慢调速，点击后可听见铜铃声并支持开关声音。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 手摇和自动均能完整逐级升球、沿螺旋送珠至岔口 (key: marble_lift_helix_and_drive_controls, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：请做一座木质框架配黄铜导轨的桌面手摇弹珠阶梯滚道机，能多角度观察机关运转。摇动侧面曲柄或切到发条自动驱动时，凸轮连杆带动交错阶梯上下往复，把金属弹珠逐级顶到顶部，再沿立体螺旋滑轨滚向分叉道岔。拨动道岔可实时切换路线：一路撞击悬挂铜铃后回到底部集珠槽，另一路进入配重跷跷板翻斗，接满两颗弹珠才失衡翻转释放并复位。支持增减弹珠、启停和快慢调速

操作与观察：从前侧查木框、黄铜导轨、金属球、曲柄、交错阶梯、螺旋轨；分别试手摇和发条自动，录凸轮→连杆→交错阶梯→顶端→道岔的同一弹珠。另从初始记录球数，再增减各一次；对照同段运转慢、快、停机及恢复。

Score 1.0: 手摇和自动均能完整逐级升球、沿螺旋送珠至岔口；可多角度观察，并能调球数、停/启及调快慢。

Score 0.5: 两种驱动、完整的升珠与螺旋、多个观察角度及增减、启停、调速都能确认；某处弹珠交接较跳或快慢变化较微弱。

Score 0.0: 题定立体滚道机或任一升珠核心机件缺失、没法多角度观察、无手摇或自动路径、不能由凸轮连杆逐级送珠再沿螺旋到岔，或缺任一增球、减球、启停、快慢调速。

### Criterion 2: 岔口决定铜铃撞击回槽或翻斗蓄球的路线 (key: marble_branch_and_two_ball_bucket, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：拨动道岔可实时切换路线：一路撞击悬挂铜铃后回到底部集珠槽，另一路进入配重跷跷板翻斗，接满两颗弹珠才失衡翻转释放并复位。支持增减弹珠、启停和快慢调速，点击后可听见铜铃声并支持开关声音。

操作与观察：先指向铜铃线，录选岔到球撞铃回槽；再让一颗入翻斗并停留，第二颗进入后录释放与复位，第三颗单独入斗再对照。点击激活后录撞铃声；静音后再次撞铃，确认无声且机械行程正常，再重新开启声音并录撞铃声恢复。

Score 1.0: 岔口决定铜铃撞击回槽或翻斗蓄球的路线，翻斗留第一颗、第二颗才翻转释放并复位，随后从一颗重新计数；点击后能听撞铃且可开关。

Score 0.5: 两支路、二球阈值、释放和复位，以及点击发声与开关均成立；某次翻斗轨迹或音画对应偏弱但可核对。

Score 0.0: 不能切两线，铜铃路不撞铃或不回底槽，翻斗接一球就翻或接两球不翻/不释放/不复位，或点击激活后无可听的撞铃音/不能开关声音。

### Criterion 3: 木架纹理或形体、黄铜轨、金属球等各具空间观感 (key: form_wood_and_brass_run, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截木架、黄铜导轨与金属球近景，比较楼梯、螺旋和铜铃区的造型组织，螺旋圈数不限。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 木架纹理或形体、黄铜轨、金属球等各具空间观感，结构件风格统一。

Score 0.5: 木与黄铜底色有区分，轨道或升降件造型较粗。

Score 0.0: 框架、阶梯、轨道和铃具外观近乎无区分，形态割裂。

### Criterion 4: 构图能跟读升阶、螺旋和分岔路径 (key: marble_route_composition, primary: visual, secondary: composition_and_clarity, weight: 0.13)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截螺旋与道岔同框和翻斗装球画面，观察球与轨的明暗反差，以及前景梁架是否在取景中遮住球路。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 构图能跟读升阶、螺旋和分岔路径，球、轨及后景光色稳定分离。

Score 0.5: 球路大体可读，螺旋后半或分岔区局部难看清。

Score 0.0: 关键路线长期被暗色、高光或拥挤构图淹没，球难追踪。

### Criterion 5: 支撑、轨道与球尺寸协调 (key: marble_rail_support_and_spacing, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：以静止侧视看阶梯与支点、螺旋导轨支架、铃与跷板摆轴、弹珠和轨道尺度。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 支撑、轨道与球尺寸协调，分岔和各落点的空间连接自洽。

Score 0.5: 主要轨道和机关接合自然，局部轴或导轨接缝露位。

Score 0.0: 轨道脱离框架、跷斗或铃体大幅浮空，或球明显大于运行净空。

### Criterion 6: 球保持合理的前后位置 (key: ball_and_bucket_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录球经过阶梯、螺旋/岔和翻斗边，检查遮挡与几何穿越，不重复评球路规则。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 球保持合理的前后位置，轨、连杆、翻斗在运动中无明显穿插、露空或闪烁。

Score 0.5: 主要运行位置清楚，仅快速切岔或翻斗时个别边暂时混层。

Score 0.0: 球持续穿过实心架、轨或斗面，或转动的斗具大面积闪烁露空。

### Criterion 7: 能清楚选择驱动、球数及目标支路 (key: marble_drive_and_route_feedback, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找手摇、发条切换、启停、快慢、选岔、增减球及声键，选择翻斗路并记录选岔反馈或可辨路线。仅评已有控制入口反馈。

Score 1.0: 能清楚选择驱动、球数及目标支路，快慢和声态反馈易读。

Score 0.5: 主要入口能用，驱动态/轨岔文字或可视指向偏含糊。

Score 0.0: 两种驱动或选岔难以辨别，开关及速度、球数提示大面积读不到。

### Criterion 8: 离线加载齐全 (key: marble_local_full_track, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。断网运行多球并转岔、开关声音及切速，核对点击激活；若额外有摄像头手势，禁用后验证普通输入。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 离线加载齐全，连杆与多球连续运转和控件切换响应稳定。

Score 0.5: 可离线运转，密集过岔/撞铃偶见卡顿。

Score 0.0: 部分外链失败或多球阶段反复长停顿，妨碍观察全路线。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_095_hand_cranked_marble_lift

## Skills

## Env

## Warmup
