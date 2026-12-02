---
id: 07_Website_Generation_task_100_brass_steam_airship
name: 黄铜蒸汽微缩飞艇
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 风格化单主体／蒸汽飞艇模型
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 黄铜蒸汽微缩飞艇

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个可自由环绕观赏的立体黄铜蒸汽微缩飞艇，铆钉铜肋气囊侧印“云鲸号”，配玻璃炉窗吊舱、对转双螺旋桨、可倾转侧翼推进器、尾舵升降舵和折叠起落架。交互需实现：调节蒸汽节气阀，气压表指针、炉火明暗、排汽环频率与双桨转速同步变化；切换悬停与巡航构型，可逆收放起落架并转动侧翼推进器倾角，带动艇身高度与晃动幅度改变；拨动尾舵和升降舵引发艇身俯仰侧倾；若气压超限且未手动泄压，艇身会震颤、警示灯闪烁，随后安全阀自动喷汽降压。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 气囊与吊舱组件可绕看 (key: airship_profile_throttle_and_modes, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一个可自由环绕观赏的立体黄铜蒸汽微缩飞艇，铆钉铜肋气囊侧印“云鲸号”，配玻璃炉窗吊舱、对转双螺旋桨、可倾转侧翼推进器、尾舵升降舵和折叠起落架。交互需实现：调节蒸汽节气阀，气压表指针、炉火明暗、排汽环频率与双桨转速同步变化；切换悬停与巡航构型，可逆收放起落架并转动侧翼推进器倾角，带动艇身高度与晃动幅度改变

操作与观察：从主视图绕到气囊题写及吊舱，核对各指定外观。低、高两档节气留连续片段，同时看气压指针、炉光、排汽环和对转双桨；保持节气，悬停→巡航→悬停，录起落架与侧推进角、艇高及晃幅。

Score 1.0: 气囊与吊舱组件可绕看，节气调整后气压、炉火、排环与桨速同时对应，两构型来回切时架和推进器姿态、艇高与晃幅均有明确区分。

Score 0.5: 题定造型都可辨并可绕看，节气全部反馈和两构型的机械/艇身变化都成立，但某项高低差异需相同角度对照才能分辨。

Score 0.0: 缺可自由环绕的题定黄铜飞艇或任一命名主体/标记，节气不联动四类效果之一，或悬停、巡航不可逆/不联动起落架、推进器角度、艇高和晃幅任一项。

### Criterion 2: 两舵操控产生可读艇姿变化 (key: flight_surfaces_and_relief_cycle, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：拨动尾舵和升降舵引发艇身俯仰侧倾；若气压超限且未手动泄压，艇身会震颤、警示灯闪烁，随后安全阀自动喷汽降压。

操作与观察：先分别拨尾舵、升降舵并反向，录舵面与飞艇侧倾及俯仰。试主动手动泄压与安全压力未触发，重新升压超限且不干预，录表针、艇震、灯闪、安全阀喷汽降压。具体压力阈值和舵面辅助控件自定。

Score 1.0: 两舵操控产生可读艇姿变化，主动可泄压；超限未手动时清楚看到震颤和闪灯，随后由安全阀喷汽令表针确实回到低压。

Score 0.5: 舵控、手动泄压和完整超限链都成立，局部震颤或排汽幅度偏弱但连续画面能核对。

Score 0.0: 任一舵不受控或无俯仰/侧倾对应反馈，缺手动泄压路径，或压力未超就自动告警降压、超限未手动时缺震颤/灯闪/随后安全阀自动喷汽降压任一结果。

### Criterion 3: 铆钉铜肋、玻璃炉窗和机械配件各具细节分区并共享一套风格 (key: form_riveted_brass_airship, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截铆钉气囊、玻璃炉窗、双桨、侧推与底架，观察装饰疏密与蒸汽微缩器物风格。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 铆钉铜肋、玻璃炉窗和机械配件各具细节分区并共享一套风格。

Score 0.5: 气囊与吊舱有统一黄铜基调，局部铜肋或侧推进轮廓刻画偏薄。

Score 0.0: 已有气囊、吊舱和推进配件造型/材质表现近乎无区分。

### Criterion 4: 蒸汽、铜肋、炉光和警示信号各有主次 (key: airship_glow_and_silhouette, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：对照稳压正常态与警示态同视图，观察炉火与警示光、艇轮廓和蒸汽的明暗关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 蒸汽、铜肋、炉光和警示信号各有主次，舰体在常见机位可读。

Score 0.5: 轮廓清楚，个别灯/排汽使邻近细节反差偏弱。

Score 0.0: 大面积蒸汽/高光吞没飞艇主轮廓或吊舱内外分层。

### Criterion 5: 气囊、吊舱、桨、舵和轮架支点可信 (key: airship_mechanism_mounts, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：看吊舱和气囊支撑、螺旋桨轴、舵轴、推进器安装与落架端点。从悬停到巡航检查接合；悬空为题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 气囊、吊舱、桨、舵和轮架支点可信，两构型的接合自洽。

Score 0.5: 艇体和机械支点大体协调，少数轴端或落架接缝略错位。

Score 0.0: 吊舱明显与气囊脱节，推进器或落架停稳后仍大幅悬离应接位置。

### Criterion 6: 运动几何不打架 (key: airship_clearance_and_vapor_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录收放、侧倾、对转螺旋桨和故障喷汽，查机械部件、玻璃与排汽的前后层及运动间隙。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 运动几何不打架，炉窗、雾及两套构型前后关系连续。

Score 0.5: 主要剖面运动稳定，局部桨根或透明边有短闪。

Score 0.0: 落架穿艇、推进件切进气囊、炉窗或蒸汽错误盖住主体大片区域。

### Criterion 7: 各入口和当前构型易分 (key: airship_pressure_and_flight_inputs, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：首屏找节气、两构型、双舵、手动泄压，再读取压力表和警示状态，在非默认机位也试关键控件。仪表盘或机件可用，只评已有入口。

Score 1.0: 各入口和当前构型易分，能及时读表识别告警，并找到泄压。

Score 0.5: 入口能操作，个别舵面提示或压力警戒反馈弱。

Score 0.0: 已有操控或压力报警信号难找，控件/仪表大面积不可读。

### Criterion 8: 本地组件齐全 (key: airship_offline_compound_states, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。断网后连续切构型并调节舵面、节气，保存超限前后网络及画面证据；可选声音与摄像头手势核查点击和普通输入。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 本地组件齐全，场景在高压变化、绕看与多操作下仍稳定响应。

Score 0.5: 离线可完整把玩，桨、雾和报警同时出现时偶有顿挫。

Score 0.0: 可打开但外链缺件或多效果同时运行明显冻结。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_100_brass_steam_airship

## Skills

## Env

## Warmup
