---
id: 07_Website_Generation_task_004_attic_clockmakers_workshop
name: 阁楼钟表匠微缩工坊
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／钟表工坊场景
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 阁楼钟表匠微缩工坊

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个双面剖开的阁楼钟表匠微缩工坊，有摆满齿轮工具的工作台、鹅颈台灯、机械座钟、斜天窗和怀表柜。拉主发条上链能带动桌面多级齿轮咬合运转、钟摆摆动与整点报时窗弹出，调台灯灯臂和放大镜悬臂可实时照亮不同零件。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 双面剖开工坊中可辨斜天窗、怀表柜及各核心物件 (key: attic_and_winding, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一个双面剖开的阁楼钟表匠微缩工坊，有摆满齿轮工具的工作台、鹅颈台灯、机械座钟、斜天窗和怀表柜。拉主发条上链能带动桌面多级齿轮咬合运转、钟摆摆动与整点报时窗弹出

操作与观察：先截双面剖开的阁楼全景核斜天窗、工具工作台、鹅颈灯、机械钟和怀表柜。有无上链各录一段，再等或用作品给的调时方式跨过整点，记录齿轮、钟摆和窗的出现时机；与未到整点的运行片段对照，确认没有提前或因为上链误触弹窗。

Score 1.0: 双面剖开工坊中可辨斜天窗、怀表柜及各核心物件；发条驱动齿轮与钟摆，钟面到整点可清楚看到报时窗弹出。

Score 0.5: 核心工坊、工作台、鹅颈灯及机械座钟齐备，上链驱动多级齿轮、钟摆且整点弹窗；缺怀表柜，或斜天窗结构及报时动作辨识度偏弱。

Score 0.0: 缺双面剖开阁楼、齿轮工具工作台、鹅颈台灯或带钟摆及报时窗的机械座钟，或上链不能带动多级齿轮和钟摆、报时窗不到整点无故弹出或到整点不弹出。

### Criterion 2: 灯臂能实时改变桌面受光位置 (key: lamp_and_magnifier, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：调台灯灯臂和放大镜悬臂可实时照亮不同零件

操作与观察：固定镜头和镜臂，先选桌上相距可辨的两件零件，记录台灯原位时的受光区域，再调灯臂对准另一处，录下两处桌面受光变化。随后单独调放大镜悬臂，验证可定位或察看另一处零件。可直接操作关节、用滑杆或选择预设点位。

Score 1.0: 灯臂能实时改变桌面受光位置，用户可实地点亮相距可辨的不同零件；镜臂可分别对准查看，操作结果和受照位置清楚对应。

Score 0.5: 两臂均可调，改变灯臂后受光位置确实移到不同零件，且镜臂可辅助观察；光斑范围或位置差异较小但可用前后帧核验。

Score 0.0: 灯臂或镜臂任一不能调整，或调灯臂后桌面受照区域始终不变，实际未照亮不同零件。镜臂可供查看已照亮的零件，无须自身发光或独立移动光斑。

### Criterion 3: 钟与怀表形面细致 (key: attic_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：在台面与阁楼侧面看工作台、钟壳、怀表柜和木梁的制作细节。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 钟与怀表形面细致，工具、木作与阁楼层次协调。

Score 0.5: 木梁、钟壳处理统一，细小工具形面偏薄。

Score 0.0: 物件表面与形体凌乱，台面没有一致风格。

### Criterion 4: 灯光重点落在台面 (key: workbench_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：用两处调灯位置截图对照，评桌面受光边缘、室内背景和斜天窗关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 灯光重点落在台面，被照零件与背景分离自然，剖面空间仍有层次。

Score 0.5: 两处能看清，光斑边缘生硬或周围明暗单薄。

Score 0.0: 灯区过曝遮住零件或工坊大块死黑。

### Criterion 5: 无需特殊机位即可分辨阁楼整体和操作热点 (key: cutaway_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：用可达机位截全貌和工作台，查看窗、钟面、齿轮区域的构图。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 无需特殊机位即可分辨阁楼整体和操作热点，室内各块主次清楚。

Score 0.5: 剖面可读，但钟面或桌子比例偏小。

Score 0.0: 主要工作区被裁掉、挤入角落或被界面挡住。

### Criterion 6: 齿轮彼此相接且有轴承感 (key: clock_contacts, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：侧录多级齿轮运行和钟摆轴，留意支承、啮合位置与桌上接地。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 齿轮彼此相接且有轴承感，钟摆、工作台和陈列结构接地协调。

Score 0.5: 主部件接合，个别齿面偏轴或工具略浮。

Score 0.0: 传动部件严重脱节，齿轮大面积离轴，或钟体浮空。

### Criterion 7: 悬臂各关节活动层次稳定 (key: arm_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：把两条悬臂移到能到的最内和最外位置，记录经过桌面、窗梁和齿轮时的遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 悬臂各关节活动层次稳定，台面和剖切边缘无明显穿帮。

Score 0.5: 正常操作可读，极端位置有局部轻微相交。

Score 0.0: 灯臂/镜臂大幅穿过窗梁、台面或自身，或剖面严重闪面。

### Criterion 8: 上链及两臂入口直观 (key: workshop_control_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：初次打开找上链、照明与镜臂入口，核对钟面整点读时或界面时间指示，以及动作反馈的可读性。

Score 1.0: 上链及两臂入口直观，动作反馈和时间信息易读。

Score 0.5: 可操作，钟面时间或悬臂选中提示偏弱。

Score 0.0: 无法区分上链与悬臂，或入口被挡/误触严重。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；在报时阶段连续改灯臂及镜臂，记录输入是否跟手并检查局部资源加载。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；钟、灯和镜臂同屏运行稳定，调节有连续响应。

Score 0.5: 可验收，悬臂连续调节时偶有停顿。

Score 0.0: 页面仍可体验，但投光或齿轮联动引发频繁冻结或场景严重资源缺损。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_004_attic_clockmakers_workshop

## Skills

## Env

## Warmup
