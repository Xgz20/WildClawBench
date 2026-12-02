---
id: 07_Website_Generation_task_096_mechanical_flip_clock
name: 复古机械翻页钟
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 桌面玩具与机械／机械翻页钟
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 复古机械翻页钟

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一台桌面复古机械翻页钟，四组数字叶片逐页自然翻落，拧侧面旋钮拨快时间时能看见逢十连环进位。定好闹钟并拔出止动销，到点顶部击锤会猛敲双铜铃（铃声可开关），按顶钮立即止闹，还能打开侧边透明窗看里面齿轮咬合。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 四组叶片逐页翻落且进位与时间数值正确 (key: clock_flip_carry_and_gear_window, primary: intent, secondary: mechanism_morph_and_character, weight: 0.18)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一台桌面复古机械翻页钟，四组数字叶片逐页自然翻落，拧侧面旋钮拨快时间时能看见逢十连环进位。定好闹钟并拔出止动销，到点顶部击锤会猛敲双铜铃（铃声可开关），按顶钮立即止闹，还能打开侧边透明窗看里面齿轮咬合。

操作与观察：拍桌面翻页钟和四组数字叶片。先记录自然走时的翻落，再拧侧钮加速，录逢十和跨时的连环进位。打开侧边透明窗，对照齿轮在走时与拨时过程中的啮合与驱动响应，纯独立循环不能作为拨时证据。12/24 小时制均可。

Score 1.0: 四组叶片逐页翻落且进位与时间数值正确，拨快可清楚看到多组连环，开侧窗能观察齿轮咬合。

Score 0.5: 四组走时、连环进位、侧钮和齿轮窗均可核对，某个叶片过渡略短而需逐帧确认。

Score 0.0: 缺立体桌钟、四组数字叶片不全或不逐页翻落、不能用侧钮拨快或逢十不连环进位，或侧窗不能打开、看不到内部按计时/拨时联动的齿轮咬合。

### Criterion 2: 止动销明确门控待响 (key: alarm_pin_hammers_and_stop, primary: intent, secondary: mechanism_morph_and_character, weight: 0.22)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：定好闹钟并拔出止动销，到点顶部击锤会猛敲双铜铃（铃声可开关），按顶钮立即止闹

操作与观察：定闹后先不拔销到点验证不触发；重新定闹再拔销，分别录未到点、到点敲双铃、按顶钮停。点击激活后记录铃音，再静音重复、确认仅无声而击锤动作仍成立。设定媒介不限。

Score 1.0: 止动销明确门控待响，到点才见击锤快速击打双铃，有声时对应铃声，按顶钮马上止动作及声音。

Score 0.5: 定闹、拔销待响、到点击打双铃与可开关铃声、顶钮立即止闹全可达，但敲双铃的动作差别较弱，需连续画面核对。

Score 0.0: 无法定闹或拔销不起待响作用，销未拔时到点也敲钟，已拔销未到点即响或到点不见击锤实际击双铃，缺可在点击后激活的铃声/声音开关，或顶钮不能立即停击和止声。

### Criterion 3: 壳、数字叶片、铜铃和侧窗有各自形态与表面层次且风格统一 (key: form_flip_clock_and_bells, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：对照钟面及侧窗、顶铃的造型和材质关系。外壳风格/数字字体/金属处理可自创。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 壳、数字叶片、铜铃和侧窗有各自形态与表面层次且风格统一。

Score 0.5: 复古主形体一致，钟面分格或击锤造型细节略弱。

Score 0.0: 已有数字叶片、钟壳及顶部机构轮廓都混同，缺少风格层次。

### Criterion 4: 正面四组数字在灯光下区分清楚 (key: flap_and_copper_contrast, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：截进位态正面与齿轮窗打开的角度，观察数字与叶面、铜铃与侧窗透视区的明暗构图。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 正面四组数字在灯光下区分清楚，顶铃与侧面也有明显画面层次。

Score 0.5: 大部分数字和铜铃清楚，但侧窗或上部边界取景不均。

Score 0.0: 数字和内部展示大面积被阴影或高光吞没，正常画面也难辨读。

### Criterion 5: 比例连接与接地 (key: flap_axles_and_bell_mounts, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：看静止钟体、叶片轴、击锤及双铃之间的尺寸和支撑，侧窗闭合/打开对照。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 钟体稳摆，叶片两端、侧窗和顶钟支撑可信。

Score 0.5: 主体部件尺寸协调，局部铰链或铃座稍离位。

Score 0.0: 叶片与钟框明显脱节，钟体悬空，或顶部铃与击锤支承大幅偏离。

### Criterion 6: 进位、敲钟和开窗运转中的几何遮挡连续 (key: flip_and_bell_motion_depth, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录数字连进与击锤打铃，并观察侧窗透层与转动内齿轮的前后状态。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 进位、敲钟和开窗运转中的几何遮挡连续，无明显穿插或掉面。

Score 0.5: 常规过渡稳定，个别叶面边缘或齿轮层短时闪面。

Score 0.0: 数字片常穿钟壳，击锤与铃大范围互穿或透明层排序大幅闪烁。

### Criterion 7: 调时与定闹、止闹、声控和看齿轮入口清楚 (key: dial_pin_and_alarm_feedback, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：从常用取景找时间拨钮、定闹、止动销、顶钮、开窗和静音，读取待响和已响反馈及翻页数字。功能是否成立只归题意。

Score 1.0: 调时与定闹、止闹、声控和看齿轮入口清楚，在通常视图能读数与识别状态。

Score 0.5: 主要入口可找到，但铃声、拔销状态或数字可读性有局部弱点。

Score 0.0: 已有重要控件难找、数字重叠，待响与响铃界面难分。

### Criterion 8: 离线加载与音画响应正常 (key: alarm_clock_local_sequence, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。运行断网作品，快速拨快、开侧窗、触发闹钟并按停，记录画面与声音；确认点击激活，不靠外网或设备输入；若有摄像头则用鼠标或触控复测。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 离线加载与音画响应正常，走时、调时、止闹可连续操作。

Score 0.5: 可离线走时，密集进位或敲铃时偶有停顿。

Score 0.0: 可开但有持续冻结、资源或音频拦截问题妨碍观察翻页与止闹。

## Workspace Path

workspace/web/3d-modeling-rsi/07_Website_Generation/07_Website_Generation_task_096_mechanical_flip_clock

## Skills

## Env

## Warmup
