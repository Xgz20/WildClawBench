---
id: 07_Website_Generation_task_043_canal_morning_market
name: 江南荷塘水上早市
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／水乡集市场景
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 江南荷塘水上早市

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个江南荷塘水上早市微缩箱庭，有石拱桥、白墙黛瓦骑楼、木埠头和荷叶间的乌篷船。拉动时辰能从薄雾清晨过渡到灯火黄昏，联动晨雾、布篷与灯影；点选船只或埠头还能派船避让靠泊卸货，吃水和波纹随载货与航速变化。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 诸物围绕同一荷塘构成早市 (key: waterside_market_and_time, primary: intent, secondary: environment_and_state_switching, weight: 0.20)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：做一个江南荷塘水上早市微缩箱庭，有石拱桥、白墙黛瓦骑楼、木埠头和荷叶间的乌篷船。拉动时辰能从薄雾清晨过渡到灯火黄昏，联动晨雾、布篷与灯影

操作与观察：保存清晨水岸全景，查桥、骑楼、埠头、荷叶与乌篷船。保持船令不动，拖时辰过一个中间点至黄昏，固定岸边区域录雾、布篷和灯影。以作品可达的机位观察。

Score 1.0: 诸物围绕同一荷塘构成早市，两端与中间时辰连续可察，晨雾、布篷和灯影随时间各有对应变化。

Score 0.5: 全部物件及三种时辰响应均可辨，沿时辰的过渡或变化幅度偏生硬。

Score 0.0: 缺任何点名类别，或没有可操作的时辰连续过渡，或雾、布篷、灯影任一无联动。

### Criterion 2: 派船目标与实际完成的避让、靠泊、卸货一致 (key: dispatch_and_unload, primary: intent, secondary: physics_and_rule_resolution, weight: 0.20)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：点选船只或埠头还能派船避让靠泊卸货，吃水和波纹随载货与航速变化

操作与观察：同一时辰先录未派船，再点船或目标埠头（允许对象对应列表）；录接近会遇区、让行或错道、到泊和卸货。比较同一船装卸前后水线和行驶、减速时尾波，也看载货变化时的水面响应。 若一次派船未出现会遇，向相向或交叉航道先后派船，或在航段已有船时派另一艘船，记录减速、等待或错道的避让结果。

Score 1.0: 派船目标与实际完成的避让、靠泊、卸货一致，装卸前后船吃水可辨，航速高低造成的波纹差异明确。

Score 0.5: 流程及吃水、波纹联动均可证实，避让意图或状态差异较弱。

Score 0.0: 缺派船、避让、靠泊、卸货中的任一步，或载货量不改变船吃水，或航速不改变可见波纹。

### Criterion 3: 瓦檐、拱圈、篷船和荷叶取形统一且各自有明确特征 (key: market_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：取骑楼前和河桥下可见画面，看瓦檐、拱圈、乌篷、铺木和荷叶的造型处理。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 瓦檐、拱圈、篷船和荷叶取形统一且各自有明确特征。

Score 0.5: 有连贯风格，局部岸边与船篷细节薄弱。

Score 0.0: 檐篷、桥拱和荷叶形面毫无层次，视觉风格支离。

### Criterion 4: 清晨雾轻重有层 (key: waterlight_palette, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：以固定埠头近景对照雾中与亮灯时，评雾的分层和水面光色。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 清晨雾轻重有层，黄昏沿岸灯与水影分明，两端配色相容。

Score 0.5: 晨昏可读，雾层或水面过渡显平。

Score 0.0: 雾吞没桥岸，或灯影/水面高亮糊成一片。

### Criterion 5: 用户在可达视图中能同时定位水路、桥口和停泊处 (key: market_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截首屏和靠泊画面，查看主航道、桥拱和木埠头取景。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 用户在可达视图中能同时定位水路、桥口和停泊处，画面疏密协调。

Score 0.5: 景物在框内，桥与靠泊区构图有挤压。

Score 0.0: 默认画面大幅裁掉水岸或操作面板盖住主要停泊区。

### Criterion 6: 骑楼、桥、埠头沿岸和跨水关系自然 (key: shore_and_bridge_joints, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从斜侧看骑楼地基、石拱跨水、埠木与岸坡，核查支承、间距和比例。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 骑楼、桥、埠头沿岸和跨水关系自然，船与桥洞尺度协调。

Score 0.5: 主结构成立，台阶或埠木有局部错位。

Score 0.0: 岸堤脱开、桥脚悬空或船桥尺度关系严重失衡。

### Criterion 7: 荷叶、桥、船和埠头的前后关系稳定 (key: river_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录船经过荷叶与桥并靠岸，检查图形的前后遮挡和表面贴合；会遇时是否采取避让只计派船项。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 荷叶、桥、船和埠头的前后关系稳定，无影响观察的穿插或闪面。

Score 0.5: 常态层次明确，船篷掠过邻物时有小穿插。

Score 0.0: 船频繁穿桥/穿岸、大幅悬浮或水面闪烁破坏深度。

### Criterion 8: 时辰与派船入口清楚 (key: market_control_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从首屏查时间入口与可派船对象，操作一次后截取选择、目标和状态提示。

Score 1.0: 时辰与派船入口清楚，点选对象和反馈对应并可读。

Score 0.5: 能操作，时辰刻度或选中埠头不够容易读出。

Score 0.0: 选取目标时交互撞车、文字重叠或入口无法辨认。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；让船同时经历雾景和波纹变化，再拖动时辰，留意帧停顿与资源缺失。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；雾景和派船同屏时响应稳定，无妨碍体验的错误。

Score 0.5: 航程可完整体验，雾和波纹同屏时有小段卡顿。

Score 0.0: 页面仍可体验，但船、篷或水景资源严重缺失，或调时输入长时间冻结。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_043_canal_morning_market

## Skills

## Env

## Warmup
