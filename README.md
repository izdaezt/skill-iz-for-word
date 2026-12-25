# iz-for-work

Skill cho Claude Code: một đội **PM, BA, Architect, Dev, Test** làm task Teamwork: lấy việc, phân tích, sửa code, test, viết comment tổng kết đến khi tạo PR.

```
PM -> BA -> Dev (cách làm) -> Dev (sửa code) -> Test -> (Final comment) -> Git
                   ^                             |
                   +---------- test lỗi ---------+
```

Xong mỗi bước, skill hỏi bạn có muốn làm bước tiếp theo không. Test lỗi thì không hỏi: quay lại Dev phân tích, sửa và test lại cho đến khi đạt (quá 3 vòng thì dừng hỏi). Final comment là tùy chọn, muốn thì gọi; riêng ticket bug thì được viết luôn sau khi test đạt.

## Cách gọi

| Bạn gõ | Skill làm |
|---|---|
| `PM task` | lấy task đang giao cho bạn, xếp theo hạn và độ ưu tiên |
| `tw: <link task>` | BA đọc ticket, tóm tắt yêu cầu, tìm nguyên nhân hoặc đề xuất phương án |
| `fix đi` | Dev sửa code từng đoạn nhỏ để bạn review |
| `test giùm` | Test chạy trên localhost và viết report |
| `commit`, `push`, `tạo PR` | làm phần git |
| `final comment` | soạn comment tổng kết: root cause (bug), solution, đã sửa gì, để bạn dán lên Teamwork. Tùy chọn, gọi lúc nào cũng được; ticket bug thì tự viết sau khi test đạt |

## Làm nhiều việc cùng lúc

Trong lúc test hay một việc lâu đang chạy nền, bạn vẫn hỏi được về dự án: BA trả lời nghiệp vụ, Architect trả lời kiến trúc và ảnh hưởng, Dev trả lời về code. Câu trả lời chỉ đọc, không làm đổi code hay dữ liệu đang test.

## Cài đặt

Cần có: Claude Code, git, Python 3, Docker (để test local), API key Teamwork và API token Bitbucket.

```bash
git clone https://github.com/izdaezt/skill-iz-for-word ~/.claude/skills/iz-for-work
```

Tên thư mục phải là `iz-for-work`. Sau đó tạo file config từ các file mẫu:

```bash
cd ~/.claude/skills/iz-for-work/config && for f in *.example; do cp -n "$f" "${f%.example}"; done
```

Mở từng file vừa tạo và điền giá trị:

| File | Nội dung |
|---|---|
| `config.env` | Teamwork, Bitbucket, URL và tài khoản test |
| `projects.ini` | mã dự án trên Teamwork, thư mục repo, container |
| `company.md` | dự án dùng 3 branch và danh sách reviewer |
| `workflow.env` | chạy một mạch hay hỏi từng bước, quy tắc release, test chạy ngầm hay hiện cửa sổ |

Các file này chỉ nằm trên máy bạn, không lên git.

## Lưu ý

- Test mặc định chạy ngầm bằng Playwright nên không chiếm máy, một phiên cho cả đợt test. Muốn xem thì đặt `TEST_HEADLESS=false`.
- `AUTO_NEXT=true` trong `workflow.env` cho chạy một mạch. Skill vẫn hỏi trước khi commit, push, tạo PR.
- Bộ viết test report (`agents/iz-test-report/`) không kèm trong repo. Thiếu bộ này thì chỉ dùng được `test nhanh`.

## Cấu trúc

```
SKILL.md      điểm vào, chọn vai
agents/       quy trình của từng vai
scripts/      pm_tasks.py: lấy và xếp task (chỉ đọc Teamwork)
              test_browser.py: một phiên trình duyệt chạy ngầm để test
config/       file mẫu; file thật không commit
```
