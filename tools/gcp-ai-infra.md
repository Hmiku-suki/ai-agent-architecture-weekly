# GCP AI 基盘构筑工具箱

[返回工具目录](README.md) · 2026-12-27 · 面向 Claude Code 企业用户

目标是完成一次从基本设计、Terraform 变更到现网核对的评审。下列路径无需另配模型 API Key。使用云服务要有相应账号、项目权限和组织许可。这里的命令依据上游文档整理，尚未在企业租户运行。请只在获准的工作环境处理项目资料，公开仓库只存通用说明。

## 一键使用

[安装 GCP 插件](../plugins/gcp/README.md) 后可直接运行 `/gcp:start demo`。下文列出的第三方工具按需启用，无需全部安装。

## 第一次试用

用一份脱敏的网络设计书和一个 Terraform 模块开始。先让 Claude Code 列出文档中写明的事实，再做交叉比对。评审时选一条有明确单元格的要求和一条信息缺失的要求，检查它能否区分两者。

| 工作产物 | 优先使用 | 验收要点 |
| --- | --- | --- |
| 基本設計書・詳細設計書 | [Anthropic 文档插件](https://github.com/anthropics/skills) 配合 [Google Cloud 架构评审指南](https://github.com/google/skills/tree/main/skills/cloud) | 指摘有原文、位置、对应实现、修正建议。看不到的嵌入图形单独列出 |
| 処理フロー・障害時対応フロー | [draw.io 插件](https://github.com/jgraph/drawio-mcp/tree/main/plugins/claude-code) 或团队已有的 [Lucid MCP](https://help.lucid.co/hc/en-us/articles/42578801807508-Integrate-Lucid-with-AI-tools-using-the-Lucid-MCP-server) | 评审人能继续编辑，异常路径有责任方、终止条件和恢复步骤 |
| 目标系统构成图 | [Application Design Center](https://docs.cloud.google.com/application-design-center/docs) | 在支持的组件范围内组装应用，导出 [Terraform](https://docs.cloud.google.com/application-design-center/docs/download-and-deploy) 后检查与现有模块的重叠 |
| Terraform 计划资源图 | [TerraVision](https://github.com/patrickchugh/terravision) | 标注环境、提交和计划时间，单列工具没画出的资源及待确认关系 |
| 現行構成・差異一覧 | [Cloud Asset Inventory](https://docs.cloud.google.com/asset-inventory/docs/reference/mcp) 和 [Network Topology](https://docs.cloud.google.com/network-intelligence-center/docs/network-topology/concepts/overview) | 区分资源存在、权限配置和实际观测到的通信 |
| Terraform 实现与测试 | [HashiCorp Terraform 插件](https://github.com/hashicorp/agent-skills/tree/main/plugins/terraform) 和 [Google Terraform 指南](https://github.com/google/skills/blob/main/skills/cloud/google-cicd-terraform/SKILL.md) | 审查模块边界、版本约束、IAM 影响、state 拆分和验证方法 |

## 按需接入

在 Claude Code 交互窗口逐行输入。只需评审设计书时先装前两行即可。

```text
/plugin marketplace add anthropics/skills
/plugin install document-skills@anthropic-agent-skills
/plugin marketplace add jgraph/drawio-mcp
/plugin install drawio@drawio
/plugin marketplace add hashicorp/agent-skills
/plugin install terraform@hashicorp
/reload-plugins
```

在终端运行下列命令，从 [Google 官方目录](https://github.com/google/skills) 选择 Claude Code 和所需条目。首次使用需要 Node.js 和访问上游仓库的权限。

```shell
npx skills add google/skills
```

- 优先选 `google-cloud-waf-security` 和 `google-cloud-waf-reliability`，分别审查安全边界、故障恢复。这里 WAF 指 Well-Architected Framework。
- 第二轮选 `google-cloud-waf-operational-excellence`、`google-cloud-waf-cost-optimization`，检查监控、交接、配额与成本。补读 [AI/ML 架构视角](https://docs.cloud.google.com/architecture/framework/perspectives/ai-ml)。
- 进入实现阶段选 `google-cicd-terraform`。涉及多项目 Agent 平台时可再看 [agent-platform-architecture](https://github.com/google/skills/blob/main/skills/cloud/agent-platform-architecture/SKILL.md)。需要在线查询的扩展能力可能另有认证要求。

draw.io 插件附带托管 MCP。在线绘图会向外部服务传送图内容。若公司已使用 Lucid，可在终端接入下面的 OAuth 方案，再在 Claude Code 的 `/mcp` 完成授权。二者按组织许可选一个即可。

```shell
claude mcp add --transport http lucid https://mcp.lucid.app/mcp
```

查公共 Provider 文档时，可选用 [HashiCorp 官方容器](https://developer.hashicorp.com/terraform/mcp-server/deploy/local)。本机需有 Docker。下列命令不传入 HCP 凭据，不挂载工作目录。它仍会联网查询 Registry。[托管服务](https://developer.hashicorp.com/terraform/mcp-server/deploy/remote-mcp) 即使仅查公共 Registry 也要求令牌。

```shell
claude mcp add --transport stdio tf-registry -- docker run -i --rm hashicorp/terraform-mcp-server
```

## 可复制的工作指令

### 1. 从设计书追到 Terraform

```text
仅阅读 docs/ 中指定的设计书和 infra/ 中的 .tf 文件。先列出读取成功的文件、工作表和未能解析的图。
不读凭据、tfvars、state 或原始 plan，不访问云端，不改文件。
以需求 ID 建表。对照 Shared VPC 宿主和服务项目、子网、PSC 端点与私有 DNS、
服务账号和 IAM 绑定范围、VPC Service Controls、Vertex AI 模型区域与配额、
请求日志脱敏、恢复目标和 Terraform state 边界。按项目要求判断各项是否适用。
每项区分「一致／矛盾／要確認／改善提案」。只在两侧有明确证据时判矛盾。
缺失的模块、运行时值、组织策略和外部管理资源列为待确认。不要猜页码、单元格或行号。
输出日文レビュー指摘一覧，按影响排序，最多先给十条。
No.｜区分｜重要度｜設計書・シート・セルまたは節｜Terraformファイル・行｜根拠｜影響｜修正案｜確認方法
最后列出覆盖范围与未核对项。每条指摘给出能关闭它的验收条件。
```

例如，设计书要求服务账号仅可读取一个指定桶，代码却在整个项目授予该账号对象查看角色。先核实账号、项目、环境和 IAM 条件。证据充分后指出授权范围差异。若角色由外部模块管理且当前拿不到定义，标为「要確認」。Excel 里的连接线或嵌入对象无法解析时可附对应页面 PDF 或原始图文件。

### 2. 分开生成流程图与资源图

```text
/drawio:drawio 使用已获准的设计摘要，生成可编辑的日文泳道图 request-flow.drawio。
按调用方、应用、AI 推理服务、运维划分泳道。画出鉴权、正常返回、拒绝访问、
限流、超时、重试终止和告警。仅使用有证据的分支，未知的重试次数和责任方标「要確認」。
如果设计书没有故障路径，另列建议，不混入现状图。
```

```text
/drawio:drawio 根据已核对的资源清单画可编辑的 gcp-resources.drawio。
以 Project 为外框，明确 Shared VPC 的归属、子网的区域和服务项目的引用。
托管服务、私有端点与调用方分别画。数据流、IAM 授权、资源引用各用不同线型并附图例。
每条边附来源 ID。不要从 depends_on 推断网络请求。无法证实的连接单列在图外。
```

### 3. 用 Terraform 计划生成初稿

根据 [TerraVision 使用说明](https://github.com/patrickchugh/terravision/blob/main/docs/usage-guide.md) 安装 CLI、Graphviz 和 Git。在同一版本、同一环境的代码目录中使用已有的受控计划 JSON 与 DOT 图。两个输入分别来自 `terraform show -json` 和 `terraform graph`，用户无需为了绘图重新部署。

```shell
terravision draw --source . --planfile plan.json --graphfile graph.dot --format drawio --outfile gcp-architecture
```

[计划 JSON 可能包含明文敏感值](https://developer.hashicorp.com/terraform/cli/commands/show)。请在受控目录处理，勿提交到 Git 或直接交给第三方服务。核对图中资源与计划的对应关系，尤其是 IAM、DNS、托管 AI 服务和跨项目引用。图中缺少一条线，不足以判定服务不可达。

### 4. 对照已部署环境

经授权后在已登录的 gcloud 环境中替换项目 ID。以下命令只列出资源类型、名称和位置，适合第一次核对。

```shell
gcloud asset search-all-resources --scope=projects/PROJECT_ID --format="table(assetType,displayName,location)"
```

正式核对时用完整资源名和项目做匹配，记录采集时间与权限范围。Shared VPC 分别查宿主与服务项目。也可由管理员为支持相应认证的客户端配置 [Cloud Asset Inventory MCP](https://docs.cloud.google.com/asset-inventory/docs/reference/mcp) 的 `list_assets`。注意索引延迟和资产类型覆盖。Network Topology 只对所选时段内支持的通信提供观测，图中没流量不能证明防火墙阻断。

### 5. Terraform 评审与测试

```text
只分析当前 Git diff 和相关模块，列出替换或删除风险、IAM 覆盖范围、
Provider 版本兼容性、跨环境 state 引用、回滚前提。区分静态推断和计划已证实的行为。
以项目锁定版本为准，起草 .tftest.hcl，显式使用 command = plan，并模拟所有需要的 provider 和别名。
覆盖一条正常输入、一条违反项目约束的输入和一条权限边界断言。
没有现有校验逻辑时指出缺口，不虚构测试结果。仅展示补丁，不执行 Terraform 命令。
```

[Terraform 测试](https://developer.hashicorp.com/terraform/language/tests) 默认可能执行 apply。Terraform 1.7 起支持 [mock_provider](https://developer.hashicorp.com/terraform/language/tests/mocking)。模拟测试无法证明真实 IAM、配额或网络连通性，需在获准的测试环境另做验证。

## 两套可对照的参考实现

- [Cloud Foundation Fabric / FAST](https://github.com/GoogleCloudPlatform/cloud-foundation-fabric) 用于组织、文件夹、项目、共享网络、IAM 和集中日志。优先查已有基盘由谁管理，避免重复创建。
- [GenAI Factory](https://github.com/GoogleCloudPlatform/genai-factory) 用于对照 AI 工作负载、私有模型访问、推理与 RAG 组件。先选一个接近实际业务的示例，提取所需 API、身份、网络与数据流，再映射到公司已有模块。

以上蓝图用于讨论架构取舍。能否投产仍需依据组织策略、区域可用性、成本和运维约束验证。
