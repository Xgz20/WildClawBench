---
id: 07_Website_Generation_task_078_mirror_laser_chamber
name: 立体镜面激光反射室
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／镜面光路谜题
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 立体镜面激光反射室

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

想玩一个半透明的立体激光反射密室，里面有激光发射器、挡路石柱、多面悬浮反射镜和目标晶体。我能从不同角度观察并调节镜子的左右和上下朝向，把激光多次反射绕过石柱照亮晶体过关，也能一键复位重玩。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 密室的空间和光束路径在多面可检视 (key: mirror_room_and_two_axis_aiming, primary: intent, secondary: physics_and_rule_resolution, weight: 0.18)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：想玩一个半透明的立体激光反射密室，里面有激光发射器、挡路石柱、多面悬浮反射镜和目标晶体。我能从不同角度观察并调节镜子的左右和上下朝向

操作与观察：截取两个可主动到达的视面，记录半透明密室、发射器、石柱、多镜和晶体。在同一镜面上分别改变左右与上下，观察镜面法向对应的光段变化，再试另一面；离散调角与连续调角均可。

Score 1.0: 密室的空间和光束路径在多面可检视，各活动镜的水平与俯仰调节改变相应反射方向。

Score 0.5: 全部对象都存在，视角可变，多面镜左右与俯仰均可调，光段随之变化，但部分短角度范围调节不够稳定仍能找到解。

Score 0.0: 缺密室半透明空间、发射器、挡路石柱、多面悬镜或晶体，不能从不同角度观察，或镜面任一朝向方向不受用户调节。

### Criterion 2: 光路与镜面方向及障碍状态自洽 (key: obstructed_multi_bounce_win_and_reset, primary: intent, secondary: physics_and_rule_resolution, weight: 0.22)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：把激光多次反射绕过石柱照亮晶体过关，也能一键复位重玩。

操作与观察：先将光束指到石柱或调偏镜子验证晶体未亮且不过关；再通过多面镜建立至少两次反射、绕柱命中晶体的光路，录光段到达与通过。点一次复位，对比镜朝向、光路、晶体和结算恢复。采用近似求交或离散求解均可。

Score 1.0: 光路与镜面方向及障碍状态自洽，未命中或被石柱截断不赢，多跳绕柱照亮目标才过关，一键还原镜位与关卡。

Score 0.5: 石柱遮挡可对照，多段反射可点亮并提示成功，一键可复位，但在边缘入射或遮挡边界有轻微判定偏差，主解仍成立。

Score 0.0: 光束穿过本应挡住的石柱仍判过关，单跳或假光路就通关，正确多跳命中不能点亮并通过，或不能一键恢复可再次玩。

### Criterion 3: 半透明空间与各对象形态有层次 (key: optical_room_object_design, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：比对初始密室与解题中间的画面，观察半透明墙、石柱、镜面、激光器及水晶造型和表面语言。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 半透明空间与各对象形态有层次，光学装置与障碍、晶体的材质或色块区分清楚。

Score 0.5: 关键形态可辨，墙、镜框或晶体的视觉质感偏单一。

Score 0.0: 已有主体轮廓近似相同，镜、柱与晶体互相混淆。

### Criterion 4: 发射、反射拐点与晶体高亮层次清楚 (key: ray_path_visibility, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：留存未命中、单段折向及多跳命中相同视角图，关注光束与镜、柱、晶体在画面上的色彩和光亮层次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 发射、反射拐点与晶体高亮层次清楚，光束有视觉能量而不遮蔽主体。

Score 0.5: 光路整体可追踪，部分多段交汇点视觉混在一起。

Score 0.0: 高光或暗部使大段光路难以辨认，晶体被溢光吞没。

### Criterion 5: 空间内固定和悬浮部件位置关系明确 (key: mirrors_center_and_static_layout, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从两侧拍镜面、柱底、发射端和晶体位置，选一面旋转观察其轴心及厚度；题意中的射线碰撞判定单独审。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 空间内固定和悬浮部件位置关系明确，镜面旋动时绕清楚的轴心，几何比例合理。

Score 0.5: 空间结构明确，少量镜片边、晶座或围墙接缝不够齐。

Score 0.0: 镜架与面板大幅错位，柱底或发射端无合理支撑，主体尺度失调。

### Criterion 6: 调角和换面查看时 (key: semi_transparent_room_sorting, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：选能同时看见近墙和远镜的角度，录调两面镜过程中墙面、光段与柱体的前后遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 调角和换面查看时，前后层次持续正确，透明墙和镜面无影响观察的重面。

Score 0.5: 多层空间大体稳定，局部墙交界或镜边在某角度有闪烁。

Score 0.0: 透明排序错误使远物盖到近物、墙体大片闪面，或镜片转动时几何大面积穿插。

### Criterion 7: 可分辨当前镜与两轴 (key: mirror_axis_and_reset_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：检查长光路亮起时选镜、左右/上下调角、复位和结果提示能否识别，记录镜面高亮及输入反馈。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 可分辨当前镜与两轴，角度操作和复位入口易用，成功提示在亮暗画面均可读。

Score 0.5: 已有交互可找到，但部分镜面、高亮标识或两轴反馈不够清楚。

Score 0.0: 已有选镜和调角提示混乱，或晶体高亮使过关与复位界面读不到。

### Criterion 8: 墙体、镜面和光束资源离线完整 (key: optical_loop_local_stability, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线观看连续调镜、多段光束变化和复位，记录画面冻结或资源错误是否妨碍瞄准。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 墙体、镜面和光束资源离线完整，连续调节、换角与复位运行稳定。

Score 0.5: 可解题，多个镜面一起更新时有明显停顿。

Score 0.0: 仍可打开，但调角或连锁反射时反复冻结使瞄准难以维持。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_078_mirror_laser_chamber

## Skills

## Env

## Warmup
