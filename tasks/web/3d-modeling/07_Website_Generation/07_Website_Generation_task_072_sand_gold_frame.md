---
id: 07_Website_Generation_task_072_sand_gold_frame
name: 流沙金箔动态画框礼盒
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／流沙金箔相框
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 流沙金箔动态画框礼盒

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请制作一件置于深木展托上的立体流沙金箔艺术画框礼盒，可自由环绕欣赏透明双层玻璃框与内部流动的彩沙。框内封存着青金蓝、琥珀金与珠光白三色细沙和透明悬浮气泡层，底部刻着“山海长明”铭牌。支持一键将画框 180° 上下翻转或手动左右微倾，看着彩沙受重力缓慢穿过气泡间隙层层落成起伏山峦与云海；可调节气泡层疏密改变落沙快慢，还能在“青绿山水”“落日金沙”“极夜星砂”三套配色与柔和背光/暗场侧光两种照明间切换。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 立体展托及双层框、框内三色沙和气泡层都可换角观察 (key: glass_sand_subject, primary: intent, secondary: subject_and_content_presentation, weight: 0.16)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：请制作一件置于深木展托上的立体流沙金箔艺术画框礼盒，可自由环绕欣赏透明双层玻璃框与内部流动的彩沙。框内封存着青金蓝、琥珀金与珠光白三色细沙和透明悬浮气泡层，底部刻着“山海长明”铭牌。

操作与观察：默认与绕看侧面分别拍照，核对深木展托、双层透明玻璃夹框、三色细沙、悬浮气泡层和“山海长明”铭牌。

Score 1.0: 立体展托及双层框、框内三色沙和气泡层都可换角观察，铭牌准确可读。

Score 0.5: 有环绕能力且指定主体和铭牌齐全，部分侧面显示深度较浅但可辨别双层夹框。

Score 0.0: 不能自由环绕，或展托、双层玻璃、三色细沙、气泡层、正确铭牌任一缺失。

### Criterion 2: 一键上下翻转和手动左右微倾各有明确的重力落沙结果 (key: sand_motion_and_scenes, primary: intent, secondary: particles_and_optical_effects, weight: 0.24)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：支持一键将画框 180° 上下翻转或手动左右微倾，看着彩沙受重力缓慢穿过气泡间隙层层落成起伏山峦与云海；可调节气泡层疏密改变落沙快慢，还能在“青绿山水”“落日金沙”“极夜星砂”三套配色与柔和背光/暗场侧光两种照明间切换。

操作与观察：从静置截基线。一键将整个画框上下翻转 180°，录旧沉积翻到上方并穿过气泡重新下落；回到可操作姿态后手动左右微倾（拖拽、滑块或可控按钮均可），记录左右斜角对落点和山峦、云海沉积的影响。以相同翻转或微倾条件做疏、密对照，逐一截三套命名配色与两种照明。

Score 1.0: 一键上下翻转和手动左右微倾各有明确的重力落沙结果，彩沙可见穿过气泡后堆起山峦与云海；疏密调速、三套配色与两种照明均可直接核实。

Score 0.5: 一键翻转和手动左右微倾都能改变落沙轨迹与沉积，气泡疏密改变落沙快慢，三套配色和两照明可区分，但某处山峦、云海形状或速度差别较细微。

Score 0.0: 一键 180° 上下翻转或手动左右微倾任一无法操作，或其中任一不能驱动重力落沙，或沙不穿过气泡并堆出山峦与云海、密度不改变落沙快慢、缺任一题述配色或照明。

### Criterion 3: 展托托衬画框 (key: frame_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：用正面和侧面截图观察外框线条、展托外观及画框内山形轮廓。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 展托托衬画框，内侧层理与外框造型统一，山形节奏清楚。

Score 0.5: 框、展托及山形有基本层次，细沙轮廓略单薄。

Score 0.0: 外框、展托和山形的形色杂乱，整体造型不协调。

### Criterion 4: 两照明下均有清楚的色光层次 (key: sand_and_glass_lighting, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：同一方向比对背光和侧光下玻璃、细沙和金箔观感，检查亮部是否吞没层理。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 两照明下均有清楚的色光层次，能突出各套配色的细沙与玻璃观感。

Score 0.5: 色彩自洽，某种照明下边缘高光或沙层反差较平。

Score 0.0: 表面泛白或过暗，已有的细沙层理大面积看不清。

### Criterion 5: 画框与沙景取景突出 (key: frame_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截展托全景、微倾及一键翻转的正常视图，观察边框、沙景与铭牌的占幅。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 画框与沙景取景突出，转动时仍保留足够观察范围。

Score 0.5: 展托、框和沙景可见，转动时边距略紧。

Score 0.0: 框或主要沙景在常用视图严重裁切。

### Criterion 6: 展托、框体和夹层比例稳定 (key: glass_and_mount_proportions, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：绕侧面查看两层玻璃间隙、框四周及展托持架，录像记录转动期间的支承位置。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 展托、框体和夹层比例稳定，边沿和安装位置可信。

Score 0.5: 整体衔接可信，局部角端或夹层间隙比例略歪。

Score 0.0: 玻璃明显脱框、展托严重错位或框的主要结构彼此脱开。

### Criterion 7: 细沙和气泡在夹层内的前后遮挡稳定 (key: sand_containment, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：在翻转和微倾过程中记录玻璃透视、气泡遮挡和沙粒靠边处，检查严重穿出、漏面、闪烁。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 细沙和气泡在夹层内的前后遮挡稳定，无影响阅读的穿插。

Score 0.5: 过程大体稳定，框边局部有少量重面或穿出。

Score 0.0: 沙大量穿出玻璃或夹层呈严重错误的前后遮挡。

### Criterion 8: 入口、操作目标与当前状态容易辨认 (key: sand_control_discovery, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找一键翻转、手动微倾、气泡疏密、配色和照明入口，查标签在背光和暗场能否辨读。

Score 1.0: 入口、操作目标与当前状态容易辨认，视角与框体操作易区分。

Score 0.5: 可照常操作，个别状态或拖动方向提示偏弱。

Score 0.0: 已完成的操作难发现或难区分当前配色、照明。

### Criterion 9: 连续落沙和换照明时运行稳定 (key: sand_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。在落沙过程中连续操作气泡、照明和环绕，记录沙最密时的响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 连续落沙和换照明时运行稳定，正常响应输入。

Score 0.5: 可看落沙和改设置，密集落沙时有短时顿挫。

Score 0.0: 画框仍显示，但资源错误或卡死反复阻断观察。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_072_sand_gold_frame

## Skills

## Env

## Warmup
