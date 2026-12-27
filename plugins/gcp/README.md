# GCP AI Infra for Claude Code

在 Claude Code 中输入这一行，安装全部 8 个手动命令。无需另开模型 API Key。核心工作流沿用当前 Claude Code 会话，不会在安装时连接 GCP、添加 MCP、注册 hooks 或安装外部二进制。

```text
/plugin install gcp --marketplace Hmiku-suki/ai-agent-architecture-weekly
```

打开新会话或运行 `/reload-plugins`，在空的可写目录试用 `/gcp:start demo`。可在聊天里看到日文评审表、设计与实现的差异、测试建议。安装 Python 3.9+ 后还能直接生成可继续编辑的两份 draw.io 文件。示例故意让东京子网与代码区域冲突，并把单桶只读权限放大到项目范围。重试次数应为待确认。

## 安装和更新

[官方安装说明](https://code.claude.com/docs/en/plugins/install) 中会话单行安装要求 v2.1.275+。终端单行安装要求 v2.1.292+。默认用户范围，组织策略仍然适用。

```shell
claude plugin install gcp --marketplace Hmiku-suki/ai-agent-architecture-weekly
```

已安装 WorkKit 且市场仍是旧缓存时，先在终端执行 `claude plugin marketplace update agent-architecture-weekly`，再运行 `claude plugin install gcp@agent-architecture-weekly`。较老客户端首次使用，先运行 `claude plugin marketplace add Hmiku-suki/ai-agent-architecture-weekly` 再按名称安装。以后用 `claude plugin update gcp@agent-architecture-weekly` 更新，或 `claude plugin uninstall gcp@agent-architecture-weekly` 移除。独立安装的扩展请独立管理。

## 从任务开始

| 在 Claude Code 中输入 | 结果 |
| --- | --- |
| `/gcp:start docs/ infra/` | 一次完成设计核对、两张图、Terraform 评审和测试建议 |
| `/gcp:review docs/design.xlsx 基本設計 A1:F30 infra/` | 对照所选可见单元格和代码行，输出日文レビュー指摘一覧 |
| `/gcp:flow docs/inference.md` | 推理调用、判断分支和异常终点，日文可编辑图 |
| `/gcp:map infra/ dev` | 标明项目、地域、IAM 及显式依赖，区分设计与现网 |
| `/gcp:terraform review infra/` | 评审模块职责、权限与替换风险 |
| `/gcp:terraform draft docs/network.md` | 生成变量、资源和约束草案，默认只展示 |
| `/gcp:terraform plan artifacts/plan.json` | 本地提取计划动作、替换顺序、漂移标记，只返回汇总 |
| `/gcp:test infra/modules/network/` | 起草 mock_provider 和 command = plan 用例，不运行 Terraform |
| `/gcp:drift target.json observed.json` | 按完整资源名列出双方差集，名称相同仍须核对属性 |
| `/gcp:setup check` | 检查当前可用能力，说明扩展接入方式 |

## 可选工具

`/gcp:setup plugins` 请求逐一安装 Anthropic 文档、draw.io、HashiCorp Terraform 官方插件。draw.io 附带托管 MCP，涉及在线绘图时确认资料允许发往相应服务。其他连接按需逐项选择。

| setup 参数 | 依赖和行为 |
| --- | --- |
| `google` | 提供 Google 架构评审、Terraform 及 Agent 平台指南的交互安装与选项 |
| `registry` | 接入 HashiCorp 公共 Registry MCP，需 Docker，不注入 HCP Token |
| `terravision` | 注册已安装的 TerraVision CLI，适合从 Terraform 计划和 DOT 绘图 |
| `lucid` | 连接 Lucid 托管 MCP，在 /mcp 完成 OAuth |
| `cloud` | 说明 Cloud Asset Inventory 只读权限、Application Design Center 导出及 Network Topology 核查 |

[外部工具与官方资料](../../tools/gcp-ai-infra.md) · [内置脚本约定与图文件格式](GUIDE.md) · [测试](../../tests/test_gcp.py)

## 数据边界与验证

Claude Code 会把会话内容发给所配置的模型。请用组织允许的文档和项目。提示词无法替代组织权限，仅给必要的读权限。不要在公开仓库上传真实设计、原始计划、凭据或现网资产。内置脚本只使用 Python 标准库。无 Python 时仍可使用文字评审、HCL 草案和 Mermaid 图。文档全文解析可选文档扩展，Excel 指定区域、原生图文件、计划摘要和资产对照需要 Python。

从仓库根目录可复现下列检查。Windows 把 python3 换成 py -3。输出路径必须是新文件。

```shell
python3 -B -m unittest discover -s tests -v
python3 -I plugins/gcp/scripts/gcp.py draw plugins/gcp/examples/flow.json flow.drawio
python3 -I plugins/gcp/scripts/gcp.py diff plugins/gcp/examples/target.json plugins/gcp/examples/observed.json
python3 -I plugins/gcp/scripts/gcp.py plan plugins/gcp/examples/plan.json
```

输入清单为含 name 的 JSON 对象数组或含 assets/results 的对象，需先完成分页。XLSX 仅支持普通可见工作表的单个矩形区域，最多 500 格，公式及图形不解析。模型评审、云端服务及真实连通性需要在获准的环境另行验证。
