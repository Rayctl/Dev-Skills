# Java 代码设计与开发

`$java-code-design-and-development` 帮助 AI 在理解具体 Java 代码、制定方案、编码和审查时，保持行为正确、代码清楚、验证可信。它使用一个入口，按当前问题读取详细规则。

## 它检查什么

| 六类能力 | 主要检查 | 典型例子 | 详细规则 |
| --- | --- | --- | --- |
| **改动依据** | 需求、当前事实、相关上下文和假设是否分清 | 没看调用方就改字段，或凭空增加默认值和限制 | [上下文与证据](references/evidence-and-verification.md) |
| **业务行为** | 输入到输出的含义、状态和边界是否一致 | 转换丢字段、重复键任意取值、新旧数据含义混用 | [契约与生命周期](references/contracts-and-lifecycles.md) |
| **理解与维护** | 名称、方法、参数和结构是否便于阅读与修改 | 布尔参数靠位置猜，短包装隐藏关键信息，共享规则散落多处 | [方法设计](references/method-design.md)、[命名](references/naming.md)、[控制流](references/control-flow.md) |
| **有效注释** | 是否补充必要信息，并与当前行为一致 | 复杂阶段缺少原因，注释复述代码，旧注释与新逻辑冲突 | [注释与 JavaDoc](references/comments-and-javadoc.md) |
| **失败与排障** | 异常是否可理解，记录是否足以定位问题 | 错误原因与恢复建议不符，第三方详情丢失，日志无法关联请求 | [异常沟通](references/exception-communication.md)、[远程调用](references/remote-calls.md) |
| **执行可靠性与验证** | 执行顺序、资源归属和验证结论是否可信 | 重试重复写入、资源未关闭、Mock 测试被当成真实链路验证 | [契约与生命周期](references/contracts-and-lifecycles.md)、[验证依据](references/evidence-and-verification.md) |

这些是检查方向，不是六个独立流程。一个异常分支可能同时涉及业务行为、注释、日志和验证，应结合起来判断。简单修改只读取相关细则。

## 哪些必须满足，哪些可以选择

| 性质 | 处理方式 | 例子 |
| --- | --- | --- |
| **必须满足的要求** | 根据已确认契约和实际影响识别问题 | 不擅自改变业务含义；不丢失必要的错误原因；正确管理事务和资源；如实报告验证 |
| **需要权衡的判断** | 比较完整写法和维护成本，允许多种合理方案 | 是否抽方法、集中异常文案、保留嵌套类型或使用三元表达式 |
| **可覆盖的偏好** | 按项目或用户的明确选择使用 | 注释句号、方法空行、大括号、集合后缀和换行习惯 |

用户明确要求和正式项目规则优先；源码中的常见写法是参考，不自动成为强制规范。可选偏好不作为缺陷；违反当前适用的风格要求时最高按 P3，行为、数据、诊断和生命周期问题按实际影响分级。

例如，三个明显的必要字段判空不必补“校验参数”；`String name = user == null ? null : user.getName();` 可以保留。短异常工厂若维护一个真实共享的错误契约，也可以保留。判断依据是缺少什么信息、是否容易误用、是否增加维护成本。

同样准确时优先使用团队熟悉的词；必要的领域术语可保留。业务异常原因与有效恢复动作必须对应。项目已确认全量业务报文时遵循其约定，凭据原值的记录范围另行确认，不能仅凭“全量”推导授权。

## 在开发过程中怎样使用

| 阶段 | 应做的检查与交接 |
| --- | --- |
| 理解需求 | 确认目标、允许改变的行为、代表性输入与预期结果，查证重要假设 |
| 制定方案 | 比较职责、数据和失败路径、复用机会及成本，提前说明如何验证 |
| 编码过程 | 简单修改做局部预检和最终检查；复杂流程在有意义的阶段交接时核对 |
| 测试与审查 | 按已确认需求验证正常、边界、失败和兼容行为，说明 Mock 和环境限制 |
| 交付准备 | 涉及配置、数据格式、API 或事件时，检查必要的迁移、版本共存、发布顺序和回退兼容条件 |
| 反馈与维护 | 区分现象、可能路径和已证实原因，限定修复范围，并补充有价值的回归验证 |

阶段可以重叠或反复，不要求每个任务生成完整文档。普通改名不会启动发布方案、性能测试或安全审计。数据量、查询次数、权限和敏感信息等，只在改动实际涉及时按项目依据检查，不编造通用指标。

新增开关、重试、追踪编号或订阅前，先说明现有链路缺少什么。涉及配置状态时，用一个例子核对编辑、保存、重开和执行；替换序列化等工具时，分别判断业务值、结构、文本和异常行为，不能凭少量样例认定完全等价。

错误文案应保留完整、稳定的失败原因，方便从报错找到代码。例如，用“字段类型与配置要求不一致；字段: …；实际类型: …；要求类型: …”，不要把主要原因拆到调用方、辅助方法和多个动态值之间。`ILLEGAL_ARGUMENT` 或 traceId 不能代替具体定位。允许参数插值、共享错误目录和国际化模板；检查时从一条代表性报错找到模板及对应失败分支，不要求整条动态报错原样出现在源码中。细则见 [异常沟通](references/exception-communication.md#keep-failure-reasons-searchable)。

验证结论对应实际版本、最终消费者和环境。中间文件合法不代表最终响应合法，Agent 自述不等于执行记录。排除失败后通过的定向测试应说明排除项及依据，不能称为完整测试通过；用于排查的逐字对比也不自动成为业务验收要求。

规划、分析和审查默认只读；修改需要任务授权。明确点名的既有方法、类或有限模块，即使没有 diff，也可以检查。实现和 diff 审查限于当前任务变更或选定对比；周边代码用于理解，不扩大为历史代码整改。

完整流程与交接边界见 [任务模式](references/task-modes.md)。PRD 理解、Git 操作和实际发布审批各有自己的流程；Java Skill 使用已确认的决定，检查其代码影响。识别交付风险不等于获准执行发布。

完成时简要说明本次相关检查、实际验证和重要缺口，例如“检查了命名、异常和远程日志；接口测试通过，生产日志可用性尚未验证”。不要求每次输出六栏清单。

## 核对需求与实际行为

涉及业务行为时，在编码前、关键阶段和最终检查时回答四个问题：需求要求改变什么，代码实际改变了什么，依据能否支持这个判断，验证能否发现实现假设有误。既从需求检查有没有漏实现，也从代码检查有没有额外改变行为。新功能同样需要遵循调用方和协作组件的契约。

例如，查询为空不一定可以返回默认值，写入超时不代表写入没有发生，捕获异常不代表操作成功，提前执行写入可能使校验失败留下数据。字段名、旧代码和新测试都是查证线索，不能单独证明业务决定正确。这些写法有明确契约和保证时可以采用，并非一律禁止。

简单修改做局部核对，不强制填表。已有证据和用户决定足够时正常继续；只有剩余歧义会实质改变业务行为时才询问，并暂停受影响部分。已经批准的改动不重复审批，必要保护不因为文档没提到就删除。

例如，增加批量导出不代表可以让旧单条导出突然丢字段，或让原配置无法原样保存。要核对具体旧输入、保存和执行结果。旧测试失败时先区分回归、已批准变化和错误的测试数据，再决定是否修改断言。已经明确批准修复的旧行为按新契约验证，不要求所有新旧输出相同。

交付时简要说明重要行为差异、依据和实际验证。行为敏感的验收使用已安装的 `$code-change-review` 或项目等价流程；Java 质量细则仍由本 Skill 维护。简单改名、注释调整保持局部检查。未安装审查 Skill 时仍完成同样的行为核对，并如实说明自查范围。

## 调用与安装

在已安装后，可直接请求：

```text
使用 $java-code-design-and-development 分析这个 Java 方法的行为和可改进点，先不要修改
使用 $java-code-design-and-development 按已确认方案实现，并验证相关行为
使用 $java-code-design-and-development 审查这次 Java diff
```

`agents/openai.yaml` 允许隐式调用。需要稳定加载时，可在自己的 `AGENTS.md` 明确要求：在规划、分析、修改或审查具体 Java 后端代码时读取本 Skill，并按触发条件读取引用。通用 Java 问答和无关文档任务不触发。

在克隆后的仓库根目录安装到新目录：

```powershell
git clone https://github.com/Rayctl/Dev-Skills.git
cd Dev-Skills
py -3 tools/install_skill.py --skill java-code-design-and-development --destination "$env:USERPROFILE/.codex/skills/java-code-design-and-development"
```

安装入口是 `~/.codex/skills/java-code-design-and-development/SKILL.md`。Git Bash 可在仓库根目录使用 `python3 tools/install_skill.py --skill java-code-design-and-development --destination "$HOME/.codex/skills/java-code-design-and-development"`。

## 本地项目提示

可选的 `.codex/project-guidance.md` 保存稳定的日志入口、工具查找线索、验证入口和偏好。它只是参考，不保存类清单、调用关系、依赖版本或方法配方；使用时以当前证据为准。

只读取当前任务相关章节。实现任务涉及相关设施且文件缺失时询问一次，拒绝后继续正常检查；普通改名、注释和局部判断不询问初始化。创建或刷新需授权，通过 Git 本地排除保存，不修改仓库 `.gitignore`；已跟踪文件不能当作纯本地文件。

章节各自记录核实基线，不能因更新一节就把全部提示标为最新。Git 基线复用、失效检查、未提交基础设施及已有文件缺少章节的处理，统一以 [项目提示规则](references/project-guidance.md) 为准。

## 自动检查能证明什么

Python 检查器支持六类固定模式（默认只启用后三种说明候选）：注释句号、方法空行、缺少大括号，以及 catch、入口判断组、复杂方法可能缺少说明的结构。后三类只能提醒进一步阅读，不能证明注释必须存在或写得正确。

默认 `--profile review` 只报告 catch、guard 和复杂方法的说明候选，不检查句号、方法空行或大括号。`--profile personal` 显式开启全部原有风格候选，`--include-rule RULE_ID` 单独加入某项提示。候选为 `ADVISORY`；退出码 `0` 仍可能有候选项。仅显式选择的规则命中才返回 `1`，参数、输入或环境错误返回 `2`。`--enforce-rule RULE_ID` 会启用并阻断该规则；`--enforce-rule all` 仅用于明确采用全部旧规则的兼容门禁，不是通用的严格模式。不要为消除提示改写符合项目规范的代码。

检查器命令行的标准输出、错误输出统一使用 UTF-8，包括重定向到文件或管道时；捕获输出的工具也应按 UTF-8 解码，避免 Windows 默认编码无法显示中文路径、注释或特殊字符。

```powershell
# 当前暂存、未暂存和未跟踪 Java 变更
py -3 ".\skills\java-code-design-and-development\scripts\check_java_backend_style.py" --changed --repo "C:\path\to\repo"

# 项目明确要求大括号时，只将该规则作为阻断项
py -3 ".\skills\java-code-design-and-development\scripts\check_java_backend_style.py" --changed --repo "C:\path\to\repo" --enforce-rule STYLE-BRACE-001

# 指定对比基线或行范围
py -3 ".\skills\java-code-design-and-development\scripts\check_java_backend_style.py" --changed --base origin/main --repo "C:\path\to\repo"
py -3 ".\skills\java-code-design-and-development\scripts\check_java_backend_style.py" --line-range "C:\path\to\Example.java:20-80"
```

完整参数、范围和规则编号见 [检查器说明](references/checker.md)。脚本通过不代表业务正确，AI 语义检查也需要实际代码、契约和测试证据。

## 详细规则在哪里

以下文件是细则的权威位置，README 负责解释能力和导航。先查看章节标题，读取与当前判断相关的完整章节及例外；不因修改一个方法就默认读取整份方法设计文件，也不规定复杂任务最多只能读两份。已读章节在范围不变时复用。三个较长引用提供 Section Lookup 目录，例子与详细约束按章节查阅：

| 文件 | 负责内容 |
| --- | --- |
| [task-modes.md](references/task-modes.md) | 任务模式、读写范围、生命周期交接 |
| [evidence-and-verification.md](references/evidence-and-verification.md) | 上下文、验收依据、质量要求、诊断证据、最终回读 |
| [contracts-and-lifecycles.md](references/contracts-and-lifecycles.md) | 数据契约、事务、缓存、重试、补偿、锁、资源 |
| [method-design.md](references/method-design.md) | 方法、常量、参数、回调、类型及维护成本 |
| [naming.md](references/naming.md) | 职责命名、通俗词、集合、状态、枚举 |
| [control-flow.md](references/control-flow.md) | 分支、循环、三元表达式、大括号和换行 |
| [comments-and-javadoc.md](references/comments-and-javadoc.md) | 注释内容、位置、更新和格式 |
| [exception-communication.md](references/exception-communication.md) | 原因、错误分类、恢复动作、用户提示和内部诊断 |
| [remote-calls.md](references/remote-calls.md) | 第三方日志、错误保留、映射、超时与重试 |
| [structure-choice.md](references/structure-choice.md) | 有实际收益时的结构建议；纯审查不主动启动 |
| [project-guidance.md](references/project-guidance.md) | 本地提示的发现、授权、基线和失效处理 |
| [checker.md](references/checker.md) | 检查器范围、提示与阻断、能力边界 |

规则参考 Clean Code 作者公开文章、《程序员修炼之道》公开节选、Fowler 重构目录及相关官方文档，出处放在对应引用中。它们提供判断方法，不把书名、方法行数或个人习惯当成通用结论。

## 验证与维护

在仓库根目录执行：

```powershell
py -3 -m unittest discover -s ".\skills\java-code-design-and-development\tests" -p "test_*.py"
py -3 "$env:USERPROFILE\.codex\skills\.system\skill-creator\scripts\quick_validate.py" ".\skills\java-code-design-and-development"
py -3 ".\skills\java-code-design-and-development\evals\validate_semantic_evals.py"

# 用同版本的全新安装比对现有运行副本
$reference = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
py -3 tools/install_skill.py --skill java-code-design-and-development --destination "$reference"
py -3 ".\tools\verify_skill_installation.py" --source "$reference" --target "$env:USERPROFILE\.codex\skills\java-code-design-and-development"
```

单元测试验证脚本行为；`quick_validate.py` 和语义场景 JSON 校验验证结构；安装比对验证文件清单及 SHA-256 一致。它们都不能代替独立模型行为评测。用 [语义场景](evals/semantic-cases.json) 和 [评测模板](evals/forward-evaluation-template.md) 记录实际决策、证据、加载引用和成本，具体方式见 [评测说明](evals/README.md)。

后续新增规则先归入现有能力，说明解决的问题、允许的例外和验证方法。细则只在对应引用维护，重复规则合并；只有出现独立任务和不同权限边界时，再考虑拆出顶层 Skill。

安装命令在克隆后的仓库根目录运行，只接受尚不存在的目标目录。运行安装排除测试和评测材料；维护这些材料时使用仓库副本。已有安装请先安装到临时目录，核对差异和个人修改后再替换。
