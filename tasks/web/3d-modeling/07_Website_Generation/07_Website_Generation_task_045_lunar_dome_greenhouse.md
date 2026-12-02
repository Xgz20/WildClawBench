---
id: 07_Website_Generation_task_045_lunar_dome_greenhouse
name: 月球穹顶温室基地
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／月面温室生态舱
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 月球穹顶温室基地

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个环形陨石坑上的微缩月球温室基地：玻璃穹顶里种着发光水培作物，外面有太阳能翼板、天线和月球车。调日照可带动长影和翼板追光蓄电，有限电力要在补光、遮光百叶和月球车采样间分配，低电就亮红灯休眠。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 环形坑包围玻璃穹顶及外部设施 (key: lunar_base_and_solar, primary: intent, secondary: environment_and_state_switching, weight: 0.20)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：做一个环形陨石坑上的微缩月球温室基地：玻璃穹顶里种着发光水培作物，外面有太阳能翼板、天线和月球车。调日照可带动长影和翼板追光蓄电

操作与观察：保存基地总览，核对环形陨石坑、玻璃穹顶、发光水培、太阳能翼板、天线和月球车。从同一视点调两个日照设置，负载保持原样，录影子、翼板转向和存电增加的证据，可用仪表或有意义的可视状态指示。

Score 1.0: 环形坑包围玻璃穹顶及外部设施，可辨水培、翼板、天线和月球车；日照改变后长影移动、翼板追光并补充可用电。

Score 0.5: 核心基地构件与三项日照响应均成立，但缺少天线，或影子位移、翼板追光或蓄电信号较弱但可核验。

Score 0.0: 环形陨石坑、玻璃穹顶、发光水培作物、太阳能翼板或月球车任一缺失，或日照不可调、长影变化、翼板追光或蓄电任一不成立。

### Criterion 2: 三种负载按分配真实工作且体现有限取舍 (key: power_budget_and_sleep, primary: intent, secondary: physics_and_rule_resolution, weight: 0.20)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：有限电力要在补光、遮光百叶和月球车采样间分配，低电就亮红灯休眠

操作与观察：先让供电充足分别验证补光、百叶和车采样。保持光照或降低供给，比较不同分配，持续至低电，记录红灯和休眠前后的基地活动。

Score 1.0: 三种负载按分配真实工作且体现有限取舍；低电红灯亮起，基地相应停止活动进入休眠。

Score 0.5: 三种负载受电力约束，确可触发红灯与休眠，但预算效应或休眠边界偏含混。

Score 0.0: 任一负载不能参与分配、三项实质无限电，或低电无红灯、无休眠。

### Criterion 3: 舱内植物和外部航天构件各有层次 (key: lunar_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：看穹顶结构线、水培作物、翼板及车的色形和材质刻画。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 舱内植物和外部航天构件各有层次，造型语言协调。

Score 0.5: 整体有月面基地风格，部分设备形面简陋。

Score 0.0: 构件的形色散乱，穹顶与设施缺少统一制作质感。

### Criterion 4: 穹顶透光、月壤和植物自发光相互区分 (key: lunar_contrast, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：对照两种日照下玻璃、陨石坑土和发光作物，评明暗层次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 穹顶透光、月壤和植物自发光相互区分，冷暖和明暗有层次。

Score 0.5: 舱内外分得清，亮面部分洗白或阴影压扁。

Score 0.0: 反光或黑影吞没主要植物和坡缘。

### Criterion 5: 穹顶有明确构图焦点 (key: crater_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截基地总览及低电状态，检查穹顶、翼板、车与坑缘在画面的主次。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 穹顶有明确构图焦点，坑缘围住基地，外围设备有足够留白。

Score 0.5: 全貌可看，外围设备略显拥挤。

Score 0.0: 初始取景把穹顶或坑大半裁去，面板遮住主体。

### Criterion 6: 基地和月球车接地自然 (key: base_support, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：看坑底与舱体、外部翼板铰点、月球车和地面的关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 基地和月球车接地自然，翼板有稳固的转动支点。

Score 0.5: 地面承托基本成立，小件轻微离地或翼板轴偏。

Score 0.0: 舱体悬空或翼板轴脱节，车严重陷入地表。

### Criterion 7: 舱内外遮挡可信 (key: dome_inside_outside, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：在可用角度观察穹顶前后植物和百叶，录翼板追光或车行时是否穿舱、透明面是否闪。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 舱内外遮挡可信，百叶和翼板活动时没有明显穿面。

Score 0.5: 内外基本分清，动作边缘局部穿插或闪面。

Score 0.0: 透明层排序失效或机件大范围穿入舱内，深度关系破坏。

### Criterion 8: 日照、负载和警示容易找到及识别 (key: energy_panel_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从首屏找日照与三种负载入口，截正常工作时各设备分配指示和低电时的反馈；进度条、数值、设备指示均可。

Score 1.0: 日照、负载和警示容易找到及识别，操作状态清楚。

Score 0.5: 能完成分配，当前供给或低电反馈不够显眼。

Score 0.0: 输入与设备难对应，状态信息不可读。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；让车采样时调日照与温室负载，检查资源加载和连续调节响应。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；舱内外同时联动时操作跟手，加载过程稳定。

Score 0.5: 能完成预算测试，影子移动时偶有卡顿。

Score 0.0: 页面仍可体验，但供电操作或主要局部画面长期失去响应。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_045_lunar_dome_greenhouse

## Skills

## Env

## Warmup
