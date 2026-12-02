---
id: 07_Website_Generation_task_060_hourglass_worlds
name: 沙漏双界微缩沙盘
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／沙漏双界沙盘
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 沙漏双界微缩沙盘

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

能做一个黄铜支架托起的立体双腔玻璃沙漏吗？上腔是古堡废墟，下腔是绿洲神殿和沙轮机关。能调细沙流速，看着上腔退沙露出阶梯与石碑，下腔落沙堆高并冲转沙轮点亮神殿符文，流完还能一键翻转把两界状态颠倒过来。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 两腔景物、沙流方向和场景层次明确 (key: hourglass_worlds_and_flow, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：能做一个黄铜支架托起的立体双腔玻璃沙漏吗？上腔是古堡废墟，下腔是绿洲神殿和沙轮机关。能调细沙流速，看着上腔退沙露出阶梯与石碑，下腔落沙堆高并冲转沙轮点亮神殿符文

操作与观察：截初始双腔，从相近沙量取慢、快两种流速的一段，记录上腔露的阶梯和石碑、下腔堆高、轮转与符文。落沙前后对照，查沙源与机关在同一过程。

Score 1.0: 两腔景物、沙流方向和场景层次明确，调速肉眼可见，上退和下积连续带动阶碑显露、轮转和符文亮起。

Score 0.5: 双腔、调速和退沙显露结构、下腔堆沙转轮亮符均成立，但只露出阶梯或石碑其中一件，或个别变化较弱但可辨。

Score 0.0: 缺黄铜支架、双腔玻璃沙漏、上腔古堡废墟或下腔绿洲神殿、沙轮，或流速不能调；退沙未显露任何原被遮埋的建筑结构，或下腔无堆沙、沙轮不转或符文不亮。

### Criterion 2: 一键翻转后两界位置或等效的退/堆沙关系明确对调 (key: invert_two_chambers, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：流完还能一键翻转把两界状态颠倒过来

操作与观察：先录沙流完时的两腔及沙堆，点一次翻转，继续录像至两界的反向退/堆沙过程。可整体倒置或翻转后进入反向循环；也可允许提前翻。

Score 1.0: 一键翻转后两界位置或等效的退/堆沙关系明确对调，反向重启的沙流清楚可证。

Score 0.5: 流完可翻且反向状态和沙流成立，但翻转和回流衔接较跳。

Score 0.0: 流完后无可用翻转操作，或翻转只改镜头、两腔沙流和世界状态未实际颠倒。

### Criterion 3: 支架、腔体与双景有各自的材质/形面表现 (key: sandglass_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：在支架与腔内废墟、神殿区域分别取图，比较黄铜/玻璃和不同建筑的造型语言。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 支架、腔体与双景有各自的材质/形面表现，微缩尺度统一。

Score 0.5: 沙漏整体风格协调，个别支脚或建筑边缘细节少。

Score 0.0: 支架与建筑画风割裂，神殿和废墟形面近似无细节块体。

### Criterion 4: 玻璃轮廓、沙层和亮符在两腔均清楚 (key: glass_sand_and_runes_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：比较落沙中和符文亮起后，观察腔壁透光、沙色、轮和符文的层次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 玻璃轮廓、沙层和亮符在两腔均清楚，有适合题材的明暗主次。

Score 0.5: 基本可辨，双腔亮度或沙色与建筑有一处混淆。

Score 0.0: 玻璃反射或符文太亮，淹没大半腔内景物。

### Criterion 5: 双腔取景完整 (key: double_chamber_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截初态和翻转过后两景，核双腔、支架和瓶颈取景。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 双腔取景完整，视线能沿瓶颈从退沙腔读到堆沙腔。

Score 0.5: 两腔可见，腰颈和下腔略拥挤。

Score 0.0: 任一腔、腰颈或支架关键支点严重超出画面，或控件遮住双景。

### Criterion 6: 腔颈与支架接合自然 (key: hourglass_support, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：查支架承托、腔体接合、沙轮相对落沙和神殿基座位置。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 腔颈与支架接合自然，阶碑、神殿与沙轮的相对尺度可信。

Score 0.5: 结构大体连贯，小部件略悬或嵌入。

Score 0.0: 支架不承托器身、腔颈严重脱离或沙轮无有效安装。

### Criterion 7: 落沙和翻转期间玻璃内外遮挡稳定 (key: inversion_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：连录沙流穿狭颈与翻转中途腔缘，看颗粒、沙堆、玻璃和内部景物的前后及几何。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 落沙和翻转期间玻璃内外遮挡稳定，沙流与景物没有明显穿面。

Score 0.5: 主要关系成立，沙堆边缘或玻璃某个角度有轻微闪面。

Score 0.0: 沙流成片穿出瓶壁、翻转两腔互穿或玻璃大片重面闪烁。

### Criterion 8: 流速和翻转入口清楚 (key: sand_speed_and_flip_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：首屏寻找流速和翻转，试一次加速及流完后的可用入口，截反馈。

Score 1.0: 流速和翻转入口清楚，沙量进度和翻转可用状态可从场景或控件读出；随时可翻也成立。

Score 0.5: 可用，当前速度或翻转可用状态提示不够明显。

Score 0.0: 流速或翻转入口难发现，流完时无合理状态可判读。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；快速流沙时检视粒子响应，流完点翻转，观察下一方向运行是否冻结；如有额外音效，核验点击后激活；若使用摄像头手势，关闭摄像头后试鼠标或触控替代。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；双向流沙与翻转能连续体验，本地运行响应稳定。

Score 0.5: 流程可验，流沙量高或翻转时偶发卡顿。

Score 0.0: 页面仍可体验，但沙粒和玻璃特效反复令操作冻结，或离线缺关键资源。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_060_hourglass_worlds

## Skills

## Env

## Warmup
