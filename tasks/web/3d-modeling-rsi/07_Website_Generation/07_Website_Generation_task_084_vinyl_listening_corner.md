---
id: 07_Website_Generation_task_084_vinyl_listening_corner
name: 黑胶唱片试听角落
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 个人空间与创意名片／唱片试听空间
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 黑胶唱片试听角落

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个暖光 3D 黑胶试听角，摆着《深夜电台》《海风磁带》《城南旧梦》三张唱片。点选后自动抽碟落盘、放臂旋转，点击可听见氛围旋律也能开关声音，灯光随节拍轻动，换碟和停止时会先抬臂归位。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 正确选中三碟均可追踪“抽碟—落盘—落臂—旋转”过程 (key: listening_corner_and_record_motion, primary: intent, secondary: mechanism_morph_and_character, weight: 0.22)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一个暖光 3D 黑胶试听角，摆着《深夜电台》《海风磁带》《城南旧梦》三张唱片。点选后自动抽碟落盘、放臂旋转，点击可听见氛围旋律也能开关声音，灯光随节拍轻动，换碟和停止时会先抬臂归位。

操作与观察：截图暖光角、唱盘唱臂和题定三封套。依序点选三张，每次连续录封套对应碟片抽出、落盘、唱臂放下和旋转；从播放某碟时换另一张，再在播放时点停止，比对抬臂归位先于退碟/停播操作中相应唱臂收尾。

Score 1.0: 正确选中三碟均可追踪“抽碟—落盘—落臂—旋转”过程，换碟及停止先将原唱臂抬回。

Score 0.5: 三碟齐全，可分别经历抽碟、落盘、放臂及旋转，换与停先抬臂亦成立，但个别动作交接较直接，状态先后仍明确。

Score 0.0: 暖光立体试听角或关键唱盘/唱臂缺失，三张固定题名任一缺失/对应错误，任一唱片不能触发抽出/落盘/放臂/转动，或换碟/停止时唱臂不先抬起归位。

### Criterion 2: 点击后可听到当前唱片的氛围旋律并关声 (key: record_audio_light_and_mute, primary: intent, secondary: environment_and_state_switching, weight: 0.18)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：点击可听见氛围旋律也能开关声音，灯光随节拍轻动

操作与观察：先静置拍原始灯区，点击激活同一张播放并录音画同步一段，留存灯光随乐节拍变化；点击关声后确认不再响，再开声。换其他两碟检查各可试听；三首编曲风格、灯具类型可自定。

Score 1.0: 点击后可听到当前唱片的氛围旋律并关声，主要灯光反馈与实际播放节拍吻合。

Score 0.5: 能点击开声、静音并试听三张，播放时灯光随拍变化可核验，但部分节拍的灯色或亮度差异偏细微。

Score 0.0: 点击不能播放氛围旋律或开关声音，任一张完全不能试听，或灯光固定/变化与节拍无关。

### Criterion 3: 不同封套均有完整设计 (key: turntable_and_cover_art, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：取唱片架和放臂画面，观察封套艺术、唱臂、唱针和转盘的表面层次及复古/现代元素是否自洽。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 不同封套均有完整设计，唱盘、落臂和转盘形态清楚，与试听环境风格一致。

Score 0.5: 封套各有色块，唱机轮廓明确，唱针或机身表面偏单薄。

Score 0.0: 已有唱片封套与机身同形同色或形态粗乱，唱机轮廓混成一团。

### Criterion 4: 唱盘有明确视觉焦点 (key: warm_corner_light_and_attention, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：在静置及播放峰值截同一画面，检查暖光色、阴影和唱片区域主次；是否随拍归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 唱盘有明确视觉焦点，暖光形成包围感，动态闪动中仍保留唱机及封套边界。

Score 0.5: 整体暖光可读，个别封套角落或唱盘高光失去细节。

Score 0.0: 暗部吞掉唱臂整段或灯光过曝掩盖封套，播放焦点不明。

### Criterion 5: 唱片与中心轴、转盘贴合 (key: tonearm_mount_and_vinyl_fit, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：截唱盘侧面、唱臂旋轴、碟片孔和台体支撑，检查针头落点和唱片放置贴合，动作流程另评。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 唱片与中心轴、转盘贴合，唱臂支点和针头接触位置可信，机台稳定落在台面。

Score 0.5: 整体装配位置可读，针头或唱片边缘略偏。

Score 0.0: 唱臂轴脱离机身、碟片与盘普遍悬离或插入机器。

### Criterion 6: 换碟和播放过程中近远遮挡清晰 (key: vinyl_transfer_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录碟片抽出、落盘、唱臂抬起与唱片更换时的可见空间，检查正常轨迹上严重穿模或重面闪烁。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 换碟和播放过程中近远遮挡清晰，可见唱臂、唱片与封套无严重几何穿插。

Score 0.5: 动作时空间关系可读，局部碟片边缘偶有闪面。

Score 0.0: 唱片穿过大量机身/唱臂，或封面和唱盘表面明显翻面闪烁。

### Criterion 7: 曲名、选中唱片与播放状态清楚 (key: record_selection_and_mute_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：检查三封套选择、播放中/换碟中状态、停止和静音入口，录已呈现控件和音量状态在暖光环境下的可读性。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 曲名、选中唱片与播放状态清楚，静音和停止易找且状态可辨。

Score 0.5: 可辨唱片和音量，换碟过程中当前曲目或操作反馈略弱。

Score 0.0: 唱片入口与音量/停止提示难分辨，已实现交互需盲试。

### Criterion 8: 乐段与舞台资源本地加载完整 (key: vinyl_local_audio_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线冷载后点击激活声音，连续试换碟、静音与停止，记录音画冻结或加载错误。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 乐段与舞台资源本地加载完整，正常点击激活，切换和停止不受运行错误阻碍。

Score 0.5: 可试听，换碟和灯效并行时有可感顿挫。

Score 0.0: 角落可见，但本地声音资源报错或画面长冻结严重阻断试听。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_084_vinyl_listening_corner

## Skills

## Env

## Warmup
