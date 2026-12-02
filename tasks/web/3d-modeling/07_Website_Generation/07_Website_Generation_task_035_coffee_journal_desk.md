---
id: 07_Website_Generation_task_035_coffee_journal_desk
name: 手冲咖啡手账书桌
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 个人空间与创意名片／手冲咖啡手账
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 手冲咖啡手账书桌

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一张临窗 3D 手冲咖啡书桌：左边能让鹅颈壶画圈注水，看滤杯滴滤和电子秤计时；右边手账写着“2025 秋季手冲笔记：耶加雪菲日晒 / 92°C / 粉水比 1:15”，翻页看耶加雪菲、曼特宁、瑰夏时，豆罐标签和冲煮目标也跟着切换。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 交互能驱动成圈注水 (key: window_desk_and_pour_brew, primary: intent, secondary: mechanism_morph_and_character, weight: 0.18)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一张临窗 3D 手冲咖啡书桌：左边能让鹅颈壶画圈注水，看滤杯滴滤和电子秤计时

操作与观察：初局截图确认窗、左侧鹅颈壶/滤杯/电子秤；右侧陈设与联动归手账项。先录未注水时滤杯与计时状态，再操作注水录壶或水柱在粉床画圈、滤杯滴滤和秤上计时，结束后对照正常停止。可手拖壶身、按住触发程序画圈或沿轨迹引导。

Score 1.0: 交互能驱动成圈注水，能追踪滤杯滴下，秤在冲煮过程呈现可核对的计时读数。

Score 0.5: 书桌方位与各器物成立，画圈注水、滴滤和电子秤实时计时都可确认，但注水圈或滴滤承接动作细节略简。

Score 0.0: 缺临窗立体书桌或左侧鹅颈壶、滤杯、电子秤中的任一关键器物，不能驱动画圈注水，滤杯无可见滴滤或电子秤不计时。

### Criterion 2: 可逐页核对三种豆与目标和实体罐标签一致 (key: journal_pages_and_brew_mapping, primary: intent, secondary: subject_and_content_presentation, weight: 0.22)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：右边手账写着“2025 秋季手冲笔记：耶加雪菲日晒 / 92°C / 粉水比 1:15”，翻页看耶加雪菲、曼特宁、瑰夏时，豆罐标签和冲煮目标也跟着切换。

操作与观察：拍耶加首页全文（允许排版分行），逐页切曼特宁、瑰夏再回耶加，同图核对所选书页、罐标和目标；停在一页不翻作为对照，避免自动字幕变化误判。后两种冲煮参数由作者合理补充。

Score 1.0: 可逐页核对三种豆与目标和实体罐标签一致，回到耶加时恢复指定 92°C 和粉水比 1:15。

Score 0.5: 首页与三种豆页正确，切换时罐与目标均跟页更新，但个别页面过渡前后存在短暂不同步。

Score 0.0: 首页指定文字/数值缺失或错，三种豆任一不能切换，或翻任一页时豆罐标签及冲煮目标任一未联动/不对应。

### Criterion 3: 器物轮廓与细节能说明冲煮用途 (key: coffee_tools_and_journal_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截桌面两区，比较鹅颈壶长嘴、滤杯、电子秤、豆罐和手账的造型、表面与画面语言；其他手冲器具均自选。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 器物轮廓与细节能说明冲煮用途，纸页、豆罐和临窗桌面材质风格协调。

Score 0.5: 壶、滤杯与纸页分得开，局部桌面或器物表面较单调。

Score 0.0: 已有主要器物的形状/材质普遍混同，壶嘴与滤杯外形缺少辨识度。

### Criterion 4: 窗光衬托操作区 (key: window_light_and_left_right_focus, primary: visual, secondary: composition_and_clarity, weight: 0.13)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截未注水、滴滤与打开新页状态，观察窗侧光、器物反差与画面左右布局；文字能否看清另评。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 窗光衬托操作区，能看清注水与手账两个焦点并有足够取景余量。

Score 0.5: 左右分区看得见，局部壶底或书页附近高光/阴影遮掉一些视觉线索。

Score 0.0: 窗光大面积压过主体，或左右操作区常用画面大幅出界。

### Criterion 5: 壶嘴、滤面、滴落区与秤呈自洽空间层级 (key: kettle_filter_and_scale_geometry, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从正常视面截图壶嘴、滤杯、接水容器或区域、电子秤与桌体的接触，录注水落点及分层摆放；是否触发另评。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 壶嘴、滤面、滴落区与秤呈自洽空间层级，器物尺度和桌面支撑自然。

Score 0.5: 主要几何接合成立，循环注水或局部器具足部存在轻微错位。

Score 0.0: 滤杯、秤或壶大面积悬空/陷入桌面，水柱渲染明显穿入不该经过的实体。

### Criterion 6: 水流、器皿和手账在浏览与交互状态下的空间层次稳定 (key: journal_leaf_and_pour_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录壶体移过滤杯和书页切换的正常画面，观察书页/罐身、桌前后层与透明水流遮挡，不强制有特定翻页动效。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 水流、器皿和手账在浏览与交互状态下的空间层次稳定。

Score 0.5: 整体深度稳定，部分纸边/水线局部偶有几何闪面。

Score 0.0: 水流、壶杯或书页大面积遮挡错序或重面闪烁。

### Criterion 7: 可定位操作和当前页 (key: brew_timer_and_book_controls, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找到注水及翻页入口，验证计时数字、罐标签与目标概况在窗亮和背光处能读，截图反馈。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 可定位操作和当前页，计时、标签及目标的界面反馈清楚易读。

Score 0.5: 基本操作可发现，罐标或过程状态的表达有一处难读。

Score 0.0: 已有注水、翻页触点难找，或计时、标签/目标被遮挡难读。

### Criterion 8: 离线完整加载并稳定支持注水、计时和页面变更 (key: coffee_desk_offline_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：冷载后连续注水两次，交错切三页，记录文字、本地材质或动画的明显运行阻碍。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 离线完整加载并稳定支持注水、计时和页面变更。

Score 0.5: 可体验冲煮和查看手账，两区动作较密时有明显停顿。

Score 0.0: 可打开但资源缺失或持续冻结让滴滤或翻页无法正常体验。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_035_coffee_journal_desk

## Skills

## Env

## Warmup
