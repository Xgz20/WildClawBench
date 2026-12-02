---
id: 07_Website_Generation_task_056_victorian_glasshouse
name: 维多利亚玻璃花房切片
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／玻璃花房剖面
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 维多利亚玻璃花房切片

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一个半剖开的白色铸铁拱顶维多利亚玻璃花房切片，支持环绕细看。室内布置螺旋铁艺楼梯、分层盆栽花架、中央棕榈水池、环形铜质喷灌管网和园艺工作台，并带温湿度仪表显示。请让太阳高度角、顶部通风百叶开合度与喷灌水压三项互相联动：改变日照角度时，阳光透过拱顶钢肋在地面投出移动的光栅阴影；调高喷灌水压会喷出细密水雾并激起水池涟漪；室内过热时自动推开顶窗散热，植物叶片的舒展状态也会随温湿度变化。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 能看清花房内外及其各设施 (key: conservatory_shell_and_sun, primary: intent, secondary: particles_and_optical_effects, weight: 0.20)

验收分类：题意与核心体验／粒子特效与光学表现

核心项题面依据：做一个半剖开的白色铸铁拱顶维多利亚玻璃花房切片，支持环绕细看。室内布置螺旋铁艺楼梯、分层盆栽花架、中央棕榈水池、环形铜质喷灌管网和园艺工作台，并带温湿度仪表显示。请让太阳高度角、顶部通风百叶开合度与喷灌水压三项互相联动：改变日照角度时，阳光透过拱顶钢肋在地面投出移动的光栅阴影

操作与观察：环视截白铁拱顶和半剖内外，逐点检查五类室内设施、顶通风百叶和温度、湿度两种可读量；保持水压和手动百叶位，改两个太阳高度并录同块地面随钢肋投影移动。

Score 1.0: 能看清花房内外及其各设施，太阳高度驱动地面出现可追踪的钢肋光栅位移。

Score 0.5: 核心构件、环看及地面移动影齐全，局部构件或影纹简略。 仅缺园艺工作台且其他结构和日照联动俱全，也记半分。

Score 0.0: 拱顶、旋梯、分层花架、棕榈水池、铜质喷灌管网、顶通风百叶、可读温湿值、剖面或环看缺失，或太阳高度不能调/钢肋阴影不在地面移动。

### Criterion 2: 日照、开合和水压均能改变相关温湿状态 (key: irrigation_and_thermal_control, primary: intent, secondary: environment_and_state_switching, weight: 0.20)

验收分类：题意与核心体验／环境氛围与状态切换

核心项题面依据：请让太阳高度角、顶部通风百叶开合度与喷灌水压三项互相联动：改变日照角度时，阳光透过拱顶钢肋在地面投出移动的光栅阴影；调高喷灌水压会喷出细密水雾并激起水池涟漪；室内过热时自动推开顶窗散热，植物叶片的舒展状态也会随温湿度变化。

操作与观察：在同日照下比较低/高水压，录雾、水池涟漪和温湿表、叶姿变化；试手动百叶，再制造过热与未过热两况，连续关注热量变化、顶窗自行打开、温湿读数和叶片舒展；三种输入可分别主要影响不同的温湿结果。可用覆盖手动设定的自动接管方式。 在未过热且日照、水压固定时，单独比较手动开合百叶后的温湿读数或散热趋势，再测试自动接管。

Score 1.0: 日照、开合和水压均能改变相关温湿状态，加压有雾与涟漪、过热开窗降温，叶姿随条件清晰对应。

Score 0.5: 各联动均可产生，温湿、叶姿或窗位改变的对比偏小。

Score 0.0: 任一控制缺失，或无温湿联动、加压不产生雾/涟漪、过热不自动开窗散热、叶片不随温湿变化。

### Criterion 3: 拱顶、铁艺、铜管与叶片各有清楚造型细节 (key: conservatory_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：截拱顶白铁、旋梯和铜质环管近景，评玻璃、铸铁和叶片的形面细节。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 拱顶、铁艺、铜管与叶片各有清楚造型细节，整体风格统一。

Score 0.5: 拱顶和梯架样式一致，植物或管网细节较薄。

Score 0.0: 花房形面粗糙，金属、玻璃和植物缺少统一处理。

### Criterion 4: 白拱玻璃、植物和雾水分层自然 (key: greenhouse_light, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：截不同太阳高度及喷雾时同一块地面与棕榈叶，评阴影、透光、雾的层次和色彩。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 白拱玻璃、植物和雾水分层自然，栅影能塑造室内体积。

Score 0.5: 主要部件可辨，玻璃雾感与地面明暗偏平。

Score 0.0: 阴影或亮雾大范围吞掉花架与池。

### Criterion 5: 首景清楚聚焦拱顶与中央池 (key: greenhouse_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：核默认斜视及剖面内侧取景，查棕榈池、旋梯及工作台能否组织在画面中。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 首景清楚聚焦拱顶与中央池，层架、旋梯和园艺区构图舒展。

Score 0.5: 全貌可见，剖开侧操作区略挤。

Score 0.0: 主要结构大幅被裁，或控制面板压住室内景物。

### Criterion 6: 拱、阶、花架、池与环管的支承和比例合理 (key: iron_frame_and_pipe, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：环到拱梁骨架、楼梯和花架角落，检查玻璃承托、埋地/附设管路、楼梯落点和水池位置。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 拱、阶、花架、池与环管的支承和比例合理。

Score 0.5: 主要部件贴合，小段喷灌管、花盆或扶栏有小错位。

Score 0.0: 拱肋或旋梯明显断层悬空，主部件空间关系破坏。

### Criterion 7: 开合顶窗净空合理 (key: greenhouse_planes, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录窗开、雾起及镜头转向玻璃边缘，查白铁物件相交、透明排序、盆架/水面闪面。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 开合顶窗净空合理，玻璃与内外遮挡、池面贴合稳定。

Score 0.5: 总体稳定，个别活动边缘短暂交叉或闪面。

Score 0.0: 百叶明显穿越玻璃框、涟漪出池或透明面持续闪。

### Criterion 8: 三控件及两份读数可读 (key: greenhouse_control_readability, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从首屏定位日照角、百叶、水压，尝试输入后截温湿值或表盘、自动/手动状态提示。

Score 1.0: 三控件及两份读数可读，自动状态能从反馈直接看懂。

Score 0.5: 可操作，温湿数值/指针或百叶反馈中文字偏小。

Score 0.0: 控制参量难对应或温湿刻度无法判读。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；加压喷雾时连续拖日照并环看，录是否出现明显停顿或资源缺失。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；玻璃、雾和动态阴影同屏时输入和渲染均稳定。

Score 0.5: 完整可验，喷雾大量叠加时略卡顿。

Score 0.0: 页面仍可体验，但视角或参量连续冻结，花房关键资源大面积缺失。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_056_victorian_glasshouse

## Skills

## Env

## Warmup
