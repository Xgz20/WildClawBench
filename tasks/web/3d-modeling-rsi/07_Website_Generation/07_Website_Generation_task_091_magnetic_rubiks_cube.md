---
id: 07_Website_Generation_task_091_magnetic_rubiks_cube
name: 三阶磁力魔方
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 桌面玩具与机械／三阶魔方
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 三阶磁力魔方

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个摆在桌面斜角底座上的三阶磁力魔方，能随时绕着观察。外层和中间层都能带磁吸感地一格格拧转，当前层没转正卡稳前别的面先锁着不能硬拧。还要支持一键打乱、撤销重做和记步，拼回六面同色时提示复原。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 可绕看三阶结构 (key: rubik_three_layer_interlock, primary: intent, secondary: mechanism_morph_and_character, weight: 0.22)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一个摆在桌面斜角底座上的三阶磁力魔方，能随时绕着观察。外层和中间层都能带磁吸感地一格格拧转，当前层没转正卡稳前别的面先锁着不能硬拧。

操作与观察：首屏和对侧核对斜底座、3×3×3 魔方及六面，分别转外层、中层；留半格时尝试转另一面，卡稳后再试。动画式步进也可在回正前连按另一面并逐帧判断是否抢转；队列待卡稳才执行允许。

Score 1.0: 可绕看三阶结构，内外层转动可感到归入下一格，未回正时其他面明确受阻，卡稳后可正常拧动。

Score 0.5: 三阶魔方与底座、环绕、内外层磁吸步进和互锁都成立，有一层卡稳的吸附反馈较弱但能从片段识别。

Score 0.0: 主体或斜角底座缺失、不能主动环绕、外层或中层无法拧转到网格位、缺回正卡稳表现，或有其他面在当前层未卡稳时同时转动。

### Criterion 2: 一键能产生可玩的打乱 (key: scramble_history_and_solved, primary: intent, secondary: physics_and_rule_resolution, weight: 0.18)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：还要支持一键打乱、撤销重做和记步，拼回六面同色时提示复原。

操作与观察：先点一次打乱，再做可反向的拧转，检查计步、单步撤销及重做的真实块位。另从复原态拧转一层保留合法的近完成态，记录至少一面未同色时未报复原；手动转回成六面同色记录复原提示。具体打乱计步口径由作者决定。 若复原提示在打乱后才启用，先一键打乱，再按可查的打乱步序逆转，或在撤销可还原乱序时回到差一步并手动复原；比较最后一步前后的提示。

Score 1.0: 一键能产生可玩的打乱，操作历史与步数自洽，旋转视角不记作拧转，只有六面同色才提示复原。

Score 0.5: 打乱、撤销重做、计步与六面复原判定均成立，但个别把玩过程中步数在动画完成前短时显示旧值。

Score 0.0: 不能一键产生打乱状态，不能撤销或重做、无记步、未六面同色就报复原，或六面同色后无提示。

### Criterion 3: 魔方、底座体块层次统一 (key: form_magnet_cube, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：从正面和斜面截块缝、色贴/色面和底座造型，磁吸不要求额外音效。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 魔方、底座体块层次统一，可通过不同面和缝隙读出整齐模组，又保留玩具质感。

Score 0.5: 轮廓与块缝基本可辨，边角或表面处理单调。

Score 0.0: 块缝和面之间几乎无形面区分，底座与魔方设计无组织。

### Criterion 4: 色面与背景和彼此同时区分 (key: cube_faces_color_separation, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：比较打乱态和复原态的六种颜色在常见光暗下是否可互相区分，兼看构图能否容纳正在转动的外层。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 色面与背景和彼此同时区分，在常用机位内可完整读取不同排列。

Score 0.5: 多数面色易辨，阴影下有一对颜色区分弱或边距紧绷。

Score 0.0: 多个颜色在画面上难区分，或运动经常被取景切掉。

### Criterion 5: 比例连接与接地 (key: cube_grid_alignment, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：转正暂停时从斜面看层间间距、中心与各角块的行列关系，检查底座比例与接触或合理承托。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 格距一致，块面归队后对齐，底座关系稳定且比例合理。

Score 0.5: 三阶行列连贯，个别接缝或座面接触略有偏差。

Score 0.0: 回正后块位仍经常错层或大范围悬空，底座与魔方明显脱节。

### Criterion 6: 半转至卡稳的块面、分缝与前后层次连续 (key: slice_turn_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录一次外层、一次中层在半转时的分缝，检查运动间隙、前后遮挡与重面；锁定规则归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 半转至卡稳的块面、分缝与前后层次连续，各层无需额外倒角也能无明显穿插。

Score 0.5: 大部分运动稳定，层边有短暂细微互穿。

Score 0.0: 拧转途中块体大幅穿插、表面闪烁或见到大片错误露空。

### Criterion 7: 绕看与转层易区分 (key: twist_and_history_discovery, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：首屏找绕看与拧转操作、打乱、撤销和重做；记录当前层转动时的锁止反馈与步数。直接拖面、按钮或键位均可按提示操作。这里只评已有入口的可达性与信号。

Score 1.0: 绕看与转层易区分，历史和步数可达可读，能理解卡稳前为何不能继续转其他面。

Score 0.5: 能区分拧转和绕看，但某个层或历史状态提示不明显。

Score 0.0: 视角与转面严重冲突，已有历史或计步入口难以查找。

### Criterion 8: 断网完整加载 (key: cube_offline_turning, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。阻断外网后快速拧三层并来回撤销重做，留屏幕与网络记录；若另有声音或摄像头手势，核查点击激活、鼠标或触控替代。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 断网完整加载，拧层、打乱和复原过程中输入和画面持续稳定。

Score 0.5: 能本地玩，打乱动画或密集转层偶有掉帧。

Score 0.0: 画面仍可开，但频繁卡顿或加载错误严重妨碍拧转。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_091_magnetic_rubiks_cube

## Skills

## Env

## Warmup
