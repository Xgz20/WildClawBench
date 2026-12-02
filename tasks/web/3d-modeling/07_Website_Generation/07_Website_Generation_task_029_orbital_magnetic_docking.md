---
id: 07_Website_Generation_task_029_orbital_magnetic_docking
name: 失重空间站磁吸接驳
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／失重磁吸接驳
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 失重空间站磁吸接驳

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

想玩一个深空失重空间站对接小游戏。我用多向微推喷口操控漂浮的接驳飞船，在惯性环境中调整三维位置和机身朝向，等对准对接口且靠近速度够稳时触发磁吸锁定过关，撞偏或撞毁可随时重来。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 按不同轴微推会改变三维漂移 (key: vessel_and_inertial_control, primary: intent, secondary: physics_and_rule_resolution, weight: 0.18)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：想玩一个深空失重空间站对接小游戏。我用多向微推喷口操控漂浮的接驳飞船，在惯性环境中调整三维位置和机身朝向

操作与观察：从深空初局识别站体对接口和接驳船。分别施加不同方向微推再放开，录释放后相对站体持续漂移以及反向修正；用姿态输入改变舰头而非只转镜头，对照三维位移与机身朝向。尾随、对接或其他可读机位均可。

Score 1.0: 按不同轴微推会改变三维漂移，放开可继续滑行，可通过反向或等效操作制动并独立调整船体朝向。

Score 0.5: 空间站、接口和接驳船可辨，三维位置和朝向均可由微推改变并有惯性；部分方向响应规律不够一致，依然可作对接修正。

Score 0.0: 深空空间站、对接口或漂浮飞船缺失，微推一放手即无惯性、只能沿平面活动，或机身朝向不能调。

### Criterion 2: 只有位置、机身朝向和接近速度同时合适才发生可见吸附锁定并过关 (key: validated_capture_and_restart, primary: intent, secondary: physics_and_rule_resolution, weight: 0.22)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：等对准对接口且靠近速度够稳时触发磁吸锁定过关，撞偏或撞毁可随时重来。

操作与观察：录三次靠近：低速但偏轴/偏位、对准但冲得过快、位置与机身方向对准且稳定低速。分别比较接触前、碰撞或吸附锁定及结论；分别在失败后及进行中触发重来，核对位置、姿态和速度恢复。容差数值和提示方式由作者定。

Score 1.0: 只有位置、机身朝向和接近速度同时合适才发生可见吸附锁定并过关，两种对照靠近均无法误获成功，重来恢复可接驳初局。

Score 0.5: 对准和速度都有合理判定，可磁吸锁定并过关、不合条件时撞偏或撞毁，亦可随时重来，但边界状态有偶发判定偏差。

Score 0.0: 未对准或过快碰撞也能过关，合格靠近未磁吸锁定，撞偏时无弹开、拒接等可辨后果，或撞毁时无失败反馈，或不能重来。

### Criterion 3: 船体方向及站体对接区域凭造型或色面能快速区分 (key: deep_space_vehicle_art, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：看未推进时船体、舱段、对接口与喷口外形；若作者做了气羽，比较它与船体材质和轮廓的搭配。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 船体方向及站体对接区域凭造型或色面能快速区分，造型和深空主题风格一致。

Score 0.5: 站船外观可辨，接口、推进端或站体层次表达单薄。

Score 0.0: 已实现对象的轮廓近似无差异，船头船尾或对接段从造型上难区分。

### Criterion 4: 远近两阶段船与对接口都有清楚轮廓 (key: station_approach_framing, primary: visual, secondary: composition_and_clarity, weight: 0.13)

验收分类：视觉表现／构图与画面清晰度

操作与观察：从远处靠近到对口时截图，比较星空亮度、接口色块和船尾的主体对比与画面层次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 远近两阶段船与对接口都有清楚轮廓，深空背景为运动参照且不夺视线。

Score 0.5: 大部分阶段可以读到两件主体，远处或近站时轮廓对比变弱。

Score 0.0: 亮星或全黑背景让船与站面大面积混同，主要画面难辨目标。

### Criterion 5: 接口、舱体和喷口安装关系明确 (key: ship_and_dock_geometry, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：取近口及侧向的可见画面，检查接口与站壳、机身与喷口、锁定后两连接端的轴心和比例；吸附触发规则归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 接口、舱体和喷口安装关系明确，贴合状态几何对齐，尺度相称。

Score 0.5: 总体结构可信，局部喷口或连接边有小离缝。

Score 0.0: 接口明显埋入站壳或游离，或锁定端从几何上大幅错位。

### Criterion 6: 漂移、对准及锁定时空间遮挡自然 (key: approach_and_capture_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录相对平移、转姿态与首次接触，观察近船、站壳和对接口的遮挡与跳面；固定机位可用这段位移取证。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 漂移、对准及锁定时空间遮挡自然，正常视面无明显重叠闪烁或镜头穿帮。

Score 0.5: 正常接近运动可读，近距离个别表面短暂闪面。

Score 0.0: 靠近时反复穿过大面积站壳、船体面消失或近远排序错乱。

### Criterion 7: 平移和姿态控制易认 (key: docking_control_and_alignment_cues, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从起飞提示辨认平移、转姿态和重来入口，接近时记录可用于判断接口位置、朝向和速度的标识、仪表或直接视觉反馈。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 平移和姿态控制易认，可借场景参照或仪表判断对准和接近状态，重来反馈易读。

Score 0.5: 可找到有效操作，某轴、速度或重来反馈的表述不够直观。

Score 0.0: 已有操控提示难以区分微推与姿态输入，或距离、朝向反馈严重遮挡。

### Criterion 8: 离线资源完整 (key: docking_local_input, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：冷开连续做微推、停推、转姿态和重来，记录卡顿是否影响靠近控制。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 离线资源完整，持续的微推和姿态操作在正常路径上稳定响应。

Score 0.5: 可对接，位移叠加转姿时有明显顿挫。

Score 0.0: 仍能进入但反复冻结或局部资源缺失，正常靠近操作难以完成。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_029_orbital_magnetic_docking

## Skills

## Env

## Warmup
