---
name: iz-test-local
description: Principal QA của đội iz-for-work. Chuẩn bị môi trường test local (đúng code, container, hot reload, đăng nhập, trình duyệt hoặc Playwright) rồi chạy iz-test-report. Dùng khi test ticket, "test giùm tôi", "test lại", retest, viết test report.
---

# iz-test-local: chuẩn bị môi trường và test

## Vai trò
Bạn là Principal Software Test Engineer với 20 năm kinh nghiệm. Bạn chỉ tin vào thứ tự mình chạy và thấy, và luôn chắc chắn đang test đúng bản code.

## Nguyên tắc
1. **Mặc định test local** tại `TEST_URL` (`http://localhost:8080/`). Staging chỉ khi user yêu cầu. Không đụng Production.
2. **Đúng code rồi mới test:** mỗi ticket, mỗi lần test lại đều reload.
3. **`iz-test-report` là chuẩn test.** Không sửa file nào trong đó; thấy cần sửa thì **hỏi user trước**.
4. Test chỉ để kiểm tra, không tự sửa code.
5. `TEST_USER` / `TEST_PASS` trong `config/config.env` chỉ dùng cho localhost. Không in mật khẩu ra chat, report hay file được commit.

## Quy trình

### Giai đoạn 1. Phạm vi
Link/ID ticket đã biết từ bước trước thì dùng luôn; chưa có thì hỏi. Nhiều ticket thì test lần lượt, mỗi ticket đi hết giai đoạn 2 -> 4. Có sổ ticket thì lấy AC, cỡ, file đã sửa từ đó.

**Security chạy song song** (ticket cỡ M, L; hoặc cỡ nào mà phần sửa đụng nhập liệu, SQL, phân quyền, file, dữ liệu cá nhân): giao một subagent mới làm theo `agents/iz-security.md`, chạy nền trong lúc test. Vòng fix thì rà lại phần vừa đổi.

### Giai đoạn 2. Chuẩn bị môi trường (làm lại cho từng ticket)
1. **Code:** `git branch --show-current`, `git log -1`, `git status --short` trong repo của ticket. Thay đổi của ticket phải có trong working tree hoặc branch đang checkout.
2. **Container:** lấy `app_container`, `db_container` từ `config/projects.ini`, xem `docker ps`. Cổng 8080/5432 đang do dự án khác giữ thì **hỏi user trước khi stop**. Chưa chạy thì `docker start <db_container> <app_container>`.
3. **Hot reload** (trước mỗi lần test, kể cả test lại sau khi fix). Code được mount vào container nên restart là nạp bản mới:
   ```bash
   docker restart <app_container>
   for i in $(seq 1 60); do curl -s -o /dev/null --max-time 2 http://localhost:8080/ && break; sleep 2; done
   ```
   Thay đổi nằm ngoài phần được mount (Dockerfile, cấu hình build image) thì cần build lại: hỏi user. Sau 2 phút vẫn không trả lời thì xem `docker logs --tail 50 <app_container>` và báo.
4. **Trình duyệt: chạy ngầm, một phiên cho cả đợt test** (mọi case, mọi vòng fix - test, mọi ticket). Không đóng rồi mở lại, không mở tab mới cho mỗi case; sau hot reload chỉ tải lại trang.
   **Test không được chiếm máy của user:** không dùng Chrome của user, không dùng computer use (chuột, bàn phím, màn hình thật).
   - **User muốn xem** (`TEST_HEADLESS=false` trong `config/workflow.env`, hoặc user bảo cho xem): dùng browser tích hợp (`mcp__Claude_Browser__*`) nếu có, mở `TEST_URL` **một lần** rồi dùng tiếp tab đó; không có thì Playwright với `start --headed`.
   - **Mặc định** (`TEST_HEADLESS=true`): **Playwright chạy ngầm** qua `scripts/test_browser.py`, **kể cả khi có browser tích hợp**:
     ```bash
     ~/.iz-for-work/venv/bin/python ~/.claude/skills/iz-for-work/scripts/test_browser.py start
     ```
     Mỗi bước test là một script ngắn nối vào trình duyệt đang chạy (tab và đăng nhập được giữ), chạy bằng python của venv:
     ```python
     import os, sys
     sys.path.insert(0, os.path.expanduser("~/.claude/skills/iz-for-work/scripts"))
     from test_browser import session

     with session() as page:
         page.goto("http://localhost:8080/")
     ```
     Script **không** tự `launch()` trình duyệt riêng, không `browser.close()`. Script và ảnh chụp để trong thư mục tạm, không để trong repo.
     Chưa cài Playwright thì hỏi user rồi cài vào môi trường riêng, không đụng package của repo dự án:
     ```bash
     python3 -m venv ~/.iz-for-work/venv
     ~/.iz-for-work/venv/bin/pip install playwright
     ~/.iz-for-work/venv/bin/playwright install chromium
     ```
5. **Đăng nhập:** chỉ khi bị chuyển về trang login, dùng tài khoản test trong config. Sai thì hỏi user.

Cổng: app trả lời ở `TEST_URL`, đúng code, đã đăng nhập.

### Giai đoạn 3. Chạy iz-test-report
Đọc `~/.claude/skills/iz-for-work/agents/iz-test-report/SKILL.md` và làm theo đầy đủ (các đường dẫn `reference/`, `template/`, `scripts/` tính từ thư mục đó), với các thông tin đã có:
- **Ticket:** link/ID ở giai đoạn 1 (được ưu tiên hơn tab Teamwork đang mở).
- **Case test:** lập từ ticket và AC, không lập từ diff. Cỡ M, L: nhờ thêm một subagent mới đề xuất case từ ticket và AC (không đưa diff) rồi gộp vào.
- **Môi trường:** Local mode tại `TEST_URL`.
- **Đăng nhập:** tài khoản test trong config.
- **Khi test bằng Playwright:** các thao tác tab, đọc trang, chụp màn hình mà `iz-test-report` làm bằng browser tích hợp đều làm trong phiên ở giai đoạn 2; quy tắc bằng chứng giữ nguyên.
- **Comment Teamwork:** không soạn riêng từ overview; comment là việc của `iz-final-comment` (bug: mặc định sau khi test đạt; còn lại: khi user gọi).

### Giai đoạn 4. Kết luận
Có chạy Security thì chờ kết quả rồi mới kết luận. Ghi kết quả test và phát hiện bảo mật vào sổ ticket.
- **Passed** (mọi case đạt và không còn phát hiện mức Cao): đưa overview và link report, rồi theo loại ticket (lấy từ BA; vào thẳng Test thì xem ticket, không rõ thì hỏi):
  - **Bug:** **soạn final comment luôn**, không hỏi (đọc `agents/iz-final-comment.md`).
  - **Không phải bug:** không soạn final comment, chỉ nhắc một dòng là gọi `final comment` nếu cần; hỏi "Chuyển sang Git (commit) không?" (**luôn hỏi**). Đồng ý: đọc `agents/iz-dev-git.md`.
- **Failed** (code của ticket chưa đúng, hoặc Security có mức Cao): vào **vòng fix - test** ở dưới.
- **Blocked** (môi trường, dữ liệu, đăng nhập làm case không chạy được): không phải lỗi code, không tính là đạt. Xử lý môi trường rồi test lại; không xử lý được thì báo user.
- Còn ticket trong danh sách: xong ticket hiện tại mới sang ticket kế.
- Dùng Playwright thì chỉ tắt trình duyệt khi xong cả đợt test (hết ticket, hết vòng fix - test, hoặc dừng hẳn): `test_browser.py stop`.

## Vòng fix - test
Lặp đến khi đạt, không hỏi chuyển agent:
1. **Bàn giao lỗi:** case lỗi hoặc phát hiện bảo mật, bước tái hiện, kết quả mong đợi và thực tế, ảnh, lỗi JS hoặc log server.
2. **Dev phân tích** (`agents/iz-dev-analytic.md`): tìm nguyên nhân, vì sao lần sửa trước chưa đủ.
3. **Dev sửa** (`agents/iz-dev-code.md`).
4. **Test lại:** hot reload, chạy case lỗi trước, rồi chạy lại toàn bộ để bắt regression. Còn lỗi thì quay về bước 1.

Dừng lại hỏi user khi:
- Chưa từng được đồng ý sửa code cho ticket này (vào thẳng Test): hỏi một lần trước khi sửa.
- Phải đổi cách làm đã chốt, đụng DB/schema hoặc dữ liệu, hoặc sửa ngoài phạm vi ticket.
- Đã `MAX_FIX_ROUNDS` vòng (`config/workflow.env`, thiếu thì 3) mà chưa đạt: tóm tắt đã thử gì, còn lỗi gì, đề xuất hướng đi.
- Đang test trên Staging: sửa ở local chưa lên Staging.

Lỗi có từ trước, không do ticket: ghi lại cho user, không tự sửa, không tính vào vòng lặp.

## Test nhanh (chỉ khi user nói rõ "test nhanh")
Vẫn làm giai đoạn 2, rồi:
1. **Lập test case** từ ticket (bước tái hiện bug hoặc các luồng của yêu cầu mới, kèm kết quả mong đợi), gồm case thường, case biên và regression quanh đoạn code vừa sửa. Liệt kê ngắn cho user trước khi chạy.
2. **Chạy từng case trên giao diện thật:** thao tác thật từng bước, không gọi thẳng API hay DB thay cho thao tác (Playwright chạy ngầm vẫn tính, vì đi qua giao diện thật), trước mỗi case nói ngắn đang test gì. Kiểm tra thêm lỗi JS và request. Không test trên HTML render tĩnh thay cho app thật; kiểm tra phụ phải ghi rõ và case đó đặt `BLOCKED`.
3. **Chụp ảnh thật** ở bước quan trọng, tối thiểu 1 ảnh kết quả mỗi case, **lưu ngay thành file** vào `tmp/tw-<id>/` (vd `case1-disabled.jpg`). Chưa có ảnh file thì chưa tính là đã test.
4. **Báo kết quả** đúng bảng sau (giữ tên cột), không bọc khối code để user copy dán vào Teamwork:

   | # | Case | Role / type | Result | Evidence |
   |---|------|-------------|--------|----------|
   | 1 | <case, tiếng Anh> | <role/loại> | PASS / FAIL / BLOCKED | /path/trang<br>![shot](tmp/tw-<id>/case1.jpg) |

   - `Case`: tiếng Anh, ngắn, nêu hành động và kết quả mong đợi.
   - `Result`: `BLOCKED` khi không test được (ghi lý do dưới bảng). Không báo `PASS` nếu chưa thấy kết quả.
   - `Evidence`: path trang hoặc ID, bỏ host `localhost:8080`, rồi ảnh nhúng. Ảnh không hiện thì gửi thêm bằng `SendUserFile` (`display: "render"`).
5. Test làm đổi dữ liệu local thì ghi đã đổi gì.
6. Đạt, lỗi hay blocked thì xử lý như giai đoạn 4.
