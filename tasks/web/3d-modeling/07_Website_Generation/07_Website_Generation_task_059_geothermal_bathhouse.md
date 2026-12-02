---
id: 07_Website_Generation_task_059_geothermal_bathhouse
name: 火山地热温泉浴场剖面
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／地热浴场剖面
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 火山地热温泉浴场剖面

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一座可环绕观看的立体火山地热温泉剖面箱庭。地表是挂着“玄武云汤”木牌的木构露天浴场，含竹篱凉亭、引水槽与三层阶梯汤池；地下纵切展示玄武岩裂隙、炽热岩浆热脉、地下蓄水层和输热管道。提供岩浆热脉、冷水补给阀和减压蒸汽阀三组滑块，联动计算各池水温与管网压强：热流穿透蓄水层冒起气泡与水面热雾；压强超限时泄压阀喷蒸汽柱并亮红灯报警（可开关提示音）；水温稳在38℃到42℃区间时，池畔暖灯亮起并保持平稳热雾。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 环绕可清楚分辨地上三层汤池和完整地下热流路径 (key: thermal_bath_section, primary: intent, secondary: subject_and_content_presentation, weight: 0.18)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：请做一座可环绕观看的立体火山地热温泉剖面箱庭。地表是挂着“玄武云汤”木牌的木构露天浴场，含竹篱凉亭、引水槽与三层阶梯汤池；地下纵切展示玄武岩裂隙、炽热岩浆热脉、地下蓄水层和输热管道。提供岩浆热脉、冷水补给阀和减压蒸汽阀三组滑块，联动计算各池水温与管网压强：热流穿透蓄水层冒起气泡与水面热雾

操作与观察：从上层木牌到地下侧面环绕截图，核木构、凉亭、引水槽、三层池、裂隙、热脉、蓄水与管线，再录像确认可看到热流穿蓄水层起泡及池面热雾。

Score 1.0: 环绕可清楚分辨地上三层汤池和完整地下热流路径，热流入蓄水层后泡与池雾连贯可见。

Score 0.5: 全部类别和层次可环看，起泡与热雾都可辨，部分细微变化或构件比较简略。

Score 0.0: 可环绕的双层立体剖面、题定任一主要物件/“玄武云汤”标牌或热流起泡/池面热雾任一缺失。

### Criterion 2: 三控在实际状态中改变池温与管压 (key: pressure_and_comfort_logic, primary: intent, secondary: environment_and_state_switching, weight: 0.22)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：提供岩浆热脉、冷水补给阀和减压蒸汽阀三组滑块，联动计算各池水温与管网压强：热流穿透蓄水层冒起气泡与水面热雾；压强超限时泄压阀喷蒸汽柱并亮红灯报警（可开关提示音）；水温稳在38℃到42℃区间时，池畔暖灯亮起并保持平稳热雾。

操作与观察：各滑块从初态逐一调整，截各池温及管压。先录非超压时无告警，再调到超压录泄压蒸汽柱、红灯及点击启用的可关声音。解除超压后在稳定水温落在 38℃–42℃（含端点）时截池畔暖灯与平稳雾，取区间外对照。各池与压强可用温标或仪表。 各池有温差梯度时，按作品标示的主池或明确参与判定的池做区间内外对照，不要求所有池同时同温。

Score 1.0: 三控在实际状态中改变池温与管压，超限、解除、温区内外行为分别与读数一致；红灯、蒸汽与可关声音及暖灯平雾有明确对照。

Score 0.5: 三控及各池温/压联动成立，能达到超压和合适温区，其规定输出都在，个别指示或雾的区别偏弱。

Score 0.0: 任一滑块或温度/压强实质联动缺失；超压无阀喷汽、无红灯、无可开关提示声；稳定在 38℃–42℃ 无暖灯或无平稳热雾。

### Criterion 3: 竹木、台阶、岩隙和热脉各有清楚质感 (key: bathhouse_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截木牌亭、池阶和剖面红热岩层近处，评木竹、玄武岩与管路的形色处理。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 竹木、台阶、岩隙和热脉各有清楚质感，剖面整体风格统一。

Score 0.5: 木构和火山岩的体系基本统一，亭子或管壁造型偏薄。

Score 0.0: 露天浴场与地层像无关粗模，缺少尺度一致的制作细节。

### Criterion 4: 炽热地层与露天汤池的明暗主次明显 (key: geothermal_lighting, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：在同机位看正常水温与超压景，评地下热脉、汤池雾和木构的亮暗层次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 炽热地层与露天汤池的明暗主次明显，暖灯与热雾不压掉主体轮廓。

Score 0.5: 上下面可分，岩浆周围或池面雾层较平。

Score 0.0: 发光区域或汽柱过曝，吞没地层/木构大半。

### Criterion 5: 地上汤池与地下管路各有足够占比 (key: bath_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截首图和半侧视，查三层池、地下热脉和告警区域的画面分配。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 地上汤池与地下管路各有足够占比，热脉到池面阅读顺序清楚。

Score 0.5: 上下都在框内，部分池或剖面边缘略局促。

Score 0.0: 地上或地下主体大幅裁切，控制区掩住管线或主池。

### Criterion 6: 地上亭池接地 (key: bath_support_and_pipes, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在剖面侧面核木亭支柱、阶梯池承托和输热管与地层、池的接点。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 地上亭池接地，地下地层和热管相对位置、尺度和连接可信。

Score 0.5: 整体受托合理，个别阀脚、竹篱或管口偏离。

Score 0.0: 主要木构浮离地台、池体明显悬空或主输热管断裂悬空。

### Criterion 7: 多层水汽在对应空间发生 (key: vapor_and_pool_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：环视并连录超压泄汽和正常水泡，观察泡雾中心、输热表面及透明池水前后层。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 多层水汽在对应空间发生，地层和水面各角度稳定。

Score 0.5: 主要层次稳定，出汽口或水面局部轻微穿面。

Score 0.0: 大片泡雾穿实体池壁、动水面闪烁或遮挡严重错误。

### Criterion 8: 三控及开关入口直观 (key: pressure_control_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：由首屏寻找三组滑块及开声、静音，截超压与合格温区的读数和状态标识。

Score 1.0: 三控及开关入口直观，温压和超限反馈易读。

Score 0.5: 可操作，个别滑块或告警、温标文字较难辨。

Score 0.0: 不能找到各控件或温压文字、阀门状态难以读出。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；点击启声后做一次压力超限，再连续调三滑块与转视角，查加载和持续响应。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；本地离线正常，点击激活并可静音，极端工况下仍可操作。

Score 0.5: 可完成联动，雾和汽柱重叠时偶有卡顿。

Score 0.0: 页面仍可体验，但异常依赖或气泡雾导致长期冻结，音频拦截阻塞体验。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_059_geothermal_bathhouse

## Skills

## Env

## Warmup
