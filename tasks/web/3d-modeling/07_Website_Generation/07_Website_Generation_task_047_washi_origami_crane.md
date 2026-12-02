---
id: 07_Website_Generation_task_047_washi_origami_crane
name: 和纸折展千纸鹤
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 风格化单主体／和纸折展模型
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 和纸折展千纸鹤

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一只带金箔折边的半透和纸立体千纸鹤，能顺着真实折痕在展翅滑翔、栖息点头和半展开折星间自如折展复原。拉动尾尖会带动双翼由内向外扑扇并泛起纸光，光标靠近鸟喙时它还会顺着折痕微微转头迎过来。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 每个形态都能通过纸片沿可辨折痕改变相对角度抵达与返回 (key: washi_crane_fold_modes, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：做一只带金箔折边的半透和纸立体千纸鹤，能顺着真实折痕在展翅滑翔、栖息点头和半展开折星间自如折展复原。

操作与观察：留展开首帧、和纸透光、金箔边、折痕近景。用状态或连续操控走展翅→栖息点头→半展开折星→展翅，录折线和纸片的改变，核对各形态都能复原；不要求实物折纸制作工艺或指定折法。

Score 1.0: 每个形态都能通过纸片沿可辨折痕改变相对角度抵达与返回，姿态及折痕可观测，纸面透光和金边清楚。

Score 0.5: 三姿态与纸面折展复原全部成立，某次沿折线的中间态过短或折缝偏淡仍可验。

Score 0.0: 缺半透和纸立体鹤、金箔边或折痕，任一姿态缺失/不能复原，或不同画面只换图、刚体整体变向而无沿折痕折展。

### Criterion 2: 从拉尾到翼根/翼端扑扇与纸光相互对应 (key: tail_wing_paper_glow_and_beak, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：拉动尾尖会带动双翼由内向外扑扇并泛起纸光，光标靠近鸟喙时它还会顺着折痕微微转头迎过来。

操作与观察：先录未拉尾的翼面，再拉尾或用拉尾入口，拍双翼从翼根到翼端扑扇及纸光变化。放尾后先录光标远离时的中性头颈姿态，再从侧面靠近鸟喙并移到另一侧，录颈线与头部随向，小幅转头即可。 由内向外可用翼根先起动并带起外翼的连续变化核验，单段折痕也可。

Score 1.0: 从拉尾到翼根/翼端扑扇与纸光相互对应，靠近鸟喙的光标能由颈部沿折线迎向相应方位。

Score 0.5: 双翼能由翼根带动外翼扑扇，纸光与喙部转头均对输入产生反馈，但某处折角或光变化幅度偏小需前后对照。

Score 0.0: 尾控不带动双翼或未从内向外扑扇、纸光无变化、或喙近时沿折痕转头迎光标缺失任一项。

### Criterion 3: 金边强调连续折线 (key: form_gold_leaf_washi, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：截纸鹤翼、颈、尾尖与半展星形的折面，看纸面、金箔边及折角在简约画风下的层次。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 金边强调连续折线，纸片、颈和翼面的造型关系统一，半透感在各姿态自洽。

Score 0.5: 整体形体和金边层次清楚，局部纸片细节或折面处理偏薄。

Score 0.0: 纸与金边已存在却难形成立体折叠的设计，大片边面无组织。

### Criterion 4: 纸的透光、边的反光及背景层次分明 (key: paper_glint_and_pose_framing, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：截三形态与一次扑翼时的光色，观察金边不溢光、纸层不暗糊、展翅有取景余量；纸光是否响应归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 纸的透光、边的反光及背景层次分明，取景容纳前后形态。

Score 0.5: 轮廓可读，某一形态的金边/纸面光色粘连或取景拥挤。

Score 0.0: 纸层在主要视图中过曝或混在暗背景，展开翅和半展形大幅被裁。

### Criterion 5: 翅、颈、尾的折面连成可信纸体 (key: origami_joint_geometry, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：定格展翅与栖息，看两翼、颈、尾的折面共边相连，纸片尺寸与折线关系。姿态接触物可由作者选。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 翅、颈、尾的折面连成可信纸体，各静态形态折边对位清楚。

Score 0.5: 主要接合自然，个别折面相交边留有小缝。

Score 0.0: 大幅纸片脱离折线、颈或翼根明显断开。

### Criterion 6: 纸片在折展与扑翼过程中前后相接 (key: crease_motion_and_transparency, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录半展开、扑扇和迎喙的中间帧，检查纸面排序、彼此是否异常穿插，避免把折叠所需贴合当缺陷。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 纸片在折展与扑翼过程中前后相接，透光层次稳定，无遮挡穿帮。

Score 0.5: 折展大体连贯，局部叠纸边瞬间闪动。

Score 0.0: 折展反复硬穿纸片，透明层闪烁或大面积缺面。

### Criterion 7: 三个位置或形态可识别 (key: crane_pose_tail_beak_targets, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：找到三形态控制或连续入口、尾尖交互和喙附近反应区域，记录操控与姿态反馈。只评已有入口和响应提示。

Score 1.0: 三个位置或形态可识别，尾与喙入口易找到，操作对象与当前姿态清楚。

Score 0.5: 主要输入可以找到，半展或尾尖的状态说明/反馈偏弱。

Score 0.0: 实际可用的折展、拉尾或喙感应区很难判断，命中区域严重重叠。

### Criterion 8: 纸面、金边等离线加载完整 (key: crane_offline_folding_and_follow, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。断网后连续折返三态、拉尾和靠近喙，观察快操作是否顿住，保留网络记录。若有声音或摄像头输入，验证点击和普通输入替代。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 纸面、金边等离线加载完整，三姿态与跟随连续响应。

Score 0.5: 可离线完成多态体验，密集折展及扑翼偶有停顿。

Score 0.0: 外链问题或折面运行频繁长停妨碍体验。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_047_washi_origami_crane

## Skills

## Env

## Warmup
