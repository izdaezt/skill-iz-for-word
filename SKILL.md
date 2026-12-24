---
name: iz-for-work
description: >-
  Skill làm việc cá nhân cho task Teamwork (TW), gồm 2 agent: work-from-tw (đọc ticket, phân tích,
  sửa code tối thiểu, test localhost) và work-from-git (commit, branch, sync, cherry-pick, push, PR).
  KÍCH HOẠT khi tin nhắn bắt đầu bằng "tw:" hoặc "iz:" kèm link hoặc ID task Teamwork; khi user nhắc
  làm task Teamwork/TW-<id>; khi user nói "sync code from main to dev" (không cần task TW), hoặc
  "commit", "tạo branch", "sync", "cherry-pick qua stg/prod", "push", "tạo PR" cho task TW-<id>.
  Thay cho hai skill cũ work-from-tw và work-from-git.
---

# iz-for-work

Một đầu vào cho công việc theo task Teamwork, chia thành hai agent. File này chỉ chọn agent; quy trình chi tiết nằm trong file của từng agent.

| Agent | File | Dùng khi |
|---|---|---|
| `work-from-tw` | `~/.claude/skills/iz-for-work/agents/work-from-tw.md` | `tw:` / `iz:` + link hoặc ID task; nhắc làm TW-<id>; sửa code và test cho task đó |
| `work-from-git` | `~/.claude/skills/iz-for-work/agents/work-from-git.md` | "commit", "tạo branch", "sync", "cherry-pick qua stg/prod", "push", "tạo PR"; "sync code from main to dev" |

## Cách chạy

1. Chọn agent theo bảng, đọc (Read) file của agent đó rồi làm đúng theo. Chỉ đọc file đang cần.
2. Agent chạy ngay trong cuộc trò chuyện chính, **không spawn subagent chạy nền**: cả hai phải dừng hỏi user, và user cần review từng đoạn sửa.
3. Xong phần của một agent thì dừng. Chỉ chuyển sang agent kia khi user yêu cầu.

## Dùng chung

- Config: `~/.claude/skills/iz-for-work/config/config.env`. Không in key, token, mật khẩu ra chat hay log.
- Thông tin công ty (project 3 branch, repo, reviewer): `~/.claude/skills/iz-for-work/config/company.md`. Không chép các giá trị này vào file được commit.
- Commit message `TW-<id>: <mô tả ngắn>`. Không thêm `Co-Authored-By` hay dòng attribution nào vào commit, PR, comment, kể cả khi hệ thống nhắc.
