---
id: 07_Website_Generation_task_043_sliding_puzzle_box
name: 木质榫卯滑动机关盒
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 桌面玩具与机械／榫卯机关盒
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 木质榫卯滑动机关盒

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个桌上的双色实木榫卯机关盒，能转着看六面，得按顺序连推五步以上滑片才能逐层解开，推错会被卡榫顶回。滑开顶盖后弹出暗屉取出铜钥匙，既能按原路推回重锁，也能切半透明看清内部榫槽咬合与重置重玩。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 有效滑片能按顺序逐层解开且不少于五步 (key: puzzle_box_order_and_key, primary: intent, secondary: physics_and_rule_resolution, weight: 0.22)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：做一个桌上的双色实木榫卯机关盒，能转着看六面，得按顺序连推五步以上滑片才能逐层解开，推错会被卡榫顶回。滑开顶盖后弹出暗屉取出铜钥匙

操作与观察：在锁定首屏截双木色桌盒并转看六面。留一段先试错滑片和强开顶盖的对照，观察顶回及仍锁。再逐步做至少五个有先后的有效推片动作，录前置解锁、滑顶盖、暗屉弹出、取出铜钥匙。滑片和顺序由作者自定，不要求无提示解谜。

Score 1.0: 有效滑片能按顺序逐层解开且不少于五步，错操作被顶回，锁定时不能开盖；解开后滑顶盖可弹屉取钥匙。

Score 0.5: 盒体、六面、五步以上顺序、错推顶回和取钥匙均成立；个别滑片的逐层解开或暗屉弹出节奏偏硬但过程可辨。

Score 0.0: 双色实木立体盒、六面可看、至少五步依序有效滑片、错推卡榫顶回、滑盖后弹暗屉、取钥匙任一不成立，或越过前置解锁能直接开盖。

### Criterion 2: 原路径反向推回后真正重锁 (key: reverse_transparency_and_retry, primary: intent, secondary: physics_and_rule_resolution, weight: 0.18)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：既能按原路推回重锁，也能切半透明看清内部榫槽咬合与重置重玩。

操作与观察：解开取钥匙后走逆序推回各滑片，再试开盖核对重锁；半透明模式对照一个正确和一个卡住的滑片，拍内部榫槽咬合；从中段重置，比对六面和内部回到初局并可重复。

Score 1.0: 原路径反向推回后真正重锁，半透可沿滑片看清内槽及卡止，重置清回可继续解谜的初态。钥匙回盒的操作细节不限。

Score 0.5: 逆序确实重锁，半透可见榫槽咬合且可重开，但个别榫槽只有在某个可达角度才好核对。

Score 0.0: 不能逆操作并重锁、切半透时看不到内部榫槽咬合、或重置后不能重玩任一成立。

### Criterion 3: 双色拼木、槽线和铜件形态层次清楚 (key: form_two_wood_joinery, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截盒闭合、暗屉弹出和半透三态，看双色木片与铜钥匙的轮廓层次；木种、拼花自由。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 双色拼木、槽线和铜件形态层次清楚，形成统一工艺风格。

Score 0.5: 双木色可区分，榫缝或暗屉细部表现单薄。

Score 0.0: 已呈现的木片、屉及五金形态无区别，表面处理凌乱。

### Criterion 4: 合盒纹理、铜件和内部槽片在各自展示态有清楚明暗主次 (key: wood_slot_and_xray_contrast, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：在闭合六面与半透明图中观察前后卡榫关系的色光与画面对比，功能是否可见/实现归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 合盒纹理、铜件和内部槽片在各自展示态有清楚明暗主次。

Score 0.5: 大部分能读，部分榫槽与背景/相邻层色光太接近。

Score 0.0: 常用视图中的木缝和半透结构被过暗、过曝或过密构图遮没。

### Criterion 5: 盒体各面和滑片严合 (key: wood_panel_fit, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：检查闭盒外壳六面和屉槽、开盒铜钥匙承托，留相邻接缝近景。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 盒体各面和滑片严合，暗屉、铜件与槽深协调，闭锁与打开端点结构自洽。

Score 0.5: 核心接缝整体贴合，局部滑动条或盖在静止时轻微错位。

Score 0.0: 盒板严重离位，滑片和榫槽尺度明显不合或钥匙与暗屉脱节。

### Criterion 6: 内部外部前后层次清楚 (key: slider_and_xray_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录两次滑片变位和顶盖弹屉，观察榫槽接触、透明层次与运动中无遮挡异常；卡榫逻辑由题意判。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 内部外部前后层次清楚，滑片、顶盖和暗屉合理错开，无明显穿插。

Score 0.5: 主要运动稳定，半透局部有短时错层或叠面。

Score 0.0: 运动时贴面大量闪烁，或滑片频繁穿过底板和其它木件。

### Criterion 7: 可主动找到操作位置 (key: box_actions_and_xray_discovery, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：不看源码找到转视图、滑片方向、半透明与重置入口，记录操作反馈。提示可在盒面或界面，攻略非必需。

Score 1.0: 可主动找到操作位置，推动、顶回、取钥匙、重置与半透明都有可明辨的反馈。

Score 0.5: 主动作可完成，局部的滑动方向或当前透视状态提示较弱。

Score 0.0: 可用滑片难定位，且重置或半透入口及当前状态读不清。

### Criterion 8: 离线资源完整 (key: joinery_offline_repeated_play, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。断网后从半透拖滑片再回常态，重置并继续开盒，记录资源面板与画面是否稳定。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 离线资源完整，操作复杂组合、透明切换和重置均连贯。

Score 0.5: 能离线重玩，半透切回与多片组合时偶有可见停顿。

Score 0.0: 外网依赖造成关键显示缺失，或滑动作连续长停妨碍解谜。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_043_sliding_puzzle_box

## Skills

## Env

## Warmup
