---
id: 07_Website_Generation_task_069_prism_spectrometer
name: 折光棱镜彩虹光谱仪
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 视觉特效与节日礼物／棱镜色散模拟
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 折光棱镜彩虹光谱仪

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

帮我做一个暗室里的立体三棱镜光学展台：一束白光射进透明棱镜，在弧形磨砂幕布上展开七彩光谱。我想自由拖动光源角度、旋转主棱镜，还能摆放反射镜或第二枚棱镜，实时操控彩虹折转、截断和叠加。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 可沿白光和七彩出射束追踪色散路径 (key: primary_dispersion, primary: intent, secondary: particles_and_optical_effects, weight: 0.16)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：帮我做一个暗室里的立体三棱镜光学展台：一束白光射进透明棱镜，在弧形磨砂幕布上展开七彩光谱。我想自由拖动光源角度、旋转主棱镜

操作与观察：无附加光学件时截暗室全景，沿白光从光源看到透明三棱镜和弧形磨砂幕布。依次固定主棱镜改变入射角、固定光源旋主棱镜，录幕上光谱位置及展开的对应变化。

Score 1.0: 可沿白光和七彩出射束追踪色散路径，改变入射角或主棱镜姿态实时可读。

Score 0.5: 白光经三棱镜后展开七彩光谱，两类调节均改变幕上光谱，局部色谱带或位置差异偏简。

Score 0.0: 暗室展台、白光、透明三棱镜、弧形磨砂幕或幕上七彩光谱缺失；拖光源角度及旋主棱镜任一无响应，或光谱固定不随任一操作变化。

### Criterion 2: 通过局部切入、调整角度或组合摆放 (key: secondary_optics, primary: intent, secondary: particles_and_optical_effects, weight: 0.24)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：还能摆放反射镜或第二枚棱镜，实时操控彩虹折转、截断和叠加。

操作与观察：先撤开附加件记录原投影，再用反射镜或第二枚棱镜从侧边局部切入彩束，试着保留一部分不受干预的彩光。对照原幕光带是否被截短，追踪反射或折射后改向的光，再尝试调角或组合摆放让光带在幕上部分重合，记录比对结果。可只用一种附加件，无调角入口时使用其支持的摆放路径。

Score 1.0: 通过局部切入、调整角度或组合摆放，能分别确认折转、原光带截断和光带重合叠加，每种变化均清楚可复现。可以由同一附加件实现。

Score 0.5: 至少一种附加件可摆放并真实改变彩光，能确认折转、截断、叠加中的至少一类；三类都出现但有一类较弱、仍可核验，同样可记半分。

Score 0.0: 没有可摆放的反射镜或第二枚棱镜，或摆放不影响彩光，折转、截断、叠加均无可核验结果。

### Criterion 3: 棱镜、幕架和附加件形体各有特点而风格统一 (key: optics_fixture_design, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：拍主棱镜、幕架与已有的附加件外形，比较边缘、支座和台面的造型语言。 题面指定的物件与材质观感成立时，体素、低多边形、卡通、手绘与写实表达均可得满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 棱镜、幕架和附加件形体各有特点而风格统一。

Score 0.5: 展具主要轮廓协调，局部台面或支座较单薄。

Score 0.0: 展具已有部件造型凌乱，边缘粗疏，缺乏统一展台风格。

### Criterion 4: 白光、七彩层次与背景分明 (key: spectral_color, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截白光与最宽色谱同框，观察暗场层次、七色分离和幕面亮度。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 白光、七彩层次与背景分明，暗场保留足够展具细节。

Score 0.5: 色带尚可读，弱端层次薄或过度辉光。

Score 0.0: 光束和色谱大范围泛白或压暗成片。

### Criterion 5: 构图便于沿光源、棱镜到幕面阅读整条路径 (key: raypath_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：拍默认与调整后的典型光路，看入射、折转和受光区在观看画面中的排列。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 构图便于沿光源、棱镜到幕面阅读整条路径。

Score 0.5: 主要环节可定位，台与弧幕略挤。

Score 0.0: 主要入射或幕面落光区长时间大幅出画。

### Criterion 6: 光学件各有可信的放置点或独立展陈关系 (key: optics_mounts, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在可见角度查看灯头、棱镜、弧形幕边和反射件的安放、支承与比例。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 光学件各有可信的放置点或独立展陈关系，台与幕比例协调。

Score 0.5: 结构整体可信，局部底边接合不紧。

Score 0.0: 附加件或主棱镜明显脱离其支承位置，幕弧与台座严重错接。

### Criterion 7: 棱镜和磨砂幕在常规观察中前后层次稳定 (key: ray_surface_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录光源调角与棱镜变化中的前后遮挡，查透面闪烁和光束是否明显穿出无关遮挡实体。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 棱镜和磨砂幕在常规观察中前后层次稳定，实体边界无明显穿插闪烁。

Score 0.5: 光路周围遮挡稳定，透明面局部短暂错序。

Score 0.0: 透明棱镜前后排序或重面严重错误，实体表面多处穿帮。

### Criterion 8: 输入对象和状态清晰 (key: optics_control_access, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找光源拖动、主棱镜旋转与附加件入口，尝试同时有两个可控件在台上时区别选中目标。

Score 1.0: 输入对象和状态清晰，直控或等价界面辅助不造成混淆。

Score 0.5: 主要入口可辨，当前附加件或旋转方向反馈偏弱。

Score 0.0: 已实现的展具频繁错选或操作提示过暗。

### Criterion 9: 连续修改光路无可感停滞 (key: optics_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：Chromium 1440×900 禁用外网，通过 127.0.0.1:4173 直接加载本地 index.html。放入附加件后连续拖光源和旋主棱镜，录光谱更新期间的响应。 核对资源均在本地且无功能所需的外链模型、贴图或依赖，记录用户可感知的运行影响。附带声音须经点击可激活；若使用摄像头，禁用设备后核查鼠标或触控替代。确认作品自身导致整页无法打开或渲染时，归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 连续修改光路无可感停滞，部件均可本地加载。

Score 0.5: 主要路径可操作，复杂叠加时有短时顿挫。

Score 0.0: 暗室可见但光路或棱镜更新频繁冻结或离线资源报错阻断操作。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_069_prism_spectrometer

## Skills

## Env

## Warmup
