---
id: 07_Website_Generation_task_053_seasonal_zen_garden
name: 京都枯山水四季庭院
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／四季枯山水庭院
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 京都枯山水四季庭院

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个抬高木框地台上的京都枯山水微缩庭院，支持环绕细看。院内要有木质回廊缘侧、耙纹白砂、青苔置石、石灯笼、逐鹿竹筒水钵和跨墙红枫。要求实现三项联动：1. 切换“春、夏、秋、冬”时，树冠叶色连续过渡，空中分别飘起花瓣、萤火、红叶和雪花，冬季檐角积雪并亮起灯笼暖光；2. 调节水阀可控制竹筒引流快慢，蓄满后竹筒自动倾倒敲石并荡开水钵涟漪（可开关声音听敲击声）；3. 在“同心圆”与“波浪纹”间切换时，沙面耙纹实时重塑。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 环视可辨木框地台、围墙两侧和全部陈设 (key: zen_garden_and_seasons, primary: intent, secondary: environment_and_state_switching, weight: 0.20)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：做一个抬高木框地台上的京都枯山水微缩庭院，支持环绕细看。院内要有木质回廊缘侧、耙纹白砂、青苔置石、石灯笼、逐鹿竹筒水钵和跨墙红枫。要求实现三项联动：1. 切换“春、夏、秋、冬”时，树冠叶色连续过渡，空中分别飘起花瓣、萤火、红叶和雪花，冬季檐角积雪并亮起灯笼暖光

操作与观察：先手动环看到缘侧及墙外枫冠，核对抬高木框地台和六种庭院陈设。固定机位逐一核对可辨的“春、夏、秋、冬”档位标识及叶色连续过渡，分别记录花瓣、萤火、红叶和雪花。从任一非冬季切到冬季再切回，截取同一檐角和石灯笼，核验积雪与暖光随冬季触发。

Score 1.0: 环视可辨木框地台、围墙两侧和全部陈设；四季档位清楚，叶色连续过渡，四类飘散物一一对应，冬檐积雪与石灯暖亮相对非冬季明确可辨。

Score 0.5: 地台、各陈设和环视成立，四季档位及各自效果均可核验，檐雪与石灯暖光随冬季触发，个别变化幅度偏弱。

Score 0.0: 无可用环视、缺抬高的木框地台或任一指定庭院元素，或春、夏、秋、冬任一缺失或无法区分、叶色无过渡、对应飘散物错缺，或冬季未触发檐雪或灯笼暖光，或两种冬季效果中有一项全季常驻而无冬季变化。

### Criterion 2: 流速明显影响蓄水时间 (key: bamboo_and_sand, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：调节水阀可控制竹筒引流快慢，蓄满后竹筒自动倾倒敲石并荡开水钵涟漪（可开关声音听敲击声）；3. 在“同心圆”与“波浪纹”间切换时，沙面耙纹实时重塑

操作与观察：以相同竹筒初始状态调慢和调快，各录从低水位引流到敲石的全段，对照未满时和蓄满瞬间；点击激活后试听并关闭声音重做。固定镜头依次选“同心圆”和“波浪纹”再切回，从砂面俯斜看实际重塑的共享圆心环纹及连续起伏波纹，保存操作前后图。

Score 1.0: 流速明显影响蓄水时间，敲石、涟漪和已启用的声响对应，同心圆与波浪纹可清楚辨认，操作后对应重塑在砂面上。

Score 0.5: 流速、蓄满敲石、涟漪、可开关声和同心圆与波浪纹的实际切换均可验证，个别变化略小。

Score 0.0: 水阀不变流速、竹筒不能在蓄满后倾倒敲石或没蓄满就敲石、无水钵涟漪、不能点击后开关敲击声，或不能切换、只改标签，或砂面任一状态未形成对应的同心圆或波浪纹。

### Criterion 3: 木廊、石笼、青苔及竹件风格统一 (key: zen_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截木廊、置石和跨墙枫冠的侧景，比较白砂与青苔的纹理刻画。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 木廊、石笼、青苔及竹件风格统一，形面细节协调。

Score 0.5: 主要材质可分，檐缘和竹筒等略简单。

Score 0.0: 陈设形面粗糙，砂石木作缺少清晰造型语言。

### Criterion 4: 叶色、砂、置石和空中点缀互不抢焦点 (key: season_palette, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：对比夏与冬的同机位截图，观察枫树、白砂和雪檐在粒子及灯光中的可读性。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 叶色、砂、置石和空中点缀互不抢焦点，冬夜暖灯与冷雪层次明晰。

Score 0.5: 四季画面可辨，某季层次较平或明暗生硬。

Score 0.0: 粒子或灯笼过曝遮住树与檐，或季节色块相互糊掉。

### Criterion 5: 庭院构图完整 (key: garden_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：检查首屏和水钵、砂纹同框角度，记录主体占用和遮盖。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 庭院构图完整，砂纹、竹钵、缘侧等自然组织视线。

Score 0.5: 整体能看，交互热点边距偏紧或不够突出。

Score 0.0: 首屏裁掉庭院主区或控件遮住水钵和砂庭。

### Criterion 6: 木框承托连贯 (key: garden_support, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：转到地台侧面和逐鹿水钵背后，看墙、枫树根部、石笼脚和竹筒轴。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 木框承托连贯，跨墙枫有合理落点，竹筒倾倒围绕支点。

Score 0.5: 整体稳，竹轴或石脚局部嵌入/略浮。

Score 0.0: 木框、墙或石件明显悬空，竹筒转动没有支点。

### Criterion 7: 耙纹贴砂面、涟漪限于水面 (key: sand_and_water_surface, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录切纹时砂面、敲石时水面及冬檐雪边，环视排查重面与穿插。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 耙纹贴砂面、涟漪限于水面，积雪和木檐边缘稳定。

Score 0.5: 层次基本正确，局部纹面或水钵边有跳闪。

Score 0.0: 沙纹大面积闪面、涟漪穿过水钵，或粒子持续穿入封闭回廊导致空间错乱。

### Criterion 8: 季节、进水和纹样入口明确 (key: garden_input_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：初次寻找四季、阀门、两纹和声音入口；尝试一轮并截当前状态。

Score 1.0: 季节、进水和纹样入口明确，声音状态易读且不抢占观察位置。

Score 0.5: 入口可达，个别设置需要多试才认清。

Score 0.0: 控件难找或砂纹/静音当前态无法从界面区分。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；点击后激活敲石声并切季，观察未授权播放不阻塞；满雪时转镜头、改耙纹检查响应。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；静态本地资源及点击后发声工作正常，庭院多种效果并用仍有稳定响应。

Score 0.5: 能完成，落雪加耙纹变化时偶发卡顿。

Score 0.0: 页面仍可体验，但声音策略阻塞正常操作、资源缺损或多特效同时引发长时间冻结。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_053_seasonal_zen_garden

## Skills

## Env

## Warmup
