# 个人发布准备

开发时记下要配的开关和要执行的脚本。上线前说“使用 $release-preparation 整理 1218 版本我需要处理的配置”，即可按当前 master 和各项目目标分支重新核对。输出目录由你指定，每个版本一份 Markdown。清单只供发布前使用。

打开清单即可按应用复制 Apollo 配置、查看数据库升级 SQL，最后核对账号和权限等提醒。默认只看本次目标环境。在 Markdown 中将 `[ ]` 勾成 `[x]`，再次整理会保留未变事项的勾选。配置值或 SQL 改动后需要重新核对。标有“模板”的内容要先补齐，标有“追加”的片段只合并到已有配置。

## 安装和初始化

在 Dev-Skills 仓库根目录运行第一行。后面是 Windows 示例，把路径和身份换成你确认的值。其他平台可使用 python3。

```powershell
py -3 tools/install_skill.py --skill release-preparation --destination "$HOME/.codex/skills/release-preparation"
$tool = "$HOME/.codex/skills/release-preparation/scripts/release.py"
py -3 $tool init --root "D:/Projects" --identity "开发者" "dev@example.com" --output "D:/MyReleases"
```

本机配置为 `~/.codex/release-preparation.json`，设置 CODEX_HOME 时改用该目录。可重复指定 --root 和 --identity，姓名与邮箱成对匹配。默认 --base master。已有配置不会被覆盖，需调整时先核对并编辑该文件。仅在初始化时创建指定的输出目录。个人信息不写入 Skill 或业务仓库。

## 常用操作

```powershell
py -3 $tool scan 1218 --live
py -3 $tool scan 1218 --repo "D:/Projects/service-a" --branch "release/1218" --live
py -3 $tool read 1218
```

- 扫描已登记的本地工作仓库，遇到仓库根即停止向下遍历。嵌套仓库需要额外登记。默认只看本地及缓存的 origin 引用，两者冲突会提示。--live 只读查询 origin 分支，需要本地已有相关 Git 对象，不拉取代码。
- 短版本 1218 可匹配 release/1218、feature_1218 和当年 develop-YYYY1218。跨年或特殊分支请直接指定准确分支和清单版本。同仓多个候选时按仓库选择。
- scan 输出提交、路径和候选位置，供 Agent 按 [证据核对](references/evidence.md) 分析。运行 scan 本身不会生成清单。read 查看清单和依据，update 按 [更新协议](references/checklist.md) 写入。旧表格首次更新时自动转换，保留受管区域外的文字。退出码 1 表示扫描有缺口或需要选择，2 表示命令或写入失败。
- 开发中也可以说“把这次新增的开关记到 1218”。隐式触发取决于会话能否发现 Skill，不持续监听文件。发布前仍需重新扫描。

测试在源码仓库运行 `python -B -m unittest discover -s skills/release-preparation/tests`。
