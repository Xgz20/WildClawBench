---
id: 07_Website_Generation_task_139_lacquer_string_puppet
name: 漆木提线机关戏偶
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 风格化单主体／漆木提线戏偶
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 漆木提线机关戏偶

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个可环绕操控的传统彩绘漆木提线机关戏偶：头戴流苏帽翅戏帽，四肢关节灵活，上方悬着漆木十字提线架，细线清楚连着头顶、双肩、双腕和双膝。拖动、倾斜、旋转或升降顶部十字架时，细线始终连在对应位置并带动戏偶点头、抬臂、跨步；十字架降得太低时，戏偶会顺势蹲坐瘫软、细线跟着松弛下垂，重新拉高则平稳站起。再做「揖礼」「走台」「变脸亮相」三套可逆身段按钮，点「变脸亮相」时帽翅灵动摆动，并依次翻转露出朱红、墨黑、鎏金三张彩绘脸谱。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 各方向提架操控时 (key: marionette_frame_and_tension, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一个可环绕操控的传统彩绘漆木提线机关戏偶：头戴流苏帽翅戏帽，四肢关节灵活，上方悬着漆木十字提线架，细线清楚连着头顶、双肩、双腕和双膝。拖动、倾斜、旋转或升降顶部十字架时，细线始终连在对应位置并带动戏偶点头、抬臂、跨步；十字架降得太低时，戏偶会顺势蹲坐瘫软、细线跟着松弛下垂，重新拉高则平稳站起。

操作与观察：从正、侧和后查漆木彩绘戏偶衣冠、四肢关节、十字提架与头顶、双肩、双腕、双膝七个接点。依次让架平移、倾转、旋转和升降，录架、对应提线和头/臂/腿动作；降到低位再升，录常态张力与蹲坐垂线/起身。可操提架或配套多轴控件。

Score 1.0: 各方向提架操控时，七处连线保持可追溯并牵引头臂腿；降架可见沉坐和松垂，拉高随提线变化平顺站起。

Score 0.5: 主体、七处连线锚点、环绕及平移/倾斜/旋转/升降均成立；连线在可见动作中保持对应，分别有点头、抬臂、跨步、低位坐垂、高位重起。局部松弛变化幅度偏小但可用前后帧核对。

Score 0.0: 缺戏偶题定帽饰、铰肢、漆木十字提架或头顶、双肩、双腕、双膝任一提线锚点，不能环绕，提架平移、倾斜、旋转、升降中任一不可做，提线运动中持续脱离对应锚点，或缺点头、抬臂、跨步、低位蹲坐与垂线、再站起之一。

### Criterion 2: 三套对应身段可选择、可复原 (key: three_routines_and_three_masks, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：再做「揖礼」「走台」「变脸亮相」三套可逆身段按钮，点「变脸亮相」时帽翅灵动摆动，并依次翻转露出朱红、墨黑、鎏金三张彩绘脸谱。

操作与观察：在中性姿态依次录揖礼、走台和变脸亮相，逐套确认能退出或回到正常操控状态；逐帧查看帽翅与朱红→墨黑→鎏金依序翻面。可自动回位、再次点或复位到中立。

Score 1.0: 三套对应身段可选择、可复原，变脸时帽翅摆动，三张彩绘脸谱按指定顺序可辨地翻转亮相。

Score 0.5: 三套动作与可逆退回、帽翅及依序三脸皆成立；某个换脸过渡较短仍能从录帧读出。

Score 0.0: 三套身段任一缺失/不能回到正常操作，或变脸不摆帽翅、缺任一彩绘脸谱、顺序错误或无可辨翻转露面。

### Criterion 3: 戏偶及操架的漆木形面和帽饰装饰细节协调 (key: form_lacquered_marionette, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截常态与露三脸的近景，看彩绘漆木、流苏帽翅、衣纹及四肢造型的统一，具体戏曲纹样自定。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 戏偶及操架的漆木形面和帽饰装饰细节协调，三色脸谱各具造型辨识。

Score 0.5: 传统漆木风明确，若干关节、帽饰或脸谱装饰较粗。

Score 0.0: 已呈现的戏服、面彩和漆木外形近似无区别，三者风格支离。

### Criterion 4: 提线、脸谱和漆木用光层次清楚 (key: marionette_thread_lighting_and_stage, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：截站/蹲和变脸段，观察线、衣、脸及背景的亮度色彩关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 提线、脸谱和漆木用光层次清楚，帽翅变脸在可达视角内有足够取景范围。

Score 0.5: 角色可辨，有个别线或帽翅背光时对比弱。

Score 0.0: 多条提线与背景无法分离，或常用视图脸谱持续失去细节。

### Criterion 5: 四肢和戏帽贴合 (key: puppet_and_crossbar_support, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：截直立与中立停帧，核骨架四肢与关节的对位、十字条交叉和悬提架空间关系；只评静态装配，七接点数量与联动归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 四肢和戏帽贴合，十字架和人物的三维位置/尺度支持提线逻辑。

Score 0.5: 机关连接大体成立，部分肢节与轴微错位。

Score 0.0: 肩腕膝主要关节严重脱臼，提架实体错接或人物比例导致牵线失真。

### Criterion 6: 操架和三个身段中 (key: marionette_action_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录跨步、蹲坐和换脸，检查实体之间穿插、重面和前后遮挡，不以线是否驱动动作再扣一次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 操架和三个身段中，衣帽、手、脚和脸面各层稳定，无明显硬穿和闪烁。

Score 0.5: 大部分姿态稳定，局部衣摆或脸边有短暂重面。

Score 0.0: 肢体或帽翅大面积互穿、脸面重叠长闪，明显失去前后空间。

### Criterion 7: 可区分镜头、提架和三套身段 (key: marionette_axes_and_routine_feedback, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从首屏找镜头、提架各轴和三套身段，按一次变脸再复原，记录模式、当前操作对象反馈，可用场景或 HUD。仅评已有入口和信号。

Score 1.0: 可区分镜头、提架和三套身段，操作入口好找，身段完毕与恢复反馈清楚。

Score 0.5: 主要入口可达，部分操架方向或回到手动状态提示稍弱。

Score 0.0: 提架操控常被镜头抢占，已有身段选择和状态反馈难识别。

### Criterion 8: 离线资源完整 (key: puppet_offline_routines, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。断网后频繁切身段、降低再抬提架，留画面及网络记录；额外有声音或手势时验证通过点击发声，以及无摄像头鼠标/触控。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 离线资源完整，多轴操控、复原和三套身段均稳定。

Score 0.5: 本地可用，某段同时运算提线和身段时偶有明显卡顿。

Score 0.0: 外链依赖或连续角色动作频繁停帧，妨碍主要操控。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_139_lacquer_string_puppet

## Skills

## Env

## Warmup
