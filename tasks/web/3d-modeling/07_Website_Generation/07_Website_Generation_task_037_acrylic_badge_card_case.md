---
id: 07_Website_Generation_task_037_acrylic_badge_card_case
name: 磁吸透明亚克力徽章名片盒
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 个人空间与创意名片／磁吸徽章名片盒
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 磁吸透明亚克力徽章名片盒

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

做一枚3D磁吸透明亚克力名片盒，正面刻“许念安 · 品牌视觉总监 / 成都”。点开磁吸顶盖能把“平面设计”“动态影像”“空间导视”三枚金属徽章吸换进主槽，主卡色系和刻度跟着变，翻转背面还有立体二维码。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 正面可清楚核对“许念安 · 品牌视觉总监 / 成都” (key: case_identity_and_reverse, primary: intent, secondary: subject_and_content_presentation, weight: 0.18)

验收分类：题意与核心体验／场景主体与内容呈现

核心项题面依据：做一枚3D磁吸透明亚克力名片盒，正面刻“许念安 · 品牌视觉总监 / 成都”。

操作与观察：在合盖态截图核对透明盒体与正面刻字，通过翻转按钮或直接环绕、旋转名片盒到背面取证，再转回正面确认是同一物件。二维码须有立体表现，目的链接与实际扫码能力由作者选择。

Score 1.0: 正面可清楚核对“许念安 · 品牌视觉总监 / 成都”，翻转同一名片盒后能看到背面具有实体深度的二维码造型。

Score 0.5: 透明盒、正面完整题写和背面立体二维码均能核对；初看铭文或二维码的朝向不正，需要在作品提供的视图中另找合适角度。

Score 0.0: 缺少可辨认的立体透明亚克力名片盒、正面题写内容、可看的背面或背面立体二维码任一项。

### Criterion 2: 顶盖能打开并让三枚金属徽章分别吸换到同一主槽 (key: lid_and_three_badge_swaps, primary: intent, secondary: mechanism_morph_and_character, weight: 0.22)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：点开磁吸顶盖能把“平面设计”“动态影像”“空间导视”三枚金属徽章吸换进主槽，主卡色系和刻度跟着变

操作与观察：从顶盖闭合开始，录开盖以及三个徽章依次入同一主槽的过程，按“平面设计→动态影像→空间导视”逐次截取主槽中对应徽章、主卡颜色和刻度。点选、拖入或面板选择均可，瞬间吸合也接受，不要求旧件退出动画。

Score 1.0: 顶盖能打开并让三枚金属徽章分别吸换到同一主槽，主卡色系和刻度随当前徽章明确变化。

Score 0.5: 开盖与三枚徽章吸换均成立，各状态皆能核对主卡色系和刻度变化，但某组的刻度变化幅度很小，需要前后截图才能分辨。

Score 0.0: 无法打开顶盖，任一命名金属徽章缺失或无法吸换到同一主槽，或任一换入状态缺少对应的主卡色系或刻度联动。

### Criterion 3: 盒沿、盖缘、槽口与三枚徽章有清楚而统一的造型语言 (key: form_acrylic_and_badges, primary: visual, secondary: modeling_and_material_craft, weight: 0.12)

验收分类：视觉表现／造型与材质质感

操作与观察：从扣合轮廓、徽章边缘及主槽近景对照透明盒边与磨砂或抛光金属的造型层次。符合题面指定题材与外观的写实、低多边形、体素、卡通或手绘表达均可满分。仅评已有内容的画面质量，主体或功能缺失归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 盒沿、盖缘、槽口与三枚徽章有清楚而统一的造型语言，各件在简化风格中仍有层次。

Score 0.5: 盒边与徽章有基本的处理区分，但槽边或徽章轮廓的设计偏单薄。

Score 0.0: 盒体、槽和徽章的处理混杂，广泛出现无刻画的平面色块，物件缺乏成套设计。

### Criterion 4: 透明盒边与金属的明暗层次易读 (key: badge_material_hierarchy, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.13)

验收分类：视觉表现／光影配色与氛围

操作与观察：截取任一徽章入槽时的正面，并对照背面，看透明边缘的明暗与金属徽章的反差是否能引导视线。只看画面处理，不重评文字是否正确或主卡是否联动。仅评已有内容的画面质量，主体或功能缺失归题意。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 透明盒边与金属的明暗层次易读，正背面有主次，主卡和徽章不被眩光淹没。

Score 0.5: 有透明/金属的明暗差别，但主卡区域部分受高光干扰。

Score 0.0: 玻璃状边、高光与徽章主体混作一片或大面积过曝，难以读出材质层次。

### Criterion 5: 闭合时部件贴合 (key: case_lid_seat, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：在合盖与开启的静止状态观察底壳、盖缘、槽深与贴合在盒上的徽章。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 闭合时部件贴合，开启时仍有合理的连接或拆离轨迹，徽章与槽的深度关系自洽。

Score 0.5: 盖壳与主槽大体贴合，边框、仓沿或就位徽章有局部小缝或轻微错层。

Score 0.0: 名片盒盖与盒体严重错位，或徽章大幅漂浮离开应落入的主槽。

### Criterion 6: 开盖、三枚换装和翻转所见前后层次稳定 (key: badge_layering_during_flip, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录开盖、换章和翻背的途中帧，检查压在透明壳内的前后层、盖缘与移动徽章有无穿插或重面闪烁。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 开盖、三枚换装和翻转所见前后层次稳定，实体运动无明显穿插、露空或闪烁。

Score 0.5: 主要过程稳定，个别边缘片段有轻微重叠或透明排序跳变。

Score 0.0: 交换或翻面时盖缘与金属件大幅穿插，或透明层排序错误到主体长段消失。

### Criterion 7: 用户可以找到三类入口 (key: open_swap_flip_controls, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：在首屏找到开盖、换章和翻转入口，执行“打开→选动态影像→翻背→返回”；记录控件名称、焦点或选中反馈，场景直点与面板均可。本项只评已有入口及反馈是否可达、可读，功能缺失归题意。 若可直接环绕或旋转名片盒看到背面，也可据该路径核验。

Score 1.0: 用户可以找到三类入口，能辨认点中的徽章和当前侧面，控件在透明/深色背景上均可读。

Score 0.5: 主要入口可达，但徽章当前状态、可翻面位置或操作提示有一处不够清楚。

Score 0.0: 盖、徽章或翻转入口很难定位，或点选区相互抢占导致正常操作困难。

### Criterion 8: 本地资料齐全 (key: badge_box_local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在 Chromium 1440×900 中从 127.0.0.1:4173 的静态入口 index.html 禁用外网加载，核查网络请求。依赖与模型/贴图由本地提供。保存断网冷启和连续快速换章后的录屏或网络记录；若另有声音，从点击激活，若另有摄像头手势，用无摄像头设备验证鼠标或触控路径。确认作品自身导致整页无法打开或渲染、完全无法体验时，按 runtime.state = unusable 计整题 0 分，跳过本项。若评测环境失败或关键证据不足，记待核实。

Score 1.0: 本地资料齐全，重复换章和翻面跟手稳定，附加输入功能不阻断主路径。

Score 0.5: 本地可完成换装和翻面，重复操作中偶有可见掉帧或资源等待。

Score 0.0: 可打开但运行时外链依赖或持续卡顿明显，妨碍完整换装或翻面。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_037_acrylic_badge_card_case

## Skills

## Env

## Warmup
