---
id: 07_Website_Generation_task_138_glass_pufferfish_lamp
name: 玻璃吹制变色河豚灯
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 风格化单主体／吹制玻璃变色灯
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 玻璃吹制变色河豚灯

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一盏环形底座上的吹制玻璃河豚台灯。轻戳或按住鱼身，它会逐渐鼓成圆球、立起玻璃短刺并急促扇动胸鳍，灯光与光晕也从静谧暖青渐变成珊瑚紫；轻抚鱼背就能慢慢消气复原，点尾鳍还能切换琉璃滤色光影。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 鱼体逐渐鼓圆、玻璃短刺立起、胸鳍加快 (key: puffer_inflation_and_recovery, primary: intent, secondary: mechanism_morph_and_character, weight: 0.22)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一盏环形底座上的吹制玻璃河豚台灯。轻戳或按住鱼身，它会逐渐鼓成圆球、立起玻璃短刺并急促扇动胸鳍，灯光与光晕也从静谧暖青渐变成珊瑚紫；轻抚鱼背就能慢慢消气复原

操作与观察：固定滤色和机位，截环形底座、玻璃鱼体、短刺、胸鳍及暖青灯光与光晕。分别在初态试轻戳和按住，记录至少一种输入能逐渐鼓圆、立刺、加快扇鳍及渐变光色。充气后先松手，不抚背短录基线；若鱼体保持，直接抚背验证能触发复原；若已缓退，重新鼓到相近大小，比较等长的不抚背与抚背片段，核验抚背明显加速消气、收刺、鳍速及光色复原。尾鳍滤色另计。

Score 1.0: 鱼体逐渐鼓圆、玻璃短刺立起、胸鳍加快，灯与光晕从暖青渐至珊瑚紫，抚背可引导逐步消气、收刺并退回原光色和扇速。

Score 0.5: 主体、程度变化和抚背能触发复原或明确加速缓退、全部刺/鳍/灯都响应，但某个扇速或色光变化幅度较弱，可用连续画面对照。

Score 0.0: 缺环形底座上的立体玻璃河豚灯、玻璃短刺或胸鳍；轻戳和按住均不能让鱼逐渐鼓圆，或鼓胀时短刺不立、胸鳍不加速、灯光或光晕未渐变暖青至珊瑚紫，或抚背无法触发复原，或在本就缓退的实现中与不抚背相比未加速复原。

### Criterion 2: 同一体型和环境下点尾即能在可辨滤色光影间切换 (key: tail_fin_filter_control, primary: intent, secondary: environment_and_state_switching, weight: 0.18)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：点尾鳍还能切换琉璃滤色光影。

操作与观察：固定鱼体大小和环境，至少连续点尾鳍两次，记录未点及两次点击后的投影或受光区，确认能在至少两种可区分的滤色光影间切换。滤色数量和投射形式自定，充气色不在此处重复评。

Score 1.0: 同一体型和环境下点尾即能在可辨滤色光影间切换，效果与充气渐变可区分。

Score 0.5: 尾鳍能引起可区分的滤色光影，某个模式在默认光线下反差偏小，需前后图才能辨明。

Score 0.0: 尾鳍缺失、不能点选，或点尾只改提示文字、不能实际形成不同的琉璃滤色光影。

### Criterion 3: 鱼体、鳍刺和灯座有完整统一外形 (key: form_glass_puffer_and_ring, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截台灯常态和充气，观察吹制玻璃鱼身、短刺形面、胸尾鳍、环形底座的造型协调。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 鱼体、鳍刺和灯座有完整统一外形，玻璃表现有厚度和透亮层次。

Score 0.5: 玻璃台灯外形可辨，短刺/鳍形体或玻璃细节偏薄。

Score 0.0: 已有鱼灯与底圈造型无主次，表面与刺鳍表现粗略割裂。

### Criterion 4: 光色有明确焦点 (key: puffer_gel_light_composition, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：对照暖青、珊瑚紫和任一尾鳍滤色，观察灯体、光晕、琉璃投色与背景明暗组织。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 光色有明确焦点，鱼体轮廓、细刺、底座和背景在不同光影下可分。

Score 0.5: 不同灯态画面可辨，但某态边缘或环底附近有明显过曝或过暗。

Score 0.0: 光晕或滤色大片盖住鱼体边线，光色糊一团难见鳍刺。

### Criterion 5: 两种体型里底圈、刺、胸尾鳍均保持可信空间接合 (key: puffer_base_and_fin_seats, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：比较常态、鼓圆停帧中底环承托、短刺在鱼身固定点和胸尾鳍接合。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 两种体型里底圈、刺、胸尾鳍均保持可信空间接合。

Score 0.5: 底环和鱼体关系大体自然，少数鳍根或短刺略不贴合。

Score 0.0: 主体明显脱离环底，或刺鳍大范围浮开、陷鱼体。

### Criterion 6: 鱼体、刺鳍和灯光各层稳定 (key: inflating_glass_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录鼓胀时玻璃体和刺鳍、滤光时透明层、抚背缩回时的几何关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 鱼体、刺鳍和灯光各层稳定，渐胀消气过程无明显异常穿插。

Score 0.5: 大体稳定，少量重叠边有短促闪烁。

Score 0.0: 体形变化时刺/鳍穿过鱼身另一侧，透明排序错误或大面积跳闪。

### Criterion 7: 鱼身/背部/尾鳍的操作有清楚触点或反馈 (key: puffer_body_back_and_tail_targets, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：分别试鱼身输入、轻抚背和尾鳍点选，截回复或视觉提示，确认不误触别的模式。只评已有操作可达性。

Score 1.0: 鱼身/背部/尾鳍的操作有清楚触点或反馈，触发所需动作易发现。

Score 0.5: 能完成充气变灯、抚背与尾鳍滤色操作，光影反馈或触点示意略含糊。

Score 0.0: 已有触点冲突、难区分，尾鳍入口或当前灯态严重不可读。

### Criterion 8: 本地稳定加载 (key: puffer_offline_light_loop, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。冷启后反复充气、抚背、点尾，留影及网络记录。若扩展声音或摄像头交互，核查点击激活与鼠标或触控。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 本地稳定加载，形变和滤色连续切换支持正常操作。

Score 0.5: 可离线尝试全流程，灯光叠加时偶有顿挫。

Score 0.0: 本地依赖缺失或玻璃光效频繁冻结，阻碍基本把玩。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_138_glass_pufferfish_lamp

## Skills

## Env

## Warmup
