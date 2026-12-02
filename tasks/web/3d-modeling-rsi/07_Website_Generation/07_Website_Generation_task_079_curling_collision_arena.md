---
id: 07_Website_Generation_task_079_curling_collision_arena
name: 冰壶滑行撞击擂台
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／冰壶碰撞游戏
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 冰壶滑行撞击擂台

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

给我做一个立体室内冰道上的冰壶对战小游戏。我可以瞄准方向、拉动蓄力并选顺时针或逆时针旋壶推出冰壶，看它在冰面划出弧线把对手的壶撞出同心圆大本营，每局按离圆心远近算分决胜负，打完随时开下一局。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 拉力、瞄准及旋向对投壶结果有可区分的影响 (key: rink_aim_and_curl, primary: intent, secondary: physics_and_rule_resolution, weight: 0.18)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：给我做一个立体室内冰道上的冰壶对战小游戏。我可以瞄准方向、拉动蓄力并选顺时针或逆时针旋壶推出冰壶，看它在冰面划出弧线把对手的壶撞出同心圆大本营

操作与观察：开局留存室内冰道、双方壶与同心圆。从近似同方向、同力度分别拉动释放顺旋和逆旋，录弧线偏移；再调整方向或力度对准对手壶，录本壶接触、对手壶出圈。可用单人对战预设局面、AI 或双人规则。

Score 1.0: 拉力、瞄准及旋向对投壶结果有可区分的影响，顺逆弯向可对照，击中时壶体交换运动且可将对手壶撞出大本营。

Score 0.5: 冰道与对手壶存在，方向、蓄力与两种旋向均可控制，切换旋向确实改变弧线，且可将对手壶撞出圈，但局部接触回弹或弧线幅度略不一致。

Score 0.0: 缺立体室内冰道、冰壶或同心圆，不能瞄准、拉动蓄力或选择两向旋壶；同一方向与力度下换旋向没有相应改变弧线，或不能实际碰撞将对手壶撞出大本营。

### Criterion 2: 每局以定局时与圆心远近相关的规则结算且可追溯到实际落位 (key: house_scoring_and_next_end, primary: intent, secondary: physics_and_rule_resolution, weight: 0.22)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：每局按离圆心远近算分决胜负，打完随时开下一局。

操作与观察：做两组局末对照：本方壶最靠内、另一组对手壶更靠内，记录最终壶位、圆心及双方得分；在回合未结束时核对未预先结算，终局后开下一局检查场地和轮次恢复。局数、每局发壶数量及同分处理可自定。

Score 1.0: 每局以定局时与圆心远近相关的规则结算且可追溯到实际落位，下一局恢复可继续的冰道和投壶阶段。

Score 0.5: 两组可按圆心距离正确分胜负并开下一局，但边缘距离判定或显示累计分存在局部瑕疵。

Score 0.0: 计分与大本营内壶到圆心远近无关、胜负与近心优势明显矛盾，或结束后无法开下一局。

### Criterion 3: 壶体、把手和冰面有清楚材料/形态对照 (key: curling_rink_materials, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：拍室内冰道、壶体和大本营，比较冰面纹理、把手轮廓与双方壶的色面；具体配色与室内陈设自定。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 壶体、把手和冰面有清楚材料/形态对照，双方在同一风格下分明。

Score 0.5: 内景和壶形可辨，冰面质感或双色组织略单薄。

Score 0.0: 壶体和场地质感混同，双方样式或颜色难以区分。

### Criterion 4: 从出手到停壶有清楚的方向和画面焦点 (key: curl_trajectory_visibility, primary: visual, secondary: composition_and_clarity, weight: 0.13)

验收分类：视觉表现／构图与画面清晰度

操作与观察：在出手沿冰道和大本营停壶两阶段截图，检查主视图是否连续突出冰壶动线和同心圆边界。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 从出手到停壶有清楚的方向和画面焦点，营区圆线和停壶相对位置易读。

Score 0.5: 近处路线清楚，远端大本营或边圈在部分时候视觉层次偏弱。

Score 0.0:  强反光、背景或取景使大部分动线或营区圆线不可辨。

### Criterion 5: 滑行停止时壶底始终联系冰面 (key: ice_plane_and_stone_grounding, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从能看出冰面高低的可用视面观察画线、壶底、壶把和馆内边界的几何关系，接触规则另评。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 滑行停止时壶底始终联系冰面，把手与壶体连接及圆线贴合合理。

Score 0.5: 冰面支撑关系清楚，少量壶边或场地线有局部错位。

Score 0.0: 壶底普遍悬浮/陷入冰面，圆圈明显游离于冰或与场馆不衔接。

### Criterion 6: 活动壶、停壶和场地边线在典型路线中遮挡有序 (key: curling_collision_presentation, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录近处冰壶相交视线、碰撞和离圈，查看壶的前后遮挡与贴面闪烁。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 活动壶、停壶和场地边线在典型路线中遮挡有序，无影响判断的几何闪烁。

Score 0.5: 正常滑行和碰撞总体稳定，贴线或壶重叠视角有少量局部闪现。

Score 0.0: 壶相互跨越时渲染前后颠倒、冰线大片重面闪烁或壶模型严重露空。

### Criterion 7: 瞄准和拉动反馈明白 (key: curling_aim_controls_and_result, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：开局识别瞄准、拉动和旋向，又到结算查看双方落位与得分提示及下一局入口；保存拖拉时的反馈图。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 瞄准和拉动反馈明白，顺逆旋向、局势及下一局入口可辨。

Score 0.5: 能发壶、查看比分、重开，方向、蓄力或旋向反馈一处不直观。

Score 0.0: 已有旋钮、投壶输入提示难辨，或比分和重开界面不可读。

### Criterion 8: 无需联网可完整载入场馆与冰壶 (key: curling_local_play, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线加载后连续瞄准拉动与释放，录屋内冰面反光、同时多个滑行壶与下一局时的卡顿。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 无需联网可完整载入场馆与冰壶，多壶滑动和换局操作无显著冻结。

Score 0.5: 投壶能完成，碰撞多个壶或开新局时有可感顿挫。

Score 0.0: 能打开但资源错误或严重冻结妨碍释放时机与碰撞判断。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_079_curling_collision_arena

## Skills

## Env

## Warmup
