---
id: 07_Website_Generation_task_064_ribbon_surprise_box
name: 丝带分层惊喜礼物盒
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／分层开盒礼物
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 丝带分层惊喜礼物盒

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个能亲手一层层拆开的 3D 惊喜礼物盒。先拖动拉开蝴蝶结丝带，才能掀开盒盖让四面盒壁向四周摊开，喷出彩纸并升起发光的小信物，拆完还能一键重新包好、换不同风格的礼盒外观。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 解绑确实解锁盒盖 (key: unwrap_sequence, primary: intent, secondary: mechanism_morph_and_character, weight: 0.16)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：先拖动拉开蝴蝶结丝带，才能掀开盒盖让四面盒壁向四周摊开，喷出彩纸并升起发光的小信物

操作与观察：从绑紧礼盒开始，保留正侧可见的合拢截图。先尝试直接掀盖，保持同一盒子拖动丝带解绑后再开盖，录四个侧壁向外摊开、喷彩纸与中央发光信物向上出场。

Score 1.0: 解绑确实解锁盒盖；掀盖后四壁向各自外侧摊开，彩纸与发光信物出场都清楚可辨。

Score 0.5: 绑带确实锁盖；拖开后能掀盖，四壁外摊、彩纸喷出与信物发光升起均可见，但某侧展开幅度局促或信物上升幅度小而可核实。

Score 0.0: 没有可辨的 3D 绑带礼盒，允许跳过解绑，无法拖动拉开丝带或随后掀盖，或任一侧壁/彩纸/升起的发光信物缺失。

### Criterion 2: 重新包好恢复可拆的合拢绑带状态 (key: repack_and_restyle, primary: intent, secondary: environment_and_state_switching, weight: 0.24)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：拆完还能一键重新包好、换不同风格的礼盒外观。

操作与观察：拆完点重新包好，截图检查盒盖、四壁与蝴蝶结。切到另一种外观，对照盒体或丝带本身，复走解绑开盖确认回到可拆的状态。

Score 1.0: 重新包好恢复可拆的合拢绑带状态，切外观可观察有区分的风格表现。

Score 0.5: 一键复原后可拆且有两种不同外观，外观变化限于局部但可以辨认。

Score 0.0: 没有一键重新包好或不能重拆，或只能一种礼盒外观、切换只改标签。

### Criterion 3: 各款配色、丝带与盒面表情相互协调 (key: gift_finish, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：在相同合拢状态对照两款礼盒，观察盒面的分区、材质表现及丝带的线条。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 各款配色、丝带与盒面表情相互协调，质感符合各自装饰风格。

Score 0.5: 丝带、盒盖和侧壁已有造型层次，但一个风格处理较单薄。

Score 0.0: 盒与带的表面处理冲突，形色层次读不出。

### Criterion 4: 光色突出信物且保持轮廓 (key: reveal_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截彩纸喷出和信物升到顶点，观察信物发光边缘与彩纸色彩是否互相衬托。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 光色突出信物且保持轮廓，彩纸色彩层次支持拆礼氛围。

Score 0.5: 信物主次清晰，但局部光色过激或较平。

Score 0.0: 强光吞没信物轮廓或配色导致彩纸与信物混成一团。

### Criterion 5: 封盒到展开取景连贯、重点明确 (key: box_reveal_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：对照封盒和完全摊开截图，查看取景是否给四壁与礼物充分空间。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 封盒到展开取景连贯、重点明确，侧壁和信物都落入观看区域。

Score 0.5: 拆盒核心动作在画内，边沿留量稍紧。

Score 0.0: 展开主要部分或上升轨迹被严重裁切。

### Criterion 6: 带子贴合清楚 (key: ribbon_box_connections, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：截图检查蝴蝶结与带尾走向、合拢盒缝和四壁展开的翻转支点。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 带子贴合清楚，盒盖、侧壁和盒底支点在展开时有稳定衔接。

Score 0.5: 盒体连接整体可信，局部带尾或折边有小间隙。

Score 0.0: 丝带或侧壁大面积脱离盒体，连接关系无法解释。

### Criterion 7: 主要活动部件的相对遮挡和空间间隙稳定 (key: unwrap_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录掀盖、信物上升和重新包好，观察盖与四壁的前后次序及信物经过盒口。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 主要活动部件的相对遮挡和空间间隙稳定。

Score 0.5: 拆包和复原能阅读，边缘偶有局部互穿。

Score 0.0: 关键运动大面积实体互穿或重面闪烁。

### Criterion 8: 丝带拖动与开盖入口易辨 (key: repacking_controls, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：首屏按界面引导找到丝带拖动起点、盖子、复包及换款；检查锁定阶段的可用提示。

Score 1.0: 丝带拖动与开盖入口易辨，锁定和复包状态反馈清楚。

Score 0.5: 路径能走完，锁盖或换款当前选择提示较弱。

Score 0.0: 已实现的操作难定位，拖动与页面滚动频繁冲突。

### Criterion 9: 彩纸触发和重新包好期间运行稳定 (key: reveal_local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。连续拆开、复包和换款再拆，记录彩纸出现时的操作响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 彩纸触发和重新包好期间运行稳定，操作可持续。

Score 0.5: 可拆和复包，彩纸最密处有短暂顿挫。

Score 0.0: 已显示盒子，但复包过程中资源报错或持续冻结。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_064_ribbon_surprise_box

## Skills

## Env

## Warmup
