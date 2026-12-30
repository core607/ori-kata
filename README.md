# Ori-Kata · 折り方

Ori-Kata 是一套面向 AI 辅助开发的工程规范。它要解决一个实际问题：**换了项目、平台或编码助手，原来保护用户的那些步骤还在吗？**

例如，部署命令超时了，服务却可能已经开始接收写入。此时一句“失败就回滚”可能让用户丢数据。Ori-Kata 要保留的是先确认结果、再决定如何恢复的判断；至于从哪里查状态，由项目自己说明。

**十二个可复用 Skill，两个隔离样例，二十一组行为对照。** [查看回放结果与边界](docs/replay.md)。

[回放场景](docs/scenarios.md) · [参考项目与取舍](docs/research/baseline.md)

## 从这里开始

- **给项目接入**：阅读[接入指南](docs/adoption.md)，按依赖选用（[最小集合](docs/adoption.md#最小移植集合)），无需在线读规则：[任务管理](.agents/skills/task-management/SKILL.md)、[代码评审](.agents/skills/code-review/SKILL.md)、[临时资源收尾](.agents/skills/task-cleanup/SKILL.md)、[主动简化](.agents/skills/find-simplifications/SKILL.md)、[范围判断](.agents/skills/review-scope/SKILL.md)、[决策维护](.agents/skills/decision-care/SKILL.md)、[行为验证](.agents/skills/verify-change/SKILL.md)、[发布安全](.agents/skills/publication-safety/SKILL.md)、[交付核对](.agents/skills/delivery-check/SKILL.md)。
- **选型、故障与界面**：[架构设计](.agents/skills/architecture-design/SKILL.md)比较复用和自研；[生产就绪](.agents/skills/production-readiness/SKILL.md)核对错误能否定位、制品能否运行和恢复；[前端工程](.agents/skills/frontend-engineering/SKILL.md)沿真实操作验证状态和交互。[按风险选用](docs/adoption.md#按风险选用专项判断)。
- **重构与退役**：按[新目标重建受影响模块](docs/adoption.md#重大变更从新目标出发)，查清仍需履行的契约，验证旧实现确实退出。
- **防止发错仓库**：用[发布预检](docs/publication.md)比对独立批准的仓库 ID、归属、可见性和目标分支。检查提交历史中的已删内容；只读，不推送。
- **准备迁移**：根据[流程账本](docs/research/preservation.md)核对旧入口、触发条件、例外及责任方。这是维护者的研究资料，接入项目不用复制。
- **验证判断**：在仓库根目录用 Python 3.10+ 和 Git 2.28+ 运行下面的命令。只使用标准库、合成数据和临时本地仓库。

```sh
python3 -m ori_kata.references
python3 -m ori_kata
python3 -m unittest discover -s tests -v
```

第一条离线检查仓内引用与 Skill 依赖；第二条跑两个样例；第三条还会故意破坏部分判断，检验错误能否被发现。执行器只验证可观察的规则样例，不解析自然语言来判断助手是否合规，也不连接真实审批或发布服务。

## 什么放在哪里

| 问题 | 维护位置 |
| --- | --- |
| 进入一个项目先看什么，什么事不能越权？ | 项目入口 `AGENTS.md` |
| 哪些条件触发什么步骤，什么时候应跳过或停止？ | 可复用的 Skill |
| 现在怎么构建、测试、发布？ | 项目的 README 和文档 |
| 为什么选这条路，什么条件下值得重选？ | 决策记录 Notes |
| 本次要解决什么，实际验证到了哪一步？ | 任务单与变更评审 |
| 哪些条件可以由程序可靠判断？ | 检查脚本与 CI |

## 怎样判断改造有效

选一条已有规则，找出它防过的具体故障。用同一组输入在改造前后各跑一次，比较可观察结果，不比较提示词长短。

- **通用规则**：审批与验证结果必须对应这次要合并的内容。
- **项目约束**：哪些测试必须跑，哪个产物才能用于发布。
- **平台操作**：如何获取最新提交、审批状态和检查结果。

如果新规则让过期的审批继续生效，或者要求改一个错别字也申请架构审批，两种都算退步。
