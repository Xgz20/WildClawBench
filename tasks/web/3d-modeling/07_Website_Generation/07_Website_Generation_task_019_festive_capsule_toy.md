---
id: 07_Website_Generation_task_019_festive_capsule_toy
name: 节日流光扭蛋盲盒机
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／节日盲盒交互
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 节日流光扭蛋盲盒机

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个透明六角舱的立体节日扭蛋盲盒机，里面装满彩色流光胶囊，配螺旋滑道和陈列台。拖动拧旋钮能搅动扭蛋并沿滑道滚出一颗，点开蛋壳绽放礼花弹出发光节日微缩摆件，收进陈列台旋转欣赏。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 旋钮带动舱内彩色胶囊搅动 (key: gachapon_feed, primary: intent, secondary: mechanism_morph_and_character, weight: 0.16)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一个透明六角舱的立体节日扭蛋盲盒机，里面装满彩色流光胶囊，配螺旋滑道和陈列台。拖动拧旋钮能搅动扭蛋并沿滑道滚出一颗

操作与观察：先看六角透明舱、彩色流光胶囊、旋钮及螺旋滑道；拖拧旋钮录像舱内搅动，以及随后一颗胶囊入轨并滚到出口。允许经不透明出蛋机构衔接，展品与陈列台归开蛋展示项。

Score 1.0: 旋钮带动舱内彩色胶囊搅动，随后有单颗胶囊入轨并沿螺旋滑道滚到出口；出蛋颈可遮挡中间交接。

Score 0.5: 指定结构都可见，拖拧使舱里胶囊搅动且有一颗沿滑道滚出，滚动姿态较简略。

Score 0.0: 立体六角透明舱、彩色流光胶囊、旋钮或螺旋滑道任一缺失，或拖拧不能搅动胶囊，或单颗扭蛋不能沿螺旋滑道滚出。

### Criterion 2: 完整开蛋与摆件亮相可追踪 (key: unseal_and_display, primary: intent, secondary: mechanism_morph_and_character, weight: 0.24)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：点开蛋壳绽放礼花弹出发光节日微缩摆件，收进陈列台旋转欣赏。

操作与观察：让滚出的蛋保持闭合一段，再点击该蛋录开壳、礼花及发光节日摆件弹出；随后将摆件收入陈列台，操作其旋转或从转动的展示位欣赏，保存两角度。放置可自动完成。

Score 1.0: 完整开蛋与摆件亮相可追踪，陈列后可从不同角度旋转欣赏。

Score 0.5: 点击后有开壳、礼花及发光摆件，陈列并转看可做，陈列的转角略窄但能看到不同侧。

Score 0.0: 点不开蛋壳，或礼花、发光节日摆件弹出任一缺失，或摆件不可收入台或不可旋转欣赏。

### Criterion 3: 机舱、胶囊、陈列摆件都有造型重点且风格呼应 (key: gachapon_form, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截六角舱、彩蛋和出货后的摆件，观察机壳、胶囊、微缩摆件之间的造型和纹样。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 机舱、胶囊、陈列摆件都有造型重点且风格呼应。

Score 0.5: 整机外形协调，但胶囊或摆件造型层次较少。

Score 0.0: 已有部件形面粗疏、纹样轮廓割裂，没有统一节日装置质感。

### Criterion 4: 透明舱、胶囊与开蛋亮区的层次清楚协调 (key: capsule_and_prize_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截舱内胶囊与开蛋礼花最亮帧，观察透面、流光胶囊与摆件的曝光层次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 透明舱、胶囊与开蛋亮区的层次清楚协调。

Score 0.5: 主体与粒子颜色可辨，局部礼花或舱面过亮。

Score 0.0: 大面积反光吞没胶囊，或礼花让摆件过曝光成白块。

### Criterion 5: 取景主次清楚 (key: vending_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：保存待机和陈列画面，查看视线能否从舱内追到螺旋道、出货口及台面。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 取景主次清楚，关键路径在正常观看中可连续定位。

Score 0.5: 关键位置可见，滚出到陈列的空间占幅略局促。

Score 0.0: 构图严重裁去螺旋道、开蛋或陈列区域。

### Criterion 6: 旋钮、舱体和螺旋道衔接稳妥 (key: capsule_track_support, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：检查六角舱接机架、旋钮接点、滑道横截与胶囊大小、出货口及摆件在台的支承。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 旋钮、舱体和螺旋道衔接稳妥，胶囊尺度及台面位置可信。

Score 0.5: 机械与陈列支承基本成立，局部接口略溢出。

Score 0.0: 主要部件互相脱接或胶囊与滑道尺度明显不相容。

### Criterion 7: 滚道、透明舱和开壳过程很少有破坏空间的闪烁、穿插 (key: capsule_track_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：旋钮拧动、胶囊出道、蛋壳打开时录舱前后与活动实体的遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 滚道、透明舱和开壳过程很少有破坏空间的闪烁、穿插。

Score 0.5: 基本深度可读，少数胶囊交叠或开壳瞬间局部跳面。

Score 0.0: 胶囊大量穿舱或滑道、壳片大面积闪烁错序。

### Criterion 8: 拧、开、陈列转看各阶段的可操作对象自然可辨 (key: gachapon_control_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：尝试找拧动方向、出货后开蛋、收入与转看入口；面板辅助可用，但能区分实体与动作目标。

Score 1.0: 拧、开、陈列转看各阶段的可操作对象自然可辨。

Score 0.5: 能使用，出货完成或可开蛋的反馈较弱。

Score 0.0: 已实现入口难找或旋钮拖动与页面输入冲突。

### Criterion 9: 舱内运动、开蛋与陈列可连续体验 (key: gachapon_local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。连续出货、开蛋和转动陈列，记录舱内较多胶囊或礼花时的响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 舱内运动、开蛋与陈列可连续体验，离线加载和输入稳定。

Score 0.5: 流程可走通，礼花峰值有轻微顿挫。

Score 0.0: 页面可见但胶囊动画反复冻结或本地依赖缺损影响体验。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_019_festive_capsule_toy

## Skills

## Env

## Warmup
