---
id: 07_Website_Generation_task_060_mangrove_stilt_village
name: 红树林潮间带高脚渔村
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／潮间带渔村
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 红树林潮间带高脚渔村

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一个可自由环绕查看的立体红树林潮间带高脚渔村切块。透明河口切面内密布红树林支柱根，挂着“红树渔湾”木牌的高脚渔屋由木栈浮桥和竹吊网相连，水底有竹编潮汐鱼栅，岸边停着木舢板。支持调节潮汐和风浪大小，联动水面升降与浪涌倾斜：涨潮漫过气生根，浮桥与舢板随水浮起、鱼群游进鱼栅；手动闭合潮闸并升降吊网，可在退潮露出滩涂时截留渔获，还能切换渔屋晾晒渔获架与夜间渔火状态。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 高脚屋及根系、鱼栅清楚立于同一河口 (key: tidal_village_and_float, primary: intent, secondary: environment_and_state_switching, weight: 0.18)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：请做一个可自由环绕查看的立体红树林潮间带高脚渔村切块。透明河口切面内密布红树林支柱根，挂着“红树渔湾”木牌的高脚渔屋由木栈浮桥和竹吊网相连，水底有竹编潮汐鱼栅，岸边停着木舢板。支持调节潮汐和风浪大小，联动水面升降与浪涌倾斜：涨潮漫过气生根，浮桥与舢板随水浮起、鱼群游进鱼栅

操作与观察：手动环绕并截水上、水下，逐点核对题定物与“红树渔湾”木牌原文。固定角度分别控制潮位和风浪，录像风浪引起浪涌倾斜或浮具随浪俯仰，并对照低潮/高潮的气生根、浮桥、舢板与入栅鱼群。

Score 1.0: 高脚屋及根系、鱼栅清楚立于同一河口，潮浪参数分别改变水高与动态，涨潮能见漫根、浮桥及舢板上浮和鱼入栅。

Score 0.5: 水上水下各类别可环视，潮位、风浪及指定后果齐全，某些幅度较弱但可辨。

Score 0.0: 不能环视、透明河口与任一题定类别缺失或“红树渔湾”木牌缺失、错字，或潮与浪不能调、高潮不漫根、浮桥/舢板任一不随水上浮、无鱼入栅或无浪涌倾斜表现。

### Criterion 2: 关闸、升降网以对应现场操作 (key: gate_net_harvest_and_house_modes, primary: intent, secondary: mechanism_morph_and_character, weight: 0.22)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：手动闭合潮闸并升降吊网，可在退潮露出滩涂时截留渔获，还能切换渔屋晾晒渔获架与夜间渔火状态

操作与观察：从相同的涨潮入鱼条件做两次退潮：先让潮闸保持未合且不升网作对照，再手动合闸、操作吊网升降，录相近低潮水位下的露滩与截留差异。可自然等待下一潮或通过已有方式恢复，不要求复位按钮或单独计数。切换晾晒架与夜间渔火，分别截架和渔屋亮区。

Score 1.0: 关闸、升降网以对应现场操作，低潮露滩使留鱼结果可对照；渔获架和夜间渔火各可见地切换。

Score 0.5: 闸、网、退潮截获及两种渔屋状态都能做，留鱼结果实际受用户作业影响，部分动作、获鱼及光线区别偏弱。

Score 0.0: 无法手动合闸或真实升降吊网，退潮不露滩涂、无法截住渔获或截留完全不受闸与网的操作影响，或晾晒/夜渔火任一不可切换到场景中。

### Criterion 3: 高脚木构、竹栅和红树根各有细节 (key: mangrove_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截木栈桥、竹编鱼栅和气生根，比较木竹、浅滩与叶冠形貌。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 高脚木构、竹栅和红树根各有细节，整体自然协调。

Score 0.5: 材质与风格可辨，竹篱或根网细节偏少。

Score 0.0: 渔屋桥根形色粗疏且混为一体，切块缺少统一造型。

### Criterion 4: 半透明水体显出深浅 (key: estuary_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：对比昼间露滩与夜间渔火同视景，观察半透明水下根网和水上木作的明暗。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 半透明水体显出深浅，灯光和木屋、根景互相衬托。

Score 0.5: 水上水下可读，浅滩或夜色层次偏平。

Score 0.0: 水面反光或渔火过曝，河口切面与滩涂糊在一起。

### Criterion 5: 水上与水下构图有平衡 (key: village_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：首景和截留状态中检查渔屋、鱼栅与浮桥摆位是否便于观看。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 水上与水下构图有平衡，潮闸、鱼栅和吊网也有观察空间。

Score 0.5: 主体齐全，低处作业区画面略局促。

Score 0.0: 首屏大幅裁掉水下区、屋或渔获区，或界面挡住它们。

### Criterion 6: 主支柱和竹构合理接合 (key: stilt_and_floating_fit, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：近看高脚屋木柱、栈桥搭接、舢板水线和竹网绳的固定。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 主支柱和竹构合理接合，浮具与随水运动支点清楚。

Score 0.5: 主要支承和水线成立，零星立柱接缝或桥脚略偏。

Score 0.0: 固定支柱不接滩或屋、吊网脱绳，舢板相对水面明显漂空。

### Criterion 7: 水陆遮挡随潮位稳定 (key: tidal_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录涨潮、鱼进栅和吊网升降途中，检查水面排序、鱼与实体的几何净空。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 水陆遮挡随潮位稳定，网、栅、船和鱼运动无明显硬穿。

Score 0.5: 大部分层次稳定，滩边或网口有局部穿面。

Score 0.0: 鱼长期穿过实体网壁、网穿木构，透明水面明显跳层或重面闪。

### Criterion 8: 水况、捕鱼和渔屋控制可直观区分 (key: fishing_controls_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从首景找到潮、浪、潮闸、吊网、晾晒及渔火入口，截下控制状态与提示。

Score 1.0: 水况、捕鱼和渔屋控制可直观区分，输入预期及反馈易读。

Score 0.5: 能完成体验，某一状态反馈容易混淆。

Score 0.0: 作业入口难发现，开闸和合闸状态或夜间文字难辨。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；高浪时升降吊网并环看水底，再切到夜态，查输入连贯性和加载；附加声/手势按运行约定测试。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；水陆与鱼网同时运动时稳定，静态资源可离线加载。

Score 0.5: 过程可验，浪大和移动水下镜头时会短时卡顿。

Score 0.0: 页面仍可体验，但外部资源或鱼水叠加使局部失效或操作持续冻结。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_060_mangrove_stilt_village

## Skills

## Env

## Warmup
