---
id: 07_Website_Generation_task_121_clockwork_music_box
name: 桌上发条音乐盒
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 桌面玩具与机械／发条音乐盒
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 桌上发条音乐盒

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做个摆在桌上的复古发条音乐盒，能环绕细看。转动或点按侧边发条钥匙上紧蓄力，打开盒盖会松开止动机关，有余力时音筒就会转起来拨动金属音梳，带着里面的小人一起旋转，随发条松完慢慢减速停下；中途合盖或拨动止动开关能立刻刹停并保住余力，再打开还能接着转。点击后可听见清脆旋律，也支持随时开关声音。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 可环绕看复古音乐盒 (key: music_box_winding_drive_and_sound, primary: intent, secondary: mechanism_morph_and_character, weight: 0.22)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做个摆在桌上的复古发条音乐盒，能环绕细看。转动或点按侧边发条钥匙上紧蓄力，打开盒盖会松开止动机关，有余力时音筒就会转起来拨动金属音梳，带着里面的小人一起旋转，随发条松完慢慢减速停下；中途合盖或拨动止动开关能立刻刹停并保住余力，再打开还能接着转。点击后可听见清脆旋律，也支持随时开关声音。

操作与观察：记录桌面音乐盒、不同侧面和开盖运转全段。允许初始已有余力，先保持开盖让发条松完，录音筒与小人减速到静止；保持开盖或合盖再打开，确认无余力时不会自行重启。随后合盖，转动或点按发条钥匙上紧，确认再开盖可转。点击激活并录清脆旋律，运转中静音后再恢复。

Score 1.0: 可环绕看复古音乐盒，蓄力开盖释放止动，音筒拨梳和小人同步旋转至减速停；点击可听清脆旋律，随时可静音并恢复。

Score 0.5: 机械及环绕完整，依余力由转到停，且点击可听并可开关旋律。筒或小人减速过程较短，但连续片段能分辨，或音画衔接略突兀但对应状态可核对。

Score 0.0: 盒、钥匙、盖、音筒、音梳、小人任一核心对象缺失，不能环绕或无法靠上弦开盖驱动筒梳及小人，余力用尽仍空转、不减速停下或未重新上弦便再次运转，或点击后无可听旋律或无法随时静音和恢复。

### Criterion 2: 合盖或止动能立即阻止运转 (key: brake_preserves_remaining_wind, primary: intent, secondary: mechanism_morph_and_character, weight: 0.18)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：中途合盖或拨动止动开关能立刻刹停并保住余力，再打开还能接着转

操作与观察：上紧开盖试转一段，在明显还有余力时合盖或拨止动，静置后不重新上弦，开盖/解除止动验证续转；比较不断行耗尽与中断后剩余运转，留带时间片段。

Score 1.0: 合盖或止动能立即阻止运转，暂停不耗尽余力，重开或解除止动从剩余状态继续。

Score 0.5: 可正常制动和保留余力续转，但重开的速度衔接有轻微跳变且仍明显承接中断前余力。

Score 0.0: 两种合法止动路径均无法刹停，停后继续消耗完或重开后不承接余力，只能重新上弦或整段从满力开始。

### Criterion 3: 外壳与筒梳有统一的复古语言 (key: form_windup_box, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截桌面盒体和打开后的内部，比较侧钥匙、盒盖轮廓、筒梳与小人的复古造型组织；小人形象、雕花和防尘内盖自由。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。 本项只评已有内容的造型表现，主体或功能缺失归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 外壳与筒梳有统一的复古语言，台座及小人形成清楚的层次。

Score 0.5: 复古盒体可辨，内部梳齿或小人形态刻画偏薄。

Score 0.0: 已呈现的盒、筒梳和小人造型无主次，外壳与内胆风格割裂。

### Criterion 4: 桌面、盒缘与内部有清楚明暗层次 (key: music_box_inner_contrast, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：在盖开后的通常视角截内部，看筒梳、小人、盖内缘的光色和构图。 本项只评已有内容的光影与取景，主体或功能缺失归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 桌面、盒缘与内部有清楚明暗层次，筒梳和小人均有明确构图，不依赖特定光色。

Score 0.5: 小人易读，但筒、梳局部光暗扁平或受到边缘裁切。

Score 0.0: 盒内糊成暗块或被高光淹没，主要观察区在常见构图持续难看清。

### Criterion 5: 比例连接与接地 (key: winding_parts_mounts, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在闭盖和开盖停稳时观察盒子落桌、钥匙轴、音筒与音梳、小人转台的接合。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 盒体接地，发条、筒梳与人偶转台的尺度及支承关系明确。

Score 0.5: 主件有合理支点，钥匙或小人转台接缝略浮空。

Score 0.0: 筒梳大幅错位或小人明显脱离盒内支座。

### Criterion 6: 盖、筒梳和小人运动在可达视角中维持前后层次 (key: lid_and_drum_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录盖开启、音筒转过音梳及小人旋转，检查盖缘和盒内遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 盖、筒梳和小人运动在可达视角中维持前后层次，无明显穿插、露空或闪烁。

Score 0.5: 通常角度大体稳定，筒梳相接或盖缘开合时局部短时闪面。

Score 0.0: 盒盖切进小人、筒梳运动大幅互穿或重面长段闪烁。

### Criterion 7: 发条/盖/止动/声音入口作用清楚 (key: winding_brake_mute_entry, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找发条、开盖和关声入口，记录静止与有余力停转时的提示。可场景直点或由面板驱动对应机关。这里只评已有入口和反馈。

Score 1.0: 发条/盖/止动/声音入口作用清楚，操作反馈在盒开闭时均可辨。

Score 0.5: 常规操作可达，停止与耗尽的界面状态或声音反馈稍含糊。

Score 0.0: 上弦、止动或声音入口难辨，视角操作与发条输入互抢。

### Criterion 8: 本地稳定进入音乐盒场景 (key: box_offline_playback, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。断网冷启后连续上弦、开合与切音；录窗口与音轨，核查点击激活和无摄像头时普通鼠标或触控路径（若使用摄像头）。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 本地稳定进入音乐盒场景，重复操作响应清楚，不受资源缺失或音频拦截干扰。

Score 0.5: 本地能体验止动和旋律，开盖并切音时偶有明显掉帧或音频延迟。

Score 0.0: 场景可开但主要件依赖外部资源或连续停顿明显妨碍把玩。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_121_clockwork_music_box

## Skills

## Env

## Warmup
