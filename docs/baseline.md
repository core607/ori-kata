# 第一阶段：先核对原流程

下表说明应该保留的行为及其来源。它不是要求每个项目安装所有工具的清单。链接固定到调研版本，不把未来上游变更当成已有证据。

| 参考入口 | 值得保留的行为 | 留给具体项目或平台 |
| --- | --- | --- |
| [Poketto Go：产品评审](https://github.com/core607/poketto-go/blob/d3944ca29a7adbab1b145651c16e7c0074ad8d94/.agents/skills/product-review/SKILL.md) | 重写前查清原方案解决过什么问题，重大范围变化单独决策 | 旧实现的目录、业务审批角色 |
| [Poketto Go：变更检查](https://github.com/core607/poketto-go/blob/d3944ca29a7adbab1b145651c16e7c0074ad8d94/.agents/skills/pre-push-checks/SKILL.md) | 对实际基线检查整次变更，区分必跑检查和建议报告 | 行数预算、测试命令、运行环境 |
| [Poketto Go：交付验证](https://github.com/core607/poketto-go/blob/d3944ca29a7adbab1b145651c16e7c0074ad8d94/scripts/test_ci.py) | 验证检查依赖、发布产物来源和故障恢复分支 | 实例数量、节点职责、传输工具 |
| [DeepSeek Harness：决策记录](https://github.com/deepseek-ai/deepseek-harness/blob/a27af8b2726eccfcbdbffc1c79b5100248bb81bc/.agents/notes/README.md) | 新提案与已交付结论分开；处理部分替代，保留尚有价值的理由 | 目录分类、语言配对、归档校验格式 |
| [DeepSeek Harness：依赖变更](https://github.com/deepseek-ai/deepseek-harness/blob/a27af8b2726eccfcbdbffc1c79b5100248bb81bc/.agents/skills/dsh-merging-stacked-prs/SKILL.md) | 追踪下层修复、批准有效性和剩余依赖，不把排队当成已合并 | 平台原生栈和专用 CLI |
| [DeepSeek Harness：公开内容](https://github.com/deepseek-ai/deepseek-harness/blob/a27af8b2726eccfcbdbffc1c79b5100248bb81bc/.agents/skills/dsh-public-content-check/SKILL.md) | 先确认事实和披露边界，再发布；检查历史和附件 | 公开渠道、组织名称和审批策略 |

## 调研中遇到的两个陷阱

1. **文字提到了检查，不代表检查存在。** Poketto Go 的 [Notes 技能](https://github.com/core607/poketto-go/blob/d3944ca29a7adbab1b145651c16e7c0074ad8d94/.agents/skills/maintain-notes/SKILL.md) 提到预算失败，但当前 [repocheck](https://github.com/core607/poketto-go/blob/d3944ca29a7adbab1b145651c16e7c0074ad8d94/cmd/repocheck/main.go) 不计算该预算。迁移时先找证据，不把它提升为通用阻断条件。
2. **检查记录格式，不代表能发现遗漏的决策。** 在只含最小目录的隔离样例中，DeepSeek Harness 的 [分类](https://github.com/deepseek-ai/deepseek-harness/blob/a27af8b2726eccfcbdbffc1c79b5100248bb81bc/scripts/verify-agent-note-classification.ts) 和 [格式](https://github.com/deepseek-ai/deepseek-harness/blob/a27af8b2726eccfcbdbffc1c79b5100248bb81bc/scripts/verify-agent-note-format.ts) 检查在零记录时均通过。给合规路径放一篇只有标题的记录，格式检查才报错。这是对两个脚本的观察，不是对整个上游 CI 的判断。

## 迁移记录

每个旧入口记录：来源版本、触发条件、例外、执行者、失败后果、验证依据和新位置。结论选保留、迁移、明确不适用或待确认。一个入口可能有多个独立行为；每个行为都要有归宿。未确认的条目不计作覆盖，能运行的检查不得悄悄降级为一条提醒。
