---
id: 07_Website_Generation_task_055_deep_sea_observatory
name: 深海热液观测潜艇舱
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／深海潜艇观测舱
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 深海热液观测潜艇舱

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个深海玄武岩海床微缩切块，可环绕细看。海床上布置耐压球形观测站、热液黑烟囱喷口、发光管虫群、多关节机械采样臂和停靠在泊位中的微型载人潜艇，水中飘着浮尘与荧光光点。要求做出三项联动操作：1. 调热液喷口活跃度，实时改变黑烟流速、水温告警状态和管虫荧光舒张度；2. 操纵机械臂多关节俯仰，抓取热液矿石放进样本舱；3. 通过注排水与推进控制潜艇离港悬停、开探照灯扫描海床并重新回泊位对接。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 海床各工作区能环视辨认 (key: seabed_and_vent, primary: intent, secondary: environment_and_state_switching, weight: 0.20)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：做一个深海玄武岩海床微缩切块，可环绕细看。海床上布置耐压球形观测站、热液黑烟囱喷口、发光管虫群、多关节机械采样臂和停靠在泊位中的微型载人潜艇，水中飘着浮尘与荧光光点。要求做出三项联动操作：1. 调热液喷口活跃度，实时改变黑烟流速、水温告警状态和管虫荧光舒张度

操作与观察：环看玄武岩海床切块，截观测站、喷口、管虫、采样臂、潜艇和环境点粒；固定同一区域调喷口由低到高，录黑烟流速、水温告警、管虫荧光及舒张；荧光与舒张可在同一材质动画中一起呈现。

Score 1.0: 海床各工作区能环视辨认，喷口设置驱动三种各自可见的响应。

Score 0.5: 场景、环视及三项输出已成立，个别变化对比偏弱。 若仅缺水中浮尘或荧光点粒，核心联动完整也可记半分。

Score 0.0: 玄武岩海床切块、球形观测站、黑烟囱、发光管虫群、采样臂、潜艇或环看缺失，或不能调喷口，或黑烟速度、温度警态、管虫荧光及舒张任一无可辨响应。

### Criterion 2: 可操纵关节抓到并将矿石送入样本舱 (key: sampling_and_submarine, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：操纵机械臂多关节俯仰，抓取热液矿石放进样本舱；3. 通过注排水与推进控制潜艇离港悬停、开探照灯扫描海床并重新回泊位对接

操作与观察：空抓与对准矿石各做一次，录至少多关节不同状态及矿石从海床到样本舱。以泊位初态录注排水与推进离港、悬停并开灯扫床，再回泊位对接。接受辅助吸附、回泊对准辅助。

Score 1.0: 可操纵关节抓到并将矿石送入样本舱；潜艇在控制下离港悬停，实际照扫海床，再回泊接合。

Score 0.5: 抓放和潜艇全流程均可执行，部分状态差别或动作衔接简略。

Score 0.0: 采样臂不能操作多关节、不能抓矿入舱，或注排水/推进、离港悬停、探照扫描、回泊对接任一缺失。

### Criterion 3: 金属设备、热液岩体与管虫形色各自鲜明且风格相关 (key: seabed_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截球站、潜艇探灯、玄武岩柱/地层和管虫的一组画面，比较外壳和有机造型处理。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 金属设备、热液岩体与管虫形色各自鲜明且风格相关。

Score 0.5: 球站和地貌风格统一，局部海洋生物或机械细节偏薄。

Score 0.0: 站体与海床拼贴感强，主要形面过于粗略。

### Criterion 4: 水下散射、黑烟及荧光主次分明 (key: deep_sea_contrast, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：在喷口低/高、潜艇灯灭/亮的可达视角截同区，评水体可读深度、管虫与探灯色光。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 水下散射、黑烟及荧光主次分明，探灯能突出可读海床区域。

Score 0.5: 水下色调连贯，黑烟或探灯的前后明暗较薄。

Score 0.0: 暗部或荧光大片糊成一团，难见海床轮廓。

### Criterion 5: 首景突出球舱和喷口 (key: submarine_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：核默认全景和常用操作机位，海床、采样区和泊位的取景边界是否合适。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 首景突出球舱和喷口，采样与对接区在取景中清晰可定位。

Score 0.5: 整体可读，某工作区较局促。

Score 0.0: 主体占比太小或罩住采样、泊位操作区。

### Criterion 6: 站、喷口与海床自然连接 (key: seabed_support, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在海床侧面查站体支承、采样臂底座和铰点、潜艇与泊位比例。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 站、喷口与海床自然连接，机械臂、潜艇及泊位尺度相称。

Score 0.5: 主要支承和关节成立，少数根部、泊位接口有微错。

Score 0.0: 支点或多关节明显断开，潜艇尺寸不可能在所示泊位连接。

### Criterion 7: 采样和航行路径有可信净空 (key: sampling_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录抓矿横移和潜艇由泊位外移到回泊，观察矿石、臂与观测球、潜艇和地形遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 采样和航行路径有可信净空，水中粒子未破坏深度。

Score 0.5: 操作深度可读，局部极限姿态轻穿面。

Score 0.0: 臂/矿石持续明显穿舱，艇反复穿床或相对遮挡颠倒。

### Criterion 8: 每组控制指代明确 (key: sea_controls, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从首屏定位喷口、多关节、采样和潜艇诸入口，查选择态、警示和灯的可读性。

Score 1.0: 每组控制指代明确，警情、当前操控对象或模式（若有）、入舱及对接的操作反馈在暗背景下易读。

Score 0.5: 可操作，但某关节或悬停/对接的提示略含糊。

Score 0.0: 操纵组与对象难对应或海床暗区提示辨不出。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；将黑烟调高并控制潜艇开灯扫床，录并行动作稳定性和控制台关键错误。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；烟尘、灯和拖动控制并用时响应稳定。

Score 0.5: 能完成进程，聚集特效区域有短时迟滞。

Score 0.0: 页面仍可体验，但部分区域勉强打开，场景资产缺失或多特效导致持续输入冻结。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_055_deep_sea_observatory

## Skills

## Env

## Warmup
