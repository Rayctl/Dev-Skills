# 个人工程观察者 · engineering-knowledge

把一次排障、一次设计取舍或一次判断修正，整理成下次能用的工程经验。你可以在 Codex 里提问、在 Obsidian 里沿着链接阅读，也可以只用文本编辑器查看笔记。

**1.0.0-rc.1 · 1.0 试运行候选版**　建议先做一次[离线演练](#离线演练)，再按[试运行与验收](#试运行与验收)验证真实工作流。本文的源码命令从 Dev-Skills 仓库根目录运行，示例使用 PowerShell 7。

[安装与初始化](#安装与初始化) · [日常使用](#日常使用) · [后台观察](#后台观察) · [设计与目录](#设计与目录) · [日志与排障](#日志与排障) · [迁移与停用](#迁移与停用)

## 可以配合什么使用

| 组件 | 什么时候需要 | 负责的事情 |
|---|---|---|
| Python 3.10+ | 运行脚本时必需 | 用标准库维护待办、索引和运行记录。无需安装额外 Python 包、SQLite 服务或向量数据库 |
| Codex + 本 Skill | 希望 AI 整理材料、比较观点或带你复盘 | 根据规则读取获准材料，判断是否值得记录，写入和修订 Markdown |
| Obsidian | 想用图形界面阅读时 | 打开笔记库，浏览内部链接、反向链接和局部关系图 |
| Codex Stop Hook | 想自动发现有更新的会话时 | 每轮结束后为指定目录中的会话登记一个待办 |
| Codex 定时任务或其他获准的执行器 | 想定期处理待办时 | 定时在观察范围外处理获准的待办，运行环境要能访问本地会话文件与笔记库 |
| Git 或其他备份工具 | 希望保留历史或换设备时 | 独立管理允许同步的笔记与附件。本包不创建远端、不执行提交或推送 |

**自动化边界**　包中包含 Codex 本机轮次读取器。默认禁用，只有指定观察目录和 sessions 目录后才能读取新登记的轮次。提取判断由授权的独立 Agent 完成。安装包不会修改用户级 Hook、创建日程或推送 Git。没有本机来源时，主动整理当前材料、检索和复盘仍然可用。

## 离线演练

只需 Python 3.10+。从源码仓库运行以下命令，无需安装 Skill 或提供真实会话。

```powershell
python -B -X utf8 .\skills\engineering-knowledge\evals\workflow.py
```

脚本在临时目录中登记四轮合成事件，演练写入、排除敏感材料、去重和跳过常规操作，再验证检索、重放和积压。预期 `notes: 1`、`pending: 0`、`recall: 1`、`canary_leaks: 0`。结束后自动清理。`evals/` 和 `tests/` 仅在源码仓库提供。

要阅读自己的笔记，完成下方初始化后，在 [Obsidian 仓库管理界面](https://obsidian.md/help/manage-vaults) 选择「打开本地仓库」，打开 `$vault` 对应的文件夹。用 `[[笔记标题]]` 连接已有笔记，在反向链接面板查看关联。

## 安装与初始化

这两步各做一次。**安装**让 Codex 找到规则。**初始化**把本机脚本连接到一份指定的笔记库。只测试本地检索时可以跳过安装。

### 1. 让 Codex 发现 Skill

首次安装可使用仓库自带的安装器。若已有同名 Skill，请复用现有目录，先在临时目录比对版本和个人修改。安装器拒绝覆盖已有目录。

```powershell
$skill = Join-Path $HOME '.codex\skills\engineering-knowledge'
python -B -X utf8 tools/install_skill.py --skill engineering-knowledge --destination $skill
Test-Path -LiteralPath (Join-Path $skill 'SKILL.md')
```

确认安装器返回 `INSTALLED`，最后一行返回 `True`。在 Codex 的 Skill 选择器中查找 `engineering-knowledge`，必要时重启 Codex。其他目录选择见 [Codex Skills 文档](https://developers.openai.com/codex/skills)。请只保留一个生效的安装副本。

### 2. 一条命令初始化

| 名称 | PowerShell 变量 | 内容与限制 |
|---|---|---|
| 笔记库 VAULT | `$vault` | Obsidian 打开的目录，setup 会为新库创建 `经验/`，也可使用已有个人库 |
| 运行目录 ROOT | `$run` | 空的本地专用目录，置于 Git、Obsidian 库外。运行目录和笔记库都需要支持硬链接的卷，例如 NTFS |
| 观察目录 SCOPE | `$scope` | 可选。精确匹配 Stop 事件的工作目录，子目录不自动加入 |
| 会话目录 SESSIONS | `$sessions` | 后台读取需要已有的本机 Codex sessions 目录。仅授权其中与范围、待办匹配的文本轮次 |

这些目录不能互相嵌套。使用真实路径，避免符号链接和目录联接。

以下示例使用新的个人库、独立运行目录和空的练习项目。接入已有笔记库时修改 `$vault`。如果安装在其他位置，请同步修改 `$skill`。所有路径均使用绝对路径。

```powershell
$skill = Join-Path $HOME '.codex\skills\engineering-knowledge'
$tool = (Resolve-Path (Join-Path $skill 'scripts\observer.py')).Path
$vault = Join-Path $HOME 'Documents\Personal-Knowledge'
$run = Join-Path $env:LOCALAPPDATA 'EngineeringObserver'
$scope = Join-Path $env:LOCALAPPDATA 'ObserverPractice'
New-Item -ItemType Directory -Force -Path $scope | Out-Null
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$sessions = Join-Path $codexHome 'sessions'
$hooks = Join-Path $codexHome 'hooks.json'
python -B -X utf8 $tool setup $run $vault --scope $scope --sessions $sessions
python -B -X utf8 $tool status $run
```

**只用手动模式**时直接执行 `python -B -X utf8 $tool setup $run $vault`。没有本机会话目录也可以使用。只传 --scope 会登记待办但无法取回正文，适合排查事件，不建议长期这样运行。

**自动模式**预期看到 `source_enabled: true`、`active_scopes: 1`、索引统计、诊断和 hook_config。首次 `UNVERIFIED` 表示还缺少运行证据。setup 只生成配置建议，下一步见[后台观察](#后台观察)。多个目录用多个 --scope。工作目录应当明确允许将所选轮次交给后台模型处理，业务项目要先核对资料使用权限。

不要重复 setup。重新打开终端时恢复路径变量即可。调整观察范围先暂停 Hook 和整理任务，核对待办，再修改 ROOT/config.json 的 scopes 数组。撤销授权会让该范围中的旧待办变为 unavailable。用 status 核对可用范围，再恢复。

### 3. 告诉 Codex 用哪个库

可把 ROOT 写在本机后台任务的提示里。经常换会话时，也可在启动 Codex 的环境中设置 `ENGINEERING_KNOWLEDGE_ROOT`，避免将个人路径写入公开 Skill。例如以下写法仅影响当前 PowerShell 及其子进程，已经启动的桌面程序不会自动继承。

```powershell
$env:ENGINEERING_KNOWLEDGE_ROOT = $run
python -B -X utf8 $tool report -
```

只有显式使用 `-` 才会取该变量。未设变量时可以直接告诉 Agent 运行目录，脚本不会搜索磁盘。Hook 命令始终写入真实的运行目录绝对路径。

## 日常使用

在已经指定运行目录和笔记库的会话中，任选一个入口。

| 想做的事 | 可以直接对 Codex 说 |
|---|---|
| 沉淀当前任务 | 用 `$engineering-knowledge` 只整理本轮已经验证的结论，检查是否与旧笔记重复。无需记录常规操作。 |
| 找相似经验 | 用 `$engineering-knowledge` 查找库存超卖与幂等控制的关联，给我适用条件和可能的反例。 |
| 周期复盘 | 用 `$engineering-knowledge` 从最近两周的判断修正里选一个，换个业务场景考我，等我回答再提示。 |
| 练习表达 | 用 `$engineering-knowledge` 模拟没听过背景的同事。先复述你听到的方案，再追问一个会影响决策的问题。 |
| 检查运行 | 用 `$engineering-knowledge` 看看还有多少待办，最近哪些阶段失败过。不要显示对话原文。 |

### 一篇经验如何保存

以“两个不同订单同时购买最后一件商品”为例。将下列内容放在 `经验/按订单加锁能否防止超卖.md`。这是演示数据，写入真实库时替换成自己的证据。

```markdown
---
status: 已观察
---

# 按订单加锁能否防止超卖

## 当前判断

按订单编号加锁只能限制同一订单的并发操作。不同订单竞争同一件库存时，还要验证共享资源的扣减条件。

## 证据与边界

在隔离演练中，两个不同订单均扣减成功，库存变成负数。条件更新是候选方案，尚未实测。

## 认知来源与变化

本人原先把请求去重和总量约束混在一起。AI 提醒检查锁的粒度，本人通过实验修正了判断。
```

在 Obsidian 中用 `[[幂等性]]` 引用已存在的笔记。正文里的链接随文件迁移。详见[提取规则](references/notes.md)和[交互复盘](references/review.md)。

### 哪些技术资料可以写入

允许讨论 Bearer token、API Key 等技术概念。真实凭据、私钥、邮箱、本机路径、内网地址不能进入个人笔记。脚本检查显式赋值、疑似认证头等常见模式；未命中规则仍须由整理者核对归属、隐私和证据。

公开引用优先写文档标题或标准号。后台写入只对以下 HTTPS 主机放行简单路径和锚点，不接受账号、密码、端口、查询参数或百分号编码。无联网检查，也不会抓取正文。

- `www.rfc-editor.org`、`datatracker.ietf.org`
- `docs.python.org`、`docs.oracle.com`、`developer.mozilla.org`、`docs.spring.io`
- 示例域名 `example.com`、`example.org`

获准的引用可留在 Markdown，索引不保存链接地址。不明确的 URL 会报告 URL_REVIEW，敏感赋值或邮箱报告 SECRET_OR_EMAIL，本机路径报告 LOCAL_PATH。请移除敏感材料，保留通用判断。已有笔记只检查用于索引的部分，不能通过建索引证明整库都已脱敏。

### 检索怎样工作

索引只覆盖 `经验/` 下的 UTF-8 Markdown。文件名作为标题，显式的“当前判断”或“当前结论”可跨段，遇下个标题或代码块停止。没有当前节时优先用修正节，旧版无节名笔记仍只取首段前 95 字。已否定的结论和历史段落不作为建议。私密数据不能靠截断保护，写入前要做脱敏。

用完整短语、中文相邻双字和英文技术标识符匹配，标题权重大于正文。保留词内的“和”“与”“的”等单字，避免将“饱和度”降为单字“饱”的匹配。返回最多三条，每条标题至多 60 字，摘要至多 95 字。真正命中的语句可能在摘要之后，需要打开对应笔记核对。没有共同字词的同义表达仍可能漏检。两个相似判断是否能合并，要再看证据、边界和版本。

## 后台观察

### 先用合成事件验证

在 Dev-Skills 仓库根目录执行。第一条只需要 Python。第二条可选，要求本机已安装 codex CLI，会在同一会话中执行一次真实的 Codex CLI 新建请求和四次续聊，接收五次 Stop。它使用临时 CODEX_HOME，临时目录中只信任测试命令。模型由本机回环服务返回固定答案，不需要登录，也不读取你的会话。两条命令都不改正式配置。

```powershell
python -B -X utf8 .\skills\engineering-knowledge\evals\workflow.py
python -B -X utf8 .\skills\engineering-knowledge\evals\codex_probe.py
```

第二条预期 `turns: 5`、`resumes: 4`、`stop: OK`、`scoped_read: OK`、`state: WRITE_OBSERVED`、`verified_writes: 1`、`pending: 0`、`unlocated: 0`。探针分别核对奇偶轮的用户输入和最终回复，用第 1、3、5 轮写入一篇固定笔记，核实只剩第 2、4 轮，再将这两轮标为 SKIPPED。因此最后一次 capture 显示 SKIPPED 属于预期。另见[独立 Agent 行为验收](evals/scenarios.md)。

### 试运行与验收

建议仅选一个允许后台处理的项目，先观察 7 个实际工作日。保持一个独立消费者，日志用 normal，首轮暂不开启远端同步。以下是判断是否扩大使用范围的建议，不会自动注册日程或开启观察。

| 阶段 | 检查内容 | 可接受的证据 |
|---|---|---|
| 开始前 | 运行上面的离线演练和本机探针，检查 doctor，再按下一节接入 | 当前 CLI 版本的新建和续聊均成功。没有该版本探测结果时记录为未验证 |
| 首日 | 实际桌面端新建会话、重新打开并续聊，交错运行 3～5 个会话 | 事先记录少量无敏感练习的轮次和预期结果，逐一对照实际入队与来源探测，排除静默漏记 |
| 每次整理后 | 用 report、doctor 查看来源失败、积压、活动计划和最近处理记录 | 新出现的 unlocated、unavailable 和未解释的活动计划为 0。超过静默窗口的有效待办能在下一次正常整理结束后收尾，失败可定位 |
| 试运行结束 | 对照原始判断和抽象后的笔记，抽查重复、修正、隐私与明确排除案例 | 笔记能区分本人实践、他人提示和待验证建议。存在未验证的关键场景时继续试用，不仅凭运行天数认定稳定 |

发现未授权内容、手写笔记被覆盖、重复写入或无法恢复时，先停对应 Hook 和整理任务，保留本机状态并核对原因。silent 只停明细日志。release、discard 和 --legacy 的用户授权依赖执行者遵守规则，脚本不能独立识别操作者身份。首次试点应限制任务可访问的项目和笔记库。

### 接入真实工作流

1. **注册 Stop。** 用 `python -B -X utf8 $tool hook-config $run` 获取本机片段。按 [Codex Hooks 文档](https://developers.openai.com/codex/hooks/) 在获准的用户级 hooks.json 或受信任的项目配置中追加相应的 Stop 项，保留其他钩子，只选一处，并确认信任。Windows PowerShell 命令以 `&` 开头。默认同步、超时 5 秒，仅登记事件，失败时不输出正文或主动阻断开发。短命 CLI 的异步 Hook 在隔离实验中曾漏记，桌面环境也应实际验证。
2. **验证范围。** 在获准的练习项目发一条无敏感信息的请求。用下方命令检查实际入队并探测刚产生的练习轮次。仅测试时可用 --idle 0。拿到多个任务时按 ID 核对，避免随意取第一条。doctor 会在运行目录和经验目录创建并清理临时探测文件，--probe 不输出正文、不签发读取凭据。
3. **安排后台整理。** 在观察范围以外安排一个可访问本机文件的独立 Agent，按需要每日运行一次或两次。使用[定时任务提示及命令参考](references/operations.md)，替换 ROOT。3～5 个开发会话可以并行入队，同一个 ROOT 只启动一个消费者。
4. **验收一次实际运行。** 在练习项目完成一个有明确修正和证据的无敏感任务。静默 30 分钟并等到整理任务实际执行后，核对原始待办消失、笔记内容、检索结果和核实的写入数。再次给出相同证据不应生成第二篇。没有值得记录的经验允许零新增。

```powershell
python -B -X utf8 $tool doctor $run --hooks-file $hooks
python -B -X utf8 $tool pending $run --idle 0
# 只把下面两个变量替换成刚才已核对的练习 ID
$sid = 'SESSION_ID'
$turn = 'TURN_ID'
python -B -X utf8 $tool doctor $run --hooks-file $hooks --probe $sid $turn
python -B -X utf8 $tool report $run
```

| doctor 状态 | 如何判断 |
|---|---|
| MANUAL | 未配置观察范围，本地手动模式 |
| LOCAL_ERROR | Python 或文件系统检查未通过，先核对本机环境 |
| CHECK_REQUIRED | 目录、Hook、索引、读取、积压中的异常记录或最近的处理结果需要排查 |
| UNVERIFIED | 尚未取得完整的执行证据，检查实际入队和独立任务 |
| WRITE_OBSERVED | 观察到过入队、读取、核实写入和索引成功，仍应核查最近时间与成品 |

`hook_config: MATCH` 只核对指定 JSON 中与生成命令匹配的同步项。没有指定文件为 UNCHECKED。实际信任、定时任务是否执行及 Git 同步需要另查。历史成功不保证当下所有链路健康。

### 轮次读取的限制

- **兼容性按实际能力检查。** 在 Windows 的 Codex CLI `0.178.0-alpha.5` 上做过隔离集成验证，未推断更早的最低版本。要求 Stop 提供 session_id、turn_id、cwd 和可用的 transcript_path。官方提示文件格式可能变化，升级宿主后重跑 codex_probe 和练习轮次。
- **本地过滤。** 按固定的 `YYYY/MM/DD/rollout-时间-会话ID.jsonl` 格式定位单个文件，不遍历历史目录。读取器在本机逐行解析该文件，检查会话、工作目录、轮次起止和用户消息，只返回目标轮次的文本输入及最终回答。排除工具输出、推理和其他轮次。不可仅凭 AI 回答认定实验发生。每批最多 20 轮、合计 64000 字符，单行上限 16 MiB。
- **隐私边界。** observer 不把原始对话写入运行目录或日志。read 的标准输出会进入整理 Agent 的上下文，宿主可能保存工具输出。不要把不允许出现在该上下文的项目加入范围。自动模式只看已登记的轮次，不会自动继承未纳入材料的口头排除要求，长期排除请移出 scope。路径白名单和哈希用于减少误读，不是抵御可任意修改本机配置者的隔离沙箱。
- **保留失败。** 没有来源、文件归档、缺少精确边界、输入含不支持的附件或格式改变时保留待办，返回 NO_SOURCE。不要改成读取整段历史。明确不许记录的材料可直接 PRIVACY 排除。

## 设计与目录

### 数据怎样流动

```text
获准工作目录中的 Codex 会话
    └─ Stop → observe → 本地待办（范围摘要、会话与轮次 ID、时间、来源时间戳）
                           ↓ 静默后由独立任务领取
本机 JSONL → read ────→ Agent 根据 Skill 筛选、抽象、查重
                           ├─ prepare → write → VAULT/经验/*.md → Obsidian
                           │                      └─ index → JSONL → search
                           └─ finish → 保存核验结果 → 逐轮回执 → 清理计划

各阶段 → 有限期运行日志 + 累计健康快照 → report / status
笔记库 → 另行授权的备份或 Git 流程 → sync-result 回报结果
```

**为什么分开存放？** Markdown 是长期资产。队列负责记录哪些轮次还没处理，索引可以从笔记重建。把队列和缓存放在库外，换设备时可保留知识关系，又不必把本机路径、待办和日志带入远端。运行时没有数据库服务或常驻进程。

### Skill 目录

```text
engineering-knowledge/
├── README.md                使用与设计说明
├── SKILL.md                 Agent 入口及权限边界
├── agents/openai.yaml       显示名称与默认调用提示
├── references/
│   ├── operations.md        命令参数、Hook 配置、后台任务模板
│   ├── notes.md             沉淀判断、来源归属、抽象及去重
│   └── review.md            复盘、场景迁移与表达训练
├── scripts/
│   ├── observer.py          命令行入口、初始化、配置、中文报告
│   ├── events.py            观察范围、文件队列、去重与回执
│   ├── source.py            定位单个会话，在本机过滤获准轮次
│   ├── changes.py           写入计划、文件变更及重试核验
│   ├── diagnostics.py       环境探测和本机 Hook 片段生成
│   ├── knowledge.py         Markdown 解析、索引重建与检索
│   └── telemetry.py         日志轮换、累计统计、并发写入
├── tests/                   Python 自动化测试
└── evals/                   离线演练、真实 CLI 探测及 Agent 行为验收
```

### 笔记库和运行目录

```text
VAULT/                       可由 Obsidian 打开
├── 首页.md                  可选的人工导航
├── 经验/                    索引范围，允许子目录
│   └── 按订单加锁能否防止超卖.md
└── 附件/                    可选，使用库内相对路径引用

ROOT/                        只留本机，部分文件按需创建
├── config.json              笔记库路径、授权目录、可选来源、日志策略
├── pending/                 每个获准轮次一个 JSON 标记
├── receipts/                以散列命名的回执，防止重复处理
├── access/                  本批已读材料的摘要凭据，确认后清理
├── changes/                 活动计划中的脱敏相对文件名、文件哈希和批次核验结果
├── indexes/knowledge.jsonl  可重建的标题、状态和当前判断正文索引
├── state/health.json        原子覆盖的累计健康快照
├── logs/                    限时限量的 JSONL 明细
└── .telemetry.lock          并发进程更新统计时使用
```

### 关键行为与失败恢复

- **事件去重**　用会话和轮次的组合生成文件名。多个会话可以同时入队，同一轮重复投递只保留一份。回执保留 30 天。只确认实际处理的轮次，计算过程中收到的新消息继续留在队列。
- **分页与失败**　pending 按会话分组，默认每次 10 个。存在 after 时继续翻页，避免前面的失败任务挡住后续任务。OK、SKIPPED、PRIVACY 会确认，NO_SOURCE、BLOCKED、FAILED、RETRY 保留。静默只表示近期没有新事件，不代表用户已经完成整件事。
- **统计核验**　read 绑定来源摘要。prepare 为本批目标记录原状态。write 检查输入、发布并核实结果。finish 复核来源、文件身份和内容哈希后统计实际新增和更新。其他文件变化不计入。只确认文件变化，不证明内容正确、脱敏完整或本人掌握。跳过原因仍由处理者判断。
- **中断恢复**　同一会话一次只写一个计划。程序在第一张回执前保存整批核验结果。如果写到一半中断，resume 列出原来的目标及其状态，只需补写尚未发布且原文件未变的笔记。如果确认到一半中断，maintain 会再次核对文件和回执，仅补剩下的轮次。后续新轮次不会被合并。
- **恢复边界**　一个 ROOT 只允许一个后台消费者。多个文件与多张回执没有跨文件事务。写前比对和原子替换之间仍有短暂竞争窗口，避免同时编辑同一篇。成品被手改、来源变化、计划损坏时保持现场。可选统计在清理计划后记录，若在这两步之间中断可能少计，重复收尾不会重复计数。
- **缓存刷新**　文件名、大小或修改时间改变时，下一次 search 会刷新索引。外部工具若保留了大小和时间戳，运行 index 强制重建。遇到损坏的笔记应检查 failed 计数，其他有效笔记仍可搜索。

### 中断后怎么处理

通常下一次定时任务启动时运行 `maintain` 即可。也可以在已经设置好变量的 PowerShell 中执行以下命令。它们不会重新生成笔记。

```powershell
python -B -X utf8 $tool doctor $run
python -B -X utf8 $tool maintain $run
python -B -X utf8 $tool pending $run
python -B -X utf8 $tool report $run
```

| 看到的信号 | 接下来做什么 |
|---|---|
| recovered 大于 0 | 已处理残留计划，核对成品和剩余待办。成功补发的回执不会再计成新笔记 |
| plans 大于 0 或失败回报中 has_plan 为 true | 把同一会话当前全部待办轮次传给 resume。IN_PROGRESS 只补待写目标，READY 用 finish 核对，VERIFIED 用 recover 收尾 |
| blocked 大于 0、CONFLICT 或 UNKNOWN | 检查人工编辑、授权变化、旧计划或损坏状态。不要直接删除队列文件。pruning_deferred 表示本轮暂停过期回执清理 |
| LEGACY_PARTIAL | 旧版没有整批核验结果。按[旧计划恢复步骤](references/operations.md)逐项核对后才能执行 recover --legacy |
| unlocated 大于 0 | 先排查真实 Hook 有无来源定位。旧待办需要明确决定是否放弃，禁止靠遍历历史补齐 |

[命令参考与人工恢复步骤](references/operations.md)涵盖活跃批次、取消、放弃和旧版迁移。release 与 discard 都需要用户明确授权，定时任务不会自行选择。

## 日志与排障

在同一 PowerShell 会话中执行下列命令。按需选择运行模式，三个模式互相替换。

```powershell
python -B -X utf8 $tool report $run
python -B -X utf8 $tool status $run
python -B -X utf8 $tool maintain $run
```

| 动作 | 完成方式 |
|---|---|
| 日常工作 | `python -B -X utf8 $tool mode $run normal` |
| 临时排查 | `python -B -X utf8 $tool mode $run debug`，增加该阶段尝试次数和连续失败数 |
| 停止写入明细 | `python -B -X utf8 $tool mode $run silent`，继续记录待办和累计状态 |
| 重新生成索引 | `python -B -X utf8 $tool index $run` |

如需调整保留策略，编辑 `ROOT/config.json` 里的 `logging` 对象。下方只展示该对象的默认值，保留文件中的 schema、vault、scopes 和其他配置。

```json
{
  "mode": "normal",
  "retention_days": 14,
  "max_file_bytes": 5242880,
  "max_total_bytes": 52428800,
  "observation_days": 30
}
```

默认按 UTC 日期保留含当天在内的 14 天明细，单文件 5 MiB、总计 50 MiB。先到上限即轮换或清理。清理发生在后续记录或执行 maintain 时，关机期间没有常驻清理程序。report 和 status 只查看快照，不触发清理或刷新观察期。满 30 天且未被活动计划保护的回执由 maintain 清理，待办不随日志过期。不要把其他资料放进 logs 下的保留文件名空间。

满 30 天后，下一次更新快照会将 `review_due` 标为 true。先看最近成功时间、积压与连续失败，再抽查几篇实际笔记，决定是否切换 silent。模式不会自行改变。日志只记录时间、阶段、固定结果码、数值和耗时。统计锁等待超过 1.5 秒可能漏计，已入队的任务仍在。

| 现象 | 检查和处理 |
|---|---|
| init 提示目录冲突 | ROOT 换成空的本机专用目录，确认祖先目录中也没有 .git 或 .obsidian |
| 可用目录少于已配置目录 | 检查目录是否仍存在、是否改成了目录联接，以及配置中的绝对路径 |
| 有积压但 pending 为空 | 核对 30 分钟静默窗口、unavailable 数量和分页游标 |
| 反复出现 NO_SOURCE | DISABLED 查 sessions 配置，LOCATOR 查事件是否有标准文件位置，SESSION、SCOPE、TURN 查身份和路径，MISSING、INCOMPLETE 查轮次是否结束，SIZE 拆批，READ_REQUIRED 先执行 read，CHANGED 要人工核实。异常时保留待办 |
| 搜索为空或 failed 非零 | 核对 VAULT/经验、UTF-8 编码和 status 值。尝试短关键词并重新 index |
| 看到 SILENT、INVALID 或 IO_ERROR | 分别检查静默模式、logging 配置和目录写权限。不要把无日志当作成功 |
| 有同步回报却找不到远端提交 | 核对执行同步的独立工具与远端记录。sync-result 本身只记结果 |
| 更新后同一个 Skill 出现两次 | 检查项目级和用户级安装副本，更新实际执行的那一份 |

## 迁移与停用

**1.0.0-rc.1 升级记录**　修复 Windows 本机盘符路径在 Codex CLI 续聊时出现扩展前缀导致定位失败的问题。保留授权目录、日期、会话和轮次校验，不扩展到 UNC 或设备命名空间。确认重试遇到已核验计划时会给出 `next: recover`。支持 Bearer token 紧邻英文逗号、句号，以及获准 HTTPS 文档路径后紧邻中文说明。旧索引初次查询会重建。

**旧待办不会自动补定位。** 对 0.3.0 已入队但缺少来源时间戳的轮次，新版本不会扫描历史猜测来源。按[中断恢复](references/operations.md)单独核对这些轮次，避免与新轮次合并读取。正常升级复用原 ROOT，不重新初始化。优先执行 doctor、maintain、pending 和 index，并在实际桌面端试一次续聊。

**0.3.0 升级记录**　加入批次核验结果、逐轮恢复、目标列表、故障诊断和显式旧待办处理。修复中文词内误拆和技术表述误拦。保持文件队列与 Markdown，无需安装数据库。识别旧哈希计划时只在授权库内反查存在的目标。尚未创建的旧目标名无法从哈希推回。

升级已有 ROOT 时先暂停后台消费者，保留原配置和待办。更新 Skill 后先 doctor，再 maintain 和 pending。不要重新 setup。新计划会短期保存脱敏的目标相对路径，完成后清理，路径不会写入运行日志。索引首次检索自动重建，也可主动执行 index。核对原有定时任务引用的是新版本再恢复。

**0.2.0 升级记录**　新增精确读取、setup、doctor、中文双字检索和写入核验。既有 Markdown 可复用，缓存按新格式重建。旧 ROOT 默认不增加读取权限，旧待办缺来源定位信息，需在原环境逐条核对，不扫描历史补齐。旧的 --added、--updated、--links 参数已移除，定时任务请换成[新版模板](references/operations.md)。报告把历史自报数与新核实数分开，新版只展示后者。若更换 Python、脚本或 ROOT 位置，需重新生成 Hook 并核对信任。

1. 在旧设备先核对待办。暂停对应 Stop 条目和定时任务，处理仍需保留的轮次。只切换 silent 不会停止观察。
2. 用获准的备份方式迁移整个 VAULT，保持库内目录、Markdown、附件和所需的视图文件。只同步有权保存的内容，检查配置和插件数据是否带有本机或敏感信息。ROOT 不加入个人 Git 仓库。
3. 在新设备安装 Skill，用 Obsidian 打开恢复的 VAULT。在新空目录重新 setup，使用新机器上的实际路径，再运行 search 和 report。Obsidian 会从笔记内的链接重建关系。旧机器的待办、授权和累计统计不会自动迁移。
4. 从 SQLite 原型迁移时保留原 Markdown。旧计数不能映射到真实轮次，旧队列需另行核对。不要把旧数据库路径作为新的 ROOT。

## 验证与维护

从 Dev-Skills 仓库根目录运行。若当前已经位于 Skill 目录，把测试路径改为 `.\tests`。

```powershell
python -B -X utf8 -Werror -m unittest discover -s .\skills\engineering-knowledge\tests -v
```

自动化测试使用临时目录和合成事件，覆盖并发、范围、确认、日志、索引等。另见 [Agent 行为验收场景](evals/scenarios.md)。真实部署还需核对 Hook 信任、轮次读取能力、定时任务和远端备份结果。
