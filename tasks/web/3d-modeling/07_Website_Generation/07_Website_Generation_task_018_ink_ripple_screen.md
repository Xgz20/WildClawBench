---
id: 07_Website_Generation_task_018_ink_ripple_screen
name: 流体墨韵山水涟漪屏风
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／流体水墨屏风
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 流体墨韵山水涟漪屏风

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

想看一幅立在静水庭池上的立体水墨山水折屏，远近黛青山峦映在水里，池底游着红鲤。点击或划过水面能激起层层交汇的涟漪、晃动倒影并让红鲤灵活避让，还能往山间挥洒浓淡墨韵，化作在峰峦间飘散的立体烟岚。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 折屏立在庭池空间中 (key: ink_screen_and_pond, primary: intent, secondary: subject_and_content_presentation, weight: 0.16)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：想看一幅立在静水庭池上的立体水墨山水折屏，远近黛青山峦映在水里，池底游着红鲤。

操作与观察：起始静水状态截图庭池、立体折屏、黛青远近山峦、水中倒影和池底红鲤，等待并录游动。

Score 1.0: 折屏立在庭池空间中，远近黛青山、倒影与池底红鲤清晰可辨。

Score 0.5: 主体与各指定元素均可辨，山峰远近或水下层次较浅。

Score 0.0: 立体水墨折屏或静水庭池缺失，或黛青山层、水中倒影、游动红鲤任一缺失。

### Criterion 2: 水面交汇涟漪、倒影晃动和红鲤避让对应实际落点 (key: ripple_and_ink_actuation, primary: intent, secondary: particles_and_optical_effects, weight: 0.24)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：点击或划过水面能激起层层交汇的涟漪、晃动倒影并让红鲤灵活避让，还能往山间挥洒浓淡墨韵，化作在峰峦间飘散的立体烟岚。

操作与观察：静置时录鱼原轨迹和水面；点或划两处相近水面，看波纹扩散交汇、倒影晃动、附近红鲤转向，远处鱼或未触发时用作对照。再在山间用不同浓淡效果挥墨，录墨迹在峰间变为有空间深度的烟岚并飘散。

Score 1.0: 水面交汇涟漪、倒影晃动和红鲤避让对应实际落点；不同浓淡墨迹可清楚变成穿行峰间的烟岚。

Score 0.5: 至少一种点/划方式可触发涟漪、倒影与红鲤三类结果，山间可洒浓淡墨并形成空间烟岚，某处变化偏细微但可证实。

Score 0.0: 题述触水方式都不能用，或无涟漪交汇、倒影晃动、鱼避让中任一，或不能在山间挥洒浓淡墨韵并形成飘散的立体烟岚。

### Criterion 3: 折屏形制、远近山势与红鲤点景协调 (key: ink_and_screen_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：默认和划墨后截画，评折屏扇面、山脊取形、鱼体与墨韵的视觉协调。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 折屏形制、远近山势与红鲤点景协调，保留水墨表现。画风与建模方式可自行选择。

Score 0.5: 山形和折屏有绘画性，池鱼或烟岚形色偏简单。

Score 0.0: 已有山形与墨痕散乱，折屏和庭池风格割裂。

### Criterion 4: 浓淡墨与倒影保持层次 (key: ink_tone_control, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：看色阶最密的山脊与波纹交汇后的水面，比较浓淡墨、暗部与红鲤颜色。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 浓淡墨与倒影保持层次，池底点色有清楚位置而不抢主景。

Score 0.5: 整体色调协调，浓墨区或水面层次少。

Score 0.0: 墨色大面积过黑或高光洗掉色阶，鱼和山水失去分离。

### Criterion 5: 取景把折屏、远近山和庭池组织清楚 (key: screen_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截图静止场景和泼墨最开的一帧，观察水域和峰峦各自占幅。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 取景把折屏、远近山和庭池组织清楚，两处可玩区域都可观察。

Score 0.5: 主要区域可见，池与峰的比例稍挤。

Score 0.0: 庭池或主要折屏缺乏完整取景，关键信息长期出画。

### Criterion 6: 折屏与池面空间衔接自然 (key: screen_pond_joins, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：查折屏底边与庭池池岸、山脊前后关系及鱼游动的水下空间。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 折屏与池面空间衔接自然，远近山峰、池岸和红鲤比例可信。

Score 0.5: 场景总体接合，屏脚或岸边有小处错接。

Score 0.0: 折屏严重悬离安放位置，或池岸和水体分离大块。

### Criterion 7: 峰间烟岚、池面与鲤鱼在动态中保持稳定的空间次序 (key: water_and_mist_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录墨岚经过前后山峰及鱼绕开两处落点，检查涟漪和倒影与折屏/岸缘遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 峰间烟岚、池面与鲤鱼在动态中保持稳定的空间次序。

Score 0.5: 主要前后遮挡稳定，局部透明层交叠有小跳变。

Score 0.0: 墨烟或鱼显著穿过实体，水面严重闪烁或翻转遮挡。

### Criterion 8: 区域和输入结果易辨 (key: water_mountain_input_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从首屏确认点水和洒墨各作用区域及浓淡反馈，检查能否在变化最浓时仍发现入口。

Score 1.0: 区域和输入结果易辨，浓淡控制容易发现且不遮画。

Score 0.5: 两处可用，浓淡选择或作用点部分难判断。

Score 0.0: 已实现的点水、泼墨区域难区分，或常把输入送错区域。

### Criterion 9: 连续点水和泼墨均跟随输入 (key: ink_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。连续做多处水面涟漪和山间泼墨，录重叠最多时的响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 连续点水和泼墨均跟随输入，动态层稳定运行。

Score 0.5: 可尝试所有操作，涟漪与烟岚同屏短暂停顿。

Score 0.0: 场景仍见但重叠效应反复冻结或离线资源缺损。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_018_ink_ripple_screen

## Skills

## Env

## Warmup
