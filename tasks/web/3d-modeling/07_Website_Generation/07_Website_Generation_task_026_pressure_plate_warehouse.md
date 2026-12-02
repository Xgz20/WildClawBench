---
id: 07_Website_Generation_task_026_pressure_plate_warehouse
name: 立体压力板推箱仓库
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 轻量小游戏与趣味物理／压力板推箱谜题
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 立体压力板推箱仓库

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一个立体仓库推箱关卡，包含上下双层高台、连接斜坡和一座可升降断桥。用方向键或点击按钮操控小搬运车在方格里推箱，把重箱推上红色压力板就能升起断桥连通通路，移开则断桥收回。场内共 3 个货箱和 3 个发光绿色装卸位，全部归位即弹出过关提示；若货箱推死在角落也要给出卡死提示。请支持自由旋转视角看清高低落差，并配齐步数统计、“撤销一步”和“重置本关”按钮。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 可用方向键或屏幕点击按钮逐格推箱上坡 (key: warehouse_movement_and_bridge, primary: intent, secondary: physics_and_rule_resolution, weight: 0.18)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：包含上下双层高台、连接斜坡和一座可升降断桥。用方向键或点击按钮操控小搬运车在方格里推箱，把重箱推上红色压力板就能升起断桥连通通路，移开则断桥收回。

操作与观察：从初始方格辨认两层高台、斜坡、断桥、红板和搬运车。用方向键或屏幕点击按钮任选一种沿斜坡推行，先对空板试断口，再将可压板的箱子推上去并走过新通路，随后挪离再尝试同一路径；连续录下桥面与车的位置。任选货箱或指定重箱均可。

Score 1.0: 可用方向键或屏幕点击按钮逐格推箱上坡；压板后桥体升起接通，移开后收回且断口不可再穿过。

Score 0.5: 双层、坡、桥、板和小车推箱齐备，方向键或屏幕点击按钮可用，压板通行及撤箱收桥都可验证，但移板前后桥与通行的切换偶有短时不同步，等到状态稳定仍符合规则。

Score 0.0: 立体高差、坡、断桥、红板或小车推箱缺失，方向键与可点击按钮均不能驱动小车，或空板、压板、撤箱时任一通行结果与桥状态不符。

### Criterion 2: 部分归位不提前结束 (key: loads_and_round_management, primary: intent, secondary: physics_and_rule_resolution, weight: 0.16)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：场内共 3 个货箱和 3 个发光绿色装卸位，全部归位即弹出过关提示；若货箱推死在角落也要给出卡死提示。

操作与观察：分别从新局走两条路线：先把一箱推到确实无解的角落验证卡死，再把三个箱逐个送到绿色装卸位；录下少一箱、最后一箱就位以及推死的提示。

Score 1.0: 部分归位不提前结束，最后一个就位时明确通关；推入无解角落时准确告知卡死，可解位置不冒报。

Score 0.5: 三箱三位、只在全归位才通关、推死角落提示都成立，但个别特殊死角漏报或局内错误提示需恢复后消失。

Score 0.0: 三个箱或三个绿色装卸位不齐，卡死无提示，少于三箱提前通关，或全归位仍不提示。

### Criterion 3: 可自由转至主要视面 (key: camera_undo_and_count, primary: intent, secondary: physics_and_rule_resolution, weight: 0.06)

验收分类：题意与核心体验／物理仿真与规则判定

操作与观察：从双层高台近侧转到另一侧，保存能说明落差的截图；读起始计数，推箱压板后撤销一步，对照车、箱和桥状态及计步，再重置比对初局。

Score 1.0: 可自由转至主要视面，计步按有效移动更新；单步撤销恢复该步影响的车、箱、桥与步数，“重置本关”恢复初局。

Score 0.5: 四项中有三项达到基本功能，或四项均可用但局部回退有误，例如压力板状态未跟随撤销。

Score 0.0: 旋转、计步、单步撤销、重置中只有至多两项可用。

### Criterion 4: 小车、货箱与台体在轮廓、局部表面或细节尺度上有清楚的用途差异 (key: warehouse_fixture_design, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：比较初始全景与斜坡侧视，观察装卸区、货箱表面、小车和工业构件的造型是否有足够层次表现用途。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 小车、货箱与台体在轮廓、局部表面或细节尺度上有清楚的用途差异，风格统一。

Score 0.5: 搬运车与货箱有造型区分，平台面和边缘过于单调，装卸区缺少视觉组织。

Score 0.0: 表面和轮廓无区分，已存在的箱件、搬运车和建筑构件外观近乎混同。

### Criterion 5: 主要视角里高台和低台走势明了 (key: warehouse_playfield_readability, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：在观察高低两层时分别取全图，比较同一层网格边线、红板、绿位与货箱的色彩和亮度对比。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 主要视角里高台和低台走势明了，红板与绿位从地面中清晰分离，发光保留边界。

Score 0.5: 可辨大部分方格与信号，边缘或背光角度局部色块粘连。

Score 0.0: 地格和目标信号大片淹没于背景或光溢出，画面深浅难分。

### Criterion 6: 斜坡首尾与相应台面衔接 (key: ramp_and_deck_joints, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：停在坡脚、坡顶及架起的桥端拍侧面，检查坡和台体、桥端与道路是否对齐及道具接地；这里只看几何衔接，通行规则归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 斜坡首尾与相应台面衔接，桥端落位与路面对应，箱车放置有明确支撑。

Score 0.5: 主路线看起来接通，局部接缝或箱车接地略有偏差。

Score 0.0: 坡与高台间有明显离缝或桥端与道路错开，大量货件陷地或悬空。

### Criterion 7: 上下层遮挡有序 (key: warehouse_depth_and_clipping, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：转到能同时看见上下高台的斜侧角，录制推箱过坡及桥体升降，观察低台沿、桥轴和上层地板的遮挡或几何穿插。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 上下层遮挡有序，桥和斜坡附近运动前后几何稳定，合理视角限位可接受。

Score 0.5: 高低关系大体稳定，桥轴或坡沿局部短暂闪面。

Score 0.0: 上层板或桥机构大面积穿插变形或闪面，遮挡错层令道路空间失真。

### Criterion 8: 移动提示明白 (key: warehouse_actions_and_hud, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：在未移动与压板后查看方向输入提示、当前步数、卡死/过关信息和撤销、重置触点；保存实际游玩画面。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。 核对“撤销一步”和“重置本关”的中文按钮标识及步数读数，功能结果由题意项核验。

Score 1.0: 移动提示明白，撤销和重置意义清楚，计步和局况反馈均可读。

Score 0.5: 可操作已有入口，但步数或异常提示对比偏弱，撤销与重置标签易混。

Score 0.0: 文字或控件密集重叠，已有方向、撤销与重置入口难以识别，状态提示读不到。

### Criterion 9: 仓库及资源离线完整加载 (key: warehouse_local_play, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在约定环境进入仓库并操作推箱上坡、撤销和连续转视角，记录因资源错误或帧停顿导致的体验影响。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 仓库及资源离线完整加载，连续操作不受加载错误和明显停顿干扰。

Score 0.5: 流程可体验，连续推箱、桥体运动或视角转动偶有明显顿挫。

Score 0.0: 页面可进入但局部加载问题或长时间冻结严重妨碍推箱。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_026_pressure_plate_warehouse

## Skills

## Env

## Warmup
