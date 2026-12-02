---
id: 07_Website_Generation_task_086_architectural_model_gallery
name: 清水混凝土建筑模型陈列室
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 个人空间与创意名片／建筑模型作品集
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 清水混凝土建筑模型陈列室

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一间清水混凝土风格的 3D 建筑师模型陈列室，三座带透明防尘罩的展台分别陈列《滨海图书馆（厦门，2023，3200㎡）》《山谷茶亭（莫干山，2024，460㎡）》《云端美术馆（成都，2025，5800㎡）》三件缩尺模型。点选展台时防尘罩自动升起、视角拉近环绕并显示建筑信息与设计理念；拖动“结构拆解”可将屋顶、楼板和立面上下分层展开细看中庭，拖动“日照时段”能让阳光随时间掠过天窗与格栅，实时改变模型上的投影。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 三台模型在清水混凝土空间中分区陈列 (key: concrete_gallery_and_model_selection, primary: intent, secondary: subject_and_content_presentation, weight: 0.22)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：请做一间清水混凝土风格的 3D 建筑师模型陈列室，三座带透明防尘罩的展台分别陈列《滨海图书馆（厦门，2023，3200㎡）》《山谷茶亭（莫干山，2024，460㎡）》《云端美术馆（成都，2025，5800㎡）》三件缩尺模型。点选展台时防尘罩自动升起、视角拉近环绕并显示建筑信息与设计理念

操作与观察：初始截三台和清水混凝土空间，先点未开一台，录该透明罩升起以及镜头近移环绕，截图建筑信息、设计理念及对应模型；对余两台逐一重复，核对滨海图书馆/厦门/2023/3200㎡，山谷茶亭/莫干山/2024/460㎡，云端美术馆/成都/2025/5800㎡。理念内容由作者创作，应分别匹配模型。

Score 1.0:  三台模型在清水混凝土空间中分区陈列，逐个点选时相应罩升起并拉近绕看，固定事实与每件独立设计理念配对。

Score 0.5:  三台和各罩齐备，逐一点选都能升罩、拉近环绕并显示准确文字及对应理念，但局部镜头落点/绕看幅度稍窄仍可看清。

Score 0.0: 清水混凝土立体陈列室、三座独立透明防尘罩及缩尺模型中任一缺失，任一展台不能触发提罩、近移环绕、对应信息及理念，或题定建筑信息不正确。

### Criterion 2: 可连续从合拢到分层再回位并观察中庭 (key: exploded_structure_and_sunlight_shift, primary: intent, secondary: mechanism_morph_and_character, weight: 0.18)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：拖动“结构拆解”可将屋顶、楼板和立面上下分层展开细看中庭，拖动“日照时段”能让阳光随时间掠过天窗与格栅，实时改变模型上的投影。

操作与观察：对选中的模型把结构从合拢拖到中间及最大拆解，记录屋顶、楼板、立面分层、露出中庭，再拖回。固定结构值和机位，拖两个时段加中间值，记录阳光掠过天窗/格栅造成投影移动，复测三台。允许程序投影近似。 逐一选择三座模型，各做一次结构拆解，核对都能展开并看到各自中庭。

Score 1.0: 可连续从合拢到分层再回位并观察中庭，经天窗与格栅形成并投在各模型上的光影随日照时段实时变化。

Score 0.5: 连拖可显示三个结构部分分层及中庭，各模型有时段相关的投影变化，但某处拆解层距或影子移动差别较小。

Score 0.0:  拖动不改变结构，屋顶、楼板、立面任一不能形成上下分层或看不到中庭，或日照时段不改变天窗/格栅影响下的模型投影。

### Criterion 3: 三个模型形态有各自建筑特征 (key: architectural_models_and_concrete_finish, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：分拍三件模型、罩和展墙，观察缩尺建筑的立面组织及清水混凝土空间质感，设计细部自定。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 三个模型形态有各自建筑特征，混凝土、透明罩和模型材料构成统一展陈风格。

Score 0.5: 三座建筑外形可区分，个别立面或混凝土表面表现偏单调。

Score 0.0: 模型与展具造型雷同或材质缺层次，既有的三个建筑轮廓难区分。

### Criterion 4: 光影强化建筑体块和分层结构 (key: gallery_models_sunlight_composition, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：截展示全景和日照斜影的模型近景，检查建筑剖层、日照高光和背景的明暗与取景。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 光影强化建筑体块和分层结构，取景突出当前模型而有层次。

Score 0.5: 大部分展示区域可读，一处近景或格栅光斑局部层次偏平。

Score 0.0: 暗处看不见主要拆解层，或阳光过亮让已有关注区域变成色块。

### Criterion 5: 展台、罩与模型支承关系协调 (key: model_plinth_and_layer_alignment, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：拍防尘罩与展台落合、模型基座及拆解复合前后的层对齐，观察屋顶与楼板、立面和中庭的几何尺寸。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 展台、罩与模型支承关系协调，原位和展开各层的几何对应关系清楚。

Score 0.5: 模型、罩和展台配合基本可信，少数部件复位有轻微缝隙。

Score 0.0: 罩与座大幅错开，缩尺模型普遍悬离展台或拆解后无法从几何关系看出归位。

### Criterion 6: 升罩与拆解时各层遮挡关系清楚 (key: model_cover_and_explosion_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录升罩、绕近和逐层拆解，观察透明罩前后排序、多层组件重面及镜头是否穿墙露空。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 升罩与拆解时各层遮挡关系清楚，正常运镜无影响阅读的穿插重面。

Score 0.5: 多数视面立体稳定，某个透明角或层板交叠时有小范围闪面。

Score 0.0: 透明件和实体顺序大范围颠倒，或拉近持续穿模、露空和闪烁。

### Criterion 7: 选台、连续调参手势和当前状态清楚 (key: exhibit_select_sliders_and_copy, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：在三台中试选台和连续拖两类参数，核对选中提示、信息、理念及位置刻度在明暗两态是否可读。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 选台、连续调参手势和当前状态清楚，建筑数据与理念正常可读。

Score 0.5: 入口可识别，某个时段标识、选中提示或文案可读性不佳。

Score 0.0: 已有选台或拆解/日照入口难发现，展签文案大面积遮挡。

### Criterion 8: 本地模型和字体完整 (key: architecture_gallery_offline_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线冷开并连选三台，连续拖拆解、改日照，记录透明罩与模型变动较密处的资源异常和卡顿。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 本地模型和字体完整，升罩、转视角、拆解和投影更新均运行稳定。

Score 0.5: 主要路径均能操作，多层模型展开或影子更新有短暂停顿。

Score 0.0: 能打开但本地模型/材质缺失或反复冻结妨碍观展。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_086_architectural_model_gallery

## Skills

## Env

## Warmup
