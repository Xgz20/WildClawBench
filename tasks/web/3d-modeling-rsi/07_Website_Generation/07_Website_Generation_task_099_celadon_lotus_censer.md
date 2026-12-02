---
id: 07_Website_Generation_task_099_celadon_lotus_censer
name: 青瓷开合莲瓣香炉
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 风格化单主体／青瓷莲瓣开合器物
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 青瓷开合莲瓣香炉

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个摆在暗木转盘上的立体宋韵青瓷莲瓣香炉，底座前缘刻“清岚莲炉”，可自由环绕细看。香炉带冰裂纹釉面，有内外两层瓷瓣、镂空博山炉盖和内置塔香：拧动腰部机关环，内外莲瓣错开开合并同步抬降炉盖；可随时点燃或熄灭塔香，燃香升温时冰裂釉纹由冷青渐染暖琥珀，洒水降温则腾起白汽并让釉色退回冷青；闭瓣时烟缕从山峰多孔散逸，开瓣时化作垂直单柱升腾，拖动风向可实时吹偏烟迹并助燃炭芯。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 可绕看标有“清岚莲炉”的冰裂釉双瓣香炉 (key: celadon_rosette_and_lid, primary: intent, secondary: mechanism_morph_and_character, weight: 0.18)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一个摆在暗木转盘上的立体宋韵青瓷莲瓣香炉，底座前缘刻“清岚莲炉”，可自由环绕细看。香炉带冰裂纹釉面，有内外两层瓷瓣、镂空博山炉盖和内置塔香：拧动腰部机关环，内外莲瓣错开开合并同步抬降炉盖

操作与观察：先转至前缘与侧面，截暗木转盘、“清岚莲炉”、冰裂青瓷、内外两层莲瓣、镂空山形盖及内部塔香。打开再合拢腰环，在中途侧面录像对比内外瓣错开动作与盖体升降。场景旋环或同步滑控均可。

Score 1.0: 可绕看标有“清岚莲炉”的冰裂釉双瓣香炉，腰环在开合中按可辨的内外错序带动瓷瓣，并同步抬降镂空炉盖。

Score 0.5: 立体香炉及所有题定对象、环绕和双瓣/罩盖联动皆齐全，个别相位差较小但能由片段核对。

Score 0.0: 缺任一指定主体/地座/铭文/釉纹/核心机件，不能自由环绕，或腰环不能使内外瓣错开开合与抬降炉盖中的任一效果成立。

### Criterion 2: 点熄结果真实可辨 (key: incense_heat_quench_smoke_and_wind, primary: intent, secondary: particles_and_optical_effects, weight: 0.22)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：可随时点燃或熄灭塔香，燃香升温时冰裂釉纹由冷青渐染暖琥珀，洒水降温则腾起白汽并让釉色退回冷青；闭瓣时烟缕从山峰多孔散逸，开瓣时化作垂直单柱升腾，拖动风向可实时吹偏烟迹并助燃炭芯。

操作与观察：同机位录点燃前后釉纹和炭芯，保持风向，分别关瓣与开瓣看烟从盖孔多处散出或成单柱；固定瓣态拖风来回观察烟迹和炭芯，再浇水看白汽并对照冷青回退、单独验证熄灭。洒水后留余火或熄灭均可。

Score 1.0: 点熄结果真实可辨，升温逐渐染色，洒水冒白汽并退色；同样风向下开闭对应各自烟路，拖风使烟偏转且炭芯燃烧显著增强。

Score 0.5: 点熄、两色温态、洒水白汽、开闭烟路与双风响应均成立，某组烟或炭芯反差较微弱但连录可核对。

Score 0.0: 不能随时点/熄、热釉不从冷青渐成暖琥珀、洒水无白汽或冷青回退、开闭不分别形成多孔散烟与竖单柱、或拖风不偏移烟迹及增强炭芯中的任一情况。

### Criterion 3: 瓷瓣形面、冰裂纹与山形炉盖表现有层次 (key: form_celadon_and_openwork_lid, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：关闭与打开各截一帧，观察暗木、冰裂釉、内外瓣及博山镂空纹样的造型与表面组织；纹样密度和器座轮廓自定。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 瓷瓣形面、冰裂纹与山形炉盖表现有层次，木座衬托宋韵器物造型。

Score 0.5: 青瓷和木面可区分，内外瓣或釉纹细部偏单一。

Score 0.0: 已呈现的瓷、木及山形盖表面无层次，造型处理彼此割裂。

### Criterion 4: 烟和汽不淹没形体 (key: celadon_steam_and_color_contrast, primary: visual, secondary: composition_and_clarity, weight: 0.13)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截冷、暖釉与白汽/烟的构图，观察烟与背景、盖孔边和冷暖釉层次。不重评效果是否出现或是否联动。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 烟和汽不淹没形体，釉面在冷暖态均保留纹理，前缘铭文取景少受遮蔽。

Score 0.5: 炉体结构可读，局部白汽或暖色高光抹掉细节。

Score 0.0: 烟或强光遮没主体大片区域，釉色与背景无主次。

### Criterion 5: 底座、内外瓣与盖配合协调 (key: censer_lid_and_base_fit, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：静置开闭端点看木盘与炉座、瓣根、盖柱或合理支撑、塔香与炉膛位置。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 底座、内外瓣与盖配合协调，塔香在炉膛中的尺度及位置自然。

Score 0.5: 主承托成立，局部瓣根或盖缘有轻微错缝。

Score 0.0: 木盘和炉体明显分离，边瓣和盖身严重对不准。

### Criterion 6: 瓣与炉盖前后层次连续 (key: censer_petals_and_smoke_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录开闭和吹烟形变，检查内外瓣跨过盖沿时有无硬穿，烟的可见前后层、釉纹重面。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 瓣与炉盖前后层次连续，烟正确经过可见空间，釉纹及几何无明显闪烁。

Score 0.5: 通常过程稳定，瓣过接缝或烟层交汇局部有短时错层。

Score 0.0: 两层瓣或盖体持续穿插，烟层错误盖住实心炉体或大片重面闪烁。

### Criterion 7: 机关和状态易定位 (key: censer_control_and_state_feedback, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：不看源码找腰环、点熄、洒水与风向入口，比较开闭与燃/灭反馈；记录拖风与环绕是否干扰。只评已有入口。

Score 1.0: 机关和状态易定位，环绕与风向、洒水互不抢占，常规背景上控件可读。

Score 0.5: 可找到主要入口，风向或塔香状态提示偏弱。

Score 0.0: 点火、洒水或腰环触点很难定位，拖风与镜头严重抢占。

### Criterion 8: 全部环节离线可正常观看 (key: censer_offline_heat_cycle, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。断网连续开瓣、点熄、洒水和拖风，留屏录与加载记录；有附加声音或摄像头交互时再试点击发声与普通输入。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 全部环节离线可正常观看，切热态、摆风和瓣运动持续稳定。

Score 0.5: 离线可完成循环，开闭高烟量时偶有明显顿挫。

Score 0.0: 缺本地资源或烟汽多效并发反复冻结，明显阻碍把玩。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_099_celadon_lotus_censer

## Skills

## Env

## Warmup
