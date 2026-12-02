---
id: 07_Website_Generation_task_017_birthday_candle_cake
name: 可吹熄许愿的立体蛋糕焰火贺卡
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／吹烛许愿贺卡
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 可吹熄许愿的立体蛋糕焰火贺卡

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个多层奶油水果立体生日蛋糕，插满烛火和冷焰火。可以开麦克风吹气，没开麦也能长按拖动把蜡烛逐根吹斜吹灭并冒出青烟；全吹灭后放礼花并升起“生日快乐，心想事成”金色祝福，还能重新点亮再许愿。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 蛋糕主题要素齐全 (key: cake_and_candle_blow, primary: intent, secondary: particles_and_optical_effects, weight: 0.16)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：没开麦也能长按拖动把蜡烛逐根吹斜吹灭并冒出青烟

操作与观察：截多层奶油水果蛋糕、蜡烛和冷焰火；禁用麦克风或保持未开启，先让火焰自然摆动，再长按拖动经过部分蜡烛并移开，录火焰吹斜、逐根熄灭和青烟，确认未划过的蜡烛仍亮。

Score 1.0: 蛋糕主题要素齐全，未开麦可按划过位置逐根吹灭，火焰偏折、熄灭及冒烟各状态清楚。

Score 0.5: 蛋糕及两种焰火可辨，无麦时能长按拖动逐根吹斜、吹灭且有青烟，但局部火焰偏移或烟持续时间短而可核实。

Score 0.0: 多层奶油水果立体蛋糕、烛火或冷焰火缺失；或未开麦路径不能长按拖动逐根驱动火焰吹斜、熄灭和青烟。仅有整体熄灭按钮不成立。

### Criterion 2: 只在全灭时出现庆祝 (key: birthday_reveal_reset, primary: intent, secondary: physics_and_rule_resolution, weight: 0.16)

验收分类：题意与核心体验／物理仿真与规则判定

核心项题面依据：全吹灭后放礼花并升起“生日快乐，心想事成”金色祝福，还能重新点亮再许愿。

操作与观察：保留末根蜡烛仍亮时的一段，核验礼花与祝福未提前出现；吹灭最后一根后录礼花和祝福上升并逐字核对金色“生日快乐，心想事成”。执行重新点亮，再吹一根并确认回到下一轮。 重新点亮后先确认上一轮祝福和礼花已复位，再吹一根进入下一轮。

Score 1.0: 只在全灭时出现庆祝，礼花展开和准确金色祝福升起可辨，重新点亮后能开始新一轮。

Score 0.5: 末根前无庆祝，全部熄灭触发礼花和正确金色上升祝福，且可再点亮，但出场层次略挤或上升范围细微。

Score 0.0: 未全灭就出祝福，或全灭后礼花、祝福的文字/金色/升起任一核心结果缺失，或不能重新点亮再次许愿。

### Criterion 3: 主动开麦后可由吹气驱动吹烛效果 (key: microphone_blow, primary: intent, secondary: particles_and_optical_effects, weight: 0.08)

验收分类：题意与核心体验／粒子特效与光学表现

操作与观察：检查页面是否提供主动开麦，许可后先录不吹气，再对准麦克风吹气，核对蜡烛响应。若设备无麦或环境阻止许可，将未取到的证据标记待核实；无麦的长按拖动计在核心项。

Score 1.0: 主动开麦后可由吹气驱动吹烛效果，未吹时不会自行触发。

Score 0.5: 能开麦吹灭，火焰反馈较弱但可通过吹、不吹对照确认。

Score 0.0: 作品未提供开麦吹气路径，或设备与许可确认可用且吹气完全不影响蜡烛。

### Criterion 4: 层叠轮廓与奶油果饰相互衬托 (key: cake_form, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截蛋糕正面，观察蛋糕层、奶油和水果装饰的造型节奏。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 层叠轮廓与奶油果饰相互衬托，质感风格统一。

Score 0.5: 奶油水果与各层协调，个别表面较单调。

Score 0.0: 已有甜品装饰形色凌乱，层叠造型缺少组织。

### Criterion 5: 各层明暗分明 (key: flame_and_confetti_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：对照点满烛火和庆祝亮帧，观察火焰、冷焰火、礼花与蛋糕表面的曝光。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 各层明暗分明，火花与金字发光但不吃掉细节。

Score 0.5: 主要轮廓和色彩可读，局部火花或祝福过亮。

Score 0.0: 高光大片溢出或暗部失去蛋糕体量。

### Criterion 6: 庆祝前后各有明确焦点 (key: cake_reveal_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截图全蛋糕与祝福升高后，检查视觉焦点和画面占幅。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 庆祝前后各有明确焦点，蛋糕、火焰和祝福有足够观看空间。

Score 0.5: 两者都在取景中，升起时边距略紧。

Score 0.0: 祝福或烛火在常规取景大幅出画。

### Criterion 7: 各层与果饰、蜡烛的支承位置自然稳定 (key: cake_contacts, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：看各层蛋糕、果饰与插烛位置的接合，记录吹前后一致的支承。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 各层与果饰、蜡烛的支承位置自然稳定。

Score 0.5: 蛋糕和蜡烛整体贴合，少量饰件稍陷入。

Score 0.0: 层体明显悬空或大量蜡烛插错位置。

### Criterion 8: 烛焰、烟和蛋糕前后关系稳定 (key: flame_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录逐根熄灭和烟、礼花交叠，查看前后遮挡与火焰底面是否穿插。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 烛焰、烟和蛋糕前后关系稳定，无明显空间错序。

Score 0.5: 总体遮挡可信，局部粒子与表面偶有交叠。

Score 0.0: 烟或火焰大面积穿入蛋糕，或火花层严重错序闪烁。

### Criterion 9: 开麦由用户选择 (key: blow_control_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：尝试分清开麦、未开麦长按拖动和重燃入口，截输入状态与拒绝授权时可继续的路径。

Score 1.0: 开麦由用户选择，无麦输入及重燃易发现，反馈清楚。

Score 0.5: 可以找到并操作，长按或开麦当前提示偏弱。

Score 0.0: 已实现入口难以找到，或许可提示覆盖备用路径。

### Criterion 10: 无麦整轮可持续 (key: cake_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。保持麦克风权限关闭，连续吹、庆祝和再点亮，记录礼花期间的响应；可选声音如有则点击激活。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 无麦整轮可持续，礼花和重新点亮期间操作正常响应。

Score 0.5: 能完成两轮流程，礼花密集时短暂停顿。

Score 0.0: 页面可见，但音频权限、粒子负载或资源错误频繁阻断操作。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_017_birthday_candle_cake

## Skills

## Env

## Warmup
