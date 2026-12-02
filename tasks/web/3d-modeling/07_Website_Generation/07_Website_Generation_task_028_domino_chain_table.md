---
id: 07_Website_Generation_task_028_domino_chain_table
name: 多米诺连锁机关桌
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／多米诺连锁机关
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 多米诺连锁机关桌

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

帮我做一个立体多米诺机关桌：桌面有起始推手、高低台阶斜坡和终点铜铃。我想先自由摆放和旋转骨牌规划路线，再点启动看骨牌连锁倾倒并触发滚球撞响铜铃过关（可开关声音），失败能一键扶正继续微调。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 玩家可布置和旋转独立骨牌形成自定线路 (key: domino_table_and_edit, primary: intent, secondary: physics_and_rule_resolution, weight: 0.18)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：帮我做一个立体多米诺机关桌：桌面有起始推手、高低台阶斜坡和终点铜铃。我想先自由摆放和旋转骨牌规划路线

操作与观察：从未启动状态截图确认立体桌、推手、高低台阶与坡、铜铃及滚球。自行摆两段有转向的路线，在可布置区域不同高程放牌并原地旋转一张，截取原后状态。拖放或点选摆放加旋转均可。

Score 1.0: 玩家可布置和旋转独立骨牌形成自定线路，推手、台阶斜坡、滚球和铜铃在同一机关桌空间中可辨。

Score 0.5: 各装置齐备且可用摆放、旋转设计不同路线，但部分本可布置的区域偶有卡位，仍可规划一条跨高差路线。

Score 0.0: 推手、高低台阶斜坡、铜铃或滚球缺失，或只能播放固定路线、无法让用户自由摆放及旋转骨牌。

### Criterion 2: 推手能触发按布置传递的倾倒 (key: toppling_chain_and_bell_finish, primary: intent, secondary: physics_and_rule_resolution, weight: 0.22)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：再点启动看骨牌连锁倾倒并触发滚球撞响铜铃过关（可开关声音），失败能一键扶正继续微调。

操作与观察：先留缺口启动，记录骨牌停在断点且滚球未撞铃、不提示成功；点击扶正核对已摆牌的位置方向保留，补缺再启动，录推手、相邻牌传递、滚球击铃、终局。可改变中段一张牌的角度作为接触条件对照。点击激活后试有声与静音，静音时核对铃的视觉响应或过关反馈。

Score 1.0: 推手能触发按布置传递的倾倒，断链不过关；足以触发滚球撞铃时给出相应过关，静音可控；一键按原位置与角度扶正便于微调。

Score 0.5: 启动传递、滚球撞响、终局、静音和保留布局的扶正均可达，但局部例如扶正后少量骨牌原地转角轻微偏移，仍能在同一草案上继续。

Score 0.0: 启动不推动骨牌，骨牌不随布局传递，滚球不因连锁撞铃，未撞铃提前过关或撞铃仍不判成功，缺铜铃声/开关，或扶正不能保留布局继续编辑。

### Criterion 3: 铜铃、推手、坡阶和牌阵以不同轮廓及表面层次体现用途 (key: domino_table_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：在布置阶段拍推手、牌面、台阶与铜铃区域，观察已实现各部件的形态与材质色块；骨牌总量和花纹自定。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 铜铃、推手、坡阶和牌阵以不同轮廓及表面层次体现用途，整体美术一致。

Score 0.5: 机关和牌可区分，牌阵或台面构件的表面结构偏单调。

Score 0.0: 牌、铃与机关都近似同色同形，局部部件用途难辨。

### Criterion 4: 从可用视面易循着牌阵、坡阶和滚球区看到铜铃 (key: domino_route_framing, primary: visual, secondary: composition_and_clarity, weight: 0.13)

验收分类：视觉表现／构图与画面清晰度

操作与观察：将摆好路线和触铃两帧放在一起，观察队列、台阶边及铃区之间的构图和色彩对照。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 从可用视面易循着牌阵、坡阶和滚球区看到铜铃，关键路径与桌面的明暗分离自然。

Score 0.5: 路线可见，台阶交接处或远端滚球路径焦点不够清楚。

Score 0.0: 画面取景或大片暗色压掉主要路线，牌序在正常视图无法读出。

### Criterion 5: 牌体与布置面接触自然 (key: domino_support_and_scale, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：看静止牌脚与斜坡和台阶接地、滚球导引与铃的位置，保存侧向或能体现高差的图；这里只评几何装配。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 牌体与布置面接触自然，坡、台阶、铃架与可见滚球机构相接，尺度足以说明彼此关系。

Score 0.5: 主要装配成立，局部牌脚、坡缝或铃架有细小偏移。

Score 0.0: 牌脚与桌面普遍脱节，坡接台阶明显错位，铃座或球轨悬空穿台。

### Criterion 6: 从推手、倒牌到滚球撞铃的可见遮挡连贯 (key: active_domino_mesh_stability, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录倒牌经过高低交界及滚球接近铃的片段，核对遮挡与重面，倾倒能否触发的游戏规则另评。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0:  从推手、倒牌到滚球撞铃的可见遮挡连贯，动画中板件、球和铜铃无严重几何闪烁。

Score 0.5: 整体连续，倒牌靠拢或坡沿附近有少量局部几何闪面。

Score 0.0:  倒牌时大量模型消失、明显穿入台面，或远端铃过渡画面反复闪断。

### Criterion 7: 控制动作易发现 (key: domino_editing_discovery, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：在高低面交界布牌时看选中提示、当前朝向、启动/扶正/声音开关的标签和反馈，留存操作图。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 控制动作易发现，牌位和当前方向反馈清楚，启动、扶正及声音状态易读。

Score 0.5: 能找到主要操作，但方向提示或音量、扶正状态对比不清。

Score 0.0: 可用摆放、旋转或扶正入口难找，声音状态和布置/运行界面易混。

### Criterion 8: 离线可流畅摆牌、启停复位 (key: domino_local_motion_and_audio, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线运行一段密集倒牌和滚球后点击启声，记录音频激活以及连续启动、扶正是否引发停顿。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 离线可流畅摆牌、启停复位；已实现的声音可在点击后正常激活，主要操作无运行阻碍。

Score 0.5: 能体验机关，密集倒牌、滚球或点击激活时存在短时明显卡顿。

Score 0.0: 画面可开，但资源错误、音频拦截错误或严重停顿妨碍机关操作。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_028_domino_chain_table

## Skills

## Env

## Warmup
