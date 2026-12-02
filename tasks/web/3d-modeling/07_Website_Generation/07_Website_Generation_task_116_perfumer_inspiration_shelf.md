---
id: 07_Website_Generation_task_116_perfumer_inspiration_shelf
name: 手作调香师瓶架灵感台
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 个人空间与创意名片／调香作品陈列台
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 手作调香师瓶架灵感台

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个能环绕细看的个人调香师阶梯瓶架灵感台：木质阶梯架上摆着琥珀色与磨砂玻璃精油瓶，桌前放着调香烧杯、滴管和试香纸条。点选“雪松”“佛手柑”“雨后青苔”三支原料瓶会依次吸液滴进烧杯，液面随之变色并升起淡淡彩雾，同时在桌角生成对应气味笔记卡，还能切换午后斜阳与微醺烛光两种桌面氛围。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 能自由绕看含试香纸条的调香台 (key: perfumer_station_and_modes, primary: intent, secondary: environment_and_state_switching, weight: 0.18)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：做一个能环绕细看的个人调香师阶梯瓶架灵感台：木质阶梯架上摆着琥珀色与磨砂玻璃精油瓶，桌前放着调香烧杯、滴管和试香纸条。

操作与观察：从桌前转至侧面，截取阶梯木架、琥珀色与磨砂玻璃瓶、烧杯、滴管与试香纸条；保持机位和配方不动，切换“午后斜阳”和“微醺烛光”，对照桌面和瓶架受光区域。

Score 1.0: 能自由绕看含试香纸条的调香台，琥珀色与磨砂瓶身可分辨。同机位下可清楚看到午后斜阳与微醺烛光作用于桌面的不同氛围。

Score 0.5: 核心调香器具齐备，可环绕且两种氛围均实际作用于桌面；若缺试香纸条、未区分两类瓶身外观，或两种氛围对比偏弱但可辨，记半分。瓶身材质的工艺质量交由视觉项。

Score 0.0: 缺木质阶梯瓶架、精油瓶、调香烧杯或滴管，不能环绕查看其他主要角度，或午后斜阳和微醺烛光任一无法在桌面呈现、仅控件变字。

### Criterion 2: 能分别从三支命名瓶吸液、滴收于杯 (key: three_named_ingredients, primary: intent, secondary: subject_and_content_presentation, weight: 0.22)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：点选“雪松”“佛手柑”“雨后青苔”三支原料瓶会依次吸液滴进烧杯，液面随之变色并升起淡淡彩雾，同时在桌角生成对应气味笔记卡

操作与观察：先录未选瓶时静置的杯面和桌角，再按非默认顺序选择三瓶。每次录取液、入杯、随后或同步发生的液色/彩雾和新笔记卡，核对气味标签归属；接受与桌角位置对应的可读浮层，文案和保留几张卡自定。

Score 1.0: 能分别从三支命名瓶吸液、滴收于杯，入杯后杯面随原料变化并升起彩雾，桌角笔记归属对应原料。

Score 0.5: 三瓶均能取液入杯，液色、彩雾和各自气味卡都有明确因果；某个反应较弱但经前后帧可认出。

Score 0.0: 任一命名瓶不能选取、选后无吸滴入杯过程、任一选瓶无可辨的与入杯对应的液色或彩雾变化，或缺对应气味笔记卡；静置时与选瓶后无区别也判零。

### Criterion 3: 木质架、琥珀与磨砂瓶、调香器皿各有合适的造型和表面层次 (key: form_perfumery_workbench, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：对照阶梯木架、两类玻璃瓶及滴管的轮廓、表面和比例设计，关注它们是否像同一套调香用具。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。仅评已有内容的画面质量，主体或功能缺失归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 木质架、琥珀与磨砂瓶、调香器皿各有合适的造型和表面层次，整体风格统一。

Score 0.5: 木架与玻璃器皿有基本区分，但瓶肩、杯沿或工具的细节处理相对单调。

Score 0.0: 架、瓶、杯的造型近乎同色同形，缺乏陈列和工具的细节处理。

### Criterion 4: 两种光照有各自层次 (key: perfumery_lighting_quality, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：在同视角对照午后桌面和烛光桌面，观察架层纵深、杯中透明液色和彩雾能否同时看清。只看已有状态的表现质量。仅评已有内容的画面质量，主体或功能缺失归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 两种光照有各自层次，架层和透明杯轮廓清楚，淡彩雾衬托液色且保留杯体细节。

Score 0.5: 木架和烧杯能读清楚，但一态的明暗过渡突兀，或彩雾压过杯中液色。

Score 0.0: 任一正常状态下器具因大片过曝或糊成暗块难看清，或彩雾完全淹没杯口。

### Criterion 5: 阶梯陈设和桌面用品贴合自然 (key: tiers_and_contact, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在广角和侧面检查瓶底接触各级台阶、烧杯与试香纸接地、滴管相对杯口的尺度。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 阶梯陈设和桌面用品贴合自然，杯口与滴管的尺度、可达位置合理。

Score 0.5: 静止摆放关系整体可靠，有个别瓶底或纸条略浮空或陷入桌面。

Score 0.0: 成组瓶体大幅浮空、陷进台阶或杯与桌板错位。

### Criterion 6: 滴落经过合理开口 (key: droplet_glass_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：观察滴管越过架层到杯口、液滴落进透明杯和雾升起的途中帧，并从可达侧面检查玻璃前后层。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 滴落经过合理开口，杯液和雾的深度有连续性，玻璃及架层无遮挡跳变或明显重面闪烁。

Score 0.5: 杯内外多数时候分明，有一次滴入或透明边缘出现轻微错层。

Score 0.0: 滴管反复穿过瓶身或杯壁，或液滴长期飘在不应出现的杯外位置，或瓶层大面积闪烁。

### Criterion 7: 三支瓶可明确区分和选择 (key: bottle_selection_and_notes, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：不看源码寻找三支原料、环绕与氛围入口，检查笔记与当前瓶标签在两种光照下是否易读；可直接点瓶或用可辨识的入口选择。本项只评已有入口及反馈是否可达、可读，功能缺失归题意。

Score 1.0: 三支瓶可明确区分和选择，灯态有清楚反馈，笔记在两种环境中均可读，视角操作不抢占点选。

Score 0.5: 主要入口可达、笔记可看，但标签对比或环绕与点按的区分欠清楚。

Score 0.0: 瓶与灯控难以发现、常误选相邻瓶，或笔记大面积被遮挡而难读。

### Criterion 8: 离线运行与交互流畅 (key: perfumer_offline_loop, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。连续选三瓶并切两种灯光和环绕，留录屏与网络记录；若另有声音或摄像头输入，验证点击后发声及无摄像头的鼠标或触控路径。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 断网可用，连续滴液和双氛围切换均稳定，无实质干扰体验的加载或输入问题。

Score 0.5: 可离线完成品香步骤，但连续滴入或烛光切换时偶见卡顿。

Score 0.0: 入口可开但需外网才能正常加载部分内容，或滴液、多雾时的严重卡顿妨碍继续体验。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_116_perfumer_inspiration_shelf

## Skills

## Env

## Warmup
