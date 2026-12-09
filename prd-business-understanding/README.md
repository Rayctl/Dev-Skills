# PRD 业务理解与协作

Use this skill for PRD-driven planning and implementation. It helps establish old behavior, requested changes, compatibility, and unresolved business decisions, then explains behavior-changing code in context.

Use the user's wording to select the working mode: a clear request to discuss or align the requirement means 一起梳理业务; a clear request for an implementation plan means 直接规划. Ask only when the intent is genuinely ambiguous. Answer narrow questions about current behavior with evidence even before giving a plan.

Before proposing a material decision, inspect current code, tests and formal contracts, and trace the affected entry points. Separate verified facts, accepted requirements, proposed solutions and unresolved decisions. Investigation may extend beyond edit scope: conditional risks do not automatically become defects to repair. Preserve accepted behavior and contracts; confirm unresolved changes to business policy or external guarantees. Internal helpers and responsibility-based extraction within that scope do not need a separate approval.

For the affected scenarios, map current behavior, requested change, compatibility, open decisions and verification. Keep important terms such as order, shipment, package and successful purchase request consistent with the observed counting unit. AI authorship alone neither invalidates nor verifies a PRD statement. When authoritative evidence settles a current-state fact, note the discrepancy and proceed from that evidence. Ask one focused question at a time only for material decisions evidence cannot settle, and continue unaffected work.

For cross-service adaptation, trace actual caller fields, defaults, matching and final overwrites rather than assuming a name has one meaning everywhere. When decisions change, say what they supersede and update affected code and verification while retaining unaffected decisions. Shared APIs must keep existing callers' failure behavior when optional data is added. Prefer existing contracts and collaborators, explicit return data and the observations needed for the decision over extra layers, mutable output parameters or repeated queries.

During implementation, explain only business-significant changes. Finish with a short mapping from scenarios to changed locations and verification. The skill does not apply to unrelated work or replace existing brainstorming, planning, or code-quality skills.

Before offering a material choice, verify that its premise is true and that the existing fields or contract do not already satisfy the need. A tentative preference accompanied by a question about the concepts is not a settled decision on that unresolved premise: answer it, check the facts, and pause only the dependent change. Clear authorization and unrelated accepted decisions continue to apply.

## 交接与编码解释

本期验收、已经批准的未来预留、尚未批准的建议和未接通环节分别处理。没有当前消费者，不代表可以自动删除已批准的设计；已批准的预留也不自动变成本期发布必需项。范围变化后同步修正受影响的代码、测试和交接说明。

关键改动用业务案例说明原因和结果。例如“明细随主记录同事务保存，现有主记录事件回查时带出明细”，比只说“SQL 加了关联”更有助于理解。配置状态要考虑保存、重开、执行是否一致；字段定义、TODO 或 Mock 返回值不能证明数据已经接通。详见按需加载的 [交接与实现说明](references/implementation-handoffs.md)。

## Install

PowerShell:

    py -3 scripts/install_skill.py --skill prd-business-understanding --destination "$env:USERPROFILE/.codex/skills/prd-business-understanding"

Git Bash:

    python3 scripts/install_skill.py --skill prd-business-understanding --destination "$HOME/.codex/skills/prd-business-understanding"

The skill entrypoint is ~/.codex/skills/prd-business-understanding/SKILL.md.

## Semantic evaluation

The evals/semantic-cases.json catalog includes single-turn cases and ordered follow-ups for scope, field adaptation, evolving requirements, shared API behavior and internal design. Use a clean conversation for each case and deliver follow-ups one at a time. See [evals/README.md](evals/README.md) for the procedure and recorded forward-test evidence.

The catalog validator checks structure only. Passing it or Skill Creator's quick_validate.py does not demonstrate model behavior; behavioral evaluation requires running the cases with a model and reviewing its responses.

## 结论对应哪段原文

重要结论附近给出文档名、章节或表格位置，必要时附短原文，便于直接核对。推断、代码现状及后续用户决定分别说明，不能都写成“PRD 要求”。图片用可见标题和附近文字定位；无法核实的位置会明确说明，不编造页码。

例如：“暂停期间不补发通知（《消息订阅需求》§3.2 第 2 条）”；“恢复后是否推送当前状态，§3.2 尚未说明，需要确认”。细则见 [原文定位](references/source-locations.md)。

安装命令在克隆后的仓库根目录运行，只接受尚不存在的目标目录。运行安装排除测试和评测材料；维护这些材料时使用仓库副本。已有安装请先安装到临时目录，核对差异和个人修改后再替换。
