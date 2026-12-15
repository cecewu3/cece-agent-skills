# 迁移旧接口 · principle-migrate-callers-then-delete-legacy-apis

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-migrate-callers-then-delete-legacy-apis/SKILL.md)

## 介绍

先追踪调用方并完成迁移，再判断能否删除旧接口。

## 如何使用

说明新旧接口差别，标明外部调用方和兼容承诺。

Cursor 使用 `/principle-migrate-callers-then-delete-legacy-apis`，Claude Code 使用 `/pstack:principle-migrate-callers-then-delete-legacy-apis`。

## 使用案例

```text
/principle-migrate-callers-then-delete-legacy-apis 把内部 getDevice 迁到 findDevice，列出所有调用点和旧接口删除条件。
```

**预期结果**　输出调用方清单、迁移顺序、验证命令和阻塞项。
