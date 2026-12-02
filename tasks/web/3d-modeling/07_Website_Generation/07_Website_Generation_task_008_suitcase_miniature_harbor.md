---
id: 07_Website_Generation_task_008_suitcase_miniature_harbor
name: 复古皮箱里的微缩港口
category: 07_Website_Generation
sub_category: 3D建模与交互
task_type: 微缩箱庭／箱内微缩港口
timeout_seconds: 900
modality: pure-text
difficulty: L3
grading_type: llm_judge
metric_profile: web-3d-modeling-v1
tags:
  - custom
  - web-site-gen
---

# 复古皮箱里的微缩港口

## Prompt

请在 /tmp_workspace 下创建项目。如果启动网站时遇到端口冲突，请自行选择其他可用端口。

想看一只复古皮箱里的立体微缩港口：下箱体嵌着港池、塔吊和拖船，上箱盖托着悬崖彩色小镇。拖动开合箱盖时，跨箱折桥和小镇随之展开立起；摊开后还能操控塔吊往货船装集装箱，船身越装越沉，装满后由拖船护航离港。

交付可用本地静态 HTTP 服务直接打开的 index.html。渲染库和素材随作品提供，运行时可离线使用。

## Expected Behavior

通过桌面浏览器操作三维作品，按各项给出的观察方法核对主体、交互与空间表现。

## Grading Criteria

本题采用桌面 Web E2E 评分。每项根据观察证据选取 0、0.5 或 1 档，按该项权重计分。任一标有“核心项题面依据”的验收点得 0 时，整题加权总分最高为 59 分；核心项半分照常加权。评测环境故障或无法核实的操作应记录为评测异常。

## Automated Checks

## LLM Judge Rubric

默认以 Chromium 在 1440×900 桌面视口通过本地静态 HTTP 服务打开作品。题中端口为示例，端口冲突时使用实际可用端口。

### Criterion 1: 复古箱上下内容清楚 (key: suitcase_port_unfolding, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：想看一只复古皮箱里的立体微缩港口：下箱体嵌着港池、塔吊和拖船，上箱盖托着悬崖彩色小镇。拖动开合箱盖时，跨箱折桥和小镇随之展开立起

操作与观察：默认摊开时先合盖，再拖过半开到摊开后再合上，连录折桥和小镇立起与收回；截下箱港池和上盖悬崖镇。允许等效连续滑杆带动盖。

Score 1.0: 复古箱上下内容清楚，能控制不同开合角度，折桥和小镇跟着盖立起与收折。

Score 0.5: 港口上下内容齐全、箱盖可开合，两类物件均联动立收，动作阶段略简略。

Score 0.0: 皮箱或下箱港池或上盖悬崖彩镇任一缺失；无法拖动或等效控制开合，折桥或小镇没有随盖展开、收回。

### Criterion 2: 塔吊确实将集装箱吊到货船 (key: load_draft_and_escort, primary: intent, secondary: mechanism_morph_and_character, weight: 0.20)

验收分类：题意与核心体验／机械形变与角色互动

核心项题面依据：摊开后还能操控塔吊往货船装集装箱，船身越装越沉，装满后由拖船护航离港

操作与观察：摊开后先录空船水线和未装满时未触发满载拖船护航（若另有独立试航，按其自身流程），操控塔吊吊装并在固定视角截不同载重的水线；录满载时货船与拖船从港池到港外。分段控或半自动装船入口均可。

Score 1.0: 塔吊确实将集装箱吊到货船，船身随叠载逐步下沉、吃水加深，到满载起航时拖船可见随它护航离港。

Score 0.5: 装货、吃水变化与满载护航均成立，载荷差异或护航过程辨识度略弱。

Score 0.0: 用户不能让塔吊装箱、货船无载荷下沉，或满载护航流程在未装满时就被触发，或装满后没有拖船护航离港。

### Criterion 3: 旧皮箱、五金与彩镇港口形面各有细节 (key: suitcase_craft, primary: visual, secondary: modeling_and_material_craft, weight: 0.10)

验收分类：视觉表现／造型与材质质感

操作与观察：对照箱沿五金与彩镇房屋、塔吊形面及集装箱造型，查皮箱与内部微缩风格。 写实、低多边形、体素、卡通或手绘均可满分，保留题面明确的物件特征。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 旧皮箱、五金与彩镇港口形面各有细节，统一呈现微缩陈设。

Score 0.5: 整体协调，箱盖五金或港池道具较单一。

Score 0.0: 外壳和小镇形色粗糙割裂，缺少统一细节处理。

### Criterion 4: 彩镇和港池在统一光色下有各自层次 (key: harbor_palette, primary: visual, secondary: lighting_palette_and_atmosphere, weight: 0.10)

验收分类：视觉表现／光影配色与氛围

操作与观察：同一角度半开、全开各截图，比彩镇、崖面、水面与箱内暗部的光色。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 彩镇和港池在统一光色下有各自层次，盖下暗部可读。

Score 0.5: 上下空间清楚，崖面或水面明暗偏平。

Score 0.0: 箱影或过曝大片吞掉镇或港池。

### Criterion 5: 箱体展开时上下两层和过渡桥在画面中关系清楚 (key: suitcase_framing, primary: visual, secondary: composition_and_clarity, weight: 0.05)

验收分类：视觉表现／构图与画面清晰度

操作与观察：截开盖终点和吊装视图，检查上下两箱构图与装船热点。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 箱体展开时上下两层和过渡桥在画面中关系清楚，吊装重点突出。

Score 0.5: 上下完整，但折桥或货船靠边难读。

Score 0.0: 小镇或港池大幅裁切，装船被面板遮蔽。

### Criterion 6: 上下箱及桥各有可信的承托 (key: hinge_and_bridge_fit, primary: space, secondary: proportion_joints_and_grounding, weight: 0.10)

验收分类：空间结构／比例连接与接地

操作与观察：查箱盖铰位、桥端落点、崖镇与箱盖支点及货船与水面尺度。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 上下箱及桥各有可信的承托，停泊与木石构件比例适合微缩布局。

Score 0.5: 主要支承成立，零星桥头或装载端有小缝。

Score 0.0: 盖与箱体脱节、折桥无有效落点或镇漂离箱盖。

### Criterion 7: 折叠各件、吊装沿途和船体相对箱体层次稳定 (key: folding_and_crane_clearance, primary: space, secondary: occlusion_depth_and_stability, weight: 0.10)

验收分类：空间结构／遮挡层次与渲染稳定

操作与观察：录半开合过渡和吊箱过港缘，检查折桥和房屋是否穿箱以及绳、箱、船和水的遮挡。

采证方式：截图，视需要对比操作前后或多个视角。

Score 1.0: 折叠各件、吊装沿途和船体相对箱体层次稳定，无明显露空或重面闪烁。

Score 0.5: 动作空间总体不错，端点偶有轻微穿插。

Score 0.0: 折叠物或吊箱长期明显穿过箱边、桥、船壳或水面闪烁。

### Criterion 8: 开盖与装船入口明确 (key: hinge_and_crane_inputs, primary: usability, secondary: control_access_and_readability, weight: 0.08)

验收分类：运行与操作／入口可达与界面可读

操作与观察：首次找到开盖和塔吊操作，默认摊开时先合上，再玩到装上首箱，记录手势或控件反馈。

Score 1.0: 开盖与装船入口明确，当前动作及所控对象反馈易读。

Score 0.5: 能开盖装货，当前载货或拖动提示略弱。

Score 0.0: 开合与吊运入口难辨、操控互相误触或反馈无法确认。

### Criterion 9: 本地静态入口直接可用 (key: local_runtime, primary: usability, secondary: offline_runtime_and_smoothness, weight: 0.07)

验收分类：运行与操作／离线运行与交互流畅

操作与观察：在禁用外网的 Chromium 1440×900 中，经本地静态 HTTP 127.0.0.1:4173 打开 index.html 并重载；反复合开后吊装，录转场是否卡死并检查本地资产；附加声/手势按点击激活和无摄像头普通输入核验。 作品自身导致整页无法打开/渲染时归 runtime.state = unusable，整题 0 分，不进入本项。

Score 1.0: 本地静态入口直接可用，无运行时外链；多阶段收展和装运流畅稳定，加载资源完整。

Score 0.5: 正常完成首轮，反复收展及水景同开时有小顿。

Score 0.0: 页面仍可体验，但多轮后长冻结或港池资源关键部位丢失。

## Workspace Path

workspace/web/3d-modeling/07_Website_Generation/07_Website_Generation_task_008_suitcase_miniature_harbor

## Skills

## Env

## Warmup
