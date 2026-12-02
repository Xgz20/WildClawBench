---
id: 07_Website_Generation_task_063_particle_christmas_tree
name: 发光粒子交互圣诞树
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／粒子节日树
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 发光粒子交互圣诞树

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一棵可环绕缩放欣赏的发光 3D 粒子圣诞树，带有盘旋星光灯带、树顶发光星、悬垂挂饰以及礼盒落雪底座。鼠标划过树身会激起粒子散开再聚回，点击树顶星可触发自上而下的星光脉冲，依次点亮挂饰并荡开底座地面流光；还能在暖金圣诞与冰蓝极夜两种氛围间切换，同步联动改变雪势、星芒亮度与底座反光层次。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 指定要素均成立 (key: particle_tree, primary: intent, secondary: subject_and_content_presentation, weight: 0.16)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：可环绕缩放欣赏的发光 3D 粒子圣诞树，带有盘旋星光灯带、树顶发光星、悬垂挂饰以及礼盒落雪底座

操作与观察：初始截全景，绕到侧面再缩放到挂饰与底座，记录圣诞树内外层、星带、树顶、悬饰、礼盒与落雪。容许防穿底座的俯仰限位。

Score 1.0: 指定要素均成立，用户可调视角与距离查看树体两侧和挂饰、底座细节。

Score 0.5: 发光立体粒子树、盘旋灯带、发光顶星、悬饰、底座与落雪均可辨，可手动环绕和缩放，但底圈或背侧查看范围局促。 仅缺底座礼盒且树体、落雪与视角要求完整，记半分。

Score 0.0: 缺立体发光粒子树、盘旋星光灯带、发光顶星、悬垂挂饰、落雪底座，或不能自由环绕、拉近查看。

### Criterion 2: 鼠标扰动后树形重聚 (key: tree_reactions, primary: intent, secondary: particles_and_optical_effects, weight: 0.24)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：鼠标划过树身会激起粒子散开再聚回，点击树顶星可触发自上而下的星光脉冲，依次点亮挂饰并荡开底座地面流光；还能在暖金圣诞与冰蓝极夜两种氛围间切换，同步联动改变雪势、星芒亮度与底座反光层次。

操作与观察：固定取景，先让鼠标从树外划过树身并离开，再点击顶星。录下聚回及顶星、沿途挂饰、底座的时间顺序。保持相同机位暂停其他输入，截暖金、冰蓝两个模式并分别录下落雪；对照顶星发光区及同一段底面反光，排除自动闪烁。

Score 1.0: 鼠标扰动后树形重聚，顶星逐段带亮挂饰直到底面扩散；切暖金与冰蓝时同一机位可清楚核对雪势、星芒亮度、反光层次同步变化。

Score 0.5: 粒子散聚、顶星脉冲顺序与地面流光、两种氛围及三处联动均成立，但恢复边界局部松散或雪势差异细微而可复查。

Score 0.0: 鼠标散开或聚回缺失，顶星点击未驱动由上到下依次点亮挂饰并带出底座流光，或两种氛围中的任一不可用、雪势/星芒亮度/底座反光层次任一无可见变化。

### Criterion 3: 星带、悬饰与礼盒造型相互呼应 (key: ornament_design, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：比较树腰星带的节奏、悬饰与底座礼盒的造型语言，截正常距离的树腰和底部。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 星带、悬饰与礼盒造型相互呼应，树腰到基座的疏密有节奏。

Score 0.5: 粒子体量与配饰造型相容，但局部装饰显得拥挤或过于单调。

Score 0.0: 已有要素的形状与填色杂乱，挂饰和礼盒之间缺乏清晰的轮廓组织。

### Criterion 4: 暖金与冰蓝环境各自色调自洽 (key: glow_balance, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：观察两种模式下树缘、顶星附近与底座高光，专看曝光与色彩层次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 暖金与冰蓝环境各自色调自洽，亮点、余光和暗部都有层次。

Score 0.5: 整体配色协调，顶星周围或底面高光局部过于刺眼。

Score 0.0: 大面积高光失控或阴影压黑，光色层次无法区分。

### Criterion 5: 树冠、树身和底座主次分明 (key: tree_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截默认全树和脉冲抵达底座的画面，查看树冠到地面的取景。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 树冠、树身和底座主次分明，脉冲完整落在取景范围。

Score 0.5: 整体在画面内，但主体占幅不均或留白局促。

Score 0.0: 顶或底被严重裁切，难以阅读整棵树。

### Criterion 6: 悬饰与树枝、灯带的空间关系清楚 (key: suspension_and_footprint, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在侧面查看挂饰接点和礼盒与底面接触，保留可见角度截图。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 悬饰与树枝、灯带的空间关系清楚，礼盒稳贴底座。

Score 0.5: 主要配饰相对位置可信，少数挂点或礼盒边缘略悬。

Score 0.0: 挂饰明显漂离树体或礼盒与底面交接严重错位。

### Criterion 7: 正常环绕与散聚中前后层次稳定 (key: particle_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录树腰转过及散聚过程，观察前后粒子、灯带、悬饰的遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 正常环绕与散聚中前后层次稳定，主要配饰无穿模闪烁。

Score 0.5: 树体层次可读，局部有偶发重叠闪烁。

Score 0.0: 前后层大面积突然换序、严重重面闪烁或地面穿帮。

### Criterion 8: 输入区域和当前氛围易辨 (key: tree_control_discovery, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：首屏寻找视角、顶星触发与氛围入口，尝试先划树、再点顶星并调氛围；允许 3D 直点与 HUD 辅助，记录入口状态。

Score 1.0: 输入区域和当前氛围易辨，旋转与点击、悬停能自然区分。

Score 0.5: 能发现和区分操作，个别提示在亮底上偏淡。

Score 0.0: 已实现的关键操作难以定位，或输入区互相抢占致频繁误触。

### Criterion 9: 落雪与脉冲活动时视角及操作正常响应 (key: tree_local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。录一段雪势较大时的环绕缩放与连续两次顶星点亮。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 落雪与脉冲活动时视角及操作正常响应，没有影响观看的加载失败。

Score 0.5: 主体可体验，粒子密集时偶有可感顿挫。

Score 0.0: 树可见但局部资源大量加载失败或输入频繁停滞，严重影响体验。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_063_particle_christmas_tree

## Skills

## Env

## Warmup
