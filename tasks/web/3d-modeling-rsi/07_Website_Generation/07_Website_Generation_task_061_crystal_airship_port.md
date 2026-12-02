---
id: 07_Website_Generation_task_061_crystal_airship_port
name: 浮空晶石飞艇系留港
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／飞艇系留港
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 浮空晶石飞艇系留港

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请搭建一座可多角度查看的立体浮空晶石飞艇系留港。底部发光浮力晶石托起阶梯空岛，岛上有标着“天枢浮港”的黄铜系留塔、伸缩登船廊桥、风标和货舱吊架，外侧悬停着印有“云帆七号”的双螺旋桨复古飞艇。提供晶石浮力与侧翼配平调节来控制空岛高度和倾角；支持按序引导飞艇靠泊：减速对准、挂接系留缆绳、伸出廊桥并装卸货物。货物增减会实时让空岛下沉倾侧，需要同步补偿晶石出力与配平才能恢复水平悬停。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 清楚辨认塔、桥、晶石和双桨船 (key: mooring_port_and_sequence, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：请搭建一座可多角度查看的立体浮空晶石飞艇系留港。底部发光浮力晶石托起阶梯空岛，岛上有标着“天枢浮港”的黄铜系留塔、伸缩登船廊桥、风标和货舱吊架，外侧悬停着印有“云帆七号”的双螺旋桨复古飞艇。提供晶石浮力与侧翼配平调节来控制空岛高度和倾角；支持按序引导飞艇靠泊：减速对准、挂接系留缆绳、伸出廊桥并装卸货物

操作与观察：以两处可用角度截平台、底部晶石、四设施及“天枢浮港”塔标、“云帆七号”艇字与双螺旋桨。自未泊状态按减速对准、接缆、伸桥、装卸录像；试在未就绪时提前伸桥或装货，观察是否仍按序。支持分步按钮或手动辅助。

Score 1.0: 清楚辨认塔、桥、晶石和双桨船，在用户引导下按序减速对准、系缆、伸桥、装卸，前后状态可对照。

Score 0.5: 主体齐全可多角度看，按序靠泊和装卸都能做，个别环节变化较小但可辨。

Score 0.0: 没有可多角度查看的立体港、缺任一题定主构件/文字，或减速对准、挂缆、伸桥及装和卸任一步骤不能按序引导完成。

### Criterion 2: 晶石和侧翼分别控制空岛高度与倾角 (key: load_balance_compensation, primary: intent, secondary: physics_and_rule_resolution, weight: 0.20)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：提供晶石浮力与侧翼配平调节来控制空岛高度和倾角；支持按序引导飞艇靠泊：减速对准、挂接系留缆绳、伸出廊桥并装卸货物。货物增减会实时让空岛下沉倾侧，需要同步补偿晶石出力与配平才能恢复水平悬停。

操作与观察：未装货时固定机位、分别调晶石和侧翼检查高度及倾角；截初态后依次装/卸对比岛体表面与背景或水平仪，再对两参数做补偿，保存恢复水平悬停。

Score 1.0: 晶石和侧翼分别控制空岛高度与倾角，载荷变化在场景实时反映，提供联合补偿后能恢复水平悬停。

Score 0.5: 可分别调高和调倾，荷载与补偿响应均有，稳态变化幅度偏小但可辨。

Score 0.0: 浮力或侧翼缺可调控制、不能影响高度或倾角，装卸不改变岛体下沉和倾侧，或不能用两参数补偿恢复水平悬停。

### Criterion 3: 晶石矿面、金属塔、飞艇机体有明确材料和轮廓层次 (key: mooring_port_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截塔面、货架和双桨飞艇近处，比较黄铜、晶面、机壳与阶梯崖体处理。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 晶石矿面、金属塔、飞艇机体有明确材料和轮廓层次，风格统一。

Score 0.5: 整体样式协调，晶石、飞艇或塔顶局部处理偏薄。

Score 0.0: 城港设施和飞艇像无关粗件，材质和轮廓少层次。

### Criterion 4: 发光晶、港面和飞艇各有可读明暗 (key: crystal_highlights, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截未泊与吞吐作业时的晶石和登船桥区域，评辉光、金属和背景天空的光色。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 发光晶、港面和飞艇各有可读明暗，主体轮廓突出。

Score 0.5: 主体可读，发光底部或金属层次偏平。

Score 0.0: 下方晶光过曝，或天空与飞艇混成一面。

### Criterion 5: 主港和飞艇取景疏密恰当 (key: mooring_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：查默认或辅助对准机位的取景，确认系留塔、伸桥与舷口在合适的画面关系中。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 主港和飞艇取景疏密恰当，靠泊与装卸焦点易辨。

Score 0.5: 可看对接两端，起降阶段局部画面略挤。

Score 0.0: 靠泊部位常态大幅裁切或面板盖住桥和塔。

### Criterion 6: 塔、架、桥的接点有合理依托 (key: dock_and_airship_alignment, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在未泊、泊定的侧面核浮石托岛、塔的支承、廊桥伸出后的桥舷处与缆绳两端。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 塔、架、桥的接点有合理依托，泊定时缆绳与廊桥对位可信。

Score 0.5: 主要对位正确，桥端或缆点有小缝。

Score 0.0: 主塔或晶石与岛体关系脱开，桥口和舷口大幅错位无法对接。

### Criterion 7: 对泊、装卸和岛倾期间相对深度稳定 (key: loading_motion_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录减速、伸桥和配平恢复时，查艇桨、塔、桥、货吊及岛沿是否硬穿或闪面。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 对泊、装卸和岛倾期间相对深度稳定，关键运动无明显穿模。

Score 0.5: 主体层次连续，接舷或吊运边界有小穿插。

Score 0.0: 飞艇明显穿岛桥、货架和桥一路交叉，或阶梯层有大片闪烁。

### Criterion 8: 靠泊阶段易读 (key: mooring_controls_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：首屏找到靠泊各步与两种配平入口，从未泊推进一轮，截阶段和高度/倾角反馈。

Score 1.0: 靠泊阶段易读，每项出力与配平输入反馈容易区分。

Score 0.5: 流程可达，高度和倾角的参照或当前一步提示偏弱。

Score 0.0: 不清楚当前步骤且入口被挡或难辨。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；做装卸并交替调浮力和配平，在透光晶与转桨同屏时核输入；附加声/手势按运行约定。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；本地资源完整，靠泊运货及连续配平稳定。

Score 0.5: 能完成，晶光和装卸同屏时偶有掉帧。

Score 0.0: 页面仍可体验，但连续配平时明显卡死，局部因缺资源无法完整呈现。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_061_crystal_airship_port

## Skills

## Env

## Warmup
