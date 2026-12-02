---
id: 07_Website_Generation_task_103_rolling_block_bridge
name: 翻滚方柱断桥过关
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／方柱翻滚过桥
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 翻滚方柱断桥过关

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一个悬空石板棋盘上的翻滚方柱解谜游戏。一根 1×1×2 的立体长方柱立在棋盘上，我能用方向键或按钮控制它向四方在直立与横卧间连续翻滚，并可旋转视角观察。棋盘设有普通石板、脆砖、机关按钮、伸缩石桥和终点方孔：方柱横卧滚过脆砖没事，直立压上则会碎裂坠落；压触机关能展开伸缩断桥；翻出边缘悬空即倾覆跌落。最终必须让方柱直立精准落入终点方孔才算过关，同时显示翻滚步数并支持一键重开。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 四向操作可连续改变滚动姿态、占格与柱位置 (key: monolith_board_roll_and_fall, primary: intent, secondary: physics_and_rule_resolution, weight: 0.18)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：请做一个悬空石板棋盘上的翻滚方柱解谜游戏。一根 1×1×2 的立体长方柱立在棋盘上，我能用方向键或按钮控制它向四方在直立与横卧间连续翻滚，并可旋转视角观察。棋盘设有普通石板、脆砖、机关按钮、伸缩石桥和终点方孔：方柱横卧滚过脆砖没事，直立压上则会碎裂坠落；压触机关能展开伸缩断桥；翻出边缘悬空即倾覆跌落。

操作与观察：从可旋视角查看悬空棋盘、1×1×2 柱、普通/脆板、机关、桥和终点。用题定方向键或按钮在安全板上往四方翻，在切换直立和横卧时对照占格；再滚过悬空边缘，录倾覆跌落，记录悬空与跌落结果。

Score 1.0: 四向操作可连续改变滚动姿态、占格与柱位置，旋转后仍可验证；一旦滚到没有支撑的边缘处便倾覆跌落。

Score 0.5: 各类物件、1×1×2 柱、四向滚动、转视角和出边坠落均成立，但少数边界位置的翻滚朝向/落格有轻微偏差，可按预期完成路线。

Score 0.0: 场地或任一题定活动构件缺失，方柱尺寸失真，不能用题定输入操作四向翻滚或转视角，或翻出悬空边缘不会跌落。

### Criterion 2: 脆砖区分柱的姿态 (key: fragile_bridge_and_upright_goal, primary: intent, secondary: physics_and_rule_resolution, weight: 0.22)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：方柱横卧滚过脆砖没事，直立压上则会碎裂坠落；压触机关能展开伸缩断桥

操作与观察：用新局或重开分别让柱横卧跨脆砖、直立压同类脆砖；在空桥前试无通路，踩机关后录桥伸出并走过。再测试横着接触或在孔旁不结束，直立落孔才通过。核对翻滚步数与重开后的柱、脆板、桥和局况。桥可保持展开或切换。

Score 1.0: 脆砖区分柱的姿态，机关触发桥伸出；唯直立落孔时结算成功，步数随翻滚更新，一键还原新局。

Score 0.5: 脆砖两态、机关桥、直立入孔过关及步数、重开均成立，局部特殊接触下桥或脆砖判定偶有边界偏差，仍能区分题面规则并通关。

Score 0.0: 两种脆砖姿态结果相同或直立不碎落，机关不接通桥，终点姿态规则错误、落入不提示成功、步数缺失或不能一键重开中的任一出现。

### Criterion 3: 柱、普通石板与特殊板有可辨的造型或色面层次 (key: stone_board_prop_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：对照初局及桥接起时的石板、柱体、脆板和孔槽，评表面、板型和纹样在同一风格下能否区分用途。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 柱、普通石板与特殊板有可辨的造型或色面层次，遗迹/奇幻等表现自洽。

Score 0.5: 各类板面可读，部分机关与方孔的外观表达偏单薄。

Score 0.0: 已呈现的石板与机关造型或色块近乎无区分。

### Criterion 4: 板面、悬空边缘和落地点都清楚 (key: void_board_action_framing, primary: visual, secondary: composition_and_clarity, weight: 0.13)

验收分类：视觉表现／构图与画面清晰度

操作与观察：保存横卧在脆板与站在终点旁的图，检查悬空边缘、石桥状态、方孔及柱姿在通常取景中的可靠辨识。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 板面、悬空边缘和落地点都清楚，画面对比帮助读出直立和横卧差异。

Score 0.5: 主要区域可看，个别角落轮廓与背景分离不足。

Score 0.0: 背景或取景大量遮失板缘、孔或柱姿。

### Criterion 5: 支撑面和柱姿尺度协调 (key: tile_fittings_and_monolith_scale, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从能显示板厚的视图截柱脚、板边和伸缩桥两端，对照方柱直立/横卧的接触尺度与孔边；玩法跌落单独评。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 支撑面和柱姿尺度协调，伸缩桥与板缘吻合，方孔位置大小关系合理。

Score 0.5: 主要接触与板层能解释，少量石板边或柱脚略错位。

Score 0.0: 柱与可承载板面大幅悬空或陷入，桥端与板缘几何明显脱节。

### Criterion 6: 旋转和翻滚过程中柱、板、桥和孔的几何遮挡连贯 (key: monolith_roll_and_bridge_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录转视角、方柱滚动经过板缝、桥升接和入孔画面，评前后遮挡、穿插、闪面和空面。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 旋转和翻滚过程中柱、板、桥和孔的几何遮挡连贯，无大面积重面或露空。

Score 0.5: 大部分结构稳定，滚过缝或入孔时有局部重面略闪。

Score 0.0: 柱体或桥大量穿过可见板件，表面反复闪烁或消失。

### Criterion 7: 操作路径、当前方向判断与局况反馈可读 (key: monolith_direction_and_round_feedback, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从起点寻找方向/旋转提示，转视角后检查输入指向是否明白，并记录步数、陷落、到终点及重开反馈。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 操作路径、当前方向判断与局况反馈可读，已有重开入口容易找到。

Score 0.5: 可操作方向和重开，但换视角后方向参照或当前结果提示不够清楚。

Score 0.0: 已有方向提示、步数或重开入口难辨，常用视角下交互状态不可读。

### Criterion 8: 离线完整加载 (key: stone_board_local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线进行连续滚动、桥变化及跌落重开，记录帧停顿和本地资产失败对操作的实际影响。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 离线完整加载，连续滚动、视角查看和重开保持稳定。

Score 0.5: 可解关，发生跌落或转视角时出现明显短暂停顿。

Score 0.0: 可开局但连续翻滚或动桥长时间冻结，或加载错误妨碍游玩。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_103_rolling_block_bridge

## Skills

## Env

## Warmup
