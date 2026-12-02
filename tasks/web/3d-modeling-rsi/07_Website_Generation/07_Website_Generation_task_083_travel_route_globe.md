---
id: 07_Website_Generation_task_083_travel_route_globe
name: 旅行航线纪念地球仪
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 个人空间与创意名片／旅行轨迹纪念地球仪
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 旅行航线纪念地球仪

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一座胡桃木底座的 3D 旅行地球仪，标出“成都 2022”“札幌 2023”“雷克雅未克 2024”“里斯本 2025”并连上发光航线。可手转细看，点城市或按年份回放会自动转正，亮起旅行小签和累计里程。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 可手动查看球面各方向 (key: walnut_globe_and_four_route_points, primary: intent, secondary: subject_and_content_presentation, weight: 0.18)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：做一座胡桃木底座的 3D 旅行地球仪，标出“成都 2022”“札幌 2023”“雷克雅未克 2024”“里斯本 2025”并连上发光航线。可手转细看

操作与观察：初局截图底座和球体，手转全球核对四个地名/年份及相对地理位置，跟踪发光航线是否连接四节点。路线组织、合理地理距离近似及选择手势自由。

Score 1.0: 可手动查看球面各方向，四点的地名、年份与相对地理位置明确，并由发光航线连接，胡桃木底座观感清楚。

Score 0.5: 主体、四个正确节点、可手转及相连发光航线齐全，某处点位略粗但可辨对应地理区域。

Score 0.0: 无胡桃木观感的立体地球仪底座，不能手动转球，或任一城市/年份、地理方位或相连发光航线完全缺失/错配。

### Criterion 2: 点选四城与按年回放两路均可用 (key: city_centers_playback_and_mileage, primary: intent, secondary: subject_and_content_presentation, weight: 0.22)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：点城市或按年份回放会自动转正，亮起旅行小签和累计里程。

操作与观察：从手动转离目标的机位开始，在球面或对应入口按非年份顺序点选四城，逐一录自动转正、相应旅行小签及累计里程。再从起点录完整按年回放，核成都 2022→札幌 2023→雷克雅未克 2024→里斯本 2025，每站分别记录同三项结果。里程可用合理近似，选城与回放各按可解释的累计规则核验。

Score 1.0: 点选四城与按年回放两路均可用，每次正确自动转正、显示对应旅行小签及自洽的累计里程，回放按年份依序推进。

Score 0.5: 点选四城和按年回放均有效，四城各有相应转正、旅行小签和累计里程；个别转正角度略偏或里程近似较粗，但对应关系可核验。

Score 0.0: 缺少点选城市或按年份回放任一路径，任一路径不能到达四城并在各站自动转正、亮起对应小签和累计里程，或回放年份顺序错误。

### Criterion 3: 木底座和球在质感上可读 (key: globe_and_walnut_material, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截正/侧视的胡桃木底座、球面海陆及发光线路，观察已有形态和材质表现，不强制真实贴图。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 木底座和球在质感上可读，海陆与路线造型有一致的装饰语言。

Score 0.5: 地球仪轮廓和木底座明显，木纹或球面画法层次单薄。

Score 0.0: 球面、底座和航线外观无区分，线条或材料组织混乱。

### Criterion 4: 球体居于画面重点 (key: globe_route_framing, primary: visual, secondary: composition_and_clarity, weight: 0.13)

验收分类：视觉表现／构图与画面清晰度

操作与观察：在手转停止、自动到站状态截路线端点和球面光色，观察发光弧线、陆地和背景对比，文字易读另评。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 球体居于画面重点，航线及球面边缘清楚，发光和背景协调。

Score 0.5: 航线可追踪，局部越陆段或端点对比偏弱。

Score 0.0: 光晕吞掉航线或球面轮廓，关键空间大面积出画。

### Criterion 5: 底座、支撑与球体尺度协调 (key: globe_base_and_route_anchor, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：比较手转前后底座对球体的相对位置、球轴支撑、城市节点和发光路径端点的几何关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 底座、支撑与球体尺度协调，弧线端点贴合城市位置并随球运动。

Score 0.5: 总体承托和端点关系成立，局部间距略有偏差。

Score 0.0: 底座与球明显脱节，航线端点不落在对应球面区域或大量剐入球面。

### Criterion 6: 手转与自动转正均保持前后稳定 (key: globe_near_far_sorting, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录回放到对侧和手动绕球时，检查背面标记、近处航线与地球、底座的遮挡先后和重面。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 手转与自动转正均保持前后稳定，无遮挡穿帮或明显重面问题。

Score 0.5: 正常角度的前后一般可信，边缘偶见闪面。

Score 0.0: 背面线路大片错误显示在前方，球面重面闪烁或模型露空。

### Criterion 7: 两个入口均易找到 (key: city_and_replay_selection_ui, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找到点选四城与按年回放的入口，各操作一次并记录选中城市、年份、小签与累计里程的可读性。可用球面点选或明确对应的面板入口。

Score 1.0: 两个入口均易找到，手转与点选易区分，点选和回放时的城市、年份及里程信息可读。

Score 0.5: 能找到作品提供的观览入口，但个别长地名、里程单位或当前节点提示难读。

Score 0.0: 已有城市选择或回放入口难以发现，旅行小签或里程大面积遮挡。

### Criterion 8: 本地加载完整 (key: globe_replay_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中禁用外网，从本地静态 HTTP 127.0.0.1:4173 的 index.html 冷启。载入后操作点选并完整播放一轮年份回放，记录连续转动时的响应和加载问题。若作品自身导致整页无法打开或渲染，按 runtime.state = unusable 计整题 0 分，跳过本项。两路功能是否存在只在题意项判。

Score 1.0: 本地加载完整，手转、自动转正与所提供的点城或回放路径运行稳定。

Score 0.5: 可手转并完成已提供的点城或回放路径，动态转动时有明显短暂停顿。

Score 0.0: 画面能开但反复冻结或严重资源错误妨碍操作。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_083_travel_route_globe

## Skills

## Env

## Warmup
