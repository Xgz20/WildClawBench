---
id: 07_Website_Generation_task_085_desktop_marble_maze
name: 桌面滚珠迷宫
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／重力滚珠迷宫
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 桌面滚珠迷宫

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做个 3D 木质桌面滚珠迷宫。我能倾斜盘面让钢珠借重力滚动，绕过挡板、避开陷阱洞口抵达终点过关，掉进洞里会提示失败，也能随时重来一局。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 不同倾向可控制滚珠沿盘运动 (key: tilt_and_obstacles, primary: intent, secondary: physics_and_rule_resolution, weight: 0.16)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：做个 3D 木质桌面滚珠迷宫。我能倾斜盘面让钢珠借重力滚动，绕过挡板、避开陷阱洞口抵达终点过关

操作与观察：截初始木盘、钢珠、挡板、陷阱与终点。先保持近水平录静置，再向不同方向倾盘并让钢珠碰一次挡板；录倾角改变、球借重力滚动且受挡板阻挡。可用键盘、鼠标或触控倾盘。

Score 1.0: 不同倾向可控制滚珠沿盘运动，球在挡板处受阻或改变路线；场景构成清楚。

Score 0.5: 各场景要素和倾盘控球成立；对照两方向可见钢珠沿盘滚动并受挡板限制，反作用或倾角幅度略简略。

Score 0.0: 木质 3D 桌面迷宫、钢珠、挡板、陷阱、终点任一缺失，或不能输入倾斜盘面让球借重力滚动，或挡板不产生限制。

### Criterion 2: 途中、入洞失败、抵达成功和重开明显区分 (key: marble_result_and_retry, primary: intent, secondary: physics_and_rule_resolution, weight: 0.24)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：抵达终点过关，掉进洞里会提示失败，也能随时重来一局。

操作与观察：开局先走一段但不抵终点，确认无过关；随后让球入陷阱录失败。重来后依路绕过陷阱到终点录胜利，最后再重开一局并在进行中验证随时重置。

Score 1.0: 途中、入洞失败、抵达成功和重开明显区分；重开恢复起点和初始判定。

Score 0.5: 三种规则状态与重来均成立，失败或胜利由游戏真实触发，某处反馈较简但可辨。

Score 0.0: 途中提前过关，进陷阱不提示失败，抵终点无过关反馈，或无法随时新开及恢复起点。

### Criterion 3: 木面与钢珠材质观感相衬 (key: marble_board_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截桌面迷宫与局部洞口，观察钢珠、木面和挡板造型的处理。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 木面与钢珠材质观感相衬，挡板、洞与终点形面有条理。

Score 0.5: 木盘、钢珠、挡板风格协调，局部造型单薄。

Score 0.0: 已有表面及挡板形色杂乱，木盘与钢珠造型风格割裂。

### Criterion 4: 球、路径、洞和挡板层次分明 (key: marble_game_lighting, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截球在阴影区与较亮处，查看盘面色阶、洞缘以及钢珠高光。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 球、路径、洞和挡板层次分明，游戏画面不因高光丢细节。

Score 0.5: 一般角度能辨球和路线，局部阴影或高光偏硬。

Score 0.0: 过曝或过暗导致球与盘面大范围混在一起。

### Criterion 5: 正常操控视图便于追踪钢珠、路线与目标 (key: marble_route_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截起点、倾斜较大和终点附近，查看关键路径占画比例。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 正常操控视图便于追踪钢珠、路线与目标，空间留幅合理。

Score 0.5: 关键区域在画内，部分路线取景局促。

Score 0.0: 常用画面大幅裁掉关键路径或钢珠。

### Criterion 6: 挡板与盘面牢靠 (key: marble_board_connections, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：用可达机位看挡板底部、洞沿、球径与通道宽度。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 挡板与盘面牢靠，通道、钢珠与洞口比例相称。

Score 0.5: 盘面总体可信，局部挡板接点或标记略浮。

Score 0.0: 挡板明显离盘或洞沿接合失真，球和通道比例明显不合。

### Criterion 7: 球、挡板和洞内外的图形遮挡稳定 (key: marble_render_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录碰墙和掉洞时球体与盘面的遮挡，核重面与穿插；碰撞及失败规则在题意项判。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 球、挡板和洞内外的图形遮挡稳定，无明显错面。

Score 0.5: 球盘层次可读，个别碰撞帧有小穿插。

Score 0.0: 正常滚动时球大面积入实体或木盘边缘反复闪面。

### Criterion 8: 入口和胜负内容都易读 (key: marble_input_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从首屏找倾盘与重来入口，查看当前按压或拖动提示、胜负信息可读性。

Score 1.0: 入口和胜负内容都易读，拖动与页面输入互不冲突。

Score 0.5: 操控和重来可用，个别指示偏弱。

Score 0.0: 已实现的控制不易定位，或重来键、反馈被画面长期覆盖。

### Criterion 9: 连续倾盘和复位都跟手 (key: marble_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。连续倾盘、入洞、重来并抵终点，尤其记录球快速滚动时的操作响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 连续倾盘和复位都跟手，离线运行稳定。

Score 0.5: 全局可完成，持续转盘时有可感顿挫。

Score 0.0: 页面能开但资源错误或频繁卡死，滚动不可稳定体验。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_085_desktop_marble_maze

## Skills

## Env

## Warmup
