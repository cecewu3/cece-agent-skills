# skill-creator

> **仅限隔离运行** · 保留原版，阻止直接安装。[复核依据](../upstreams.md#holds)

[作者原版 · anthropics/skills](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/skill-creator) · [环境、限制和输入格式](../../INSTALL.md#isolated)

## 介绍

校验技能的 SKILL.md，并将已有评估结果汇总为离线只读报告。此入口不启动动态预览，也不运行待评估技能。

## 如何使用

在可信仓库根目录执行。需本机 Docker 的 Linux 容器、Git、Python 和 Cisco CLI。目标文件必须尚不存在。

```sh
python3 -I scripts/run_isolated.py skill-creator validate my-skill/SKILL.md report.txt
python3 -I scripts/run_isolated.py skill-creator static eval-workspace review.html
```

## 使用案例

```text
请用隔离入口检查 my-skill/SKILL.md，再将 eval-workspace 里的文本评估结果导出为 review.html。不启动服务或调用模型。
```
