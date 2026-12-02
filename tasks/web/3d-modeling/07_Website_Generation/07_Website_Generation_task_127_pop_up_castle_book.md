---
id: 07_Website_Generation_task_127_pop_up_castle_book
name: 立体折纸城堡弹出书
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 桌面玩具与机械／立体折纸弹出书
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 立体折纸城堡弹出书

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一本摆在书桌上的立体折纸城堡弹出书，慢慢翻开封面时，城堡、吊桥、松林和云层跟着联动立起来，合上又能稳稳压平收回书里。展平后拉动侧边纸条能让纸马车过吊桥，拨动纸轮还能转起风车并切换城堡昼夜。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 四组折纸形态在翻开时逐步支起、合本时回到书内压平 (key: paper_book_pop_and_fold, primary: intent, secondary: mechanism_morph_and_character, weight: 0.22)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一本摆在书桌上的立体折纸城堡弹出书，慢慢翻开封面时，城堡、吊桥、松林和云层跟着联动立起来，合上又能稳稳压平收回书里。

操作与观察：拍书桌上的立体折纸弹出书和封面，录闭合→途中→展平→再闭合，分别标记城堡、吊桥、松林、云层随角度展开收回的状态。拖封面、进度或可见连续动画均接受；重开仅用来重复核对开合。

Score 1.0: 四组折纸形态在翻开时逐步支起、合本时回到书内压平，开合过程可完整观察。

Score 0.5: 四组折纸单位皆随开合立起和收回，有局部转折显硬但能看出随书页角联动。

Score 0.0: 书桌上的立体折纸书、城堡、吊桥、松林、云层任一缺失或任一不随开合立起收回，或仅交换两端画面而无开合联动。

### Criterion 2: 展开后纸条控制马车连续过桥 (key: paper_carriage_windmill_and_night, primary: intent, secondary: mechanism_morph_and_character, weight: 0.18)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：展平后拉动侧边纸条能让纸马车过吊桥，拨动纸轮还能转起风车并切换城堡昼夜。

操作与观察：展平静置留基线，再拉侧条录马车过桥。保持马车在原位置拨纸轮，录风车与昼→夜→昼变化，同机位截场景对照。场景拖件或对应进度控制可。

Score 1.0: 展开后纸条控制马车连续过桥，纸轮同时驱动风车和场景昼夜，往返操作可重复达到对应状态。

Score 0.5: 纸马车真实过桥，纸轮带动风车和昼夜切换均成立，但马车部分行程衔接突兀，或风车开始转的时序需录像核对。

Score 0.0: 缺侧边纸条、可走桥纸马车、纸轮或风车；不能以纸条驱动车过吊桥、纸轮不驱动风车或纸轮不能切换两种真实昼夜状态。

### Criterion 3: 纸景轮廓和折边有一贯的手工感觉 (key: form_folded_castle_paper, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：开书截城堡、松林、云层与桥马，合书截封面，比较纸面折线、剪影和纹理表达；颜色和主题细节由作者选择。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 纸景轮廓和折边有一贯的手工感觉，封面与展开的各层景片美术连贯。

Score 0.5: 纸景和封面大体协调，远处层或少量折角偏单调。

Score 0.0: 已呈现的景片与书页表面造型没有纸艺层次，形态大片混同。

### Criterion 4: 昼夜都可看清主要纸景与路径 (key: paper_scene_day_night_lighting, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：保存城堡同视角昼夜对照，看前景马车/吊桥、后景树和云的剪影/色光，不重复评是否切换。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 昼夜都可看清主要纸景与路径，色光主动区分纸的前后层次。

Score 0.5: 两种暗亮关系有区分，但夜间桥面或远层细节弱。

Score 0.0: 任一已实现态重要纸景被刺眼高光或黑块淹没，构图主要动线不可读。

### Criterion 5: 纸景和书页连接自洽 (key: pop_up_hinges_and_page_fit, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在部分打开和展开停帧看书脊、纸景折脚与书页、桥与马车尺度，合上后看纸景是否能收纳。 随封面折收的联动规则归题意；这里只评纸景折到位后与书壳容积的几何贴合。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 纸景和书页连接自洽，马车与桥尺寸相称，闭合时折收在书壳范围。

Score 0.5: 支持关系和纸景容积大体合理，个别折脚与纸页略错缝。

Score 0.0: 书脊或景片多处脱离书页，或闭合后大件凸出书壳。

### Criterion 6: 纸层运动时前后关系连续 (key: popup_motion_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录翻开翻合和马车走桥，检查云、树林、城堡、桥面与移动件前后关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 纸层运动时前后关系连续，动作中的桥和马车无明显穿插、露空或重面。

Score 0.5: 角度切换过程中多数遮挡正确，局部折页边短时互穿。

Score 0.0: 展开时层片经常硬穿书壳或互相闪面，马车大幅穿出桥板。

### Criterion 7: 开书、拉条、拨轮可主动找到 (key: paper_cover_strip_and_wheel_controls, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：在合书与展平态分别核查封面开合、侧边纸条和纸轮入口。记录不同开合状态下的操作反馈，只评已有入口的可见与可达性。

Score 1.0: 开书、拉条、拨轮可主动找到，展开前后各控件与可操作状态反馈清楚。

Score 0.5: 开页/操纸可达但何时能够拉条、拨轮的提示略含糊。

Score 0.0: 不能判断怎样开页或纸机关入口难定位，被画面部件遮挡。

### Criterion 8: 离线资源齐全 (key: paper_book_repeat_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。断网冷启后连做两次开合、拉条与昼夜切换，取可复查的片段；若加声音或摄像头输入，验证点击激活和普通鼠标或触控路径。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 离线资源齐全，开合、马车与昼夜反复运行稳定。

Score 0.5: 可本地玩，场景折叠和昼夜切换并行偶有顿挫。

Score 0.0: 外链缺失或连续开合反复冻结，妨碍纸景展开。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_127_pop_up_castle_book

## Skills

## Env

## Warmup
