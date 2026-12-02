---
id: 07_Website_Generation_task_054_rainforest_terrarium
name: 玻璃生态瓶热带雨林
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／生态瓶水循环模拟
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 玻璃生态瓶热带雨林

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个带软木塞的透明广口玻璃生态瓶，能360度细看瓶内外层次。瓶底自下而上分出鹅卵石滤水层、活性炭层和腐殖土层，上面长着蕨类、厚苔藓、盘根沉木、微型叠水溪流和一只树蛙。需要做出完整的微气候联动：拔开或盖紧软木塞、调节顶置补光灯强弱，会同步改变瓶内温湿度——密封升温时瓶壁起雾结珠并沿壁滴落补充滤水层，过于干燥则苔藓泛黄失绿、叠水变细；按手动喷雾泵可即时喷雾增湿，带动溪流加速并触发树蛙跳跃。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 环视可清晰辨认广口瓶内外、三层材料的正确层序和上方完整生态布置 (key: terrarium_and_view, primary: intent, secondary: subject_and_content_presentation, weight: 0.20)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：做一个带软木塞的透明广口玻璃生态瓶，能360度细看瓶内外层次。瓶底自下而上分出鹅卵石滤水层、活性炭层和腐殖土层，上面长着蕨类、厚苔藓、盘根沉木、微型叠水溪流和一只树蛙

操作与观察：从瓶外绕行一整圈，截前后及基质近景，核对瓶/塞/补光灯、三层顺序、蕨、苔、木、溪及蛙。合理俯仰限位可接受。

Score 1.0: 环视可清晰辨认广口瓶内外、三层材料的正确层序和上方完整生态布置。

Score 0.5: 有正确三层和各类场景对象，可按要求环视，个别非核心生态物件或层界须换至可达侧面才能确认。

Score 0.0: 任一指定主体类别缺失、基质层明显顺序错误，或不能水平环绕一周。

### Criterion 2: 塞和补光分别可改变温湿状态 (key: humidity_loop, primary: intent, secondary: environment_and_state_switching, weight: 0.20)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：需要做出完整的微气候联动：拔开或盖紧软木塞、调节顶置补光灯强弱，会同步改变瓶内温湿度——密封升温时瓶壁起雾结珠并沿壁滴落补充滤水层，过于干燥则苔藓泛黄失绿、叠水变细；按手动喷雾泵可即时喷雾增湿，带动溪流加速并触发树蛙跳跃。

操作与观察：先保持灯强只变塞，再盖紧并增加灯强，记录温度和湿度的变化（两输入可分别主要影响不同量），连录清晰瓶壁到起雾、结珠、沿壁滴回并补充滤水层；切到过干并对照苔色和溪流细度；在干态点泵录像，检查即时雾、变湿、溪流与树蛙。读数或可辨状态均可。 干态先录数秒未按泵的树蛙与溪流，再按泵录同一区域，对照蛙跃与喷雾的触发时机。

Score 1.0: 塞和补光分别可改变温湿状态，湿态到结珠滴回滤水层、干态到苔色和溪流衰减、喷雾到增湿加速和蛙跃均能从同视点追踪。

Score 0.5: 密封、光照及喷雾均有题定因果输出，局部强弱或过渡不够清晰。

Score 0.0: 瓶塞或灯强的改变对微气候完全无作用、温度或湿度无可查证的变化、密封升温时未起雾/结珠/滴回并补充滤水层；过干时苔藓不显黄或叠水不变细；手动喷雾无即时喷雾增湿、叠水加快或树蛙跳跃中的任一结果。

### Criterion 3: 玻璃、木土和多层植被各有适合所选风格的细节 (key: terrarium_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：看瓶肩软木、蕨叶、苔藓、沉木和树蛙造型，截一张靠近溪流的场景图。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 玻璃、木土和多层植被各有适合所选风格的细节，蛙与植物造型一致。

Score 0.5: 软木、植物和蛙风格协调，局部材质表现薄。

Score 0.0: 生态构件表面粗糙，叶、苔、沉木的质感毫无差异。

### Criterion 4: 瓶壁、溪流与植被光色分层自然 (key: glass_and_moisture_lighting, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：固定角度截湿、干两态，评瓶壁亮边、苔色、湿润高光及溪流可读性。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 瓶壁、溪流与植被光色分层自然，干湿两个画面各有清晰焦点。

Score 0.5: 瓶内可辨，玻璃高光和基质阴影略平。

Score 0.0: 凝雾或高光遮没大多数瓶内物件。

### Criterion 5: 首景构图突出瓶身及生态层次 (key: bottle_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：查默认画面是否留全瓶肩、树蛙和三层瓶底，并看操控区遮盖情况。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 首景构图突出瓶身及生态层次，关键部位不被控件挤遮。

Score 0.5: 主瓶在屏，树蛙或底层构图局促。

Score 0.0: 瓶身或土层大面积被裁掉/覆盖。

### Criterion 6: 三个基底层彼此贴合 (key: substrate_and_contacts, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：从贴近瓶底的可达视角查三层贴合、沉木和溪床支承、蛙站立点。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 三个基底层彼此贴合，沉木、植被与溪道尺度和落点协调。

Score 0.5: 主要关系可信，根木或某处溪石有微小缝隙。

Score 0.0: 层体脱离瓶底、溪床断开或蛙明显悬空。

### Criterion 7: 透明壁内外清晰 (key: bottle_wall_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录转到背面时雾珠、透明瓶壁与叶片遮挡，续录喷水和蛙起跳。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 透明壁内外清晰，滴水沿壁、蛙和水流在瓶内层次稳定。

Score 0.5: 主要深度能看出，瓶壁或蛙落点有局部轻微穿面。

Score 0.0: 瓶壁渲染前后颠倒、大量水滴飞到外面或蛙明显穿物。

### Criterion 8: 主要入口清楚 (key: mist_pump_discovery, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：初次尝试找到瓶塞、灯和泵，操作后截取状态辨识证据。

Score 1.0: 主要入口清楚，瓶塞与光强状态可认，喷雾易触发。

Score 0.5: 能用，个别对象可点提示或干湿反馈偏弱。

Score 0.0: 开放/密封和补光设置难辨，或喷雾入口不可达。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；在密封雾和手动喷雾重叠时连续转视角，检查资源与响应。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；复杂湿态下仍可稳定查看并操作泵和灯。

Score 0.5: 完整可体验，湿态多层透明时有短时卡顿。

Score 0.0: 页面仍可体验，但瓶内多处关键资源因加载失败而消失，或雾珠计算频繁冻结操作。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_054_rainforest_terrarium

## Skills

## Env

## Warmup
