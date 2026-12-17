# 个人工程观察者

**1.0.0-rc.2 · 试运行版**　用 Codex 把解决问题的过程写成 Markdown 笔记，以后能查、能复盘，也可以每周自动备份到自己的 GitHub 私有仓库。

假如你曾以为按订单加锁就能防止超卖，后来发现两个不同订单仍会争抢最后一件商品。观察者会记录原来的判断、哪个实验改变了它、还有什么没验证。下次遇到类似问题，可以直接问 Codex「以前有没有碰到过这种并发问题？」

**日常只需要记住一个文件夹**，默认在「文档」里的 `Personal-Knowledge`。用 Obsidian 或任意文本编辑器打开它。程序、运行记录和备份副本由安装时单独配置，平时不用打开。

[开始使用](#开始使用) · [自动整理](#自动整理) · [定时备份](#定时备份) · [检查运行情况](#检查运行情况) · [换电脑或停用](#换电脑或停用)

## 安装后会发生什么

| 功能 | 何时发生 | 你能看到什么 |
|---|---|---|
| 主动记录 | 指定材料并请 Codex 整理 | 有价值的判断写进 `经验/`，同一份证据不反复记 |
| 查找与复盘 | 你主动提问 | 最多返回三条相关经验。复盘先出一道新题，等你回答再讨论 |
| 自动登记 | 你选定项目并启用 Stop Hook 后，每轮回答结束时 | 本机记一条待办。此时还没有笔记 |
| 自动整理 | 另行安排的本地 Codex 任务运行时 | 只处理安静至少 30 分钟的获准会话，读取对应轮次，筛选、脱敏、查重，写入后再核对 |
| 定时备份 | 授权一个私有仓库并注册备份任务后 | 将选定的 Markdown 更新到指定分支和子目录，核对远端提交。无变化不重复提交 |

只安装 Skill 不会读取历史会话、添加 Hook、创建日程或上传文件。**自动整理和定时备份可以单独打开**。只想备份手写笔记，可以完全不授权读取项目。

举例来说，你安排周五 17:00 整理、17:30 备份。一场会话 16:15 结束，满足静默条件后有机会赶上当周备份。16:50 刚结束的会话要等下一次整理。备份任务只看已保存的笔记，不会主动整理待办。时间都可调整。

## 开始使用

### 直接请 Codex 帮你配置

下面是一段示例请求，把尖括号里的内容替换成你自己的选择。没想好观察哪些项目，可以先只用笔记和备份。

> 请安装 Dev-Skills 里的 engineering-knowledge。我想用文档中的 Personal-Knowledge 作为个人笔记库。先不读取任何项目。请核对我的 GitHub 私库 <账号/仓库>，每周五 17:30 把经验笔记备份到 main 分支的 Obsidian 目录。先预览范围，再用一篇不含私人资料的笔记验证，告诉我备份位置和下次执行时间。

### 自己安装

以下用 Windows PowerShell 7 和 Python 3.10+ 演示。在 [Dev-Skills 源码仓库](https://github.com/Rayctl/Dev-Skills) 根目录运行。有现成安装时跳过安装步骤，先核对版本。想先体验效果可运行 `python -B -X utf8 skills/engineering-knowledge/evals/workflow.py`，它只用临时样例。

```powershell
$skill = Join-Path $HOME '.codex\skills\engineering-knowledge'
python -B -X utf8 tools/install_skill.py --skill engineering-knowledge --destination $skill
```

看到 `INSTALLED` 后，在 Codex 里查找 `$engineering-knowledge`。已有安装不会被覆盖。重新打开终端时，执行下面四行恢复变量即可。

```powershell
$skill = Join-Path $HOME '.codex\skills\engineering-knowledge'
$tool = Join-Path $skill 'scripts\observer.py'
$vault = Join-Path $HOME 'Documents\Personal-Knowledge'
$run = Join-Path $env:LOCALAPPDATA 'EngineeringObserver'
```

**初次建库只执行一次。** `$vault` 是你的笔记，`$run` 是程序在本机使用的队列和索引。默认分开存放。两处使用支持硬链接的本地磁盘，避免使用目录联接。

```powershell
python -B -X utf8 $tool setup $run $vault
python -B -X utf8 $tool doctor $run
```

看到 `initialized: true` 和 `MANUAL` 即可手动使用。若希望一开始就自动整理，改用下节带项目参数的初始化命令，二选一。已建库切勿重新初始化。

在 [Obsidian](https://obsidian.md/help/manage-vaults) 选择「打开本地仓库」，选择 `Personal-Knowledge`。`经验/` 里存放可搜索的笔记。首页和其他普通 Markdown 也能阅读，搜索只索引 `经验/`。用 `[[已有笔记标题]]` 建立关联。

### 日常怎么说

- 「使用 $engineering-knowledge，运行目录用本机 LocalAppData 下的 EngineeringObserver。只整理这次排障中已经验证的判断。」
- 「查找库存超卖和幂等控制的关联，告诉我旧结论有哪些限制。」
- 「从上个月修正过的判断里选一个，换个业务场景考我。先别告诉我答案。」

若常用同一个库，可在启动 Codex 前设置 `$env:ENGINEERING_KNOWLEDGE_ROOT = $run`。让 Agent 在脚本命令里用 `-` 指代运行目录。已经启动的桌面应用不会自动继承这个变量。定时任务应保存明确的运行目录。

## 自动整理

只有你同意把指定项目中的用户文字和 AI 最终回答交给另一个整理会话时，才打开这一项。后台模型可能保留工具输出。不要把含有未获准资料的项目加入观察范围。

1. **指定项目。** 初次建库时可在已获准项目的根目录运行以下命令。只匹配该目录，子目录和其他工作区不会自动加入。已经建好手动库时按[已有库接入方法](references/operations.md#已有库开启观察)操作，无需搬笔记。
2. **登记待办。** 将生成的 `hooks.Stop` 条目追加到本机的 [Codex Hooks 配置](https://developers.openai.com/codex/hooks/)，保留现有条目，按宿主提示确认信任。生成命令本身不会注册 Hook。
3. **安排整理。** 在观察项目外新建一个[可访问本机文件的独立定时任务](https://learn.chatgpt.com/docs/automations?surface=app)。让电脑开机并保持桌面应用运行。可以并行开发，同一知识库只安排一个整理任务。

```powershell
$project = (Get-Location).Path
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$sessions = Join-Path $codexHome 'sessions'
$hooks = Join-Path $codexHome 'hooks.json'
# 下行只适用于全新的运行目录
python -B -X utf8 $tool setup $run $vault --scope $project --sessions $sessions
python -B -X utf8 $tool hook-config $run
```

任务提示可直接复制。把「运行目录」替换为在 PowerShell 中输入 `$run` 后显示的完整路径。

> 使用 $engineering-knowledge 整理「运行目录」里的待办。先检查未完成的写入，按操作说明恢复，再处理已静默的会话。只读获准的指定轮次，排除敏感材料，查重并核实写入。不要改项目、放弃待办或上传文件。有异常请报告阶段、错误码和剩余数量，不显示原文。

先发一条无敏感信息的练习消息。用 `pending` 查看是否登记，等静默窗口和一次真实调度都过去后，检查笔记内容。没有可复用的新经验时可以零新增。[详细验收、设计与失败恢复](references/details.md)

## 定时备份

**从 1.0.0-rc.2 开始提供实际备份。** 旧版 `sync-result` 只能记录其他工具的回报。升级后仍需单独配置。备份由 Windows 任务计划程序独立执行，不需要 AI 读取对话。

| 你决定什么 | 示例和影响 |
|---|---|
| 备份到哪里 | 自己的 GitHub **Private** 仓库，`main` 分支下的 `Obsidian/`，与存放 Skill 的仓库分开 |
| 备份哪些 | 默认 `notes` 只备份 `经验/`。选 `vault` 会备份本库所有非隐藏 Markdown，包括首页、子目录、手写和以后新增的文件 |
| 什么时候 | 例如每周五 17:30，按本机时间。需要开机且已登录，错过时允许系统稍后补跑 |
| 删除与冲突 | 单向新增或更新。删除或改名不会清掉远端旧文件，远端出现其他提交时停止，不自动合并 |

例如本地 `经验/锁的范围.md` 会出现在私库的 `Obsidian/经验/锁的范围.md`。聊天原文、运行队列、日志、附件和 `.obsidian` 配置不随脚本自动复制。**如果你手动把对话或公司资料保存成普通 Markdown，也会进入备份范围。** 备份前会检查路径和全文，发现常见敏感内容会整批停止。程序识别不了所有企业信息，不能以通过检查作为上传授权。

**接入顺序**　先确认 GitHub 私库和已有分支，再预览范围，执行一次真实备份，最后注册周任务。需要 Git、SSH 登录、个人 GitHub 隐私邮箱和同仓库的 git-safe-collaboration。完整复制命令见[备份设置、验证和停用](references/backup.md)。无需阅读源码。

## 检查运行情况

```powershell
python -B -X utf8 $tool report $run
python -B -X utf8 $tool doctor $run
python -B -X utf8 $tool pending $run --idle 0
# 仅在注册 Windows 定时备份后运行
Get-ScheduledTaskInfo -TaskName EngineeringKnowledgeBackup
```

| 现象 | 先看这里 |
|---|---|
| 没有待办 | 手动模式正常。开了观察后检查工作目录、Hook 信任和 `doctor --hooks-file`。`--idle 0` 仅供诊断 |
| 有待办，没笔记 | 检查是否静默 30 分钟、整理任务是否已运行。`NO_SOURCE` 表示指定轮次还不能读取，会保留待办 |
| 有笔记，搜索没有 | 确认文件在 `经验/`，有「当前判断」段落，再执行 `python -B -X utf8 $tool index $run` |
| 想确认备份 | 核对任务最近与下次运行时间、报告中「私库备份核验」和 GitHub 目标目录。`VERIFIED` 表示已回查推送结果，`UNCHANGED` 表示无需新提交 |
| 显示 `MANUAL` 但备份正常 | `MANUAL` 描述会话观察。`backup_last_result` 单独显示内置备份最近结果。`sync` 和 `schedule` 的 `UNCHECKED` 表示不探测外部工具 |

## 换电脑或停用

换电脑时从私库取回 `Obsidian/` 的内容作为新笔记库。保留子目录和文件名，Obsidian 会根据笔记里的链接重建关系。附件另行迁移。重新安装 Skill，使用空的运行目录初始化，重建索引。备份、项目授权和定时任务在新设备单独设置。

要停止备份，执行 `Disable-ScheduledTask -TaskName EngineeringKnowledgeBackup`。要停止观察，另行暂停整理任务，移除自己添加的 Stop 条目。日志的 `silent` 模式只关闭明细记录。停用不会删除笔记或已上传的历史。

## 进一步了解

[笔记样例、设计、存储结构、日志保留和排障](references/details.md) · [完整命令和恢复步骤](references/operations.md) · [筛选与隐私](references/notes.md) · [复盘练习](references/review.md) · [行为测试](evals/scenarios.md)
