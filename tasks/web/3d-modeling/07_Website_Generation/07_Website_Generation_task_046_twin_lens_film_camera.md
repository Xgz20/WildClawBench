---
id: 07_Website_Generation_task_046_twin_lens_film_camera
name: 复古中画幅双反胶片相机
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 桌面玩具与机械／双反胶片相机模拟
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 复古中画幅双反胶片相机

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一台摆在书桌上的复古中画幅双反胶片相机，各处机关都要联动起来：点顶扣按序弹开四片式腰平取景罩，露出里面的毛玻璃取景屏；拧侧面调焦手轮带动上下双镜头前板同步伸缩，同时联动改变对焦刻度与毛玻璃画面清晰度。拨动光圈环可见多片金属叶片同心开合；摇动过片曲柄同时给快门上弦并让片数从 1 到 12 递增，按下快门叶片瞬时开闭后锁止防重拍，须再次过片才解锁；打开后背片仓能看到双卷轴和胶片随过片同步卷进。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 按序弹开四片见毛玻璃 (key: tlr_hood_focus_aperture, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：请做一台摆在书桌上的复古中画幅双反胶片相机，各处机关都要联动起来：点顶扣按序弹开四片式腰平取景罩，露出里面的毛玻璃取景屏；拧侧面调焦手轮带动上下双镜头前板同步伸缩，同时联动改变对焦刻度与毛玻璃画面清晰度。拨动光圈环可见多片金属叶片同心开合

操作与观察：拍书桌双反整体和顶部、前板，录顶扣→四片罩依序打开→露屏；转侧面调焦手轮来回两次，截上下镜头前板、对焦刻度与屏面清晰度；改变光圈观察金属叶片同心开合。辅助入口可同步驱动机件。

Score 1.0: 按序弹开四片见毛玻璃，从侧轮调焦使双镜头前板同步伸缩且刻度和毛玻璃清晰度可核对，光圈环驱动多个叶片径向一致开合。

Score 0.5: 主体、四片罩及毛玻璃、对焦三联动和光圈开合均成立；罩片先后或焦点变化需连续画面辨识。

Score 0.0: 缺桌上复古中画幅双反立体主体或任一对应机件，四片罩不能按序打开露屏，双镜头前板、对焦刻度或毛玻璃清晰度中任一不随调焦改变，或无多片叶片同心开合。

### Criterion 2: 曲柄过片的计数与同步胶片卷进可核对 (key: film_advance_shutter_and_interlock, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：摇动过片曲柄同时给快门上弦并让片数从 1 到 12 递增，按下快门叶片瞬时开闭后锁止防重拍，须再次过片才解锁；打开后背片仓能看到双卷轴和胶片随过片同步卷进。

操作与观察：记录过片前、摇曲柄到一格、拍摄叶片瞬开闭、未再过片连续按不重拍、再过片解锁；核对片数 1 到 12 的全过程。打开后背另录双卷轴及胶片同步卷进。12 张之后行为由作者选择，必要时逐帧核对快速快门。

Score 1.0: 曲柄过片的计数与同步胶片卷进可核对，每次上弦只允许一次快门瞬开闭，再次过片才准拍，打开后仓可看清双轴运转。

Score 0.5: 上弦、1 至 12、瞬开闭与复锁、双卷轴和胶片联动均可验证，某段片窗更新或叶片来回需逐帧才清楚。

Score 0.0: 不能用曲柄过片上弦、片数缺失或不按 1 至 12 递增、快门无瞬间开闭/不锁止/再次上弦不解锁，或后背打不开、看不到双卷轴和胶片实际过卷。

### Criterion 3: 镜头、壳、金属件与毛玻璃层次清楚 (key: form_vintage_tlr_camera, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：对照相机闭合、掀罩和后背开的视图，看复古机壳、镜头、腰平取景和胶卷机件的造型与材质连贯性。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 镜头、壳、金属件与毛玻璃层次清楚，闭合与打开造型协调。

Score 0.5: 有复古机械语言，侧边或后仓细节偏单薄。

Score 0.0: 相机机身、双镜头和仓盖轮廓与表面处理过度混同。

### Criterion 4: 可用取景充分呈现双镜、叶片与毛玻璃 (key: camera_aperture_and_screen_view, primary: visual, secondary: composition_and_clarity, weight: 0.13)

验收分类：视觉表现／构图与画面清晰度

操作与观察：拍打开取景罩和光圈叶片区域，查看亮暗与构图是否清楚表现屏、前板及叶片，不重评联动有无。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 可用取景充分呈现双镜、叶片与毛玻璃，光暗与材质层次明确。

Score 0.5: 屏及镜头大体清楚，部分叶片和玻璃的反差偏低。

Score 0.0: 高光糊掉镜面、叶片或毛玻璃，主要机构常被画面边切掉。

### Criterion 5: 外壳、镜头前板、罩片和卷轴都稳妥对位 (key: tlr_plate_hood_and_spools, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：截静止结构看四片罩铰接、双镜头装在前板、后仓双卷轴与胶片贴合、桌面支撑。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 外壳、镜头前板、罩片和卷轴都稳妥对位，胶片尺度与后仓相合。

Score 0.5: 主部件支撑成立，罩边或卷轴触点有轻微错缝。

Score 0.0: 镜头主体或后背卷轴显著离位，罩片与实际铰接关系断裂。

### Criterion 6: 机关全程保持连续遮挡 (key: tlr_optical_mechanics_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录取景罩开片、双镜伸缩、光圈叶片及后仓卷片，有可转角度时换角核对机械层。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 机关全程保持连续遮挡，无明显穿插、露空或重面闪烁。

Score 0.5: 动作主要层次成立，个别金属边或蒙片短时闪面。

Score 0.0: 罩片/叶片大面积互穿或闪烁，胶片跨越实心机壳，前板深度严重错乱。

### Criterion 7: 各机关入口能快速找到 (key: camera_mechanism_discovery, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：依次找顶扣、侧轮、光圈、过片曲柄、快门和后背，记录片数窗、锁止/可拍反馈与刻度可读性。可场景直点或同步控件，只评已有入口。

Score 1.0: 各机关入口能快速找到，片数、焦距、能否再拍的反馈清楚。

Score 0.5: 主操作可达，但何时需过片或当前刻度的提示偏弱。

Score 0.0: 已有操作难找或误点相邻件，片数和对焦刻度大面积不可读。

### Criterion 8: 离线加载齐全 (key: camera_offline_repeated_advance, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。冷启后连过片、按快门、开罩和后仓，检查常规连续操作是否导致冻结。可选声音由点击激活；若有摄像头手势，禁用后用鼠标或触控。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 离线加载齐全，打开多个机关、过片与拍摄反复尝试响应稳定。

Score 0.5: 可完成本地流程，开后仓或连过片时偶有顿挫。

Score 0.0: 可开但关键组件依赖外网或重复过片时显著卡死。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_046_twin_lens_film_camera

## Skills

## Env

## Warmup
