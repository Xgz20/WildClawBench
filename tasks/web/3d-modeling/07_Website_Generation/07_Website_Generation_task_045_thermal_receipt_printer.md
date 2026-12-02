---
id: 07_Website_Generation_task_045_thermal_receipt_printer
name: 光束显影咖啡小票机
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 桌面玩具与机械／光束显影小票机
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 光束显影咖啡小票机

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一台微缩复古未来风的桌面咖啡小票机，机身上有实体拨动开关选配方：风味可选美式、拿铁、燕麦馥芮白，杯型可选中杯、大杯，温度可选热饮、少冰。拨好开关按下打印拨杆后，透明玻璃舱里的扫描头沿导轨来回移动并发出聚焦光束，在纸带上逐行显影出“晨光咖啡站”、所选饮品配方、递增取餐号和咖啡杯图标，胶辊同步把纸带缓缓送出并自然垂卷。划过锯齿裁纸刀就能把小票撕下掉进前方托盘堆叠，还能翻看历史小票、更换新纸卷和清空托盘。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 三组选项可组合 (key: recipe_scan_and_feed, primary: intent, secondary: mechanism_morph_and_character, weight: 0.22)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：请做一台微缩复古未来风的桌面咖啡小票机，机身上有实体拨动开关选配方：风味可选美式、拿铁、燕麦馥芮白，杯型可选中杯、大杯，温度可选热饮、少冰。拨好开关按下打印拨杆后，透明玻璃舱里的扫描头沿导轨来回移动并发出聚焦光束，在纸带上逐行显影出“晨光咖啡站”、所选饮品配方、递增取餐号和咖啡杯图标，胶辊同步把纸带缓缓送出并自然垂卷。

操作与观察：拍桌面微缩复古未来机、实体拨开关与打印拨杆、玻璃舱/导轨/扫描头、胶辊/纸卷；从待机留空纸，再打印覆盖美式、拿铁、燕麦馥芮白及中/大杯、热/少冰三种组合，录往返扫描、光束、纸条逐行显影、辊送纸和垂卷。核对店名、各配方、递增号与杯图标。

Score 1.0: 三组选项可组合，拨杆启动后扫描头沿轨往复、聚焦光束驱动纸带逐行呈现完整信息，胶辊连贯送出垂卷小票。

Score 0.5: 题定配方、扫描、显影内容和递增号、送纸垂卷皆实现，某次扫描来回或一处卷曲幅度较弱但可核对。

Score 0.0: 少任一配方选择或实体开关表现、拨杆不能启动、玻璃扫描舱/导轨/扫描头/聚焦光束任一项缺失、无逐行显影、未按所选配方或缺“晨光咖啡站”店名或咖啡杯图标、取餐号不递增、胶辊不同步送纸或无垂卷。

### Criterion 2: 连续小票可从裁刀处撕离并掉入托盘堆叠 (key: tear_tray_history_and_roll_change, primary: intent, secondary: mechanism_morph_and_character, weight: 0.18)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：划过锯齿裁纸刀就能把小票撕下掉进前方托盘堆叠，还能翻看历史小票、更换新纸卷和清空托盘。

操作与观察：第一张留在机口对照未裁位置，再沿锯齿拖划或点击有撕票效果的裁刀，录小票落入托盘；第二张也裁下并查堆叠和历史两条配方。核对换卷前后纸卷替换或余量复位，再继续打印，最后清托盘核对前后。历史保存周期、换纸动画细节不限。

Score 1.0: 连续小票可从裁刀处撕离并掉入托盘堆叠，能查到对应历史小票、换上新纸卷并继续打印，也能清盘。

Score 0.5: 裁落和堆叠、历史、换纸与清盘均可核对，某次小票落轨略突兀或换卷结果不够醒目。

Score 0.0: 没有题定锯齿裁刀和前托盘，不能撕离纸条使小票落盘形成堆叠，或历史翻看、换纸、清托盘任一不可用。

### Criterion 3: 外壳、打印件和用户触点有各自轮廓与细节 (key: form_retro_future_coffee_printer, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截开关、玻璃舱、胶辊、裁口与托盘近景，观察复古未来机壳与各机关的造型配合。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 外壳、打印件和用户触点有各自轮廓与细节，整体设计一致。

Score 0.5: 复古未来风基本可见，机内或裁刀局部刻画偏粗。

Score 0.0: 机壳、开关与打印件形态和表面处理缺少区分，设计割裂。

### Criterion 4: 扫描束、纸面、玻璃及机壳的色光层次分明 (key: scan_beam_and_receipt_framing, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：在发光扫描与小票落盘各截一帧，评光线和构图对露纸、胶辊和小票阅读区的影响，不重扣文字缺失。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 扫描束、纸面、玻璃及机壳的色光层次分明，视线由显影导向裁口与托盘。

Score 0.5: 操作焦点可辨，玻璃舱局部光色或纸色层次较平。

Score 0.0: 强光糊住整片纸带或裁口托盘区域持续被画面切去。

### Criterion 5: 机内轨道及纸路装配可信 (key: roller_rail_and_tray_support, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：静止时看导轨与扫描头、胶辊与纸路、机身与前托盘接合。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 机内轨道及纸路装配可信，垂纸尺度与裁口、托盘相合。

Score 0.5: 主纸路和托盘成立，有少量辊端或壳口错位。

Score 0.0: 扫描头明显不在导轨、纸带不接胶辊或托盘与机身空间明显脱节。

### Criterion 6: 纸带收送、裁落和堆叠层次连续 (key: scanning_paper_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录扫描移动、垂卷、裁纸落盘与换纸中途，观察玻璃排序和纸带与壳体、裁刀相对变化。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 纸带收送、裁落和堆叠层次连续，机件与玻璃无明显异常穿插。

Score 0.5: 运动大体稳定，纸弯边或玻璃角局部有短时重面。

Score 0.0: 纸带反复贯穿玻璃或胶辊，扫描头大幅穿壳，或透明/纸面大范围闪烁。

### Criterion 7: 三种配方维度、打印与后处理均好找 (key: printer_recipe_and_ticket_readout, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从首屏寻找配方拨件、打印、裁口、历史、换纸与清盘，阅读小票及已选风味/杯/温。场景控制可有同步提示。仅评已有入口。

Score 1.0: 三种配方维度、打印与后处理均好找，已选和历史小票信息可在正常视图中读取。

Score 0.5: 主要功能可达，个别标签或小票读数在玻璃反光中不够清楚。

Score 0.0: 已有配方开关用途难明，票面或历史明细严重遮挡，三类后续入口难找。

### Criterion 8: 离线内容完整 (key: receipt_printer_offline_runs, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。断网连印两票并换卷，保存扫描时的加载/卡顿和纸带录屏；若有附加声音或摄像头，验证点击启动声音和普通输入。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 离线内容完整，多次打印、裁落、看历史和换卷响应稳定。

Score 0.5: 可本地反复打印，光束效果或历史渲染偶有明显停顿。

Score 0.0: 外链导致资源问题或连续扫描冻结到难以完成打印。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_045_thermal_receipt_printer

## Skills

## Env

## Warmup
