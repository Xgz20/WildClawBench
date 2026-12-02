---
id: 07_Website_Generation_task_065_spectrum_crystal_stage
name: 音律频谱晶柱光效舞台
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／音频频谱光效
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 音律频谱晶柱光效舞台

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个会随节拍律动的 3D 音乐光效舞台，中间悬着发光晶核、周围一圈频谱光柱，地面有镜面倒影。点击可以开关内置节奏音乐，静音时点按节拍或拉动高中低频滑块，也能让晶核、光柱和射灯分层跳动。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 能清楚辨认中心悬浮晶核、围绕的频谱光柱、可辨的射灯光束层与镜面地面 (key: spectrum_stage, primary: intent, secondary: subject_and_content_presentation, weight: 0.16)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：做一个会随节拍律动的 3D 音乐光效舞台，中间悬着发光晶核、周围一圈频谱光柱，地面有镜面倒影。点击可以开关内置节奏音乐，静音时点按节拍或拉动高中低频滑块，也能让晶核、光柱和射灯

操作与观察：固定初始取景记录悬浮发光晶核、外围频谱光柱、射灯与镜面地面同框；启动后留一张倒影帧。

Score 1.0: 能清楚辨认中心悬浮晶核、围绕的频谱光柱、可辨的射灯光束层与镜面地面。

Score 0.5: 指定场景各层可辨，环形分布和地面倒影成立，但晶核与外围的空间体量区分较浅。

Score 0.0: 三维舞台不可辨，或悬浮发光晶核、环形频谱光柱、射灯、地面镜面倒影中任一缺失。

### Criterion 2: 点击开关后声画状态对应 (key: music_and_silent_play, primary: intent, secondary: particles_and_optical_effects, weight: 0.24)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：点击可以开关内置节奏音乐，静音时点按节拍或拉动高中低频滑块，也能让晶核、光柱和射灯分层跳动。

操作与观察：先不点入口等待几拍，点击开音乐录音画同段，再点关并确认静音。静音时按作者提供的点按节拍或高中低频滑块路径操作，录空闲与输入的对照；若有滑块，逐个单独改高中低，观察晶核、光柱、射灯及相应地面倒影。

Score 1.0: 点击开关后声画状态对应；静音时用户输入能明确驱动晶核、光柱、射灯分层律动，地面反射跟随。

Score 0.5: 音乐可点击开关并带动舞台，静音下至少一种题述手动方式能驱动晶核、光柱和射灯各层及倒影，部分分层变化较弱但可验证。

Score 0.0: 点击不能开/关内置节奏音乐、开声播放与舞台无节拍联动、静音没有可用的点按或高中低频控制，或静音时任一指定层无可见响应。

### Criterion 3: 晶核是鲜明的中心形状 (key: crystal_and_column_design, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截静态与某一节拍峰值，比较晶核的切面形状和外围光柱阵列的规律。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 晶核是鲜明的中心形状，光柱阵列疏密有序，造型风格一致。

Score 0.5: 晶核与环形光柱比例相容，局部造型变化较简单。

Score 0.0: 已有部件轮廓散乱，主体与外围造型缺乏层次。

### Criterion 4: 发光、阴影和反射共同分出焦点 (key: stage_emission, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：抓亮度峰值与静音静置帧，观察光束的明暗过渡及镜面高光曝光。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 发光、阴影和反射共同分出焦点，最亮时仍可读。

Score 0.5: 主要舞台层次可读，某些强光重叠时略有溢亮。

Score 0.0: 亮部成片糊白或过暗，舞台轮廓在常见状态中消失。

### Criterion 5: 取景覆盖峰值动势与地面反射 (key: concert_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：查看默认和最高律动帧的主体占幅、光柱顶端和镜面反射留白。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 取景覆盖峰值动势与地面反射，视觉中心始终明确。

Score 0.5: 关键区域可见，峰值画面留幅略紧。

Score 0.0: 主要光柱或舞台下半部分被严重裁切。

### Criterion 6: 悬浮距离与光柱间距合理 (key: stage_proportions, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：静音不操作，截晶核悬浮间距、光柱基脚与台面，按可用正常机位取证。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 悬浮距离与光柱间距合理，周边发光体和地面对位稳定。

Score 0.5: 主体与阵列关系成立，个别柱脚接合稍松。

Score 0.0: 柱脚明显悬空或插入相邻结构，台面层次错乱。

### Criterion 7: 实物前后遮挡与镜面边界稳定 (key: stage_dynamic_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：记录一次节拍高潮，检查光柱、光束或倒影与前后实体的遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 实物前后遮挡与镜面边界稳定，变化中无严重穿插。

Score 0.5: 跳动时大部分遮挡可信，个别局部闪烁。

Score 0.0: 柱阵大面积互穿或镜面出现明显反向遮挡、翻面。

### Criterion 8: 音乐与手动输入的入口、当前状态和命中反馈明确 (key: music_control_discovery, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：定位内置音乐、静音点按或频段入口，检查能否从使用反馈分辨当前模式并读清已有控件。

Score 1.0: 音乐与手动输入的入口、当前状态和命中反馈明确。

Score 0.5: 能找到入口，静音或频段指示稍弱。

Score 0.0: 已实现入口需盲试才发现，或文字被光效吞没。

### Criterion 9: 反复切进静音与律动保持可用 (key: music_local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。先点击激活声音，再连续试节奏开关和静音手动输入，记录高峰帧的响应及音频是否阻塞交互。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 反复切进静音与律动保持可用，操作不因音频策略受阻。

Score 0.5: 能操作，音乐峰值或滑动频段可感短暂停滞。

Score 0.0: 舞台可见但操作因资源或音频错误频繁挂起。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_065_spectrum_crystal_stage

## Skills

## Env

## Warmup
