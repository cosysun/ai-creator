@AGENTS.md

兼容入口：本项目唯一规范源是 AGENTS.md 和 .agents/skills/。运行 python3 scripts/install.py --agent claude-code 可创建项目内兼容链接；若无法发现，直接读取对应 SKILL.md。不要另写一套流程。

原生编辑角色位于 .claude/agents/；主 Agent 按 editorial-desk Skill 发现并调用，不另建固定流程。
