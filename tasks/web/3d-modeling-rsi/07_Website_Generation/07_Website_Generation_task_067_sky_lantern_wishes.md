---
id: 07_Website_Generation_task_067_sky_lantern_wishes
name: 千灯祈愿孔明灯海
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／祈愿灯群动画
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 千灯祈愿孔明灯海

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

帮我做一个夜色山谷与镜面湖畔的 3D 孔明灯祈愿场景，可自由环绕欣赏灯海与湖面随距离渐弱的暖光倒影。放飞台可选“祥云”“锦鲤”“梅枝”三种灯面纹样，灯身题字提供“平安顺遂”“前程似锦”“岁岁常欢”并支持改写。放飞时需长按点燃灯芯蓄热，热气够足才自动离手升空，松手太早会熄火缓落；升空后灯笼随不同高度的风场摇摆飘移，支持调节风向风速与持续放飞数量，汇成纵深灯河。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 可环绕欣赏完整的夜谷湖畔 (key: lantern_look_and_wind, primary: intent, secondary: particles_and_optical_effects, weight: 0.16)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：帮我做一个夜色山谷与镜面湖畔的 3D 孔明灯祈愿场景，可自由环绕欣赏灯海与湖面随距离渐弱的暖光倒影。放飞台可选“祥云”“锦鲤”“梅枝”三种灯面纹样，灯身题字提供“平安顺遂”“前程似锦”“岁岁常欢”并支持改写。放飞时需长按点燃灯芯蓄热，热气够足才自动离手升空，松手太早会熄火缓落；升空后灯笼随不同高度的风场摇摆飘移，支持调节风向风速与持续放飞数量，汇成纵深灯河。

操作与观察：从放飞台绕到看见山谷和湖面的一侧。使用相同输入分别调风向和风速，对照相近高度的升空灯轨迹；再录同一批灯经过不同高度，改变持续放飞数量，比较灯河与对应湖面远近倒影。

Score 1.0: 可环绕欣赏完整的夜谷湖畔；风向、风速和持续放飞数量分别可调，灯在不同高度有可辨飘摇，形成纵深灯河与随距离渐弱的暖光倒影。

Score 0.5: 上述场景与调节均成立，但远近倒影衰减或不同高度的摆动轨迹差异较小而能对照确认。

Score 0.0: 缺少夜色山谷、镜面湖畔、放飞台或暖光灯河，无法自由环绕，倒影无随距离衰减，或分层风场飘移、风向/风速/放飞量中的任一调节缺失。

### Criterion 2: 可逐项核对所有纹样和文字 (key: design_and_heat_release, primary: intent, secondary: physics_and_rule_resolution, weight: 0.24)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：放飞台可选“祥云”“锦鲤”“梅枝”三种灯面纹样，灯身题字提供“平安顺遂”“前程似锦”“岁岁常欢”并支持改写。放飞时需长按点燃灯芯蓄热，热气够足才自动离手升空，松手太早会熄火缓落

操作与观察：放飞前逐一点选祥云、锦鲤、梅枝并截灯身，逐条选择三句题字，再输入自定义文字核对题字效果。固定机位从冷灯开始先短按后早松，录熄火缓落；再长按过阈值，录发光蓄热与自动离手升空。

Score 1.0: 可逐项核对所有纹样和文字，蓄热未足松手熄火并缓落，持续按压足热后灯自动准确升空。

Score 0.5: 三款纹样、三句题字和改写均能在灯身核对，两条蓄热分支都能走通，但纹样差异偏细小或蓄热状态较难辨。

Score 0.0: 三种指定纹样、三句题字、自定义改写中任一缺失或不呈现在灯身；或长按蓄热、过阈值自动升空、早松熄火缓落任一不成立。

### Criterion 3: 暖灯造型、纹样和题字排版自然协同 (key: lantern_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截放飞台尚未离手的一盏灯和升空后的近灯，看灯体、纹样和发光面的整体造型。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 暖灯造型、纹样和题字排版自然协同，近看仍保有造型层次。

Score 0.5: 灯体纹样搭配协调，局部字图间距或造型显平。

Score 0.0: 透光纸面和灯体轮廓杂乱，题字图案与灯体排版不相容。

### Criterion 4: 夜色稳住环境 (key: valley_lighting, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截夜谷静景和灯河密集时的画面，对照灯色、岸线暗部及倒影高光的曝光。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 夜色稳住环境，灯火、反光与暗部各有清楚阶调。

Score 0.5: 暖光与夜谷协调，密集灯笼处局部泛白。

Score 0.0: 全屏泛光或暗部抹平，层次大面积丢失。

### Criterion 5: 前景能带入远方灯河 (key: river_of_lights_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截放飞台视图与纵深灯河常用视图，观察近灯、远灯和水面占幅。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 前景能带入远方灯河，山谷和湖面给暖灯留出阅读空间。

Score 0.5: 灯河与水面都能看见，近远 焦点略挤。

Score 0.0: 主要欣赏路径下灯河或倒影严重超出画面。

### Criterion 6: 放飞台与岸线、山势比例协调 (key: shore_and_platform, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从放飞台转向湖岸，截台基、湖水边界与山谷坡脚。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 放飞台与岸线、山势比例协调，交界清楚稳固。

Score 0.5: 总体接合协调，少数边角有轻微间隙。

Score 0.0: 台基、地形、水面有明显错位或悬空裂缝。

### Criterion 7: 升空过程与交叠遮挡稳定 (key: lantern_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录点燃到离台、经过其他灯和远岸的过程，观察灯与地形及水面边缘遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 升空过程与交叠遮挡稳定，水面边界不穿帮。

Score 0.5: 主要深度关系可信，个别交叠有局部闪烁。

Score 0.0: 大量灯穿入地形、频繁交换前后或倒影遮挡顺序严重错乱。

### Criterion 8: 入口和状态清楚 (key: release_control_discovery, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找纹样、题字、长按、风参数与连续放飞入口；观察命中、按住、选中与编辑状态，自由接受面板或场景内入口。

Score 1.0: 入口和状态清楚，文本编辑、长按与环绕输入互不误触。

Score 0.5: 主路径可发现，当前纹样、蓄热或风参数指示偏弱。

Score 0.0: 已实现的控件难辨，正在长按或题字编辑时发生严重输入冲突。

### Criterion 9: 密集放飞也持续运行 (key: lantern_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。增大持续放飞数后编辑题字、释放另一盏灯并环绕，记录最密集灯河时的响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 密集放飞也持续运行，编辑和环绕正常。

Score 0.5: 能执行全部操作，最密时出现短暂顿挫。

Score 0.0: 场景显示但密集放飞频繁冻结或离线关键资源不能加载。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_067_sky_lantern_wishes

## Skills

## Env

## Warmup
