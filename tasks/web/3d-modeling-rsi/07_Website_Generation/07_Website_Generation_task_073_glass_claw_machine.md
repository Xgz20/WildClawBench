---
id: 07_Website_Generation_task_073_glass_claw_machine
name: 玻璃柜抓娃娃机
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／抓娃娃机模拟
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 玻璃柜抓娃娃机

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

我想玩一台立体透明玻璃柜抓娃娃机。能前后左右移动顶部三爪抓钩，对准底下的小玩偶降下去夹起并运回角落出货口松爪掉落，没夹稳还可能在半空晃掉，限定次数内抓够目标就过关并能重开。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 玩家能在前后和左右对准 (key: claw_grab_and_delivery, primary: intent, secondary: physics_and_rule_resolution, weight: 0.16)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：我想玩一台立体透明玻璃柜抓娃娃机。能前后左右移动顶部三爪抓钩，对准底下的小玩偶降下去夹起并运回角落出货口松爪掉落，没夹稳还可能在半空晃掉

操作与观察：截透明玻璃柜、三爪抓钩、下方玩偶、角落出货口。前后左右移钩对准玩偶，录下降、夹紧、上升并运输到角落松爪落下；做一次偏钩或不稳抓法，验证可发生半空晃落。

Score 1.0: 玩家能在前后和左右对准，并观察完整夹起、运回与出货；偏移或重心不稳时，玩偶可在升起或运送途中晃动后从半空滑落。

Score 0.5: 各部件和完整抓取运输、偏抓滑落风险成立，按钮或键盘等均可，部分动作幅度较小。

Score 0.0: 立体透明玻璃柜、三爪、玩偶或角落出货口缺失，或夹爪沿前后、左右两轴移动、对准下降合爪、举起运回松爪、抓不稳半空晃落任一体验缺失。

### Criterion 2: 顺利出货才推进进度 (key: claw_target_and_restart, primary: intent, secondary: physics_and_rule_resolution, weight: 0.24)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：限定次数内抓够目标就过关并能重开。

操作与观察：先让钩空抓或玩偶途中掉落，核对不加成功进度且次数真实消耗，继续到耗尽仍未达标，核对能否辨别本局失败且不能继续抓。重开，逐个送出玩偶，核对限次内目标达标前后，再重开验证玩偶、次数与进度恢复。

Score 1.0: 顺利出货才推进进度，限额内达目标才过关；耗尽未达标时有可辨的失败状态并结束抓取，重开后回到新局。不限定结算形式。

Score 0.5: 只有正常出货计分，限额与过关规则生效，耗尽未达可辨为非胜利终局，重开恢复初态；某处状态反馈略简但可读。

Score 0.0: 次数不限或耗尽仍可抓，落空/中途掉落也计成功，未到目标就过关，限次内达标不判过关，耗尽未达没有可辨的结束状态，或无法重开。

### Criterion 3: 柜体设计衬托玩偶 (key: claw_machine_design, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截柜架和下层玩偶，观察抓钩三瓣轮廓、玩偶造型及玻璃柜的视觉一致性。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 柜体设计衬托玩偶，轮廓和重复陈设各有层次。

Score 0.5: 风格协调，玩偶细节或柜面较单薄。

Score 0.0: 柜形、玩偶和抓钩的已有造型外观杂乱，主体包装割裂。

### Criterion 4: 柜外、柜内及玩偶的光色区分明确 (key: claw_glass_lighting, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截玻璃反光最强及玩偶阴影区，查看夹取位置与柜内表面色阶。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 柜外、柜内及玩偶的光色区分明确，透明观感不牺牲操作区视认。

Score 0.5: 主要区域可读，局部反光过强。

Score 0.0: 玻璃高光或暗部吞没大片已有玩偶与抓钩。

### Criterion 5: 钩、玩偶和出货角落在常规视图中容易定位 (key: claw_path_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：拍待机、抓取与出货机位，观察上轨、柜底和角落的留幅。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 钩、玩偶和出货角落在常规视图中容易定位。

Score 0.5: 全程基本在画面中，出货区或夹子上沿略紧。

Score 0.0: 常用画面大幅截去抓取对象或出货口。

### Criterion 6: 轨、升降索或伸缩杆、三爪及出货口空间比例和连接可信 (key: claw_supports, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：核对顶部轨道与升降索或伸缩杆、三爪接点、底部玩偶支承和出口尺度。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 轨、升降索或伸缩杆、三爪及出货口空间比例和连接可信。

Score 0.5: 主要支撑成立，个别轴和玩偶底边错位。

Score 0.0: 顶部支撑或爪明显分离，或玩偶和出口尺度严重不符。

### Criterion 7: 玻璃柜和活动物体遮挡可信 (key: claw_cabinet_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录透明柜前后、抓钩与柜壁和玩偶交叠。检查重面和可见几何穿插；滑落风险只在题意判。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 玻璃柜和活动物体遮挡可信，无影响画面的穿模闪烁。

Score 0.5: 常规位置层次稳定，局部靠边短暂相交。

Score 0.0: 抓钩大面积穿柜壁或玻璃前后渲染频繁翻错。

### Criterion 8: 移动、夹取和重开操作易辨 (key: claw_input_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：不看说明文档找移动、下钩、当前次数和重开，观察出货前后状态能否看懂。

Score 1.0: 移动、夹取和重开操作易辨，尝试和出货反馈清楚。

Score 0.5: 可操作，定位或进度读数稍弱。

Score 0.0: 已实现入口难发现或移动控制与其他输入频繁冲突。

### Criterion 9: 控制与多物体运动时运行稳定 (key: claw_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。连续移动、抓取、掉落与重开，录多数玩偶同屏时的响应以及柜体加载。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 控制与多物体运动时运行稳定，资源本地可用。

Score 0.5: 抓取可玩，柜内运动密集时有短暂停顿。

Score 0.0: 柜可开但关键资源错误或反复冻结阻断体验。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_073_glass_claw_machine

## Skills

## Env

## Warmup
