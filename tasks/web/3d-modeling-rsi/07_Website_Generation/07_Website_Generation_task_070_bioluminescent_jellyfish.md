---
id: 07_Website_Generation_task_070_bioluminescent_jellyfish
name: 深海荧光水母潮汐剧场
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／水母生物光效
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 深海荧光水母潮汐剧场

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

帮我做一个幽暗深海里的立体荧光水母剧场，一群半透明水母伞盖一收一放地游动，拖着飘逸的发光触须。点击海中任意位置会扩散出光波，吸引水母盘旋聚拢或受惊散开，还能调洋流方向和荧光色系。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 可辨同一深海空间内多只半透明水母 (key: jellyfish_bloom, primary: intent, secondary: subject_and_content_presentation, weight: 0.16)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：幽暗深海里的立体荧光水母剧场，一群半透明水母伞盖一收一放地游动，拖着飘逸的发光触须。

操作与观察：从初始机位录多只不同距离的水母游过，截半透明伞盖收合和张开两帧，核对其推进和发光触须摆动。

Score 1.0: 可辨同一深海空间内多只半透明水母，伞盖收放与游动、发光触须拖曳协调。

Score 0.5: 深海群游、半透明收放伞盖和发光触须都可辨，水母泳姿或触须表现较简。

Score 0.0: 无幽暗深海三维场景，或没有一群半透明水母，或伞盖收放游动和随动发光触须任一缺失。

### Criterion 2: 不同点击落点形成对应的扩散源 (key: wave_current_and_palette, primary: intent, secondary: mechanism_morph_and_character, weight: 0.24)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：点击海中任意位置会扩散出光波，吸引水母盘旋聚拢或受惊散开，还能调洋流方向和荧光色系。

操作与观察：先录不点击的游向，固定机位点至少两处不同水域含头顶空水，跟踪光波源和相邻水母聚拢盘旋或受惊外散；保持光色不变改洋流方向并比较群体游向，另看触须是否随洋流偏折以区分完成度，再固定洋流换荧光色系截图。

Score 1.0: 不同点击落点形成对应的扩散源，水母盘旋聚拢或受惊外散与落点清楚关联。只改洋流时群体漂移和触须摆向均可直接对照，换色系会改变水母的荧光。

Score 0.5: 至少一种题述群体响应和扩散光波成立；调洋流后群体的游动或漂移方向有实际变化，荧光换色可见，但控制前后某处差异细微而可核验。

Score 0.0: 水域点击不扩光波或没有盘旋聚拢、受惊外散中任一种群体响应，或调洋流未实际改变水母群总体游动或漂移方向，或换荧光色系没有可见光色差异。

### Criterion 3: 伞盖与轻盈触须有一致造型语言 (key: jellyfish_silhouettes, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截一只近水母收、放两姿和水母群全景，评伞形边沿、触须粗细与群体剪影的组织。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 伞盖与轻盈触须有一致造型语言，群体个体形态清楚。

Score 0.5: 水母与触须造型协调，群体外形变化略单一。

Score 0.0: 已有水母轮廓在动态中呈大量杂点或形面毫无组织。

### Criterion 4: 发光部件仍保有轮廓 (key: deepsea_emission, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：对照两种色系的暗场和波峰截图，观察伞盖边光、触须发光与背景的亮度。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 发光部件仍保有轮廓，暗场为光波和触须提供层次。

Score 0.5: 荧光色可读，波峰时局部溢亮或暗部较平。

Score 0.0: 大面积辉光洗掉伞盖与触须，或深海暗部难辨。

### Criterion 5: 构图兼顾群体的活动余量和深海尺度 (key: jellyfish_cluster_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：看默认与群体盘旋或外散后的片段，检查入画留白与波源关注点。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 构图兼顾群体的活动余量和深海尺度，波源和水母是清楚焦点。

Score 0.5: 波源与水母仍可看，部分画面略满。

Score 0.0: 正常点击后大部分主要响应区无合理取景。

### Criterion 6: 触须根随伞边活动稳定 (key: bell_tentacle_attachments, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：取近处水母观察伞沿与触须根部，录伞盖收放时连接关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 触须根随伞边活动稳定，水母比例协调且能读出个体体量。

Score 0.5: 大多数触须与伞盖接合，局部会错位。

Score 0.0: 触须明显脱离伞体或收放时破坏主要连接。

### Criterion 7: 群游和波前在遮挡上前后有序 (key: translucent_school_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录外散或聚拢时几个水母交叠、穿过波前，观察透明层遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 群游和波前在遮挡上前后有序，透明材质变化稳定。

Score 0.5: 群体空间可读，交叠最多时偶有错序。

Score 0.0: 伞盖大量互穿或层次频繁颠倒、闪烁。

### Criterion 8: 水域输入、洋流和光色调整易找到 (key: current_palette_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：实际点击水域后试洋流方向和荧光入口，检查当前洋流/色系能否读懂；有模式钮的作品分别核查命中反馈。

Score 1.0: 水域输入、洋流和光色调整易找到，反馈清楚。

Score 0.5: 操作可用，方向或色系当前态指示偏弱。

Score 0.0: 已存在操作区难定位，控件挡住多数可点水域。

### Criterion 9: 光波与大群水母同屏时正常响应 (key: jellyfish_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。在水母交叠较多处连续激起两次光波并切换色系，观察操作响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 光波与大群水母同屏时正常响应，运行稳定。

Score 0.5: 群游和波动可体验，最密状态有可感顿挫。

Score 0.0: 场景还能打开，但透明层更新持续卡死或离线资产缺损。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_070_bioluminescent_jellyfish

## Skills

## Env

## Warmup
