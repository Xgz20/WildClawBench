---
id: 07_Website_Generation_task_071_marbled_lacquer_fan
name: 水面漂漆团扇流光工坊
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／漂漆团扇制作
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 水面漂漆团扇流光工坊

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请帮我做一个非遗手作风格的立体漂漆团扇工坊，桌上摆着发光水盆、五色流光大漆（朱砂红、石青、藤黄、月白、鎏金）、木簪和空白团扇。先在水面点选落点滴入大漆，再用木簪划动搅出绚丽旋涡云纹；接着控制空白团扇的入水倾角、下潜深度和旋转姿态浸入水中，把水面流纹实时印到扇面双侧；提扇时会有水珠滴落并漾起余波，随后置入展示灯台360度旋转赏鉴，还能调节灯光角度看漆面珠光光泽，并支持重置再做一把。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 不同落点的五色可被木簪搅成云纹 (key: lacquer_bath_and_transfer, primary: intent, secondary: particles_and_optical_effects, weight: 0.16)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：请帮我做一个非遗手作风格的立体漂漆团扇工坊，桌上摆着发光水盆、五色流光大漆（朱砂红、石青、藤黄、月白、鎏金）、木簪和空白团扇。先在水面点选落点滴入大漆，再用木簪划动搅出绚丽旋涡云纹；接着控制空白团扇的入水倾角、下潜深度和旋转姿态浸入水中，把水面流纹实时印到扇面双侧

操作与观察：从空白扇和相对平静的水盆开始，截发光水盆、颜料、木簪和团扇。选朱砂红、石青、藤黄、月白、鎏金分别点入不同落点，用木簪划出可辨识旋涡。变动倾角、深度和转姿浸扇，录水纹及双面结果；重做明显不同的水纹作对照。

Score 1.0: 不同落点的五色可被木簪搅成云纹，三项入水参数可控，两侧印纹与入水时流纹一致。

Score 0.5: 五色和全部制作操作、双面转印都可核对，但水纹细节或与扇面映射的局部对应偏简。

Score 0.0: 缺发光水盆、木簪、空白团扇或朱砂红、石青、藤黄、月白、鎏金任一色，或无法指定滴漆落点、用木簪搅云纹、控倾角/深度/旋转任一，或扇面两侧任一不印入当前流纹。

### Criterion 2: 提起扇子后可追踪滴珠及其余波 (key: fan_drops_and_display, primary: intent, secondary: particles_and_optical_effects, weight: 0.24)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：提扇时会有水珠滴落并漾起余波，随后置入展示灯台360度旋转赏鉴，还能调节灯光角度看漆面珠光光泽，并支持重置再做一把。

操作与观察：录提扇水珠落下和余波。转入展示灯台录一次完整 360 度转赏，同一扇姿对照两种灯角的珠光位置和亮度；重置后核空扇和清水，重做一次。

Score 1.0: 提起扇子后可追踪滴珠及其余波，展台完整转赏，变灯角后漆纹珠光对应清楚，复位能重做。

Score 0.5: 提扇、滴珠余波、展示转看、灯角与珠光以及重做都成立，某处液滴表现或光泽差异偏小。

Score 0.0: 没有立体展示灯台，或提扇无水珠/余波，不能让扇整体转一圈欣赏、不能调灯角表现珠光，或无法重置重做。

### Criterion 3: 扇框、工具和旋涡云纹有鲜明形态 (key: workshop_and_fan_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截工坊桌面、团扇外框及印出的纹样，观察手作器具和团扇线条的协调。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 扇框、工具和旋涡云纹有鲜明形态，各自衬托手作场景。

Score 0.5: 手作风格连贯，扇柄或漆纹造型稍单薄。

Score 0.0: 已有扇框、盆或桌台形面散乱，纹样与扇面组织冲突。

### Criterion 4: 多色清晰分层 (key: lacquer_gloss, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：比较多色水纹与两种灯角下的成品漆面，评光泽层次和暗部曝光。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 多色清晰分层，珠光游移时仍能辨认纹样与扇体。

Score 0.5: 纹理可读，强光下局部珠光泛白。

Score 0.0: 高光洗掉扇面纹样或过暗无法读出已有的色层。

### Criterion 5: 制作到展示始终突出当前用具和成扇 (key: lacquer_workflow_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截滴漆、入水与展台三个阶段，查看活跃区域留幅。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 制作到展示始终突出当前用具和成扇，正常观看留幅恰当。

Score 0.5: 操作区都可看，个别取景局促。

Score 0.0: 水盆或扇在必要制作、展示阶段大面积出画。

### Criterion 6: 盆和展台支承稳定 (key: workshop_supports, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：看水盆、桌面、木簪与扇柄的支承，截扇置入展台后的安装关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 盆和展台支承稳定，扇框、扇柄与各器具比例自然。

Score 0.5: 主体支承可信，少量边缘错位。

Score 0.0: 器具与桌面明显脱节，扇体或展台比例严重失衡。

### Criterion 7: 入水和转赏过程的液面、扇面遮挡稳定 (key: immersed_fan_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录扇面入水、出水与展台转动，检查盆壁、液面与扇子的前后遮挡及双面贴合。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 入水和转赏过程的液面、扇面遮挡稳定，无影响体验的穿插或错面。

Score 0.5: 典型姿态基本稳定，极角或贴面有局部问题。

Score 0.0: 扇体频繁穿过盆壁、漆面重面闪烁或背面明显露空。

### Criterion 8: 各操作对象和当前阶段能辨认 (key: lacquer_controls, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：照正常使用路线找点漆、簪划、三个入水参数、提扇、灯光和重置。检查看在多色或暗场中能否辨读当前输入和阶段。

Score 1.0: 各操作对象和当前阶段能辨认，工具或参数选择反馈明确。

Score 0.5: 主步骤可找，某个入水参数或展台状态提示偏弱。

Score 0.0: 已实现的关键操作区隐蔽或容易把滴漆误当搅动，阶段提示不可读。

### Criterion 9: 连滴、连划与重做过程运行稳定 (key: lacquer_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。连续滴漆、搅动、提扇转赏再重置，录水纹最密时的输入反馈。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 连滴、连划与重做过程运行稳定，无影响体验的停滞。

Score 0.5: 制作和展示能完成，密集云纹更新偶有短顿。

Score 0.0: 场景可开但水纹或展台渲染反复卡死或资源缺失。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_071_marbled_lacquer_fan

## Skills

## Env

## Warmup
