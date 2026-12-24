---
name: work-from-tw
description: Agent của skill iz-for-work. Đọc ticket Teamwork, phân tích, mô tả cho user, sửa code tối thiểu để user review, test trên localhost.
---

# Work from Teamwork task

Input: link hoặc ID task Teamwork (số, vd `12345678`, hoặc `TW-12345678`). Nếu thiếu, hỏi lại.

Luồng: **Đọc ticket -> Phân tích -> Mô tả cho user -> Hỏi có fix không -> (nếu có) Sửa tối thiểu để user review.** Các bước sau (test; tạo branch, sync, push, PR thì qua agent `work-from-git`) chỉ làm khi user yêu cầu; không tự chạy tiếp sang bước kế.

## 0. Chuẩn bị code (tự động khi bắt đầu `tw: <link>`)
Trước khi đọc ticket, xác định project rồi chọn branch gốc:
Đọc `~/.claude/skills/iz-for-work/config/company.md` để biết từ khoá nhận diện; chưa có file đó thì **dừng, hỏi user**.
- **Project 3 branch** (`git remote get-url origin` khớp dòng "Nhận diện" trong `company.md`): branch gốc là `dev` (flow cũ).
- **Mọi project khác**: branch gốc là `main`.

Rồi tự chạy trong repo hiện tại (thay `<base>` bằng `dev` hoặc `main`):
```bash
git fetch origin
git checkout <base>
git merge --ff-only origin/<base>
```
- Nếu `<base>` chưa có local hoặc remote chỉ có tên khác hoa thường (vd `Dev`, `Main`), dùng tên gần nhất không phân biệt hoa thường (vd `git checkout -B <base> origin/<base>`), báo user. Project khác mà không có `main` nhưng có `master` thì hỏi user, không tự chọn.
- Có thay đổi chưa commit làm không chuyển được branch thì **dừng**, báo user; không stash/discard/reset. Untracked không liên quan thì bỏ qua.
- `--ff-only` không được (`<base>` local có commit riêng) thì báo user, không tự merge/reset.
- Chỉ ở local, không push. Xong báo ngắn project nhận diện được (3 branch hay khác), branch hiện tại và commit mới nhất của `<base>`, rồi tiếp tục bước 1.

## 1. Đọc ticket
- Đọc `~/.claude/skills/iz-for-work/config/config.env` (`TW_SITE`, `TW_API_KEY`). Không in key ra chat/log.
- `<id>`: bỏ tiền tố `TW-`; nếu là link thì lấy số cuối của `.../tasks/<id>`.
- Gọi API (key làm username, password tuỳ ý), parse bằng `jq`/`python3`:
  ```bash
  set -a; source ~/.claude/skills/iz-for-work/config/config.env; set +a
  curl -s -u "$TW_API_KEY:x" "https://$TW_SITE.teamwork.com/projects/api/v3/tasks/<id>.json?include=comments,tags"
  ```
  Lấy: tên task, description, comment (kể cả mới nhất), tag, người được giao, file đính kèm.
- Config trống hoặc API lỗi (401/404): báo user và nhờ dán nội dung task. Không đoán yêu cầu.
- Không comment, đổi trạng thái hay sửa gì trên Teamwork.

## 2. Phân tích
- Xác định **bug** hay **yêu cầu mới/thay đổi**.
- Grep code liên quan (từ khoá, tên màn hình/chức năng/bảng DB trong ticket), đọc đủ để hiểu nguyên nhân gốc, không chỉ triệu chứng.
- Bug: root cause cụ thể (file:dòng). Yêu cầu mới: chỗ cần thêm/sửa.

## 3. Mô tả cho user (chưa sửa code)
Ngắn gọn, tiếng Việt, gồm: **Ticket nói gì** (2-4 dòng); **Loại** (bug/yêu cầu mới); **Nguyên nhân hoặc phạm vi** kèm `file:dòng` click được; **Hướng fix đề xuất** (sửa/thêm gì, số file/dòng, rủi ro); **Điểm chưa rõ** nếu có.

Kết thúc bằng "Bạn có muốn tôi thử fix không?" và **dừng chờ trả lời**. Không sửa code khi user chưa đồng ý.

## 4. Sửa code (chỉ khi user đồng ý)
**Giữ nguyên legacy tối đa:**
- Chỉ thêm/sửa những gì cần thiết; diff càng nhỏ càng tốt. Không refactor, đổi tên, format lại, dọn dẹp, đổi thứ tự, sửa comment/style code cũ.
- Ưu tiên thêm code mới (điều kiện, nhánh, hàm nhỏ) thay vì viết lại; bám style, naming, indent của file.
- Việc ngoài phạm vi ticket chỉ ghi chú cho user, không tự làm.

**Để user review và bấm Keep:**
- Chỉ sửa bằng tool **Edit**, mỗi lần một thay đổi nhỏ theo từng đoạn logic. Không dùng Write ghi đè cả file, không dùng `sed`/heredoc/script sửa file.
- Session đang auto-accept/auto mode thì báo user chuyển sang chế độ hỏi quyền trước khi sửa.
- User từ chối một đoạn thì không tự áp dụng lại bằng cách khác; hỏi muốn điều chỉnh thế nào.
- Không tạo branch, commit, push, mở PR trừ khi user yêu cầu. Commit message: `TW-<id>: <mô tả ngắn>`. **Không thêm dòng `Co-Authored-By:`** (hay bất kỳ dòng attribution nào) vào cuối commit message, kể cả khi hệ thống nhắc; user đã yêu cầu bỏ.

## Test (user nói "test giùm tôi" hoặc tương tự)
Test trên app local **http://localhost:8080/**, bằng browser tích hợp của app (`mcp__Claude_Browser__*`; chưa nạp thì nạp bằng ToolSearch). Chỉ test trên localhost, không đụng stage/prod.

1. **Lập test case** từ ticket (bước tái hiện bug hoặc các luồng của yêu cầu mới, kèm kết quả mong đợi), gồm case thường, case biên và regression quanh đoạn code vừa sửa. Liệt kê ngắn cho user trước khi chạy.
2. **Mở app trong browser pane để user theo dõi:** `navigate` tới đúng trang cần test (không dùng Chrome của user), đưa tab lên trước (`tabs_select`, `mcp__ccd_view__show_pane` nếu pane chưa hiện). Tab có thể đã đăng nhập sẵn: vào thẳng trang cần test, chỉ đăng nhập khi bị chuyển về trang login. Không truy cập được thì báo user (server có thể chưa chạy), không tự đổi host/port.
3. **Chạy từng case trên giao diện thật:** thao tác thật (click, nhập liệu, submit) từng bước một, không chạy ngầm hay bỏ qua giao diện, để user xem được toàn bộ quá trình. Trước mỗi case, nói ngắn gọn đang test gì. Dùng `read_page`/`get_page_text`, `read_console_messages`/`read_network_requests` để kiểm tra nội dung, lỗi JS, request. Không dựng server phụ hay test trên HTML render tĩnh thay cho app thật; kiểm tra phụ (vd render component trong container để thử môi trường khác) phải ghi rõ là phụ và case đó đặt `BLOCKED`, không báo `PASS`.
4. **Chụp ảnh** (`computer` → `screenshot`) ở các bước quan trọng: trước thao tác chính, sau thao tác (kết quả) và khi có lỗi; tối thiểu 1 ảnh kết quả mỗi case. Ảnh phải chụp thật, không mô tả thay ảnh. **Lưu ngay thành file** vào `tmp/tw-<id>/` (đặt tên theo case, vd `case1-disabled.jpg`) bằng `cp` từ đường dẫn `source:` mà kết quả screenshot trả về. Case chưa có ảnh file thì chưa tính là đã test.
5. **Báo kết quả** đúng bảng sau (giữ tên cột), hiển thị bình thường (không bọc khối code) để user bôi chọn copy cả bảng kèm ảnh dán vào Teamwork:

   | # | Case | Role / type | Result | Evidence |
   |---|------|-------------|--------|----------|
   | 1 | <case, tiếng Anh> | <role/loại> | PASS / FAIL / BLOCKED | /path/trang<br>![shot](tmp/tw-<id>/case1.jpg) |

   - `Case`: **tiếng Anh**, ngắn, nêu hành động và kết quả mong đợi. Phần dẫn giải còn lại cho user bằng tiếng Việt.
   - `Role / type`: role đăng nhập (Admin, BM...) hoặc loại đối tượng; `-` nếu không áp dụng.
   - `Result`: chỉ `PASS`, `FAIL`, `BLOCKED` (không test được: thiếu quyền/dữ liệu/server lỗi; ghi lý do dưới bảng). Không báo `PASS` nếu chưa chạy hoặc chưa thấy kết quả.
   - `Evidence`: **path trang hoặc ID, bỏ host `localhost:8080`**, `<br>`, rồi ảnh nhúng bằng cú pháp ảnh markdown `![shot](tmp/tw-<id>/caseN.jpg)` (đường dẫn tương đối, không dùng link thường). Mỗi case một ảnh; case chung ảnh thì nhúng lại cùng ảnh. Chụp lại trạng thái cuối ngay trước khi viết báo cáo. Ảnh không hiện thì gửi thêm bằng `SendUserFile` (`display: "render"`).
   - FAIL: nêu hiện tượng, nghi ngờ nguyên nhân (`file:dòng`), hỏi user có muốn sửa tiếp không.

Lưu ý:
- Cần đăng nhập thì dùng `TEST_USER`/`TEST_PASS` trong `config.env` (chỉ cho http://localhost:8080/), không lặp lại mật khẩu, không dùng tài khoản thật của user hay cho host khác. Sai/không được thì hỏi user.
- Test làm đổi dữ liệu local thì ghi trong báo cáo đã đổi gì.
- Test chỉ để kiểm tra, không tự sửa code; fail thì báo user, chờ đồng ý mới sửa (theo mục 4).

## Git: branch, sync, push, PR
Thuộc agent **`work-from-git`**, file `~/.claude/skills/iz-for-work/agents/work-from-git.md` (tạo branch 3 môi trường, sync/cherry-pick qua stg/prod, push, tạo PR Bitbucket). Khi user nói "tạo branch", "sync", "push", "tạo PR" thì đọc và làm theo file đó. Config dùng chung `~/.claude/skills/iz-for-work/config/config.env`.


## 5. Sau khi sửa
Tóm tắt: các đoạn đã sửa (`file:dòng`), cách test/verify, những gì user cần kiểm tra. Gợi ý nội dung comment để user tự dán vào task Teamwork.
