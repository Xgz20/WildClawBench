---
id: 07_Website_Generation_task_081_suspended_balance_mobile
name: 多层悬吊天平调平器
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／多层天平调平
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 多层悬吊天平调平器

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一个立体多层悬吊天平调平小游戏。装置由三级嵌套悬吊的平衡横杆组成，每根横杆左右各标有 4 格等距刻度挂钩，其中两处悬臂已预置不可取下的固定配重（分别为 3g 和 4g）使装置初始倾斜，支持自由旋转视角观察。一旁备有 5 个标明克数的几何砝码挂坠（1g、2g、3g、4g、6g），可挂到任意空挂钩或随时取下重挂。每次挂取后，下级子天平与顶层主梁都会按重量和力臂实时倾斜摆动并慢慢晃稳；将全部 5 个砝码挂上且三级横杆同时调平并锁定即判过关，并支持一键重置。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 三级装置、各侧四等距钩及固定 3g/4g 引起的初始倾斜可以核对 (key: tiered_beams_and_placeable_weights, primary: intent, secondary: physics_and_rule_resolution, weight: 0.18)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：装置由三级嵌套悬吊的平衡横杆组成，每根横杆左右各标有 4 格等距刻度挂钩，其中两处悬臂已预置不可取下的固定配重（分别为 3g 和 4g）使装置初始倾斜，支持自由旋转视角观察。一旁备有 5 个标明克数的几何砝码挂坠（1g、2g、3g、4g、6g），可挂到任意空挂钩或随时取下重挂。

操作与观察：初始多角度清点三级悬挂、每梁两端各四等距钩、固定 3g/4g、倾斜状态及五枚标重活动砝码。尝试拔固定配重，应保持原位；在不同层的空钩挂、取、改挂，录变更。点选挂入与拖放可。

Score 1.0: 三级装置、各侧四等距钩及固定 3g/4g 引起的初始倾斜可以核对；五枚活动砝码准确标明 1g、2g、3g、4g、6g，固定配重不可取，转动视角后可在任意空钩稳定挂入、取回与改挂。

Score 0.5: 三级、各侧四等距钩、固定 3g/4g、初始倾斜和五枚准确标重的 1g/2g/3g/4g/6g 砝码齐备，可自由绕看、挂任意空钩并取下改挂，个别换挂过程短时显示旧占位，随后仍能正确核对。通过合理换角操作挂钩可给满档。

Score 0.0: 级数、每侧四格等距钩、固定 3g 与 4g 配重或初始倾斜任一不成立，可移动的 1g、2g、3g、4g、6g 标重砝码任一缺失或标错，不能自由绕看，固定配重可取下，或存在空挂钩无法挂、取与改挂。

### Criterion 2: 挂取导致与重量、力臂相符的各层反应 (key: moment_coupling_and_balanced_victory, primary: intent, secondary: physics_and_rule_resolution, weight: 0.22)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：每次挂取后，下级子天平与顶层主梁都会按重量和力臂实时倾斜摆动并慢慢晃稳；将全部 5 个砝码挂上且三级横杆同时调平并锁定即判过关，并支持一键重置。

操作与观察：在同梁同侧分别近、远挂同一砝码，或同点更重作对照，逐帧看下层与祖先梁的受力变化、摆动与晃稳。分别验证少于五件、五件但一层倾斜均不过关；全部用上且三级水平时观察锁定，再比较重置前后。

Score 1.0: 挂取导致与重量、力臂相符的各层反应，逐步晃稳；五件齐且各层同时平衡才锁定过关；重置使活动件归位并恢复固定重物引起的倾斜。

Score 0.5: 重量与力臂、上下层联动和晃稳均能观察，双条件锁定、通过及重置成立；在摆动阶段前后角度或阻尼变化局部欠连贯。

Score 0.0: 挂取无重量/力臂影响，子梁到主梁不联动，缺少摆动晃稳，有缺件/有倾层误通过或全挂调平不锁定过关，或不能一键重置。

### Criterion 3: 构件的形态和材质区分清楚 (key: mobile_beam_and_weight_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：从同角度对比空梁和多层挂重，比较横梁、钩与各砝码的轮廓、材料及节奏；不要求特定金属和外形。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 构件的形态和材质区分清楚，嵌套梁及砝码轮廓协调。

Score 0.5: 装置与砝码视觉可区分，挂钩或砝码构型变化较单调。

Score 0.0: 已有砝码、挂钩、横梁外观相互混同，结构失去形态层次。

### Criterion 4: 不同倾角下各级轮廓和砝码色面易读 (key: tier_balance_silhouette, primary: visual, secondary: composition_and_clarity, weight: 0.13)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截一张大幅倾斜与一张调平状态，观察层级读图、挂点颜色和背景明暗，不重计是否调平达标。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 不同倾角下各级轮廓和砝码色面易读，画面主次清楚并支持判读哪个梁在歪。

Score 0.5: 主梁和子梁总体可辨，个别视面层次或轮廓对比较弱。

Score 0.0: 主要各级轮廓大面积淹没，挂钩或砝码从背景中无法分辨。

### Criterion 5: 父子挂点和支撑关系明确 (key: suspension_hooks_and_weight_contact, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在正常侧视截梁轴与父层悬点、等距挂钩和砝码吊环接触，只看装配和比例。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 父子挂点和支撑关系明确，各钩位及砝码吊环相接，零件尺度合理。

Score 0.5: 悬吊关系可信，个别环和钩接合处有轻微错位。

Score 0.0: 多级梁明显断开，吊坠大面积浮空或陷入横杆。

### Criterion 6: 无论晃动或静止 (key: swing_occlusion_over_tiers, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录相邻层摆动和晃稳，在能看清前后横杆的视角取证，观察吊件穿插、重面或错序。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 无论晃动或静止，层级间遮挡与空间间隔清楚，无妨碍观察的几何伪影。

Score 0.5: 多数角度空间稳定，摆幅较大时少量挂件局部闪面。

Score 0.0: 摆动引起大面积穿插、缺面或层序错位。

### Criterion 7: 标重及目标钩清晰 (key: weight_hook_selection_ui, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从相似重量和邻接挂点选、挂、取下再挂，检查克数、选中/挂放反馈和重置读数。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 标重及目标钩清晰，挂取和替换操作好找，锁定及重置适当反馈。

Score 0.5: 可挂取，个别砝码标签、空钩反馈或锁定/重置提示读起来费力。

Score 0.0: 已有挂取入口或空钩提示难辨，克数与交互反馈严重挡住。

### Criterion 8: 离线资源完整 (key: tiered_mobile_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线连续挂取多级砝码，转观察角后重置，记录加载错误和摆动中持续响应。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 离线资源完整，连续挂取和摆动、转视面、重置运行稳定。

Score 0.5: 可完成调平，连续挂取或全梁运动时有可感卡顿。

Score 0.0: 可见天平但挂取或三层摆动反复冻结妨碍交互。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_081_suspended_balance_mobile

## Skills

## Env

## Warmup
