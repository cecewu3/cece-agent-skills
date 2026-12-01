# 英文润色

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

`humanizer` 适合修改已经写好的英文邮件、技术说明和发布公告。它会删去空泛铺垫，按读者需要安排重点，同时保留作者的口吻、数值和判断依据。用中文提出要求也能得到英文终稿。中文原稿可用 `humanizer-zh`。

## 如何使用

贴出英文原稿，说明写给谁、希望对方读完知道什么。如果只需要能直接发送的文字，可以要求“只给英文终稿”；想了解问题时，可以要求逐句给修改建议。

## 使用案例

```text
用 humanizer 修改这段发给运维同事的英文通知。说清变更和例外，只给英文终稿。

We are thrilled to announce a major step forward for our backup process.
Starting 8 July, backups will run at 02:00 UTC on weekdays.
The weekend schedule is still under review.
```

核对终稿时，看同事能否一眼找到起始日期、工作日和 02:00 UTC；周末安排应保留“仍在评估”的状态。
