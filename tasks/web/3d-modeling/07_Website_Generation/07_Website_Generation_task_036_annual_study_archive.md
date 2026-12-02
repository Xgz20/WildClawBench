---
id: 07_Website_Generation_task_036_annual_study_archive
name: 微缩年度书房纪念馆
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 个人空间与创意名片／年度回顾书房
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 微缩年度书房纪念馆

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请把“2025 个人年度总结”做成一间可自由旋转的微缩 3D 书房纪念馆，房内设有三个核心纪念区和一面四季落地窗：书架写着“全年读完 24 本书（代表作《看不见的城市》）”，运动墙记录“跑步 182 天”，吉他架展示“解锁 6 首指弹曲目”。支持在“春、夏、秋、冬”间切换，窗外随之呈现落樱、夏雨、金杏或飞雪，室内光色、书桌台历和逐季累积的纪念物件也同步变化；点击各纪念区可拉近视角查看数据与随笔，切到“年度全景”则点亮全部成就并浮现汇总标牌。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 房间可自由旋转 (key: study_memorial_and_zone_details, primary: intent, secondary: subject_and_content_presentation, weight: 0.20)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：请把“2025 个人年度总结”做成一间可自由旋转的微缩 3D 书房纪念馆，房内设有三个核心纪念区和一面四季落地窗：书架写着“全年读完 24 本书（代表作《看不见的城市》）”，运动墙记录“跑步 182 天”，吉他架展示“解锁 6 首指弹曲目”。支持在“春、夏、秋、冬”间切换，窗外随之呈现落樱、夏雨、金杏或飞雪，室内光色、书桌台历和逐季累积的纪念物件也同步变化；点击各纪念区可拉近视角查看数据与随笔

操作与观察：开局手动绕房，核对四季落地窗和各区。按书架、运动墙、吉他架依次点选，记每次拉近视面与该区题定数据/作品名及独立随笔，避免把通用文字当对应。随笔内容与房间装饰可创作。

Score 1.0: 房间可自由旋转，各区点击移近即能核对正确数据、书名与各自随笔，四季落地窗可辨。

Score 0.5: 房内各区和四季落地窗可辨，能自由旋看，数值、代表作与随笔正确对应，各区可拉近查看，但个别近景取向略偏。

Score 0.0: 微缩立体书房/指定结构/任一纪念区缺失、不可旋看，数据/代表作错误，或任一区不可点选拉近核对数据及随笔。

### Criterion 2: 春夏秋冬窗景各对应 (key: seasons_accumulation_and_annual_summary, primary: intent, secondary: environment_and_state_switching, weight: 0.20)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：支持在“春、夏、秋、冬”间切换，窗外随之呈现落樱、夏雨、金杏或飞雪，室内光色、书桌台历和逐季累积的纪念物件也同步变化；点击各纪念区可拉近视角查看数据与随笔，切到“年度全景”则点亮全部成就并浮现汇总标牌。

操作与观察：保持同入口机位，依次截春落樱、夏雨、秋金杏、冬飞雪及各态室内色光、台历与新增/累积纪念品；倒切一季验证对应状态。然后从普通季节进入年度全景，录三区全部成就点亮和带 2025 年度总结的汇总标牌。 年度全景核对“2025 个人年度总结”所对应的汇总内容。

Score 1.0: 春夏秋冬窗景各对应，光色、台历、累积物件与当前季节自洽，年度全景点亮三项全成就并呈现汇总。

Score 0.5: 四季与三组联动及全景点亮和汇总成立，但个别季节间的物件累积层次或光色差异偏弱，还可对比确认。

Score 0.0: 少任一季或其对应窗景，光色、台历、逐季累积物件中任一无变化，或年度全景不能使三个成就全亮并展示汇总标牌。 缺书桌台历也在本项判零。

### Criterion 3: 纪念物造型呼应各区主题 (key: study_memorial_zone_design, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截书区、运动墙和吉他架近景，观察已有物件的形态语言与空间主题组织；运动道具和随笔装饰可自由创作。题面限定的材质或主题照常验收；体素、低多边形、卡通、手绘和写实等表现语言均可。造型和画面质量针对已呈现的内容，题意对象缺失仅在题意归扣。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 纪念物造型呼应各区主题，书房材料及陈列语言统一。

Score 0.5: 各区可辨，局部台历、墙饰和陈列形态层次单薄。

Score 0.0: 主要已呈现区域轮廓与表面大幅混同，书房塑造松散。

### Criterion 4: 季节窗景衬托室内三块主体 (key: season_window_and_achievement_lighting, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：取冷暖季各一帧与年度全景，观察窗景、室内焦点及成就照明的曝光、空间对比，只看画面质量。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 季节窗景衬托室内三块主体，曝光与色彩在单季和全景下均有可读层次。

Score 0.5: 室内外可辨，个别季节亮度和颜色过渡较生硬。

Score 0.0: 强光或暗角让纪念区或窗景大面积看不清，主体焦点丢失。

### Criterion 5: 书房各区家具、陈列物与围合构件位置和尺度自洽 (key: study_fixture_grounding, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：旋至靠墙和窗侧检查书架、运动墙、吉他架、台历和窗框的比例及支撑，保存支点截图。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 书房各区家具、陈列物与围合构件位置和尺度自洽，摆放稳定。

Score 0.5: 主要部件装配合理，局部桌脚、框角或陈列有轻微离缝。

Score 0.0: 多数家具悬空或明显陷进墙和地，窗与室内框体严重脱节。

### Criterion 6: 转看及拉近时前后关系正确 (key: study_orbit_and_season_occlusion, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录初局旋转、拉近纪念区和窗景切换，检查窗外与室内、前后陈列、近置家具遮挡是否稳定。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 转看及拉近时前后关系正确，季节布景与室内正常遮挡，结构表面稳定。

Score 0.5: 总体顺序可信，局部墙角或窗框附近有轻微穿插。

Score 0.0: 频繁穿墙露空、前后换序或重面闪面导致某区空间破碎。

### Criterion 7: 切季与全景入口易达 (key: study_zone_and_calendar_ui, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：初次体验寻找三区、四季和年度全景，分别检查数据、随笔和汇总标牌在对应季节光照下的可读性。HUD、场景直点或题面容许的快捷键均可。这里只评已有入口的识别、反馈及界面可读性；功能是否实现归题意。

Score 1.0: 切季与全景入口易达，三区操作反馈明确，已显示数据、随笔和标牌均可读。

Score 0.5: 主要途径清楚，一些状态、季节提示、随笔字号或对比偏弱。

Score 0.0: 已有切季或选区入口难辨，数据/标牌难以读出。

### Criterion 8: 房间与纪念文案本地加载完整 (key: study_memorial_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：离线冷开后连续切季、绕看并点击三个近景，记录重绘、点亮或局部资源错误的可感影响。Chromium 1440×900，在阻断外网后从 http://127.0.0.1:4173/index.html 冷加载，无需另行构建。核对本地资源请求，禁止外链 .glb、贴图等现成资产；若含声音，先点击激活发声，若含摄像头手势，禁用摄像头后以鼠标或触控复测。整页无法打开/渲染归 runtime.state = unusable 计整题 0 分，不进入本项；环境故障或关键证据缺失留待核实。

Score 1.0: 房间与纪念文案本地加载完整，操作与模式连续切换稳定。

Score 0.5: 可按路径观看，切季或点亮汇总时有明显短暂停顿。

Score 0.0: 书房能显示，但切季或转视角容易持续挂起，明显妨碍观展。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_036_annual_study_archive

## Skills

## Env

## Warmup
