---
id: 07_Website_Generation_task_061_polar_icebreaker
name: 极地破冰科考船切片箱庭
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／极地科考船剖面
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 极地破冰科考船切片箱庭

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请制作一艘停泊在浮冰海面切块上的双层极地破冰科考船微缩箱庭，可自由环绕查看。船体分为上层驾驶舰桥与可一键掀开查看的下层实验舱和轮机舱，甲板配有起降停机坪、橙色吊臂与探照灯，冰面旁搭着科考帐篷和气象杆。支持控制破冰船沿冰道向前缓行并联动船首推开浮冰块，操作甲板吊臂将补给箱从船尾吊装到冰面营地，还能切换极昼晴雪与极夜极光两种天气，并在极夜下独立开关舰桥室内灯与船首探照灯。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 双层船体和冰面基地完整 (key: icebreaker_structure_and_operations, primary: intent, secondary: mechanism_morph_and_character, weight: 0.22)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：请制作一艘停泊在浮冰海面切块上的双层极地破冰科考船微缩箱庭，可自由环绕查看。船体分为上层驾驶舰桥与可一键掀开查看的下层实验舱和轮机舱，甲板配有起降停机坪、橙色吊臂与探照灯，冰面旁搭着科考帐篷和气象杆。支持控制破冰船沿冰道向前缓行并联动船首推开浮冰块，操作甲板吊臂将补给箱从船尾吊装到冰面营地

操作与观察：手动环看浮冰海块和上下甲板，截停机坪、橙吊臂、灯、冰营帐篷与气象杆。录一键掀上层，确认下层实验舱和轮机舱能分别辨认；录船首缓行推冰和吊臂拾船尾箱放到冰营。掀顶、推进的相对运动及分段/一键吊装均可。

Score 1.0: 双层船体和冰面基地完整，能从多侧环看；一键打开看到两舱，船首明确推开近冰，吊臂将补给箱实际从船尾送到营地。

Score 0.5: 船及营地齐全，可环看、掀露两舱、推冰和送箱，某过程幅度或衔接略简。

Score 0.0: 主要布局或任一题定构件缺失、不能自由环视、不能一键掀开并辨认下层实验舱或轮机舱，或实际前行推冰及用户触发吊臂送补给到冰营任一步缺失。

### Criterion 2: 极昼晴雪和极夜极光在同场中明确 (key: polar_modes_and_independent_lights, primary: intent, secondary: environment_and_state_switching, weight: 0.18)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：还能切换极昼晴雪与极夜极光两种天气，并在极夜下独立开关舰桥室内灯与船首探照灯

操作与观察：固定机位对照极昼晴雪、极夜极光。在极夜保持天气不动，测试舰桥亮/探照灭及反向两组合，再分别复开；截室内与船前受光。

Score 1.0: 极昼晴雪和极夜极光在同场中明确，极夜下两控制各自改变其受光区，不误动另一盏。

Score 0.5: 两种极地状态和灯组独立开关均成立，某盏灯照亮范围或天气变化偏弱但可辨。

Score 0.0: 极昼或极夜任一无法切换到场景、缺所指晴雪/极光语义，或舰桥灯和探照灯不能各自真实单独开关。

### Criterion 3: 舰桥和船面设备造型细致 (key: icebreaker_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截舰桥、船舷、甲板吊机及冰面帐篷，评船体、陆营和浮冰的形色。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 舰桥和船面设备造型细致，冰层和科考营地的处理与微缩船协调。

Score 0.5: 船与极地环境风格统一，甲板/舱壁细节较简单。

Score 0.0: 船壳、营地和冰道像粗糙无关联拼模，形体缺乏层次。

### Criterion 4: 昼雪和极光色层清晰 (key: polar_light_and_color, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：取极昼和极夜相同角度，评白冰/船壳区分、极光与探照光色在夜空里的层次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 昼雪和极光色层清晰，探照、舱光不淹没船体轮廓。

Score 0.5: 明暗态可读，极夜强光或极昼雪色对比偏平。

Score 0.0: 极昼船壳和冰面混白，或极夜看不清大部分船与海冰。

### Criterion 5: 船、冰道与营地各有画面位置 (key: ship_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截默认、揭顶和吊装时的构图，核前行冰路、舱室及冰营取景。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 船、冰道与营地各有画面位置，剖视与补给区能自然聚焦。

Score 0.5: 主体可见，但掀舱或营地在构图边缘偏局促。

Score 0.0: 主要船体或两端行动区被大面积裁切/罩住。

### Criterion 6: 船体、水面和各舱的静止相对位置可信 (key: ship_mounting_and_draft, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：察舰桥与下船体贴合、舱室分隔、吊臂轴座及船冰水线。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 船体、水面和各舱的静止相对位置可信，设备接合稳固。

Score 0.5: 整体稳定，舱盖或栏/吊臂的局部接缝偏离。

Score 0.0: 上层漂离船体或轴明显脱开，船壳大幅浮空或没进冰层。

### Criterion 7: 打开和运输连续段的几何净空、冰船相对遮挡稳定 (key: ice_cargo_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录打开上层、船首推冰和吊箱过舷，排查舱壁/吊索/箱/冰块交叉与透明层闪烁。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 打开和运输连续段的几何净空、冰船相对遮挡稳定。

Score 0.5: 主要行为不受影响，动作端点有轻微相交。

Score 0.0: 浮冰大块穿船体、补给箱反复穿舷或掀舱产生重面闪烁。

### Criterion 8: 入口可达与界面可读 (key: polar_ship_control_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从首屏找掀舱、缓行、吊装、天气及两灯入口，截图暗场上反馈与灯名。

Score 1.0: 各路径易找，当前舱位、天气及独立灯态均清楚可读。

Score 0.5: 主流程可用，暗态某些状态指示对比不足。

Score 0.0: 常把两盏灯混淆，或主作业入口与环看严重冲突。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；夜间极光下运行推冰或吊装，并重复掀上层，查看资源与长停顿；如另有声音或手势按运行约定查替代。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；极光、推冰或吊装与镜头操作同屏仍稳定，离线资源完备。

Score 0.5: 可完成，各动态对象同时出现时有短暂卡顿。

Score 0.0: 页面仍可体验，但极光或浮冰叠加时输入长期冻结或重要局部资产加载失败。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_061_polar_icebreaker

## Skills

## Env

## Warmup
