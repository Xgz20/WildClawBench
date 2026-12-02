---
id: 07_Website_Generation_task_088_tin_collection_box
name: 怀旧铁皮盒个人收藏箱
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 个人空间与创意名片／个人藏品展示盒
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 怀旧铁皮盒个人收藏箱

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个能环绕细看的怀旧铁皮饼干盒个人收藏箱：打开盒盖，里面分层摆着旧火车票、海边贝壳、胶片底片和玻璃弹珠，抬起上层隔板还能看到盒底藏着的手写明信片。点不同物件会凑近亮起暖光并浮现对应回忆（如“2019·绿皮车去大理”“2022·东极岛退潮”），盖上盒盖或开着盖都能切换桌面台灯的暖黄与月光两种氛围。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 开合盒盖与抬起上层隔板均可用 (key: tin_layers_and_lookaround, primary: intent, secondary: mechanism_morph_and_character, weight: 0.18)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一个能环绕细看的怀旧铁皮饼干盒个人收藏箱：打开盒盖，里面分层摆着旧火车票、海边贝壳、胶片底片和玻璃弹珠，抬起上层隔板还能看到盒底藏着的手写明信片。

操作与观察：从桌面绕看闭盒正侧，开盖依次核对车票、贝壳、胶片、弹珠。保持同一机位拍抬起隔板前后，确认盒底才显露手写明信片；按作品路径合盖。盖子可掀或取下，隔板可抬起悬停或移到桌面，若提供放回也可记录。

Score 1.0: 开合盒盖与抬起上层隔板均可用，可清楚从上下两层辨出题定物件和隐藏手写明信片。隔板可保持移出，只需能合盖。

Score 0.5: 可绕看并开合盒盖，各件收藏和可抬隔板齐全，盒底能核对手写明信片，但隔板变化和下层揭露的过程较简。

Score 0.0: 无可环绕的怀旧铁皮盒，盒盖无法开合或上层隔板无法抬起，任一指定上层物件缺失，或隔板抬起后盒底无手写明信片。

### Criterion 2: 逐件触发均可清楚辨认其物、近看效果与回忆 (key: keepsake_memory_mapping_and_lighting, primary: intent, secondary: subject_and_content_presentation, weight: 0.22)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：点不同物件会凑近亮起暖光并浮现对应回忆（如“2019·绿皮车去大理”“2022·东极岛退潮”），盖上盒盖或开着盖都能切换桌面台灯的暖黄与月光两种氛围。

操作与观察：开盒时逐一点车票、贝壳、胶片、弹珠，再抬隔板点明信片，录镜头近看、该物件局部暖光与对应回忆。车票与乘车、贝壳与海岛回忆要对应，示例或同类合理具体文案均可。固定机位，在开盖时切两氛围，闭盖后再切，分别截对照。 此项只核已有收藏品触发结果，原物缺失归箱体陈列项。手写明信片若在凑近亮起暖光后可直接读出手写回忆，也成立。

Score 1.0: 逐件触发均可清楚辨认其物、近看效果与回忆，开盖和闭盖时均可切两类桌面氛围，近物局部暖光在两种氛围下均可辨。

Score 0.5: 各物件与各自回忆能对应，凑近和暖光生效，两种盖态均能切光，但个别光色或近看幅度变化偏小。

Score 0.0: 任一已呈现的收藏物件不能触发凑近、局部暖光和对应回忆三项中的任一结果，回忆错配，或开盖/闭盖中任一状态下不能切到可辨的暖黄与月光两种氛围。

### Criterion 3: 盒体的怀旧观感与藏品一致 (key: tin_and_keepsakes_detail, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：拍盒面、上层物品和底部纸件，观察铁皮边缘、旧票、贝壳、底片、玻璃和纸纹的质感、轮廓与风格；方圆造型和旧化形式自定。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 盒体的怀旧观感与藏品一致，金属、纸张、贝壳和玻璃各有清楚形态或材料表达。

Score 0.5: 各物件造型可辨，铁皮或小件表面表现偏单薄。

Score 0.0: 已呈现的收藏品与盒面材料表达混同，几类物没有可辨的形态。

### Criterion 4: 两种环境光与物件暖光均有明确画面层次 (key: collectors_lamp_and_moonlight, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：对照暖黄、月光与当前局部聚光的画面，观察灯色、材料反光、箱内暗部和背景焦点；灯切换能力另评。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 两种环境光与物件暖光均有明确画面层次，主体与桌面清楚分离。

Score 0.5: 桌面和盒内主要物件可读，一种氛围局部对比弱。

Score 0.0: 暖暗状态画面大面积过曝或死黑，使藏品失去边界。

### Criterion 5: 合拢与开启结构可解释 (key: tin_hinge_and_divider_structure, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从侧面截闭盒与抬隔板，看看盒盖/盒口、底层、嵌隔板和藏品与托面的几何关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 合拢与开启结构可解释，盒口/隔板及底层贴合稳定，藏品比例和支撑可信。

Score 0.5: 上下层尺度可信，少量收藏品或盖边略有错缝。

Score 0.0: 盒盖、隔板和盒底严重比例错配或主藏品大面积浮空、陷入盒体。

### Criterion 6: 开合、层间切换和近看均能读出前后关系 (key: tin_open_close_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录环绕、开合盖、抬隔板与凑近藏品，检查箱壁与低层藏品、隔板、盖边的遮挡及重面、穿插。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 开合、层间切换和近看均能读出前后关系，无影响阅读的几何闪烁穿插。

Score 0.5: 主要遮挡正确，隔板边、玻璃弹珠局部出现短时几何闪面。

Score 0.0: 隔板或盖常大面积穿过箱壁，挡前物件被后物盖住或持续闪面。

### Criterion 7: 入口顺着使用路径清楚显示 (key: box_controls_and_memory_copy, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：在开盖和闭盖查旋转、开盖、亮暗可切入口，并查看抬板、选中物件与当前记忆提示在两态是否易读。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 入口顺着使用路径清楚显示，暖黄和月光下均易辨当前回忆、展开及灯态。

Score 0.5: 多数可用操作能找到，隔板或灯态反馈、回忆对比一处不清。

Score 0.0: 已有触点或灯态难以分辨，回忆文案严重遮挡。

### Criterion 8: 盒体、细件与文字均本地可用 (key: tin_collecting_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线冷载后连续开盖、抬隔板、轮流点藏品和切台灯，记录文字、材料加载及运动卡停。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 盒体、细件与文字均本地可用，环绕与状态交替稳定运行。

Score 0.5: 可看藏品，切亮暗或连续看近景时有可感顿挫。

Score 0.0: 画面可开但资源缺失或长期冻结妨碍查看藏品。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_088_tin_collection_box

## Skills

## Env

## Warmup
