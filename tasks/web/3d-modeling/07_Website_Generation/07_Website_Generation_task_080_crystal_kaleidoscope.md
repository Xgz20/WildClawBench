---
id: 07_Website_Generation_task_080_crystal_kaleidoscope
name: 立体万花筒水晶光镜盒
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／镜面万花筒
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 立体万花筒水晶光镜盒

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一个立体水晶万花筒光镜盒，前端透明舱里装满彩色琉璃碎晶和金箔花瓣，能在“外部剖切结构”和“镜筒内窥赏花”两种视角间一键切换，且内外看到的碎晶姿态实时同步。拨动前端转盘时，碎晶会随重力翻滚重排，让镜中对称星花图案实时变化；同时支持切换内腔反射镜夹角（60度、45度、30度）来改变对称重数与繁复度，并调节背光冷暖色温与亮度，观赏碎晶边缘变化的折射辉光。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 外剖清楚展示彩色碎晶、金箔和内镜布局 (key: crystal_views_and_tumble, primary: intent, secondary: particles_and_optical_effects, weight: 0.16)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：请做一个立体水晶万花筒光镜盒，前端透明舱里装满彩色琉璃碎晶和金箔花瓣，能在“外部剖切结构”和“镜筒内窥赏花”两种视角间一键切换，且内外看到的碎晶姿态实时同步。拨动前端转盘时，碎晶会随重力翻滚重排，让镜中对称星花图案实时变化

操作与观察：截外部剖切中前舱、琉璃碎晶、金箔花瓣和内镜结构，一键切内窥截星花。保持一组易辨碎晶组合不动，两次往返核对同步；再拨前转盘录下重力翻滚与镜中星花更新，切外视图核对与新排布对应。接受拖拨或等价转盘滑控。

Score 1.0: 外剖清楚展示彩色碎晶、金箔和内镜布局，内窥可见对称星花；前盘拨动时碎晶按重力翻滚，两个视角对所见姿态实时对应。反射镜片数量及镜像方式不限。

Score 0.5: 外剖可辨透明舱、两类填料与内腔反射镜，内窥可看对称星花，前盘拨动驱动填料和星花同步重排，但局部对应或反射镜轮廓较难辨。

Score 0.0: 缺立体光镜盒、前端透明舱、彩色琉璃碎晶、金箔花瓣、外部剖切可辨的反射镜或内窥星花中的任一；或任一视角不可一键切、碎晶不随转盘翻滚重排，或内外不对应同一姿态。

### Criterion 2: 三种角度得到清楚不同的对称重数与繁复度 (key: mirror_angles_and_backlight, primary: intent, secondary: particles_and_optical_effects, weight: 0.24)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：支持切换内腔反射镜夹角（60度、45度、30度）来改变对称重数与繁复度，并调节背光冷暖色温与亮度，观赏碎晶边缘变化的折射辉光。

操作与观察：固定转盘不动，依次切 60 度、45 度、30 度，在内窥截星花扇瓣重数；再固定夹角先单改冷暖、再单改亮度，对照同处碎晶边缘的辉光与镜内画面。接受程序化镜像。

Score 1.0: 三种角度得到清楚不同的对称重数与繁复度；独立验证背光冷暖和亮度时，碎晶边缘与镜内色调或明暗同步有明确的对应变化。

Score 0.5: 三种角度的对称重数和繁复度可区分，两类背光调整都可影响外舱碎晶辉光和内窥画面，但某处变化细小而可对照。

Score 0.0: 任一指定角度缺失、夹角不影响对称重数或繁复度；或调色温、调亮度任一在外部碎晶边缘辉光或内窥图案上无可见效果。

### Criterion 3: 盒体和填料造型统一 (key: kaleidoscope_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截透舱与星花各一帧，比较碎晶切形、金箔花瓣和盒体线条组织。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 盒体和填料造型统一，内窥星花形状既有节奏又保留填料特征。

Score 0.5: 主体造型连贯，部分星花线条或金箔形面偏单薄。

Score 0.0: 已有碎晶、花瓣与盒身造型杂乱，星花形成难以阅读的碎块。

### Criterion 4: 不同色温和亮度下反射层次清晰 (key: prismatic_tone, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：比较冷、暖、明、暗代表状态，聚焦碎晶切边与镜腔中心的色阶。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 不同色温和亮度下反射层次清晰，辉光不会吞没碎晶细节。

Score 0.5: 主要色阶分明，极亮或极暗的局部失去细节。

Score 0.0: 色彩大范围泛白或压黑，碎晶与镜中边缘失去层次。

### Criterion 5: 内外取景均有明确视觉中心与足够观看空间 (key: kaleidoscope_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截两个默认视角，看外剖能否读出结构，内窥是否留足完整星花区域。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 内外取景均有明确视觉中心与足够观看空间。

Score 0.5: 两模式都能观察，外剖或内窥取景略挤。

Score 0.0: 一个模式严重裁去主要装置或星花主体。

### Criterion 6: 前舱、转盘和镜筒结构接合可信 (key: crystal_chamber_layout, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在外剖查看舱口、转盘、碎晶厚度与镜筒接合，从两角度或各状态取证。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 前舱、转盘和镜筒结构接合可信，填料体量与舱的承载相称。

Score 0.5: 外结构大体成立，舱壁或镜面接合处有局部偏移。

Score 0.0: 前舱和镜筒明显错位，碎晶大面积离开舱体。

### Criterion 7: 内外切换和姿态变化时空间次序稳定 (key: kaleidoscope_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录碎晶翻滚、围挡遮挡和镜角切换，检查透舱排序及碎晶是否大量穿出。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 内外切换和姿态变化时空间次序稳定，无明显穿帮。

Score 0.5: 主层关系成立，局部翻滚处会短暂相交。

Score 0.0: 反射与透明遮挡严重跳面，或碎晶大量穿出舱壁。

### Criterion 8: 视图、夹角和光照入口易辨 (key: kaleidoscope_control_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找视图切换、前盘、三个夹角和两类背光设置，截一个暗态和一个亮态的当前反馈。

Score 1.0: 视图、夹角和光照入口易辨，转盘与视图切换不会互抢输入。

Score 0.5: 能找到并操作，夹角或调光状态提示略弱。

Score 0.0: 已实现的关键输入难发现，或内窥时状态反馈完全不可辨。

### Criterion 9: 两视角、翻滚和调光连续可用 (key: kaleidoscope_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。在较多对称重数时连续拨盘并内外切换，同时调整背光，录响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 两视角、翻滚和调光连续可用，无影响体验的加载错误与运行停滞。

Score 0.5: 可正常操作，内外快速切换时有短暂停顿。

Score 0.0: 页面可见，但内窥频繁卡死或局部资源错误阻断体验。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_080_crystal_kaleidoscope

## Skills

## Env

## Warmup
