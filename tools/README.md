# Claude Code 工作工具

[返回周报](../README.md) · [WorkKit 源码](../plugins/workkit) · [模拟输入](../plugins/workkit/examples) · [四个现成工具](#四个现成工具)

**GCP AI 基盘构筑**　[一键安装八个 GCP Skills](../plugins/gcp/README.md) · [设计书审查、流程图、资源图和 Terraform 工具箱](gcp-ai-infra.md) 提供云端与本地工具选型、安装命令、日文指摘表和可复制的评审指令。

**从最常做的事开始。** 写代码前跑 `/workkit:cases`，提交前跑 `/workkit:review staged`。如果你在值班，直接用 `/workkit:oncall`。这三个命令不依赖 Python。插件沿用 Claude Code 当前的登录方式与额度，不创建 API Key，不启动 MCP，不注册 hooks，不预授予工具权限。

Claude Code 仍会将会话上下文交给配置的模型服务。安装插件需要能访问 GitHub。受管设备请遵守组织允许的来源和数据范围。不要把工作代码、真实日志、计划或报告提交到这个公开仓库。只需本地统计时可跳到[离线解析](#离线解析)。

## 安装与试用

**常用方式**　在本机终端执行以下两行。用户级安装会影响该用户的各个项目。

```shell
claude plugin marketplace add Hmiku-suki/ai-agent-architecture-weekly
claude plugin install workkit@agent-architecture-weekly --scope user
```

重新打开 Claude Code，或在现有会话输入 `/reload-plugins`。先在空目录里试一个模拟需求。

```text
/workkit:cases demo
```

检查结果是否包括并发重试、跨租户隔离、写入后超时，以及“同号不同参数”仍待确认。该示例对应[本期周报的验收设计](../reports/2026/2026-12-25.md#参考设计)。

**仅当前会话**　如只想试用，先将工具仓库克隆到工作项目之外。在工作项目的终端中，用实际插件目录启动。下面是 PowerShell 示例。

```powershell
git clone https://github.com/Hmiku-suki/ai-agent-architecture-weekly.git "$HOME/ai-agent-architecture-weekly"
$kit = "$HOME/ai-agent-architecture-weekly/plugins/workkit"
claude plugin validate "$kit"
claude --plugin-dir "$kit"
```

会话结束后这次临时加载失效。若已按用户级安装，卸载可用 `claude plugin uninstall workkit@agent-architecture-weekly`，移除该来源可用 `claude plugin marketplace remove agent-architecture-weekly`。遇到组织策略限制，请联系管理员或在许可范围内单独使用本地脚本。

## 六个工作场景

以下命令在 Claude Code 交互界面中逐条输入。每个命令均需手动触发。流程指令是行为约束，不能替代组织权限或隔离环境。工具输出也要按项目数据分级处理。

### 1. 代码审查

```text
/workkit:review staged 重点看 Spring 事务回滚、批处理重试和 MyBatis 空集合
/workkit:review origin/main 检查本分支的接口兼容性和遗漏的回归测试
```

[审查规则](../plugins/workkit/skills/review/SKILL.md) 会要求给出触发输入、文件与行号、影响、最小修复和验证步骤。默认 `worktree` 对比 HEAD 与工作区内已跟踪文件。`staged` 只看暂存区，`main` 或 `origin/main` 看共同祖先到当前 HEAD 的提交，不自动 fetch。先确认基础分支可用且足够新。

### 2. 需求变验收用例

```text
/workkit:cases 同一批次重跑不能二次记账，第一次写入后可能超时。请用 JUnit 5 给出关键断言。
```

[验收规则](../plugins/workkit/skills/cases/SKILL.md) 先固定预期行为，再给出需求编号、输入、操作、可观察结果和失败信号。可传规格文档路径。输出是测试设计，实际执行结果需要另行确认。

### 3. 值班与日文交接

```text
/workkit:oncall 01:18 JST 作业 B 超时，应用已发出请求，下游是否受理未知。01:21 已暂停重试。01:40 再次汇报。
```

[交接规则](../plugins/workkit/skills/oncall/SKILL.md) 生成中文时间线、重跑前的核查项和日文初報草稿。只提供脱敏事实。不会要求公司系统登录，也不自动操作调度器或发送通知。可用 `demo`。

### 4. Gradle / Maven 测试结果

```text
/workkit:tests build/test-results/test
/workkit:tests target/surefire-reports
```

[报告规则](../plugins/workkit/skills/tests/SKILL.md) 只统计选定目录**直接包含**的 `TEST-*.xml`，也可指定单文件。多模块项目按模块和测试任务分别运行。按 testcase 元素计数，error 优先于 failure 和 skipped。重试标记另计。不含用例的文件记入 `empty_files`。空报告、跳过、构建阶段失败和其他测试框架的自定义状态需另查。异常按常见类型尾缀粗分，不输出测试名称、异常消息和堆栈。

### 5. Terraform 变更审查

```text
/workkit:plan demo
```

[计划规则](../plugins/workkit/skills/plan/SKILL.md) 区分先删后建、先建后删、单独删除与脱管。演示中有一次数据库先删后建、一次 IAM 新增和一项未变化。真实计划优先走下方管道，核对结果再粘贴摘要。不要粘贴原始 JSON。类型分组由名称片段估计。移动和导入标记可能和其他动作重合，输出、漂移、延迟变更仅计条目数，不展开策略或依赖关系。摘要不能作为 apply 批准。

### 6. PostgreSQL 慢查询

```text
/workkit:pg demo
```

[计划分析规则](../plugins/workkit/skills/pg/SKILL.md) 读取已有的单条 JSON 计划。模拟 CTE Scan 每轮估算 10 行、实际 400 行，循环 100 次，约输出 4 万行，另过滤约 12 万行。节点 `1.2` 指根节点的第二个子节点。按估算的累计节点耗时排序，缺少耗时时按 cost 排序，最多展示 20 个节点。父子节点时间有重叠，不能相加。脚本不执行 SQL，不读取数据库连接。普通 EXPLAIN 没有实测时间，EXPLAIN ANALYZE 会真正执行语句。

## 离线解析

这三个解析器只需要 Python 3.9+ 标准库。无需启动 Claude Code，无网络请求，不保存输入。若通过 Claude Code 传入路径，模型仍会收到路径和统计数据。对于敏感环境，直接在终端运行，审查输出后仅分享许可范围内的摘要。脚本不是通用脱敏工具。

在克隆后的仓库根目录，用 PowerShell 测试以下命令。macOS、Linux 或 WSL 可将 `py -3` 换为 `python3`。

```powershell
py -3 -I plugins/workkit/scripts/workkit.py tests --demo
py -3 -I plugins/workkit/scripts/workkit.py pg --demo
py -3 -I plugins/workkit/scripts/workkit.py plan --demo
```

真实输入应保存在工作目录内的受控位置。下面假设已按上面的 PowerShell 路径克隆工具仓库，并在业务项目根目录执行。只运行需要的那一行。

```powershell
$wk = "$HOME/ai-agent-architecture-weekly/plugins/workkit/scripts/workkit.py"
py -3 -I "$wk" tests "build/test-results/test"
py -3 -I "$wk" pg "explain.json"
terraform show -json saved.tfplan | py -3 -I "$wk" plan -
```

Terraform 管道仅用于已有的、获准查看的计划，要求本机 Terraform 及相应 provider 可用。`show -json` 可能产生明文敏感值，避免打印或保存中间结果。旧版 Windows PowerShell 的管道编码可能改变非 ASCII 字符，建议使用支持 UTF-8 的终端。也可让脚本读取已妥善保管的 JSON 文件。对已有的 JSON 输入，解析器不会打印资源地址、属性值、SQL、表名、测试日志或输入路径。统计数据仍可能具有业务敏感性。

将允许分享的单行输出接到相应命令后，例如 `/workkit:pg` 后跟完整摘要。输入限制为 UTF-8、每个文件不超过 64 MiB、一次最多 2,000 份 XML。仅处理可信本地文件。返回码 0 代表解析成功，2 代表输入或参数错误。脚本不判断是否允许部署或执行重跑。

## 四个现成工具

这些工具独立于 WorkKit，按需选择。下列用法不需要额外的模型 API Key。安装程序、仓库访问和被测应用可能需要网络或已有的组织权限。

| 用途 | 优先工具 | 先确认的条件 |
| --- | --- | --- |
| 比较两种修复方案 | [Claude Code worktree](https://code.claude.com/docs/en/common-workflows#run-parallel-sessions-with-worktrees) | 已有提交，工作树之间不会自动同步未提交修改 |
| 定位 Spring Boot 依赖冲突 | [Gradle dependencyInsight](https://docs.gradle.org/current/userguide/viewing_debugging_dependencies.html) | 项目 wrapper、JDK 和依赖缓存可用 |
| 找跨行 Java 调用 | [ast-grep 0.51.4](https://github.com/ast-grep/ast-grep/releases/tag/0.51.4) | npm 安装需要 Node.js 20+ |
| 验证浏览器行为 | [Playwright CLI v0.1.27](https://github.com/microsoft/playwright-cli/releases/tag/v0.1.27) | Node.js 20+、可用浏览器和批准的测试环境 |

**隔离修复分支**　在有提交的 Git 项目中运行 `claude --worktree fix-retry`。在新工作树中复现失败并修订，再在原项目对照。工作树之间仍可能共享数据库、端口和外部服务。不要同时写同一测试库。

**定位依赖冲突**　在 Windows 的 Gradle 项目根目录执行下面一行。把 `:app:` 换为实际模块路径，单模块项目直接使用 `dependencyInsight`。其他系统用 `./gradlew`。查看最终生效的版本和选择原因，再决定是否调整 BOM。Gradle 会加载构建脚本，只在可信项目中执行。[离线模式](https://docs.gradle.org/current/userguide/dependency_caching.html#sec:offline-mode) 依赖现有缓存，首次运行 wrapper 仍可能下载 Gradle。

```powershell
.\gradlew.bat --offline :app:dependencyInsight --dependency jackson-databind --configuration runtimeClasspath
```

**查 Java 调用**　需要时安装 [ast-grep](https://ast-grep.github.io/reference/cli/run.html)。下面的单引号写法适合 PowerShell 或 Bash。它匹配调用结构，不执行改写。需要类型解析时再用 IDE 核实。

```shell
npm install --global @ast-grep/cli@0.51.4
ast-grep run --lang java --pattern '$EX.printStackTrace()' src
```

**浏览器回归**　需要时安装 [Playwright CLI](https://github.com/microsoft/playwright-cli)。在测试用的临时目录中针对本机应用开一个独立会话。先看可访问性快照，再选界面元素。示例端口须换成实际测试地址。不要接管日常登录的浏览器，也不要将生成的快照、截图或登录状态提交到仓库。

```shell
npm install --global @playwright/cli@0.1.27
playwright-cli -s=smoke open http://localhost:8080
playwright-cli -s=smoke snapshot
playwright-cli -s=smoke close
```

## 核验和维护

- 发布前在仓库根目录运行 `python3 -B -m unittest discover -s tests -v`。测试覆盖目录结构、演示结果、输入错误、敏感字符串过滤和计算边界。
- 若本机装有 Claude Code，再运行 `claude plugin validate .` 和 `claude plugin validate ./plugins/workkit`，在临时会话输入 `/workkit:cases demo`。验证清单通过不代表模型输出已验收。
- 本版在 Linux 和 Python 3.12 上验证了脚本与清单结构。Claude Code 的实际安装、受管设备策略、其他 CLI 及真实项目结果需在目标环境确认。
- 参考 [Claude Code 登录](https://code.claude.com/docs/en/authentication)、[插件创建](https://code.claude.com/docs/en/plugins/create)、[安装范围](https://code.claude.com/docs/en/plugins/install)、[指令参数](https://code.claude.com/docs/en/skills)、[Terraform JSON](https://developer.hashicorp.com/terraform/internals/json-format)、[敏感值注意事项](https://developer.hashicorp.com/terraform/cli/commands/show)、[PostgreSQL EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html) 和 [Gradle 测试报告](https://docs.gradle.org/current/userguide/java_testing.html)。
