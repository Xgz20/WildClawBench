---
id: 07_Website_Generation_task_068_lantern_shadow_theater
name: 元宵走马灯投影光影台
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／走马灯投影
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 元宵走马灯投影光影台

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请制作一盏悬在暗夜展台中央的立体元宵走马灯，可自由环绕观察灯笼骨架、透光纱面与周围环绕的浅色投影屏风。灯笼内圈刻有奔马、游鱼、飞燕三组剪纸剪影，点亮灯芯后暖光会由内向外把剪影清晰投射到外圈纱面和周围屏风上，并随热气上升带动内圈持续旋转，让影子在屏风上循环追逐。支持在“朱红宫灯”“青花瓷蓝”“琥珀金暖”三种光色间切换，自由调节旋转快慢与暂停定格，还可点击拨动灯笼下方的丝穗让灯身轻晃并联动投影光影随之摇曳。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 立体走马灯悬于暗夜展台中央 (key: lantern_projection, primary: intent, secondary: particles_and_optical_effects, weight: 0.16)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：请制作一盏悬在暗夜展台中央的立体元宵走马灯，可自由环绕观察灯笼骨架、透光纱面与周围环绕的浅色投影屏风。灯笼内圈刻有奔马、游鱼、飞燕三组剪纸剪影，点亮灯芯后暖光会由内向外把剪影清晰投射到外圈纱面和周围屏风上，并随热气上升带动内圈持续旋转，让影子在屏风上循环追逐。

操作与观察：首屏与侧面截图核对暗夜展台中央悬挂的立体元宵走马灯、骨架、透光纱和周围浅色屏风；若有点灯或熄灯入口，固定机位对照两种状态。无论是默认点亮或用户点亮，都录奔马、游鱼、飞燕先后出现在外纱和屏风及内圈带动影子循环。悬挂呈现和投影技术不限。

Score 1.0: 立体走马灯悬于暗夜展台中央，环绕可核对内外结构；点灯后内圈带动三组暖光剪影在外纱、浅屏上清楚循环，接受动态映射或实时投影。

Score 0.5: 灯中央悬在暗夜展台，指定结构、环绕、三种剪影和两个接影区域都成立，内圈转动和影子循环可验证，但一处投影轮廓偏浅。

Score 0.0: 暗夜展台中央的悬挂灯主体不成立，或无立体灯笼骨架、透光纱或浅屏风，或不能自由环绕，或缺任一剪影，或灯芯点亮后无法看到内圈旋转带来的纱、屏两处循环投影。

### Criterion 2: 三种光色易辨 (key: lantern_modes_and_tassel, primary: intent, secondary: environment_and_state_switching, weight: 0.24)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：支持在“朱红宫灯”“青花瓷蓝”“琥珀金暖”三种光色间切换，自由调节旋转快慢与暂停定格，还可点击拨动灯笼下方的丝穗让灯身轻晃并联动投影光影随之摇曳。

操作与观察：同机位依序截三种命名灯色，分别录快慢状态，再暂停观察剪影是否停在原位。固定灯色与转动设定，点击下方丝穗，录像对照灯体位姿和外纱、外屏两处投影各自是否随之摆动，可用同步投影映射。

Score 1.0: 三种光色易辨，调速和定格结果清楚，拨丝穗时灯身与外纱、外屏投影都有同步可见的轻晃。

Score 0.5: 三色、调速、暂停成立，灯身轻晃与两处投影摇曳均可验证，但快慢差别不大或一处摆幅较小。

Score 0.0: 任一指定光色缺失，或无法调速或暂停定格，或点击丝穗不能引起灯身轻晃，或纱面、屏风投影任一无相应摇曳。

### Criterion 3: 灯架、纱面、剪纸与丝穗造型呼应 (key: palace_lantern_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截灯笼侧面、丝穗和内圈一个剪纸，观察边框、剪纸轮廓及纱的材质组织。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 灯架、纱面、剪纸与丝穗造型呼应，剪影的疏密与线条有辨识度。

Score 0.5: 灯骨和纱有结构感，剪纸细节或丝穗造型较单薄。

Score 0.0: 已有的骨架、纱或剪纸轮廓杂乱，造型语言互相打架。

### Criterion 4: 暗台、灯身与屏面在各色中分级清楚 (key: lantern_exposure, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：对比三种光色下内灯、浅屏和展台暗处，检查高光与色彩过渡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 暗台、灯身与屏面在各色中分级清楚，光衰自然且轮廓可读。

Score 0.5: 总体光色有层次，某一模式局部溢亮。

Score 0.0: 纱或屏大片过曝、灯身被压黑，场景无法分出层次。

### Criterion 5: 构图与画面清晰度 (key: projection_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：拍默认机位及正常绕到侧面时的屏风和灯笼，查看取景是否照顾两处投影区域。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 灯笼是焦点，纱面和外围屏风都有清楚的观看空间。

Score 0.5: 灯和投影同场可读，个别视图裁切略紧。

Score 0.0: 主要投影区或灯笼被构图切去大半。

### Criterion 6: 悬挂与围屏用途明确 (key: suspension_and_screen, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：绕看灯笼悬挂点、丝穗下垂以及屏风在展台的落点。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 悬挂与围屏用途明确，比例和连接关系稳定。

Score 0.5: 主体位置可信，少数接点间距异常。

Score 0.0: 灯身脱离悬挂支承而漂浮、丝穗脱节、屏风悬空离台，或结构明显错接。

### Criterion 7: 内外圈、丝穗和屏面的遮挡关系始终可信 (key: lantern_motion_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：在转内圈、拨丝穗和绕看时录相交区域，检查内骨、外纱、穗子与屏面的前后遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 内外圈、丝穗和屏面的遮挡关系始终可信。

Score 0.5: 整体空间稳定，局部布面或边框偶有轻微重叠。

Score 0.0: 主要部件反复严重穿插、屏面闪烁或有明显露空。

### Criterion 8: 入口可达与界面可读 (key: lantern_controls, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找点灯（若有）、三色、调速暂停、拨穗和环绕入口；观察亮灯后高亮区域中的选中与暂停反馈。

Score 1.0: 入口易区分，切换和定格反馈明确，拨穗与旋转视角输入有清楚边界。

Score 0.5: 核心入口可找，某个光色或暂停提示不清。

Score 0.0: 已实现键位难以定位或环绕常误触丝穗。

### Criterion 9: 投影、切换与输入均在离线条件下稳定响应 (key: lantern_local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。点亮后切灯色、调速和拨穗同时观察多处投影，记录交互是否停滞。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 投影、切换与输入均在离线条件下稳定响应。

Score 0.5: 投影仍可体验，复杂状态下短暂顿挫。

Score 0.0: 页面显示但投影场景频繁冻结或运行错误阻断操作。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_068_lantern_shadow_theater

## Skills

## Env

## Warmup
