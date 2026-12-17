# 独立备份到 GitHub 私有仓库

本页供首次接入、换设备或排障使用。日常只要把可备份的笔记放在自己的笔记库里。安装观察者、允许读取会话、同意上传笔记是三个独立决定。后台整理任务不得自行配置备份。

## 一次性准备

需要 Python 3.10+、Git、可非交互使用的 GitHub SSH 登录和同仓库的 [Git 安全协作 Skill](../../git-safe-collaboration/README.md)。自动注册任务需 Windows 任务计划程序。先在 GitHub 页面确认仓库属于自己、标明 **Private**、已有目标分支，且可直接推送。新建私库时可勾选初始化 README。私库的协作者也可能看到笔记及历史。

以下 PowerShell 命令沿用 [README](../README.md) 的默认位置。已有安装不要重复安装。先替换 `YOUR-ACCOUNT/YOUR-PRIVATE-REPO`。该操作使用单独的干净克隆，不能指定日常开发仓库。

```powershell
$skill = Join-Path $HOME '.codex\skills\engineering-knowledge'
$backup = Join-Path $skill 'scripts\backup.py'
$run = Join-Path $env:LOCALAPPDATA 'EngineeringObserver'
$guard = Join-Path $HOME '.codex\skills\git-safe-collaboration\scripts\git_safe_collaboration.py'
$copy = Join-Path $env:LOCALAPPDATA 'EngineeringKnowledgeBackup'
$github = 'YOUR-ACCOUNT/YOUR-PRIVATE-REPO'
$branch = 'main'
$folder = 'Obsidian'
if (!(Test-Path -LiteralPath $guard)) { throw '请先从 Dev-Skills 安装 git-safe-collaboration' }
if (Test-Path -LiteralPath $copy) { throw '已有备份副本，请核对配置，不能覆盖' }
git clone --single-branch --branch $branch --no-tags "git@github.com:$github.git" $copy
if ($LASTEXITCODE) { throw '克隆失败' }
git -C $copy status -sb
# 核对这个副本的提交身份。若默认使用工作邮箱，请先按下方提示设置个人身份。
git -C $copy config user.name
git -C $copy config user.email
```

Git 会在笔记正文之外写入提交者姓名和邮箱。为避免工作邮箱进入私人历史，自动备份要求使用自己的 GitHub 隐私邮箱。登录 GitHub 的 [Emails 设置](https://github.com/settings/emails) 核对准确的 noreply 地址。经本人确认后，可用 `git -C $copy config --local user.name '自己的用户名'` 和 `git -C $copy config --local user.email '自己的 GitHub 隐私邮箱'`，只改这个专用副本。不要照抄示例占位文字。

## 绑定和预览

确认用户允许这个范围和目的地后，以下命令只建立本机绑定并核对文件数。`notes` 只备份 `经验/` 下的 Markdown。**仅在整个库都能上传时**把它改为 `vault`，会包含首页、子目录和未来手写的 Markdown。`--folder` 是仓库里的相对目录，不能留空。凭据交给已有 SSH 登录，不放在配置或提示词里。

```powershell
$binding = python -B -X utf8 $backup configure $run --repo $copy --github $github --branch $branch --folder $folder --scope notes --guard $guard --confirm-private | ConvertFrom-Json
if ($binding.status -ne 'CONFIGURED') { throw "请核对目标和错误码 $($binding.reason)" }
$pin = $binding.pin
python -B -X utf8 $backup preview $run
```

`CONFIGURED` 表示已绑定。`files` 为范围内的文件数，`changes` 为与本地备份副本不同的文件数，`pending` 为已有待推送提交。预览会查询远端，不上传笔记。重新打开终端后可恢复上述变量，用 `$pin = (Get-Content -Raw -Encoding utf8 (Join-Path $run 'backup-state.json') | ConvertFrom-Json).pin` 取回原绑定指纹。指纹用于发现配置误改，不是密钥。请勿在任务中动态获取指纹。

## 首次同步和每周定时

先确认当前及未来文件都获准发往该私库。下方第一条会真实提交和推送。有需要逐步检查提交的规则时，先用 `prepare` 代替 `run` 生成本地提交，查看差异并按仓库规则单独验证和推送，再运行 `run` 复核。自动任务只能在已授权无人值守提交和推送的场景开启。

```powershell
python -B -X utf8 $backup run $run --pin $pin
if ($LASTEXITCODE) { throw '备份未通过，先检查错误码' }
& (Join-Path $skill 'scripts\schedule-backup.ps1') -Root $run -Pin $pin -Day Friday -At '17:30'
Get-ScheduledTaskInfo -TaskName EngineeringKnowledgeBackup
```

每周五本机时间 17:30，由当前用户的 Windows 任务运行。注册只做一次，不覆盖同名任务。可先追加 `-WhatIf` 看计划。需开机并登录，错过时允许系统在可用后补跑，实际执行时间看 `LastRunTime`。无需 Codex 或 Obsidian 常驻。其他系统可将同一条 `run` 交给当地调度器，使用固定绝对路径和指纹。每个库只运行一个备份任务，和整理任务错开。网络或权限失败等待下次执行，也可核对后手动重试。

`VERIFIED` 表示已回查远端提交，`UNCHANGED` 表示远端已和本次备份一致。两者都应在 GitHub 目标目录抽查内容。`observer.py report` 的「私库备份核验」显示最近本机记录。任务计划的退出码 0 不单独证明有新文件。

## 失败、暂停和恢复

| 看到什么 | 怎么办 |
|---|---|
| SENSITIVE、UNSAFE_PATH、TOO_LARGE | 检查文件名、全文、链接和大小。单篇上限 1 MiB。移走不适合备份的笔记，避免把原文粘贴到排障对话 |
| WRITER_ACTIVE | 有未收尾的写入计划，先完成或恢复整理 |
| PUBLIC_ACCESS、VISIBILITY_UNKNOWN | 停止上传，登录 GitHub 重新确认 Private 和网络。脚本还会匿名访问 Git 读取端点，仅接受 GitHub 的 401 认证挑战。该检查不能代替所有者核对可见性 |
| IDENTITY_NOT_PRIVATE、IDENTITY_CHANGED | 核对本地作者和提交者。只允许已绑定的 GitHub 隐私邮箱身份，不自动切换账户 |
| GIT_FAILED、REMOTE_CHANGED、WRONG_BRANCH、WRONG_REMOTE | 检查 SSH、目标分支、上游和远端提交。不会自动拉取、合并、强推或创建分支 |
| CHECKOUT_CHANGED、INITIAL_CONFLICT、PENDING_CHANGED | 备份副本出现人工变动、初次绑定存在同名不同内容，或待推送笔记已变。先对比两端并保留手写内容，不自动清除现场 |
| BINDING_CHANGED、VAULT_CHANGED、UNVERIFIED | 检查原目标、笔记库和远端提交。未经核实不重绑，不手改指纹 |

每次只提交新增和变化的 Markdown，保留原目录。备份只访问普通文件，跳过点号开头的路径及 Windows 隐藏项，拒绝链接、硬链接、目录联接。命中阻断条件时不会上传部分笔记。发起推送前执行 `verify-push`，回查时核对完整提交号。成功提交但网络中断时，只在待推送版本仍对应现有内容的情况下重试。推送后回查失败可能已有远端提交，先核实再操作。

```powershell
Disable-ScheduledTask -TaskName EngineeringKnowledgeBackup
# 核对旧任务和绑定后再按需恢复
# Enable-ScheduledTask -TaskName EngineeringKnowledgeBackup
```

暂停不终止已开始的操作。改目标前先暂停并核对待提交内容，保留旧副本和运行状态。换设备先取回远端目标目录里的笔记，使用新的本地副本和运行目录初始化，核对目录及内容后重新绑定。不要让两台设备同时向同一个分支写入。原文件被移走或改名后，旧版仍在远端，敏感信息误传时仅删除本地文件无法清除历史。
