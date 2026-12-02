---
id: 07_Website_Generation_task_092_mechanical_switch_board
name: 桌面机械解压开关板
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 桌面玩具与机械／机械开关解压板
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 桌面机械解压开关板

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一块斜摆在桌上的胡桃木金属解压开关板，能多角度把玩。板上要有带红保护盖的主开关、档位旋钮、推杆、指针表盘、指示灯和按键滚轮计数器。得先掀盖通电才能联动表针灯光并按压进位，关电或总复位时全部回位。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 板上题定器件完整 (key: protected_panel_and_sightlines, primary: intent, secondary: mechanism_morph_and_character, weight: 0.18)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一块斜摆在桌上的胡桃木金属解压开关板，能多角度把玩。板上要有带红保护盖的主开关、档位旋钮、推杆、指针表盘、指示灯和按键滚轮计数器。得先掀盖通电

操作与观察：从关电首屏截图，换到另一主要观察面查桌面斜置、红盖和主开关、旋钮、推杆、指针表、灯、按键滚轮计数器；对照掀盖前拨开关和掀盖后拨开关。

Score 1.0: 板上题定器件完整，具有多角度观察能力，未开红盖不通电，开盖后可拨通。

Score 0.5: 斜置板和全部器件可见，可换角度且红盖确实门控通电；某些器件的前后关系需侧视确认。

Score 0.0: 缺斜摆于桌面的胡桃木与金属主题立体开关板，任一题定装置缺失、不能切换观赏角，或未掀红盖也可通电/掀盖仍不能通电。

### Criterion 2: 通电顺序自洽 (key: powered_inputs_carry_and_reset, primary: intent, secondary: mechanism_morph_and_character, weight: 0.22)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：得先掀盖通电才能联动表针灯光并按压进位，关电或总复位时全部回位。

操作与观察：先断电试旋钮、推杆和计数，拍表针、灯与滚轮是否联动。通电后逐一操作，改变旋钮档位和推杆位置后录对应反应；连续按键越过一处十进位，例如 09→10；最后用关电或总复位，核对各有状态器件恢复。精确表值、档位数和局部正常浮动方式不限。

Score 1.0: 通电顺序自洽，旋钮与推杆调整对应表针及灯光，按键滚轮如实逢十进位，关电或总复位使各仪表与状态回位。

Score 0.5: 断电门控、通电后各项联动、滚轮进位及至少一种回位均成立，但某处进位或回位过渡短促而需连续录像辨识。

Score 0.0: 未通电也联动指针、灯或计数；通电后表针、灯或计数任一不能联动、旋钮或推杆任一完全无作用、滚轮无法正确进位，或关电与总复位均无法使表针、指示灯与滚轮计数器等状态完整回位。

### Criterion 3: 胡桃木板与金属件的纹理或形面各有层次 (key: form_walnut_metal_panel, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截斜面总览和掀盖后局部，比较胡桃木、金属、红保护盖、表盘和滚轮轮廓层次；不定型号、刻度或字样。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 胡桃木板与金属件的纹理或形面各有层次，主开关与仪表具有统一造型。

Score 0.5: 木与金属材料区分基本成立，但表框、滚轮或拨控部件轮廓较薄。

Score 0.0: 板面、五金和表的表现近似无区分素色块，操作件缺少造型处理。

### Criterion 4: 灯点、红盖与金属刻度在木底色上层次清楚 (key: panel_pointer_light_contrast, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：在通断电两态截面板，观察红盖、灯点与表针在木面上的明暗取景；指针和灯的联动是否发生归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 灯点、红盖与金属刻度在木底色上层次清楚，视线可移到正在操作的局部。

Score 0.5: 主要仪表可辨，个别亮点或表盘阴影局部干扰观察。

Score 0.0: 指示灯溢亮淹没表面或暗部大片糊住，表针和灯点都难区分。

### Criterion 5: 角度支撑明确 (key: panel_hardware_seating, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：静置拍斜底、主开关轴、推杆滑槽、表框和滚轮槽的侧向位置。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 角度支撑明确，座面、旋钮、推杆槽和滚轮窗的装配在各可达视面成立。

Score 0.5: 主要件贴合并合理支撑，个别底角、孔边稍有缝或歪斜。

Score 0.0: 板体与桌面脱节，或推杆和表壳大幅陷板、悬空。

### Criterion 6: 盖、推杆和滚轮具有可信的移动范围 (key: guard_dial_and_counter_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录开红盖、拨主开、推杆及滚轮进位，留活动件与面板间隙和重叠边缘。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 盖、推杆和滚轮具有可信的移动范围，各面遮挡顺序连贯，无明显穿插。

Score 0.5: 常见路径稳定，个别盖铰、滚轮数字边有短时错层。

Score 0.0: 盖、旋钮轴或滚轮运动时大面积穿板、闪烁或消失。

### Criterion 7: 可顺序发现各控件 (key: power_guard_and_counter_feedback, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：检查掀盖/拨主开、旋钮推杆、计数、回位入口，录未通电时的操作反馈及数轮清晰度。场景主控和有清楚指代的界面均可，规则归题意。

Score 1.0: 可顺序发现各控件，通电、计数和回位有可读反馈，视角观察不抢占正常输入。

Score 0.5: 可按正常路径操作，反馈可辨但当前通电或进位显示不够醒目。

Score 0.0: 未通电与已通电的操作状态难分，触点重叠或数轮大面积读不到。

### Criterion 8: 离线资源稳定 (key: fidget_panel_local_response, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。冷启后连续开盖、拨动两类控件并数次过十，记录画面及资源请求；可选机械声须支持点击激活，摄像头交互须有鼠标或触控路径。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 离线资源稳定，连续按压、推杆及回位响应自然。

Score 0.5: 大体离线可玩，联动灯光和滚轮同时响应时偶有纹理等待或卡顿。

Score 0.0: 依赖外链或连续操纵时反复长停顿，妨碍解压把玩。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_092_mechanical_switch_board

## Skills

## Env

## Warmup
