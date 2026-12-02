---
id: 07_Website_Generation_task_014_aurora_observation_deck
name: 极地极光帘幕观测台
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／极光帘幕模拟
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 极地极光帘幕观测台

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

帮我做一个能环绕欣赏的 3D 极地极光观测夜景，雪峰和冰湖上方悬着多层流动的极光帷幕。可以实时调节太阳风强弱和高空风向，让极光翻涌变色，同时带动雪坡色调和冰湖倒影跟着变化。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 雪峰与冰湖处于同一立体极地空间 (key: polar_stage, primary: intent, secondary: subject_and_content_presentation, weight: 0.16)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：能环绕欣赏的 3D 极地极光观测夜景，雪峰和冰湖上方悬着多层流动的极光帷幕

操作与观察：首屏拍雪峰、冰湖和极光，手动绕至另一侧，记录同一帷幕、天际和湖面的相对位置。

Score 1.0: 雪峰与冰湖处于同一立体极地空间，上方可清楚见到多层流动帘幕，可环绕观察。

Score 0.5: 可环绕且各指定要素可见，多层帘幕随时间流动，但远近层次略浅或部分角度可达范围有限。

Score 0.0: 不能环绕，或极地夜景、雪峰、冰湖、上方多层流动帷幕任一缺失。

### Criterion 2: 控制强弱与风向时极光实时有可区分的翻涌、色彩及偏转表现 (key: solar_and_airflow_linkage, primary: intent, secondary: particles_and_optical_effects, weight: 0.24)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：可以实时调节太阳风强弱和高空风向，让极光翻涌变色，同时带动雪坡色调和冰湖倒影跟着变化。

操作与观察：锁定机位，先录控件不动时的基线，再仅改太阳风强弱，比较帘幕翻涌和颜色；回到基线强弱后只改高空风向，观察帘幕运动方向。在同时间片截雪坡受色区域和湖面倒影，判断是否对应帘幕的变化。

Score 1.0: 控制强弱与风向时极光实时有可区分的翻涌、色彩及偏转表现，雪坡与湖面可同步见到相应色光变化。

Score 0.5: 两个参数均可控制，帘幕形色运动变化与雪坡、湖面联动均成立，至少一处变化偏细小而可通过对照确认。

Score 0.0: 强弱或方向任一调不了，或帷幕翻涌、走向、变色或雪坡色调和湖面倒影的联动任一无可复查差异。

### Criterion 3: 雪峰轮廓与飘展的帘幕彼此衬托 (key: curtain_and_snow_shapes, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截帷幕一处褶皱和相邻雪峰，比较曲线起伏、山脊剪影与表面表现。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 雪峰轮廓与飘展的帘幕彼此衬托，褶皱与体量组织清楚。

Score 0.5: 帘幕起伏和雪峰形态协调，但局部变化单调。

Score 0.0: 峰体和帷幕轮廓粗劣，局部丝带大量挤在一起。

### Criterion 4: 帷幕、雪坡和冰湖的色光层次清楚 (key: aurora_color_balance, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：在两个强弱状态截同一片帘幕、雪坡和湖畔，比较明暗分布与过渡色。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 帷幕、雪坡和冰湖的色光层次清楚，夜景有统一的明暗关系。

Score 0.5: 夜色协调，湖面或帷幕一处色阶较平。

Score 0.0: 高光溢出或暗部死黑导致极地画面失去层次。

### Criterion 5: 取景能兼顾帘幕高处、山际与倒影区域 (key: lake_sky_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：观察默认构图及正常转到另一侧的构图，截帘幕起伏最大的画面。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 取景能兼顾帘幕高处、山际与倒影区域，视线焦点明确。

Score 0.5: 主要景物都在画面中，天与湖的分布略局促。

Score 0.0: 主帷幕或湖面大面积出画。

### Criterion 6: 雪峰、湖岸与冰湖比例自然 (key: terrain_and_lakeshore, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从近岸转到可见雪坡侧，记录山脚、湖面及封闭地形的交界。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 雪峰、湖岸与冰湖比例自然，关键交界稳定。

Score 0.5: 湖岸和坡地总体相接，少数接缝露空。

Score 0.0: 湖面穿山或雪坡明显脱离邻接地形。

### Criterion 7: 帘幕叠层和湖水遮挡随绕看保持稳定 (key: curtain_transparency_layers, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：在强风下换两个正常视角录帘幕重叠及湖面遮挡，接受程序化倒影。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 帘幕叠层和湖水遮挡随绕看保持稳定，无破坏空间的翻面。

Score 0.5: 帘幕层次总体正确，交叠处偶有局部跳变。

Score 0.0: 重叠帘幕经常错误反转渲染次序，或湖面重面闪烁严重。

### Criterion 8: 两类调节与场景拖动易区分 (key: weather_controls, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：在无说明文档的情况下找风强、风向与环绕入口，试着分别调整；控件形态不限。

Score 1.0: 两类调节与场景拖动易区分，标签在明暗场景内可读。

Score 0.5: 入口可找到，但当前方向或强弱状态不够直观。

Score 0.0: 已实现的两种参数难以区分或调整时意外拖动视角。

### Criterion 9: 连调或环绕时无可感阻塞 (key: aurora_local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。将强弱和方向调到不同端点并持续环绕，记载帘幕叠层最多时的响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 连调或环绕时无可感阻塞，关键资源离线可用。

Score 0.5: 能完成环绕与调节，较强状态有短暂停顿。

Score 0.0: 可见场景但频繁冻结或缺失大量渲染资源。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_014_aurora_observation_deck

## Skills

## Env

## Warmup
