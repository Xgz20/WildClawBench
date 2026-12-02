---
id: 07_Website_Generation_task_089_cliff_tower_stack
name: 悬崖木块叠叠高
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／木块平衡堆叠
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 悬崖木块叠叠高

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做个悬崖石台上的 3D 木块叠叠高小游戏。新木板在塔顶来回滑行，找准时机一点就落下去，多出来的悬空边角直接切掉坠落，塔越叠越高视角也跟着往上抬，叠满目标层数过关，完全落空就重来。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 点击落板与时机对应 (key: moving_plank_and_trimming, primary: intent, secondary: physics_and_rule_resolution, weight: 0.16)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：做个悬崖石台上的 3D 木块叠叠高小游戏。新木板在塔顶来回滑行，找准时机一点就落下去，多出来的悬空边角直接切掉坠落

操作与观察：截悬崖石台和木塔，录新木板来回滑行。先对齐点落，再故意部分错位，录超出下层的部分当场切掉并坠落。用同轴下一板尽量对准旧顶面已切去的边带；若沿双轴交替滑行，先在正交下一板核对尺寸已缩窄，再到同轴下一板对准旧边带，核验边带失去承托，实际重合的窄顶面才是新判定范围。

Score 1.0: 点击落板与时机对应；部分错位时超出部分切落坠下，剩余重合部分成为下一板的真实承托范围。

Score 0.5: 场景、滑行、点击、切落成立，重合后的新顶宽度实际影响下一板；切落姿态或切线轮廓略不显眼。

Score 0.0: 缺悬崖石台或立体木塔，或新板不往复、不受点击落下，或悬空边角不切掉坠落，或已切掉的范围仍能托住下一层。

### Criterion 2: 升塔时视线跟到当前塔顶 (key: stack_height_and_restart, primary: intent, secondary: physics_and_rule_resolution, weight: 0.24)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：塔越叠越高视角也跟着往上抬，叠满目标层数过关，完全落空就重来。

操作与观察：从首层开始叠数层，录塔越高、视角越抬的对应；在目标前暂停录未过关，再完成目标层数。另一局故意完全落空，录失败重来并检查初始塔与新板。

Score 1.0: 升塔时视线跟到当前塔顶，目标前后规则清楚，完全落空后可开始初始新局。

Score 0.5: 视角随层数抬升、到目标过关与彻底落空重来都成立，局部视角衔接较简单。

Score 0.0: 视角不随塔高上抬，目标前就过关、叠到目标无过关，或完全落空不判失败或不能重来。

### Criterion 3: 岩石和木板造型层次协调 (key: plank_and_cliff_form, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截石台、岩壁与数层木板，观察木形、岩线与切落断面的视觉风格。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 岩石和木板造型层次协调，窄板与断面仍可辨读。

Score 0.5: 岩木风格相容，部分板缘或岩壁较平。

Score 0.0: 已有木与岩形状杂乱，板层边缘缺乏组织。

### Criterion 4: 移动板、现层和切落块在不同高度清晰 (key: stack_color_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截木板经过塔顶和切落边角，在明暗区对照木纹、断面与石崖背景。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 移动板、现层和切落块在不同高度清晰，光色统一。

Score 0.5: 木板及背景能分开，局部阴影层次不够。

Score 0.0: 木板和背景明暗糊成一团，切块难观察。

### Criterion 5: 正常观察画面容易辨读顶层重叠和两侧滑行范围 (key: stack_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截初局及高塔阶段，观察塔顶落点附近的构图空间；是否随层抬视角在题意判。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 正常观察画面容易辨读顶层重叠和两侧滑行范围。

Score 0.5: 落点能看，个别阶段留幅不足。

Score 0.0: 正常游戏取景大范围裁掉落点或在途新板。

### Criterion 6: 石台和木塔接地 (key: cliff_stack_support, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：检查悬崖石台承托、未切多层的层间贴合与窄板后的比例。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 石台和木塔接地，逐层叠放的厚度与支承位置自然。

Score 0.5: 主体支承可信，少数板层略有缝。

Score 0.0: 塔基大幅脱离石台，板层严重漂浮或陷入。

### Criterion 7: 切角和抬视时空间遮挡稳定 (key: cutoff_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录边角坠落或高层视角抬升，查切面露空、重面及坠块互穿；是否切落只计题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 切角和抬视时空间遮挡稳定，层面没有明显穿帮。

Score 0.5: 层面大体稳定，切边局部短暂闪面。

Score 0.0: 切后频繁露空、重面闪烁或边角明显穿过相邻实体。

### Criterion 8: 时机输入、目标及结果反馈清楚易读 (key: stack_input_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从初局找点击时机、目标提示、胜败反馈与重来，查输入区域和当前层数可读性。

Score 1.0: 时机输入、目标及结果反馈清楚易读。

Score 0.5: 可正常落板和重来，当前目标或失败反馈略弱。

Score 0.0: 已实现输入难找，或点击常被面板拦截，计数不可读。

### Criterion 9: 连叠、切落和重来响应稳定 (key: stack_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。连叠高层并故意切掉多块，再失败重来，录视角抬升时操作响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 连叠、切落和重来响应稳定，无影响体验的加载失败。

Score 0.5: 可玩，切落或高层抬升时有短暂顿挫。

Score 0.0: 页面可开，但高层运动或离线资源错误频繁卡死。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_089_cliff_tower_stack

## Skills

## Env

## Warmup
