---
id: 07_Website_Generation_task_087_film_darkroom_memories
name: 胶片暗房显影记忆室
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 个人空间与创意名片／暗房显影回忆录
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 胶片暗房显影记忆室

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一间3D私人胶片暗房，抽屉里有“大理洱海 2023”“重庆山城 2024”“漠河雪夜 2025”三卷胶片。拉开抽屉选卷进灯箱，在显影盘看相纸慢慢显出画面并挂上晾晒绳，还能切换暗红安全灯和冷白审片灯。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 三卷标签正确 (key: darkroom_and_labeled_roll_selection, primary: intent, secondary: subject_and_content_presentation, weight: 0.18)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：做一间3D私人胶片暗房，抽屉里有“大理洱海 2023”“重庆山城 2024”“漠河雪夜 2025”三卷胶片。拉开抽屉选卷进灯箱

操作与观察：截图立体暗房、抽屉、灯箱。拉开抽屉，拍三卷标签，逐一选进灯箱对照各卷与底片关系。入口可拖抽屉或点击拉出，转送可由程序完成。

Score 1.0: 三卷标签正确，各卷都可自打开的抽屉选入灯箱，并能核对所选卷和底片对应。

Score 0.5: 立体暗房、抽屉与灯箱和三卷标签、开抽屉与送灯箱均成立，但个别卷在灯箱内的底片与标签关系需额外一步确认。

Score 0.0: 立体暗房及抽屉或灯箱、三个指定标签任一缺失/错配，或抽屉不可开、不能逐卷选入灯箱看见对应底片。

### Criterion 2: 可逐卷追踪从灯箱底片到相纸显出对应画面并挂起该次显影的照片 (key: photo_development_and_light_mode, primary: intent, secondary: environment_and_state_switching, weight: 0.22)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：在显影盘看相纸慢慢显出画面并挂上晾晒绳，还能切换暗红安全灯和冷白审片灯。

操作与观察：用同一机位逐卷记录标签与灯箱底片，再录显影盘内相纸从未显到半显、完整图，随后截同张相纸挂在晾晒绳上；把完整图与挂片并置，核对两者都追溯到本次所选卷。允许自动挂片或只保留当前一张。固定机位分别切安全灯和审片灯，截图相纸与场景变化。

Score 1.0: 可逐卷追踪从灯箱底片到相纸显出对应画面并挂起该次显影的照片，两灯模式对全场和观片区域有对应变化。

Score 0.5: 每卷均可逐步显出对应画面并挂起该张相纸，两灯态实效可辨；个别显影阶段衔接较粗但仍可追踪同一张图。

Score 0.0: 选定任一卷不能在盘内逐步显出对应画面、不可挂起或挂的并非本次显出的同张图，或暗红安全灯与冷白审片灯不可切/不实际改变场景。

### Criterion 3: 胶片与显影器材能从造型辨用途 (key: darkroom_tools_and_photo_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截开启抽屉和挂片状态，观察胶片卷、灯箱、盘、相纸的形态及表面层次；照片可风格化且题面未提供的细节自定。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 胶片与显影器材能从造型辨用途，各卷照片有可区分的题材处理且和展场风格统一。

Score 0.5: 器材和底片可辨，局部造型、材质或照片处理较单薄。

Score 0.0: 既有器物造型普遍混同，卷、相纸和器材无可读层次。

### Criterion 4: 暗红和冷白均保留操作器具和相纸边界 (key: red_and_white_darkroom_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：取同机位的暗红和冷白两状态及相纸半显时画面，看曝光、暗部层次和相纸视觉焦点；色态切换实现另评。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 暗红和冷白均保留操作器具和相纸边界，照明合理引导视线到当前工作区。

Score 0.5: 主要区域能看，红光或冷光一态反差偏弱。

Score 0.0: 大面积死黑或强对比吞没相纸/器材层次。

### Criterion 5: 器材支承、抽屉和悬挂相纸明确 (key: drawer_tray_and_line_attachments, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：截抽屉、灯箱、显影盘和挂绳相对台面的位置，检查抽屉导向、托盘落置、相纸接触及绳支撑。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 器材支承、抽屉和悬挂相纸明确，工作台布局与部件尺度协调。

Score 0.5: 空间支承可信，局部盘脚、抽屉或夹挂位置轻微错位。

Score 0.0: 抽屉/灯箱或显影盘显著浮空，挂片或晾晒绳接点几何错误。

### Criterion 6: 各插入、移出与晾挂状态中的前后关系稳定 (key: film_transfer_and_sheet_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录拉抽屉、底片送灯箱及相纸悬挂，观察抽屉前后、设备边缘与片材遮挡及重面。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 各插入、移出与晾挂状态中的前后关系稳定，无影响观看的穿插。

Score 0.5: 多数动作清楚，局部薄片、轨道或灯箱边缘有微小闪面。

Score 0.0: 纸片和抽屉大片穿过器材，或光箱和底片大面积闪烁错序。

### Criterion 7: 卷和选中状态易读 (key: film_labels_and_safe_light_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：在暗红和冷白条件下读三卷标签并查已有步骤提示、灯态和挂片入口，记录选片反馈。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 卷和选中状态易读，各阶段与灯态转换的使用反馈清楚。

Score 0.5: 能找到步骤，部分卷名或光态/阶段提示略暗或不清。

Score 0.0: 操作入口难发现，已有卷标签或灯切换反馈看不清。

### Criterion 8: 相纸、照片及字体等资源本地加载 (key: darkroom_development_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线冷开连续开屉选卷、显影、挂起及换灯，记录本地照片资源缺失和可感顿挫。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 相纸、照片及字体等资源本地加载，交互和显影持续稳定。

Score 0.5: 暗房可用，连续转送或灯态切换时有明显短停。

Score 0.0: 场景可开但大块资源缺失或显影时反复冻结妨碍体验。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_087_film_darkroom_memories

## Skills

## Env

## Warmup
