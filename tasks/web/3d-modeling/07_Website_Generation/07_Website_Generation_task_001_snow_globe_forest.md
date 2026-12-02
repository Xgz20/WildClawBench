---
id: 07_Website_Generation_task_001_snow_globe_forest
name: 冬雪松林水晶球
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／雪景水晶球
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 冬雪松林水晶球

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

帮我做一个能环绕细看的冬雪松林水晶球：雕花木底座托着玻璃球，里面有雪地松林、尖顶木屋、冰溪和绕山铁轨。摇晃或拖动球体能让雪花盘旋扬起再落厚积雪，转动底座发条可以联动控制小火车车速、烟囱白烟和壁炉暖光。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 木座托着玻璃球 (key: snow_globe_and_orbit, primary: intent, secondary: subject_and_content_presentation, weight: 0.20)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：帮我做一个能环绕细看的冬雪松林水晶球：雕花木底座托着玻璃球，里面有雪地松林、尖顶木屋、冰溪和绕山铁轨。摇晃或拖动球体能让雪花盘旋扬起再落厚积雪，转动底座发条可以联动控制小火车车速

操作与观察：从未摇动的初始球体开始，找松林、木屋、冰溪、绕山轨和小火车，再用提供的手动视角从正侧看过去，保存两图；允许合理俯仰限位。

Score 1.0: 木座托着玻璃球，球内雪地松林、尖顶屋、冰溪、绕山铁轨及其列车齐备，能从多个主要角度环视。

Score 0.5: 玻璃球、木座和所有核心球内主体齐备且可环视，但缺冰溪，或手动环视仍可查看多个侧面而范围较受限。木座雕纹的有无与工艺只在视觉项评判。

Score 0.0: 玻璃球、木底座、雪地松林、尖顶木屋、绕山铁轨或其上的列车缺失，或无法手动转到不同侧面。

### Criterion 2: 摇球触发盘旋飞雪 (key: snow_and_clockwork, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：摇晃或拖动球体能让雪花盘旋扬起再落厚积雪，转动底座发条可以联动控制小火车车速、烟囱白烟和壁炉暖光

操作与观察：固定镜头先录未操作的雪场，再摇/快拖球或点模拟摇晃入口，录扬起到沉降。雪落定后单独调发条两档，固定视窗比较列车走过同段的速度、烟囱白烟和屋内暖光。发条允许拨盘或等效滑块；共用拖动手势同时摇雪和转视角、或分开操作均可。

Score 1.0: 摇球触发盘旋飞雪，沉降后雪层可见变厚；发条不同设置下，三项场景输出均作清晰对应的变化。

Score 0.5: 摇雪、落厚和三项发条响应俱全，个别增量或档间差别较弱但可辨。

Score 0.0: 雪不随操作扬起、没有沉降加厚，或速度、白烟、壁炉光任一完全不受发条控制。

### Criterion 3: 雕纹、尖屋与覆雪松枝的造型语言统一 (key: globe_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：取球外一张近观图，看雕纹、玻璃缘、雪松与尖顶屋的形色处理。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 雕纹、尖屋与覆雪松枝的造型语言统一，轮廓有层次。

Score 0.5: 木座雕纹可认，松枝和屋顶表面处理较单薄。

Score 0.0: 木座和林屋形面粗糙，交接处呈杂乱拼接。

### Criterion 4: 冷雪和暖窗相互衬托 (key: frost_and_hearth, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：对照同一角度的雪地和窗内暖光，观察内外材质与明暗；冰溪可用手绘反光。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 冷雪和暖窗相互衬托，玻璃轮廓清楚，冰溪与覆雪光泽有区分。

Score 0.5: 暖窗和雪地可分，但冰溪或雪层细节对比偏平。

Score 0.0: 雪、玻璃和屋内光白成一片或黑成一片。

### Criterion 5: 玻璃球和底座构图完整 (key: globe_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：比较球体默认视图与扬雪最大时截图，查木座、冰溪和屋顶是否仍易阅读。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 玻璃球和底座构图完整，扬雪仍留有清晰的主次。

Score 0.5: 球体完整，扬雪时短暂压住主要轮廓。

Score 0.0: 球体被切掉关键部分或被界面覆盖。

### Criterion 6: 球和底座、冰溪和岸坡、车轮和绕山轨关系稳固 (key: globe_mount_and_track, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从球座接点转到坡上铁轨，观察球座承托、房屋接雪地和车轮沿轨的位置。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 球和底座、冰溪和岸坡、车轮和绕山轨关系稳固。

Score 0.5: 整体成立，车轮或岸坡局部略浮或陷入。

Score 0.0: 球座脱开或轨道与列车显著错位，破坏承托或行车空间。

### Criterion 7: 雪、林木与车轨的前后层次稳定 (key: glass_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：侧看飘雪落地及列车转到树后，连录一段观察玻璃内外和遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 雪、林木与车轨的前后层次稳定，玻璃面和雪层无明显穿面或重面闪烁。

Score 0.5: 主要遮挡成立，侧面局部玻璃排序或雪贴面有毛刺。

Score 0.0: 大量雪穿出球面或前后遮挡翻转、闪烁严重。

### Criterion 8: 摇球、环看与上弦方式易辨 (key: shake_and_wind_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：首次打开找到环看、摇晃和发条入口，试一轮并保存提示或界面图。 专用摇晃按钮、已明确说明或可自然识别的共用拖拽均可。仅在摇球和旋转视角采用分离手势时，核验是否出现输入误触。

Score 1.0: 摇球、环看与上弦方式易辨，发条反馈可读。分离手势时输入不易混淆；专用按钮或共用手势的效果与提示一致。

Score 0.5: 找到并能完成操作，当前发条设定或手势区别提示偏弱。

Score 0.0: 主要入口难以辨认，或采用分离手势时，摇球与转视角经常互相误触而妨碍体验。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；录雪粒最密时连续转视角和调发条的响应，检查加载失败是否影响作品。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；连续扬雪、环看和调发条响应稳定。

Score 0.5: 可玩，雪粒密集时可见卡顿或局部资源迟到。

Score 0.0: 页面仍可体验，但雪效或依赖错误导致长时间卡死或关键局部无法体验。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_001_snow_globe_forest

## Skills

## Env

## Warmup
