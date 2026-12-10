# Windows运行约定

在本题exec目录操作，运行python -X utf8 prepare.py初始化。产物保存在results/project。
原题/app、/work、/workspace及/tmp_workspace/results/project均指该工程根。原题/tests属于评分端说明，私有测试不下发；可使用公开保留的tests自测。
执行与评分依赖由评测端提前按requirements-windows.txt准备，不把私有gt、隐藏测试或参考实现交给模型。无需Docker/WSL或真实业务账号。
保留的LoopsBench实验为Python模拟/实现，不要求真实gem5、Mininet或Frama-C产品；其脚本使用Git for Windows Bash。WorkflowArena新增代码题使用Python3.12.7，其他题使用Python3.11.18。
原题的已安装软件列表是原环境记录，不表示当前本机已安装。任务运行期间不联网的限制仍按原题执行。

执行端须在下发前按公开requirements-windows.txt准备独立exec/.venv；本题使用.venv/Scripts/python.exe，并将该Scripts目录加入终端PATH。不要向模型提供私有评分环境。
