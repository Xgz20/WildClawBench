---
id: 07_Website_Generation_task_074_mini_putting_green
name: 迷你果岭推杆高尔夫
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／迷你推杆高尔夫
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 迷你果岭推杆高尔夫

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

帮我做一条带上下坡、拐弯护栏和旋转风车挡板的 3D 迷你高尔夫球道。拖拽定好方向和力度就能把球推出去，看它撞墙反弹、冲坡绕过风车，在规定杆数内滚进旗杆洞口过关，出界可回位也能重来。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 拖力度、方向后球的运动清楚可辨 (key: course_and_ball_motion, primary: intent, secondary: physics_and_rule_resolution, weight: 0.16)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：帮我做一条带上下坡、拐弯护栏和旋转风车挡板的 3D 迷你高尔夫球道。拖拽定好方向和力度就能把球推出去，看它撞墙反弹、冲坡绕过风车

操作与观察：截立体球道、坡、弯护栏、转动风车和旗杆洞。从起球位不同方向与力度各拖一杆，录球上/下坡运动、撞弯栏反弹，先让球遇转叶受阻，再改时机通过。

Score 1.0: 拖力度、方向后球的运动清楚可辨，上下坡与弹墙效果真实可观察，风车构成需要选择时机的障碍。

Score 0.5: 题设球道和拖击成立，坡道、护栏与风车关系都可见，但某种运动变化幅度较小。

Score 0.0: 任一题设球道要素缺失，不能拖设方向和力度，或球的冲坡、撞墙反弹、受转动风车挡板影响任一缺失。

### Criterion 2: 已打杆数在出界与回位之间正确保留 (key: hole_limit_and_recovery, primary: intent, secondary: physics_and_rule_resolution, weight: 0.24)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：在规定杆数内滚进旗杆洞口过关，出界可回位也能重来。

操作与观察：先打一杆未入洞并核对不提前过关。记录出界一杆前、出界后以及手动或自动回位后的杆数，确认已打的一杆保留，不规定额外罚杆。另一局用完上限且未进洞，观察本局可辨地结束为未达标；重开后在限杆内入旗洞确认过关。 护栏较密时可大力冲坡越界或打入作品设定的失落区；确认出界发生后再试回位入口。新一局核开球位与杆数同时归初。

Score 1.0: 已打杆数在出界与回位之间正确保留，限杆内进洞过关、耗尽未达时结束本局，自动或手动回位及重开都可验证。

Score 0.5: 限杆内进洞才判胜，耗尽未进洞可辨为本局失败，出界可回位并保留已打杆数，能重开；个别反馈简略。

Score 0.0: 途中提前过关、限杆内进洞不判成功、没有杆数限制、耗尽未进洞无可辨非胜利终局，或出界后不能回位、回位抹去已打杆数、无法重来。

### Criterion 3: 弯道和风车线条有层次 (key: mini_golf_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截坡道、护栏和风车形体，观察球道材质和旗杆造型。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 弯道和风车线条有层次，赛道、障碍和旗杆风格统一。

Score 0.5: 造型协调，局部坡道饰面或风车较单薄。

Score 0.0: 已有场景部件形面杂乱，障碍和路径风格割裂。

### Criterion 4: 球、路径与障碍在不同光区层次明确 (key: golf_color_reading, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截球处在坡影、风车旁及旗杆区的明暗画面，察球在场景中的颜色分离。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 球、路径与障碍在不同光区层次明确，环境配色连贯。

Score 0.5: 各区域可读，阴影或高光局部偏硬。

Score 0.0: 大面积强光或压暗使球道和已有关键实体难阅读。

### Criterion 5: 正常视图能追踪球及前路 (key: golf_course_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截图拖击前与滚向风车、终点的通常取景，观察局部动作可见性。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 正常视图能追踪球及前路，关键碰撞区留幅得当。

Score 0.5: 球和主要路径能看，局部跟看取景略挤。

Score 0.0: 常用画面严重裁掉球或正经过的障碍。

### Criterion 6: 赛道接合自然 (key: golf_supports, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：查坡道衔接、弯栏根部、风车轴架及球与洞口的尺度。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 赛道接合自然，风车、墙、球与洞的比例协调。

Score 0.5: 主结构可信，局部坡脚接合或栏下有缝。

Score 0.0: 明显缺乏支承，大块赛道脱接或洞口与球径严重不合。

### Criterion 7: 球路周围前后遮挡清晰 (key: golf_render_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录正常滚动、墙边和叶片相交区域，检查可见几何遮挡稳定性；是否弹墙和受叶片阻挡只计题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 球路周围前后遮挡清晰，赛道及运动部件无显著穿帮。

Score 0.5: 动态深度通常可读，个别叶片帧略穿插。

Score 0.0: 球、风车或坡面严重重面闪烁、大幅穿出实体。

### Criterion 8: 拖击与状态易理解 (key: golf_input_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：试拖向和力度、核当前杆数与出界回位提示，并找重来入口。接受弹弓式或前拖式，不规定瞄准线。

Score 1.0: 拖击与状态易理解，回位与重开入口清楚。

Score 0.5: 击球入口和回位可用，力度或杆数反馈较弱。

Score 0.0: 已实现的拖拽不可发现或识别命中区困难，提示不可读。

### Criterion 9: 击球、回位与重开正常响应 (key: golf_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。连续击球通过风车及出界回位，录快速滚动和重开期间的响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 击球、回位与重开正常响应，无影响体验的离线资源错误。

Score 0.5: 可通关，球快速遇障碍时短暂顿挫。

Score 0.0: 页面可开但滚动或回位频繁冻结，或依赖错误阻断玩法。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_074_mini_putting_green

## Skills

## Env

## Warmup
