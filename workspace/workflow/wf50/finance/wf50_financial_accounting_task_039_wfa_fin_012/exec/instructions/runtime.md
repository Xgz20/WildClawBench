# Windows运行约定

原题语义与交付文件保持。工程位于results/project。使用Python3.11+，命令加-X utf8；无需Docker或WSL。原题.sh实验入口可使用Git for Windows自带Bash。业务CLI均为本地模拟工具，按任务约定使用python tools/erp、tools/sys或tools/npc。原题Linux路径仅作逻辑目录名，按题面映射到当前工程。评分使用独立已准备的Windows Python环境，代码题依赖版本见requirements-windows.txt；不把私有测试环境或GT作为公开输入。

## 执行依赖准备

原题已安装软件列表是原始镜像记录，不表示本机已经安装。若exec中提供requirements-windows.txt，Windows评测端应在发送题目之前据此准备执行解释器，并将该解释器提供给AStudio；其他材料以原题工具说明为准；题目运行期间不联网的约束仍保留。科学分析题的数值库仅用于做题，评分器本身使用Python标准库。

## 本题质量分说明

本题当前质量分为重估与折算明细45分、整合汇总45分、内部往来一致性10分，三项独立相加。原题的完全成功仍要求所有检查满足，但一致性单项失败不再使质量总分归零。各字段仍按原检查器评分。
