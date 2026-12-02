---
id: 07_Website_Generation_task_093_brass_armillary_sphere
name: 桌面黄铜浑天仪
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 桌面玩具与机械／浑天仪联动模型
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 桌面黄铜浑天仪

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

请做一台石材与黄铜底座的古典桌面浑天仪，能多角度环绕和拉近细看。包含刻有“东、南、西、北”的固定地平圈、带纬度卡销的子午环、赤道环、标出“春分、夏至、秋分、冬至”与指针的黄道环，以及中心地球和月球公转臂。摇动底座曲柄，能通过齿轮同步带动地球自转、月球公转与黄道环按比例运转；拨动卡销可连续调节并锁定地轴倾角；支持切换手摇联动与单环拨动，并可打开底座观察窗看内部齿轮咬合与节气对应。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 主要形体、方位/四节气与指针准确 (key: armillary_structure_and_gear_drive, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：请做一台石材与黄铜底座的古典桌面浑天仪，能多角度环绕和拉近细看。包含刻有“东、南、西、北”的固定地平圈、带纬度卡销的子午环、赤道环、标出“春分、夏至、秋分、冬至”与指针的黄道环，以及中心地球和月球公转臂。摇动底座曲柄，能通过齿轮同步带动地球自转、月球公转与黄道环按比例运转

操作与观察：从石材与黄铜底座前视绕到侧面并拉近，截固定地平圈四方刻字、子午环与纬度卡销、赤道环、黄道环四节气与指针、中央地球及月球公转臂。在手摇联动模式下先静置，再摇同等幅度多次，录地球自转、月球公转、黄道环位移及停止摇动后反应。传动比自定。 摇动以及调节倾角时，核对标有四方的地平圈保持固定。

Score 1.0: 主要形体、方位/四节气与指针准确，能近处多角度核对，手摇幅度与三路运动按稳定比例对应。

Score 0.5: 结构、环绕近看与三路传动均成立，速率关系可对照，但某一推进的时序或指针表现略突兀。

Score 0.0: 底座或任一指定环、刻字、卡销、指针、中心地月等核心对象缺失，不能主动换角或拉近，或手摇不能按比例联动任一指定旋转。

### Criterion 2: 极轴倾斜可连续调整并锁定 (key: tilt_latch_single_ring_and_window, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：拨动卡销可连续调节并锁定地轴倾角；支持切换手摇联动与单环拨动，并可打开底座观察窗看内部齿轮咬合与节气对应。

操作与观察：调纬度卡销到高、低之间的中间值，锁定再摇，核对极轴保持。切到单环拨动，以地月和其它环静止位置作对照，确认仅目标环改变；可有正常的轻微回差。切回手摇检查联动，打开底座窗看机械啮合与对应节气。节气信息可由窗口内机构或外环指针表达。

Score 1.0: 极轴倾斜可连续调整并锁定；单环实动且其它无关部件不被带动，回到手摇时联动继续成立，窗口可见运动啮合并能对应节气。

Score 0.5: 连续调锁、两种模式且单环实际可独立拨动、开窗可见同步啮合与节气对应均可验证；切换时局部标记短暂偏位，稳定后仍对应。

Score 0.0: 卡销不能连续调倾角或不能锁定，任一模式缺失，单环实际拖动整套传动或目标环不能独立拨动，或观察窗无法打开、看不到齿轮随摇动同步啮合，或无法对应节气。

### Criterion 3: 石材与黄铜有可辨的设计层次 (key: form_stone_brass_sphere, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截石底、环框、刻字和地月近景，评材质和古典仪器造型层次，写实纹理非必需。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 石材与黄铜有可辨的设计层次，环框、卡销与地月形成统一仪器造型。

Score 0.5: 古典仪器基调成立，但部分环边或底座造型刻画薄。

Score 0.0: 石底、金属环与地月造型处理不协调，器械外表接近无区分色块。

### Criterion 4: 金属、石基与中心天体有清楚的色光关系 (key: armillary_ring_light_balance, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：取近景和器身全貌，看同心环多层轮廓与暗亮遮蔽关系，地月和节气区是否得到清楚的视觉组织。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 金属、石基与中心天体有清楚的色光关系，常见视角内能稳定分出多层环。

Score 0.5: 环间轮廓可读，但某些环的明暗差偏弱。

Score 0.0: 反光、暗部或取景使大部分环面轮廓淹没。

### Criterion 5: 地平圈、环轴与月臂支撑清楚 (key: armillary_ring_supports, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：拍固定地平圈、轴承、卡销、月臂与底座在静止和锁定态的支撑关系。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 地平圈、环轴与月臂支撑清楚，锁倾后空间比例自洽。

Score 0.5: 仪器基本装配完整，少量接头或环座略有错缝。

Score 0.0: 轴系、月臂或多个环严重脱离支撑，轴心大幅偏移。

### Criterion 6: 高低倾角、开窗与摇动中各层几何前后有序 (key: armillary_gear_and_ring_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：在低、高倾角分别录摇柄，开底窗记录齿轮与环转动时的遮挡及间隙；只评几何显像质量。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 高低倾角、开窗与摇动中各层几何前后有序，无明显穿插、露空或闪烁。

Score 0.5: 观察窗和大部分运动稳定，仅少数极端角度出现小范围闪面。

Score 0.0: 齿轮或环在转动中明显互穿、大部分错层消失或重面闪烁。

### Criterion 7: 环绕、拉近、手摇、单环及开窗入口好找 (key: armillary_controls_and_markings, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找到摇柄、卡销、模式和底窗，测试锁定提示和近景各刻字可读性；允许拖控或配套入口，按题意验三维机关效果。

Score 1.0: 环绕、拉近、手摇、单环及开窗入口好找，当前模式、轴锁定和节气刻字可读。

Score 0.5: 入口大都可辨，某项切换反馈或小号刻字比较难看清。

Score 0.0: 已有模式或观察窗入口难找，节气、方向或锁定提示大面积不可读。

### Criterion 8: 资源离线齐全 (key: armillary_offline_gear_motion, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。断网后持续手摇并切单环，开窗再拉近看齐动齿轮；记录卡顿与加载。若有附加声音/摄像头输入，再验点击激活和普通输入降级。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 资源离线齐全，曲柄、卡销、运镜和观察窗多次操作表现稳定。

Score 0.5: 可离线观看整体传动，开窗或调倾角偶有卡顿。

Score 0.0: 启动后仍缺本地器件资源或持续冻结，无法顺利观察传动。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_093_brass_armillary_sphere

## Skills

## Env

## Warmup
