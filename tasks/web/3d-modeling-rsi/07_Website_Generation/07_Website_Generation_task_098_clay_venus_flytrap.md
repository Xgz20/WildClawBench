---
id: 07_Website_Generation_task_098_clay_venus_flytrap
name: 软陶贪吃捕蝇花
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 风格化单主体／软陶食虫植物
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 软陶贪吃捕蝇花

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一盆栽在素陶小盆里的立体软陶捕蝇花，鼠标靠近时它会弯着花茎张嘴跟着看。投喂小糖豆就会一口咬住、鼓腮咀嚼到打嗝吐泡，还没消化完会扭头拒吃；连戳几下就害羞蜷缩，浇水或轻抚才会慢慢舒展。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 素陶盆里能看出立体软陶捕蝇花 (key: clay_flytrap_tracking_and_pot, primary: intent, secondary: mechanism_morph_and_character, weight: 0.18)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一盆栽在素陶小盆里的立体软陶捕蝇花，鼠标靠近时它会弯着花茎张嘴跟着看。

操作与观察：先留光标远离时的素陶盆和立体软陶花全貌；将鼠标靠近花冠后左右移，录像花茎弯向光标、花冠大嘴张开并持续跟随。触控辅助可以用点或拖，桌面需有光标靠近反馈。

Score 1.0: 素陶盆里能看出立体软陶捕蝇花，鼠标靠近及移动时，弯茎、张嘴与视向变化明确跟随当前光标位置。

Score 0.5: 盆栽主体和弯茎张嘴跟随均可见，但某方向弯向位移较小，仍可核对实际跟踪。

Score 0.0: 缺立体软陶捕蝇花、素陶盆，或光标靠近时不引起花茎弯、张嘴并跟着光标中任一反应。

### Criterion 2: 从吞前到打嗝有清楚连续形变 (key: candy_digestion_and_shy_recovery, primary: intent, secondary: mechanism_morph_and_character, weight: 0.22)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：投喂小糖豆就会一口咬住、鼓腮咀嚼到打嗝吐泡，还没消化完会扭头拒吃；连戳几下就害羞蜷缩，浇水或轻抚才会慢慢舒展。

操作与观察：投一豆连录咬住、鼓腮、咀嚼、打嗝冒泡；咀嚼或消化内再投一豆，核对扭头拒吃并未吞下。连戳触发蜷缩，先短候保持，分别试作品提供的浇水或轻抚；每次从相同蜷缩态起录渐舒展，重新体验跟随。投豆可直拖、点按或用按钮。

Score 1.0: 从吞前到打嗝有清楚连续形变，未消化的再投确实被拒，连戳后蜷缩使互动进入等待安抚状态，浇水或轻抚能让它渐回常态；仅提供一种有效入口也可满分，两种均提供则逐一核验。

Score 0.5: 所有进食和防重复投喂反应成立，连戳后可蜷缩并通过浇水或轻抚恢复（只实现一种也可）；某次打嗝冒泡或舒展动作较短但可辨。

Score 0.0: 无糖豆或咬住、鼓腮咀嚼、打嗝吐泡、未消化拒食、连戳蜷缩中任一环节不成立；浇水和轻抚均不能触发舒展，或短时未照料即自行恢复常态。

### Criterion 3: 软陶圆润形面与素陶盆质感有区分 (key: form_terracotta_and_clay_jaw, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截张嘴、鼓腮和蜷缩分别一帧，看素陶与软陶形体、花瓣与茎的统一程度，颜色和牙数自定。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 软陶圆润形面与素陶盆质感有区分，开合和蜷缩中的造型语言自洽。

Score 0.5: 软陶花和陶盆可区分，瓣、牙和茎的造型处理单薄。

Score 0.0: 花与盆造型和触感刻画混同、形面变化全靠无层次色块。

### Criterion 4: 盆栽在取景中有空间余量 (key: clay_plant_and_bubble_contrast, primary: visual, secondary: composition_and_clarity, weight: 0.13)

验收分类：视觉表现／构图与画面清晰度

操作与观察：从常见机位比较常态和打嗝画面，关注花嘴、鼓腮、糖豆、泡泡与背景的取景与色光。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 盆栽在取景中有空间余量，嘴缘、泡泡及糖豆明暗分离清楚。

Score 0.5: 关键处大体可看，泡泡或盆侧阴影区域对比较弱。

Score 0.0: 主茎、嘴缘或泡泡被高光和背景吞没，主要动画局部反复裁切。

### Criterion 5: 盆底和主茎支撑清楚 (key: plant_stem_and_pot_attachment, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从闲置和蜷缩停帧看盆底、土面、茎根、茎与花冠支持，豆与嘴的大小关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 盆底和主茎支撑清楚，花冠与花茎连接可信，糖豆和嘴有协调比例。

Score 0.5: 主体接地自然，茎根或花瓣结合局部略断开。

Score 0.0: 花茎离土或大幅陷盆，花冠明显脱节，豆与嘴体量失配。

### Criterion 6: 弯茎、鼓腮、冒泡和卷曲恢复的前后层次合理 (key: flytrap_motion_and_bubble_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录弯茎、拒食转头、吃豆冒泡或浇水恢复，检查瓣边、豆、泡泡及盆的前后关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 弯茎、鼓腮、冒泡和卷曲恢复的前后层次合理，无明显穿插或闪烁。

Score 0.5: 主要形变稳定，个别瓣缘或泡气临界位置短时错层。

Score 0.0: 大嘴频繁互穿、泡泡从盆内错误闪现、或转头时花冠几何大片穿帮。

### Criterion 7: 能发现并正确使用相关入口 (key: flytrap_feeding_and_care_entry, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找投糖、连戳和可用的浇水/抚摸入口，记录投喂、拒食与蜷缩时的交互反馈，功能缺失只归题意。

Score 1.0: 能发现并正确使用相关入口，拒食和待恢复的状态靠外观或提示可辨。

Score 0.5: 入口找到后可用，拒食、需安抚或台面交互区的提示略弱。

Score 0.0: 可用的投喂或恢复入口难发现，靠近和点击常抢占导致难操作。

### Criterion 8: 离线资源齐全 (key: clay_plant_offline_interaction, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。断网后快速摆动光标、投两次糖、连戳并恢复，记录帧停顿。若可选声音或摄像头输入，验证点击后发声及无摄像头的鼠标或触控路径。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 离线资源齐全，光标跟随、喂食、蜷缩及恢复均可反复操作。

Score 0.5: 互动可离线运行，快速跟随与状态变换偶有明显顿挫。

Score 0.0: 本地加载有依赖缺失，或连续跟随与投喂时持续长停。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_098_clay_venus_flytrap

## Skills

## Env

## Warmup
