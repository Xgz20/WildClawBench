---
id: 07_Website_Generation_task_083_chladni_resonance_plate
name: 克拉尼声波光粒共振盘
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／声波粒子共振
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 克拉尼声波光粒共振盘

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请制作一个悬浮在发光底座上的立体金属共振盘，盘面散落着细密的发光晶砂，支持切换方形盘和圆形盘。页面提供频率、谐振阶数和振幅滑块：调节参数时，盘面振动剧烈处的晶砂会明显向上弹跳、亮度增强，并自发聚拢成清晰对称的立体克拉尼几何光纹，方盘与圆盘呈现各自不同的对称图案，增大振幅还能看到晶砂跳得更高。另外配一个声音开关，点击可听见随频率变化的和声共振音，静音时滑块也能照常驱动变化，并能一键重新撒匀晶砂。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 分别修改频率和谐振阶数时 (key: resonance_patterns, primary: intent, secondary: particles_and_optical_effects, weight: 0.16)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：请制作一个悬浮在发光底座上的立体金属共振盘，盘面散落着细密的发光晶砂，支持切换方形盘和圆形盘。页面提供频率、谐振阶数和振幅滑块：调节参数时，盘面振动剧烈处的晶砂会明显向上弹跳、亮度增强，并自发聚拢成清晰对称的立体克拉尼几何光纹，方盘与圆盘呈现各自不同的对称图案，增大振幅还能看到晶砂跳得更高。

操作与观察：从晶砂散落态截发光底座和悬浮金属盘。分别切方、圆，固定另两项后单改频率、单改阶数，各录像对照聚纹或弹跳活跃区域；单改振幅再录跳高，观察活跃区亮度和迁移聚拢过程。用同机位对照两盘的对称结构。

Score 1.0: 分别修改频率和谐振阶数时，聚纹或弹跳活跃区各有清楚差异；方盘、圆盘形成不同对称光纹，活跃区跳亮并可观察到增幅提高跃高。近似模态可验收。

Score 0.5: 主体、方圆两种图纹及三参数实际作用均成立，单改频率与单改阶数都可观察到聚纹或活跃区变化，增幅跳高，活跃区跳亮与聚拢均能验证；个别图案边缘较散。

Score 0.0: 底座、悬浮金属盘、发光晶砂、方/圆盘或任一指定参数缺失；或单改频率或单改阶数任一未改变聚纹或活跃区域；或看不到活跃区域跳亮、颗粒聚拢成对称纹、两种盘区别或增幅跳得更高。

### Criterion 2: 声开关和随频率变化的和声清楚 (key: resonance_sound_and_redistribute, primary: intent, secondary: particles_and_optical_effects, weight: 0.24)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：另外配一个声音开关，点击可听见随频率变化的和声共振音，静音时滑块也能照常驱动变化，并能一键重新撒匀晶砂。

操作与观察：点击开声后保持盘形、阶数与振幅不变调两个频率，录有可听差异的和声；关声后再调参数确认晶砂照常响应。从已聚纹盘面点重新撒匀，录聚纹解除、晶砂重新分布的瞬间。

Score 1.0: 声开关和随频率变化的和声清楚，静音参数仍可用；一键能明确回到重新撒匀的分布。

Score 0.5: 和声可调并可关，静音依然响应，一键撒匀能打散旧纹；声调差别或重新铺匀程度较弱但可辨。

Score 0.0: 不能点击开或关声，和声完全不随频率变，静音阻断视觉，或一键不能重新撒匀。

### Criterion 3: 方圆盘外形清楚 (key: resonance_plate_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截方盘和圆盘的框沿、底座和纹样，比较盘形、厚度观感与图案构成。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 方圆盘外形清楚，盘面与晶砂图案的形色相互衬托。

Score 0.5: 金属盘和底座一致，局部图案线条偏单薄。

Score 0.0: 已有盘形、底座与粒子走形，纹样组织杂乱。

### Criterion 4: 跳砂亮度有层次 (key: resonance_glow, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：对照低、高振幅，观察金属面的亮度、晶砂尖峰及图案周围层次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 跳砂亮度有层次，金属盘基调统一，强振动时细节也可看。

Score 0.5: 盘和纹分明，活动最强处局部曝光溢出。

Score 0.0: 盘与砂大面积泛白或过暗难读。

### Criterion 5: 俯看或斜看方式能充分展示盘形、纹样及弹跳高度 (key: resonance_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：拍方圆盘的正常视图与跳砂高点，判断纹样、跃高是否有合适的取景留幅。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 俯看或斜看方式能充分展示盘形、纹样及弹跳高度。

Score 0.5: 关键动作在画内，个别状态略局促。

Score 0.0: 常用画面裁掉大部分盘面或跳跃区域。

### Criterion 6: 盘与底座上下关系可信 (key: levitation_geometry, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在常用视角观察悬浮盘与底座的相对间隙、砂粒贴盘处和圆方边缘比例。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 盘与底座上下关系可信，静置晶砂与盘面贴合自然。

Score 0.5: 悬浮与砂层位置总体可信，局部边角有异常间距。

Score 0.0: 盘、底座明显错位或砂大量与表面脱节。

### Criterion 7: 盘沿与砂粒前后次序稳定 (key: grain_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录高幅弹跳和方圆切换，检查盘沿、前后砂层遮挡、穿盘与重面闪烁。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 盘沿与砂粒前后次序稳定，各阶段无影响表达的穿插。

Score 0.5: 主要层次可读，粒子密集处偶有局部闪烁。

Score 0.0: 砂大量穿透盘面、切盘露空或遮挡频繁翻转。

### Criterion 8: 参数目标、当前盘形、声态及撒匀反馈清楚 (key: resonance_input_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找盘形、滑块、开声和重新撒匀入口，操作后截图高亮晶砂背景上的选中和状态读数。

Score 1.0: 参数目标、当前盘形、声态及撒匀反馈清楚。

Score 0.5: 入口都可用，某个参数或静音指示偏弱。

Score 0.0: 已实现的控制难区分或操作反馈无法辨读。

### Criterion 9: 声音启停、换盘、重撒时均稳定响应 (key: resonance_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。点击启声后调频关声，在高振幅和高晶砂密度下换盘和重撒，录输入响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 声音启停、换盘、重撒时均稳定响应。

Score 0.5: 共振可体验，切盘或高幅峰值偶有顿挫。

Score 0.0: 页面可见但音频策略、资源错误或过载持续阻断操作。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_083_chladni_resonance_plate

## Skills

## Env

## Warmup
