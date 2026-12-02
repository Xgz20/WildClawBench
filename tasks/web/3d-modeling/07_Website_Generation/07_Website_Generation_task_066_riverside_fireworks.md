---
id: 07_Website_Generation_task_066_riverside_fireworks
name: 江畔跨年立体烟花秀
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／跨年烟花表演
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 江畔跨年立体烟花秀

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

帮我做一个江畔跨年 3D 烟花夜景，有城市剪影和波光江面。点夜空不同方位就能发射不同造型的礼花，余烬随风飘落、江面同步映出同色倒影，支持一键齐射，点击后还能开关烟花声效。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 城市剪影、夜空和近处有波光的江面构成清楚的跨年观景空间 (key: riverside_at_night, primary: intent, secondary: subject_and_content_presentation, weight: 0.16)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：江畔跨年 3D 烟花夜景，有城市剪影和波光江面

操作与观察：初始记录远景城线和近处江面，再从第一次礼花的粒子前后层观察夜空深度。

Score 1.0: 城市剪影、夜空和近处有波光的江面构成清楚的跨年观景空间。

Score 0.5: 城市剪影、波光江面和夜空组成可辨的 3D 江畔布景，但江岸与远景纵深较浅。

Score 0.0: 无立体江畔夜景，或城市剪影、波光江面任一缺失。

### Criterion 2: 点击方位与立体起爆造型、余烬漂落清楚对应 (key: firework_show, primary: intent, secondary: particles_and_optical_effects, weight: 0.24)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：点夜空不同方位就能发射不同造型的礼花，余烬随风飘落、江面同步映出同色倒影，支持一键齐射，点击后还能开关烟花声效。

操作与观察：同一机位依次点击夜空至少三个不同方位；若造型随机，再补点一到两次以核验多种造型，保留未点击基线和每次升空到余烬消散的片段，同时观察对应水域。再点齐射看多发，用户点击开启并录到声效后关闭，再放一发对照。 观察同一朵礼花绽开时粒子或光迹在前后空间的展开，允许固定机位及任意等效立体呈现。

Score 1.0: 点击方位与立体起爆造型、余烬漂落清楚对应，江面及时映出同色倒影；单次齐射输入触发多发，开声有声、关声后仍可照常放烟花。

Score 0.5: 不同方位和造型的礼花均具有可辨的立体展开，余烬风漂、同色倒影、齐射和声音开关均成立，但手动触发造型区分较简或水面位置对应较粗。

Score 0.0: 只有平面礼花贴图、没有可观察的立体绽放，或异地点击无法发射不同造型，余烬无随风落向、江面无对应同色倒影、一键齐射不出多发，或经点击不能开关烟花声效。

### Criterion 3: 各造型线条与绽放轮廓完整 (key: burst_design, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截取两种不同礼花展开峰值，比较已实现造型的线条、密度与收束轮廓。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 各造型线条与绽放轮廓完整，余烬的疏密与尾迹组织有节奏。

Score 0.5: 造型轮廓可读，峰值细节和拖尾层次较单一。

Score 0.0: 粒子组织乱且造型轮廓被大量散点淹没。

### Criterion 4: 光影配色与氛围 (key: night_exposure, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：对照没有礼花与齐射最亮帧，观察沿江夜色、天空发光区和水面暖光。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 夜色统一，城市层次与水光保留，强光绽放仍可读。

Score 0.5: 城市和水面仍可读，齐射时高光有局部溢出。

Score 0.0: 画面被照白或暗到失去水面与远景的明暗分区。

### Criterion 5: 竖向空间容纳发射轨迹和展开轮廓 (key: sky_water_composition, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：保存默认和最大绽放画面，查看天空留空、水面取景与地平线。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 竖向空间容纳发射轨迹和展开轮廓，水面与远景托住主体。

Score 0.5: 主要区域可见，城线或留空比例稍显拥挤。

Score 0.0: 取景严重裁去主要绽放或反光区域。

### Criterion 6: 江面延展、城线与岸边衔接稳定 (key: bank_and_water, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：静置截城市底边、江岸和近水的空间交界，若有换角入口用通常视角复核。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 江面延展、城线与岸边衔接稳定，远近比例可信。

Score 0.5: 总体能读出远近岸线，部分边界错位。

Score 0.0: 江岸和江面有严重层面撕裂或城市大面积错位漂浮。

### Criterion 7: 前后升空、落烬和水面层次保持稳定 (key: burst_depth_layers, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录两发时间交错的烟花，查看远近粒子队列与江面边缘遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 前后升空、落烬和水面层次保持稳定，光效不造成几何穿帮。

Score 0.5: 远近层次成立，少数交叠时有局部排序错乱。

Score 0.0: 绽放明显穿越前景实体或水面翻面、重面闪烁严重。

### Criterion 8: 点击范围清晰 (key: launch_and_audio_entries, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找可点的夜空、齐射和音量切换，检查开关标签在爆炸最亮时能否辨读。

Score 1.0: 点击范围清晰，齐射与音量入口状态易辨。

Score 0.5: 能放烟花并找到控制，个别状态标识弱。

Score 0.0: 已实现的发射区域或开关难以发现，或可点区域被界面截获。

### Criterion 9: 连续发射、齐射及音量操作持续可用 (key: fireworks_local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。在开启音效后连点夜空、执行齐射，再静音重放；检查爆发期间响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 连续发射、齐射及音量操作持续可用，无影响体验的顿挫。

Score 0.5: 烟花仍可体验，齐射峰值明显顿一下后可恢复。

Score 0.0: 页面仍显示，但过载或局部资源错误频繁阻断操作。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_066_riverside_fireworks

## Skills

## Env

## Warmup
