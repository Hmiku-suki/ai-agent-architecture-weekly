# AI Agent 架构研究周报

每周五更新，按日本时间标注期次。每期从论文、开源版本和工程实践中选取能影响架构决策的证据，说明适用条件、技术局限，以及如何用小规模实验验证。

## GCP AI Infra · Claude Code

[八个命令与可选连接](plugins/gcp/README.md) · [Google 与 HashiCorp 等工具选型](tools/gcp-ai-infra.md)

在 Claude Code 中粘贴下面一行，安装设计审查、流程图、资源图、Terraform 与资产比对工具。

```text
/plugin install gcp --marketplace Hmiku-suki/ai-agent-architecture-weekly
```

运行 `/reload-plugins` 后在空目录试用 `/gcp:start demo`。已有 WorkKit 但找不到新插件时请先[刷新市场](plugins/gcp/README.md#安装和更新)。生成原生 draw.io 文件需 Python 3.9+。

## Claude Code 工作工具

[安装 WorkKit 与查看示例](tools/README.md) · [插件源码](plugins/workkit) · [本地测试](tests/test_workkit.py)

用现有 Claude Code 登录即可，无需另配 API Key。首次体验可运行 `/workkit:cases demo`。本地脚本也可独立使用。

```shell
claude plugin marketplace add Hmiku-suki/ai-agent-architecture-weekly
claude plugin install workkit@agent-architecture-weekly --scope user
```

| 在 Claude Code 里输入 | 适用场景 |
| --- | --- |
| `/workkit:review staged` | 提交前检查 Spring 事务、MyBatis 查询、任务重试 |
| `/workkit:cases demo` | 从需求生成验收矩阵，找出自测遗漏 |
| `/workkit:oncall demo` | 整理夜间作业异常，起草日文初報 |
| `/workkit:tests build/test-results/test` | 汇总 Gradle 的 JUnit 报告 |
| `/workkit:plan demo` | 核查 Terraform 资源变更与替换顺序 |
| `/workkit:pg demo` | 识别 PostgreSQL 执行计划中的重复扫描与估算偏差 |

重新启动 Claude Code 后使用。后三项的文件解析需要 Python 3，示例数据均为虚构。请遵守所在组织的插件和数据处理规定。

## 历期周报

| 期次 | 主题 | 阅读入口 |
| --- | --- | --- |
| 2026-12-25 · 补刊 | [代码通过了自测，Agent 交付了需求吗？](reports/2026/2026-12-25.md) | [参考设计](reports/2026/2026-12-25.md#参考设计) · [可运行示例](reports/2026/2026-12-25.md#验证实验) |

**按主题阅读**　[任务编排](reports/2026/2026-12-25.md#任务编排) · [长期记忆](reports/2026/2026-12-25.md#长期记忆) · [设计到代码生成](reports/2026/2026-12-25.md#设计到代码生成) · [自动化测试](reports/2026/2026-12-25.md#自动化测试)

## 研究范围

| 方向 | 要回答的问题 | 关注指标 |
| --- | --- | --- |
| 任务编排 | 何时拆分任务？中断、重试和人工审批后，谁负责继续执行？ | 正确完成率、重复执行次数、每次成功的成本 |
| 长期记忆 | 哪条记录仍然有效？冲突、遗忘和权限变化如何处理？ | 证据命中率、过期信息误用率、检索延迟 |
| 设计到代码生成 | 如何让规格、架构约束和代码变更逐项对应？ | 需求可追溯率、功能完成率、整体验收率 |
| 自动化测试 | 怎样发现实现与自测共同遗漏的行为？ | 回归检出率、误报率、复现成本 |

## 如何阅读

每期先列出三条值得关注的发现，再按主题给出原始链接、对照组、指标与局限。最后提供参考设计和可验收的小型实验。

- **作者实验**列明数据集、对照和度量方式。预印本可能修订，引用以文中版本为准。
- **工程记录**注明来自发布说明、合并请求或部署报告。项目方自测与第三方复现分别标记。
- **设计建议**说明具体改动、成本和失败处理。实验门槛是建议值，实测结果单独标明。

## 归档约定

每期全文存入 `reports/YYYY/YYYY-MM-DD.md`，日期取对应的周五。补刊另注整理日期。勘误沿用原路径，保留 Git 版本历史。

[来源索引](index/sources.json) 采用 JSON 数组，`first_included` 记录首次收录的期次，`archived_on` 记录实际归档日期。`coverage` 区分当期资料（`in_window`）和背景资料（`background`）。

来源按 DOI、arXiv 编号或 GitHub 仓库标识去重。只有出现重要版本、新实验或独立复现时才再次收录，并说明变化。
