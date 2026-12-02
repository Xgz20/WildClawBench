---
id: 07_Website_Generation_task_101_six_face_gravity_room
name: 六面重力翻转密室
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／重力翻转解谜
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 六面重力翻转密室

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一个半透明的立体六面重力翻转密室解谜游戏。立方体密室内有凸起石柱、尖刺陷阱、3 枚浮空能量核和顶面出口门，可自由旋转视角查看内部。我能随时将重力切至上、下、左、右、前、后六个方向，让磁力滑块沿新方向直线坠落并停在墙面、顶面或石柱上。触碰尖刺会立即失败重来；集齐全部 3 枚能量核后顶面出口才会解锁亮起，滑块落入出口即过关，同时记录翻转步数和收集进度并支持一键重置。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 六向控制均使滑块沿明确直线坠落 (key: chamber_layout_and_six_way_gravity, primary: intent, secondary: physics_and_rule_resolution, weight: 0.18)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：请做一个半透明的立体六面重力翻转密室解谜游戏。立方体密室内有凸起石柱、尖刺陷阱、3 枚浮空能量核和顶面出口门，可自由旋转视角查看内部。我能随时将重力切至上、下、左、右、前、后六个方向，让磁力滑块沿新方向直线坠落并停在墙面、顶面或石柱上。

操作与观察：初局绕半透明立方体，截石柱、尖刺、三核、顶门和滑块；用选定的参照系依次验证六向重力，录连续直线运动及靠墙、顶、柱停止的代表片段。可用固定或视角相对轴。

Score 1.0: 六向控制均使滑块沿明确直线坠落，阻挡结构有效，手动绕看能核对密室内各对象位置。

Score 0.5: 场景各类要素齐备，能自由绕看、切六向，并能在墙面、顶面和石柱处分别停靠，但个别临界位置的停止点小幅偏移，仍可按规则解谜。

Score 0.0: 半透明立方密室、石柱、尖刺、三核、顶门或滑块任一缺失，无法自由绕看，有任一重力方向不可切换，或滑块不能沿新方向直落并在墙面、顶面或石柱等相应阻挡处停下。

### Criterion 2: 事件和步数进度一致 (key: spike_unlock_exit_and_reset, primary: intent, secondary: physics_and_rule_resolution, weight: 0.22)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：触碰尖刺会立即失败重来；集齐全部 3 枚能量核后顶面出口才会解锁亮起，滑块落入出口即过关，同时记录翻转步数和收集进度并支持一键重置。

操作与观察：先滑入尖刺直录失败；另局未满三核尝试到门口，录门锁与无过关；集齐第三枚看门亮但尚未过关，随后入顶门成功。对照翻转步数、进度与事件，点重置看核及滑块回位。 触刺失败后验证能立即重来。重置后核翻转步数、收集进度归零及顶门重新锁定。

Score 1.0: 事件和步数进度一致，尖刺触及立即失败，三核齐才亮门，实际滑入才过关，一键还原完整初局。

Score 0.5: 尖刺失败、三核开亮、入门、步数、进度及一键重置均成立，但个别翻转的计数同步或门状态切换瞬间有局部瑕疵。

Score 0.0: 刺中不立即失败、少于三核便开门、集齐门不亮/不解锁、未入门提前过关或正确入门不赢、步数/进度任一缺失、不能一键重置。

### Criterion 3: 墙内结构、危险与能量核形态各异 (key: chamber_trap_and_core_design, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：比较可见石柱、尖刺、能量核与出口的轮廓及材质，科技或石窟等主题均可。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 墙内结构、危险与能量核形态各异，整体材料与场景风格协调。

Score 0.5: 关键对象可辨，部件视觉语言略单一或局部色面不协调。

Score 0.0: 已呈现对象形态混淆，陷阱、滑块或能量件缺乏轮廓区分。

### Criterion 4: 箱体线框、陷阱、核和门在亮暗状态下均有清楚画面分离 (key: chamber_transmission_and_highlights, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：分别取门锁与门亮状态图，看半透明密室、内部路径与核/出口高亮边界；解锁逻辑仅在题意评。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 箱体线框、陷阱、核和门在亮暗状态下均有清楚画面分离。

Score 0.5: 主要通道能辨，某些亮核与墙线或门后层次偏弱。

Score 0.0: 内景因过亮、过暗或大面积色块混合而读不到。

### Criterion 5: 墙面和柱的三维体量及门框安装明确 (key: chamber_solid_surface_and_door_fit, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：绕看近墙、石柱和顶门，拍滑块停靠与门边位置，观察各阻挡面的比例及结构连接。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 墙面和柱的三维体量及门框安装明确，滑块停靠画面有自然的接触位置。

Score 0.5: 主尺度可信，少量墙边或顶门框衔接有偏差。

Score 0.0: 挡墙、石柱或顶门大面积脱离/陷入箱体，空间比例无法说明落点。

### Criterion 6: 近墙、陷阱及滑块的前后变化连续 (key: chamber_depth_during_falls, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：滚动回看顶向或侧向翻转时的滑块经过核、柱和透明面，检查透明遮挡次序、重面和掉面；重力与陷阱规则另评。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 近墙、陷阱及滑块的前后变化连续，绕看和翻转均无明显几何穿帮。

Score 0.5: 翻转与转视角可读，个别交界处短时闪面。

Score 0.0: 滑落时普遍有前后反转、重面闪烁或主要面大量消失。

### Criterion 7: 六向指向清楚 (key: gravity_direction_and_progress_ui, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：边绕看边读六向输入和当前方向参照，录翻转步数、能量核进度、失败/过关和重置入口。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 六向指向清楚，步数和收集状态在箱内亮暗背景可读，重置容易找到。

Score 0.5: 可走通流程，视角变化后方向含义或收集进度表达仍需判断。

Score 0.0: 已有方向输入无法辨别所指轴，或进度、重置严重遮挡。

### Criterion 8: 离线完整加载 (key: chamber_local_motion, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线冷入后连换六向重力与视角并重置，记录路径对象加载及连续坠落时的卡停。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 离线完整加载，六向下落、收集和新局的响应稳定。

Score 0.5: 能连续解谜，宽角绕看或多次重置时有可感顿挫。

Score 0.0: 可进入但连换时长时间冻结或资产缺失妨碍操作。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_101_six_face_gravity_room

## Skills

## Env

## Warmup
