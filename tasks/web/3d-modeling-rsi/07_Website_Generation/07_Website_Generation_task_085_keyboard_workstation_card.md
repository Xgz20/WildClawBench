---
id: 07_Website_Generation_task_085_keyboard_workstation_card
name: 机械键盘工位个人名片
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 个人空间与创意名片／键盘交互名片
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 机械键盘工位个人名片

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一把桌上的 3D 机械键盘个人名片，可环绕查看。外壳刻着“陈默 · 全栈前端工程师 / 深圳”，设四枚特制功能键：“关于我”“代表项目（《星图协作引擎》《低延迟画板》）”“技术栈（界面交互与全栈架构）”“联系方式（chenmo@studio.cn）”。鼠标点击或键盘按键均可压下回弹，触发底座灯带涟漪和顶部小屏联动切页；按键可听见青轴或茶轴清脆声响并支持静音，旋转右上角金属旋钮可连续调节背光亮度与桌面冷暖光。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 主动换面能看到身份与控制件 (key: keyboard_identity_and_feature_mapping, primary: intent, secondary: subject_and_content_presentation, weight: 0.22)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：做一把桌上的 3D 机械键盘个人名片，可环绕查看。外壳刻着“陈默 · 全栈前端工程师 / 深圳”，设四枚特制功能键：“关于我”“代表项目（《星图协作引擎》《低延迟画板》）”“技术栈（界面交互与全栈架构）”“联系方式（chenmo@studio.cn）”。鼠标点击或键盘按键均可压下回弹，触发底座灯带涟漪和顶部小屏联动切页

操作与观察：绕桌面键盘，录刻字、顶部小屏、底座灯带。依次点四键，再用实体键盘上的映射键复测；每项记录压下回弹、底灯涟漪、顶部对应行/页，核对两项目、技术栈文案和邮箱，避免沿用上一页。关于我补充文案可自定。

Score 1.0: 主动换面能看到身份与控制件，任一输入逐个操作均能对应压下回弹、底座涟漪及顶部四种不同介绍页，信息准确。

Score 0.5: 造型和刻字、环绕、四功能键、所有对应文案、两种输入和三种可见反馈均成立，但某次顶屏切换和回弹只有轻微时序瑕疵。

Score 0.0: 缺立体桌面键盘、手动环绕、指定身份印刻、任一特制键、底座灯带或顶屏，四项内容任一错配，或鼠标与键盘任一路径不能实际压下回弹并触发涟漪、切页。

### Criterion 2: 点击激活后按键有清晰对应的声响 (key: switch_click_and_backlight_knob, primary: intent, secondary: environment_and_state_switching, weight: 0.18)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：按键可听见青轴或茶轴清脆声响并支持静音，旋转右上角金属旋钮可连续调节背光亮度与桌面冷暖光。

操作与观察：用鼠标点击激活声音后测试按键青轴或茶轴声与静音，从同机位录低端、中间、高端的键盘背光和桌面冷暖变化，核对是右上旋钮作用；允许鼠标拖动或与旋钮对应的连续操作。 静音后复按同一键确认无声，解除静音后再按确认声响恢复。

Score 1.0: 点击激活后按键有清晰对应的声响，静音立即可辨；旋钮连续调亮暗和桌面冷暖，同一机位可看出端点和中间值。

Score 0.5: 至少一种题述轴声可听并能静音，右上旋钮连续改变键盘背光和桌面冷暖，但其中一处中间值差异微弱。

Score 0.0: 按键无可闻青轴/茶轴感的声响或不能静音，右上金属旋钮不存在/不可操作，或背光亮度与桌面冷暖中任一无连续改变。

### Criterion 3: 键帽、边框、屏框和旋钮造型各有用途线索 (key: mechanical_keyboard_body_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截键帽近景、金属旋钮及外壳，比较键帽轮廓、刻字工艺表达和桌面配饰风格；键盘一般键数和配列不限定。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 键帽、边框、屏框和旋钮造型各有用途线索，工位风格一致。

Score 0.5: 键帽和外壳可辨，个别键区表面质感或帽体层次单薄。

Score 0.0: 已有键帽、壳和旋钮造型近乎混同，构造外观缺乏层次。

### Criterion 4: 冷暖端点均保留机身轮廓与桌面层次 (key: keyboard_illumination_and_framing, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：在低亮、较亮、桌面冷暖端点和涟漪峰值比较机位及曝光；只评光色表现，涟漪/调参是否实现归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 冷暖端点均保留机身轮廓与桌面层次，涟漪能衬托键盘但不洗白主体。

Score 0.5: 键区和工位焦点可辨，部分涟漪或按键近处高光偏溢出。

Score 0.0: 大片强光或暗色吞掉键帽与机身边缘，摆位使关键键区出画。

### Criterion 5: 键帽、旋钮和屏幕均有明确安装位 (key: keycaps_chassis_and_knob_fit, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：用斜侧截键帽与键盘台体、顶屏、旋钮和桌面的接合，拍静止与单键按下两帧。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 键帽、旋钮和屏幕均有明确安装位，压下状态与底座尺度合理，键盘接地可靠。

Score 0.5: 主要部件齐整，个别按键/屏框接缝稍空或偏位。

Score 0.0: 多个键帽或旋钮悬空、屏幕和机身大块脱开，尺度不可信。

### Criterion 6: 常用视角中几何连续 (key: keyboard_motion_and_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录按下、回弹、旋钮转动与绕看，判断键帽面、灯带和桌面层的遮挡前后及重面。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 常用视角中几何连续，运动零件和灯带遮挡关系稳定。

Score 0.5: 按键与旋钮运动整体可读，局部细缝或灯条角度偶有重面。

Score 0.0: 动键时大片穿插或键面反复闪消，灯带错误遮住壳体。

### Criterion 7: 四键和按键映射明确 (key: feature_keys_shortcuts_and_screen, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：实测已有四枚特制键、键盘快捷映射、静音和旋钮，记录按下反应及顶部屏幕在调光两端的可读性。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 四键和按键映射明确，静音及旋钮状态清楚，顶部屏幕在主要照明下可读。

Score 0.5: 主要操作能完成，个别键提示或屏幕在暗态/高亮时难读。

Score 0.0: 已有快捷键、静音或旋钮操作难发现，或顶部文字严重不可读。

### Criterion 8: 各页文案与声光资源离线完整 (key: keyboard_runtime_and_click_audio, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线冷开后先点击激活声，再连续鼠标/键盘操作并转旋钮，检查本地声音、字号资源和渲染阻塞。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 各页文案与声光资源离线完整，连续按键、调光和静音无明显运行阻塞。

Score 0.5: 可以操作，连按和涟漪密集时存在可感停顿。

Score 0.0: 可见键盘但本地资源错误或反复冻结，妨碍切页与击键。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_085_keyboard_workstation_card

## Skills

## Env

## Warmup
