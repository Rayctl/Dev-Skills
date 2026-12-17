# Dev-Skills

面向 Java 后端开发的六个 Codex Skills，覆盖业务理解、设计与实现、变更审查、Git 协作、个人发布准备和工程经验复盘。可独立使用，也可以配合使用。

## 目录导航

| 目录 | 用途 |
| --- | --- |
| [skills/](skills/) | 每个 Skill 独立维护，包含使用说明、执行入口和按需加载的资源 |
| [tools/](tools/) | 仓库共用的安装、目录比对和校验工具，工具测试放在 `tools/tests/` |
| [evals/](evals/README.md) | 跨 Skill 对照评测，包含固定案例、评分标准、隔离材料准备脚本和[历史记录](evals/archive/) |
| [.github/workflows/](.github/workflows/validate.yml) | GitHub Actions 在推送、PR 和手动运行时执行的检查 |

只想使用某个 Skill 时，按下方表格打开对应说明即可。仓库里的 `skills/<名称>/` 安装后仍是 `~/.codex/skills/<名称>/`。

## 该用哪个 Skill

| 当前要做的事 | 调用入口 | 负责什么 |
| --- | --- | --- |
| 理解 PRD、梳理业务、确认关键决定 | [`$prd-business-understanding`](skills/prd-business-understanding/README.md) | 定位原文依据，区分需求、现状、方案和未决事项，解释改动与业务的关系 |
| 分析、规划、实现或审查具体 Java 代码 | [`$java-code-design-and-development`](skills/java-code-design-and-development/README.md) | 检查依据、行为、可维护性、注释、排障和验证 |
| 验收最终改动、检查兼容性或排查升级回归 | [`$code-change-review`](skills/code-change-review/README.md) | 对照需求和修改前行为，检查实际差异与验证证据 |
| 开始 Git 仓库开发，或进行提交、集成和推送 | [`$git-safe-collaboration`](skills/git-safe-collaboration/README.md) | 确认开发目标与基线，保护已有修改和提交来源，核验操作目标 |
| 开发时记录发布依赖、上线前按版本跨仓库核对 | [`$release-preparation`](skills/release-preparation/README.md) | 将个人改动整理成可勾选的发布清单，先列可复制的 Apollo 配置和增量 SQL，再列依赖提醒 |
| 沉淀工程经验、查找相似判断或练习复盘 | [`$engineering-knowledge`](skills/engineering-knowledge/README.md) | 从指定材料提取可迁移的判断。可分别开启自动整理和[定时备份至 GitHub 私库](skills/engineering-knowledge/README.md#定时备份)，当前为 1.0.0-rc.2 试运行候选版 |

## Java Skill 的六类能力

| 检查方向 | 你可以期待它关注的问题 |
| --- | --- |
| **改动依据** | 是否理解上下文，是否把猜测或偏好当成业务要求 |
| **业务行为** | 数据、状态、默认值、失败和兼容行为是否一致 |
| **理解与维护** | 名称、方法、参数和结构是否容易读懂、修改 |
| **有效注释** | 是否说明必要原因与约束，是否与当前逻辑一致 |
| **失败与排障** | 用户能否理解错误，开发能否凭记录定位问题 |
| **执行可靠性与验证** | 事务、资源、缓存、重试等是否可靠，验证结论是否有证据 |

六类能力保留在一个 Java Skill 中，详细规则按需读取。它们不是六个必跑流程，也不代表每项都由脚本自动检查。

已确认的业务契约、正确性和验证真实性必须满足；方法拆分、三元表达式和类型放置需要结合实际权衡；标点、空行、大括号和集合后缀作为可选偏好，按项目或用户的明确选择使用。另一种合理写法本身不构成缺陷。

Java Skill 的阶段流程、例子与完整规则索引见 [使用说明](skills/java-code-design-and-development/README.md)。

## 怎样配合工作

1. **PRD 驱动的任务**先明确业务协作方式，复用已确认的需求和决定；非 PRD 任务无需经过这一步。
2. **进入 Git 仓库的实质代码规划或修改前**，由 Git Skill 确认开发目标与基线，再应用语言规则。普通解释和固定提交的只读分析使用相应边界，不机械启动开发检查。
3. **Java 规划与实现中**，核对需求要求改变什么、代码实际改变什么、依据是否足够、验证能否发现错误假设。复杂流程按阶段检查，简单任务保持局部。分析和审查默认只读，不自动变成重构。
4. **交付前**对行为敏感的改动，用代码变更审查 Skill 或项目等价流程从需求查遗漏、从代码查额外变化；独立核对依据和相关反例，不能因测试通过就接受实现者的业务假设。保留已批准变化及必要的兼容检查，简单修改保持局部。正式审批、提交和发布继续遵循项目流程。
5. **发布前**按版本号或指定分支核对个人发布清单。先确认本机仓库范围、Git 身份和输出目录。只整理事项，不发布配置、执行 SQL 或部署应用。
6. **收到运行反馈时**区分现象与已证实原因，限定修复范围，补充有价值的回归验证。

按任务选择需要的步骤。Git 的开发分支、比较目标、集成目标与推送目标分别核实。检查通过不自动授权提交、推送或历史改写，具体行为以 [Git Skill](skills/git-safe-collaboration/SKILL.md) 为准。

方案先核实现有能力缺口，再决定是否增加开关、订阅或包装。配置与数据改动用具体案例追到保存、回读及最终消费；需求交接保留本期范围、已批准预留和未接通环节。验证区分实际版本与环境、最终结果与中间产物、业务验收与诊断指标。Java 与 PRD Skill 保留各自规则，代码变更审查负责最终核对，详细规则按需读取。

## 环境与许可

脚本支持 Python 3.10 及以上版本，需要 Git。Windows 示例使用 `py -3`；macOS/Linux 使用 `python3` 并将路径分隔符改为 `/`。维护测试额外安装 `python -m pip install -r requirements-dev.txt`。CI 覆盖 Python 3.10/3.14 和 Windows/Linux。提交 `42bddd6` 的 [四组检查已通过](https://github.com/Rayctl/Dev-Skills/actions/runs/48027953678)；后续提交请查看 [最新 CI 状态](https://github.com/Rayctl/Dev-Skills/actions)，历史通过不代表当前未提交内容已经通过云端验证。

主仓库由 Rayctl 维护，暂不接受外部贡献。允许下载、安装和使用，不授权重新分发或发布修改版；完整范围见 [使用许可](LICENSE)。这不是开放源代码许可证。使用者可以向 Agent 提供仓库地址，请其读取 README、选择需要的 Skill 并安装。

## 安装与调用

```bash
git clone https://github.com/Rayctl/Dev-Skills.git
cd Dev-Skills
```

按需选择 Skill，依照各自 README 安装到 `~/.codex/skills`。例如在 PowerShell 中安装 Java Skill：

```powershell
py -3 tools/install_skill.py --skill java-code-design-and-development --destination "$env:USERPROFILE\.codex\skills\java-code-design-and-development"
```

显式调用示例：

```text
使用 $prd-business-understanding 和我一起梳理这份 PRD
使用 $java-code-design-and-development 分析这个方法，先不要修改
使用 $code-change-review 验收本次改动，检查是否影响应当保留的旧行为
使用 $git-safe-collaboration 核对这次推送的目标和提交
使用 $release-preparation 整理我在 1218 版本需要发布的配置和 DDL
使用 $engineering-knowledge 从指定的笔记库里查找与本次排障相关的经验，说明适用条件和反例
```

安装脚本只写入不存在的新目录，保留运行资源、README 和许可；测试、评测及缓存不安装。维护链接指向上游说明，运行引用保持本地。已有安装不会被覆盖：更新时先安装到新的临时目录，对比版本及个人修改，再决定替换；不要直接删除旧安装。源码维护副本仍可包含完整测试目录。

安装后请 Agent 核验：所选目录存在 `SKILL.md`；显式调用能读取该文件；相关脚本可以运行。Git Skill 保持显式调用模式，若希望编码前自动检查，需要按 [Git 安装说明](skills/git-safe-collaboration/README.md#安装与全局规则) 配置用户级 `AGENTS.md`，再用一次只读检查确认接入，不要把“文件已复制”当作自动触发已生效。安装本身不授权更新业务仓库、修改全局规则或推送。

需要固定版本时，在安装前 `git checkout <commit-sha>`；更新时重新核对版本及本地修改。评测与测试文件留在仓库供维护，不应在普通任务中主动读取。

各 Skill 的 `agents/openai.yaml` 声明调用策略。需要稳定触发时，可在自己的 `AGENTS.md` 配置相应入口和适用范围；详细规则留在 Skill 中，避免多处复制。

## 本地项目提示

Java Skill 支持可选的 `.codex/project-guidance.md`，保存稳定的日志入口、工具查找线索和验证提示。它按章节核实，只是参考，不缓存类清单、调用关系、依赖版本或方法配方。

创建和刷新需要授权，通过 Git 本地排除保存，不修改仓库 `.gitignore`。当前证据和正式规则优先，不能因核实一个章节就把整份提示标为最新。详见 [项目提示规则](skills/java-code-design-and-development/references/project-guidance.md)。

## 检查结果怎样理解

- **单元测试**验证脚本的已覆盖行为。
- **Skill 与语义场景结构校验**验证文件格式和结构，不证明模型做出了正确判断。
- **语义评测**需要查看实际输出，判断是否符合业务证据和规则，并允许合理替代方案。
- **Java 样式检查器**默认仅输出说明覆盖候选，风格规则需显式选择；结果为 `ADVISORY` 提示，退出码 `0` 仍可能包含候选项；显式 `--enforce-rule` 命中才阻断。旧全规则门禁可用 `--enforce-rule all`，详见 [检查器说明](skills/java-code-design-and-development/references/checker.md)。

检查结果应说明实际覆盖范围和缺口。测试数量、干净工作区或一次检查通过，都不能单独证明需求已经正确完成。

## 仓库如何维护

在 `skills/` 下按名称建目录。安装器和校验器会自动发现各 Skill。每个目录需提供 `SKILL.md`、`README.md` 和 `agents/openai.yaml`，其他目录按需添加。

- `references/` 保存详细规则，`scripts/` 只放执行任务需要的脚本，`assets/` 放运行资源。
- `tests/` 用单元测试验证脚本。单个 Skill 的 `evals/` 保存语义场景及其校验器，跨 Skill 的对照材料统一放在仓库根目录的 [evals/](evals/README.md)。
- 比对两个同类副本时运行 `python tools/verify_skill_installation.py --source <参考目录> --target <待检查目录>`。检查精简安装时，用同版本安装脚本生成临时参考目录，避免把有意排除的测试和案例当作缺失文件。

新增规则先明确问题、适用范围、例外和验证方式；优先归入已有能力并合并重复。个人偏好不提升为通用缺陷，项目特例不扩散为所有 Java 仓库的要求。独立业务目标或明显不同的权限流程，才是考虑新增顶层 Skill 的依据。

## 维护与对照评测

先运行 `python -m pip install -r requirements-dev.txt`，再运行 `python tools/validate_repository.py` 检查结构、引用、评测记录完整性和仓库说明；仓库工具测试运行 `python -B -m unittest discover -s tools/tests`。各 Skill 的测试命令见 [CI 配置](.github/workflows/validate.yml)。小规模固定案例、隔离运行方法与结果限制见 [对照评测](evals/README.md)。保留已有案例库，不用案例数量代替真实执行记录。

评测分别记录脚本回归、模型输出和未执行范围。实际开发增益仍在验证，不能由案例数量或 CI 通过推导。引用按完整相关章节加载，读取量应通过执行记录核对，不把所有文件的总字节数当作单次 Token。
