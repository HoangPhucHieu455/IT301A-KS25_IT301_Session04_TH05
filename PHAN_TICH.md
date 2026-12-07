# Phân tích và thiết kế: lịch sử ví ZaloPay

## 1. Input / Output

| Chức năng | Dữ liệu nhập (kiểu) | Kết quả in ra khi hợp lệ | Thông báo trong các bẫy |
|---|---|---|---|
| 1. Xem số dư và khoản chi lớn nhất | Không nhập thêm (sử dụng danh sách `txs` kiểu `list[list]`) | - Luôn in `Số dư: <tiền> (tính bằng <đệ quy hoặc vòng lặp>, <n> giao dịch)` (`len <= 500` dùng đệ quy, `> 500` dùng vòng lặp).<br>- Nếu `len(txs) <= 500`: in thêm `Khoản chi lớn nhất: <Mã> <Số tiền>` (hoặc `Chưa có khoản chi nào.`). | - Lịch sử rỗng / chỉ có `NAP`: số dư đúng, khoản chi lớn nhất trả `None` và in `Chưa có khoản chi nào.`<br>- Nhiều khoản chi bằng nhau: lấy khoản đứng trước.<br>- Lịch sử > 500 (tới 100.000): tự chuyển sang vòng lặp, không tràn stack. |
| 2. Nạp hoặc chi | `kind_input` (`str`), `amount_input` (`str`) | Tự sinh mã `ZP<STT 3 chữ số>` nối vào cuối `txs`, in `Đã ghi <Mã>. Số dư: <Số dư mới>` (chi đúng bằng số dư còn `0đ` vẫn hợp lệ) | Lịch sử giữ nguyên, in:<br>- `Lỗi: Loại phải là NAP hoặc CHI`<br>- `Lỗi: Số tiền phải là số nguyên dương`<br>- `Lỗi: Số dư không đủ: còn <tiền>` |
| 3. Nạp lịch sử dài (giả lập) | Không nhập thêm | Nạp lịch sử mẫu kèm 20.000 giao dịch giả lập (`20006` giao dịch) và in `Đã nạp lịch sử 20006 giao dịch.` | Không phát sinh lỗi |
| 4. Đo đệ quy và vòng lặp | Không nhập thêm | In bảng thời gian `timeit` (ms/lần) cho `n = 200, 400, 800` và dòng `Đệ quy với 5000 giao dịch: gặp RecursionError` | Tự bắt `RecursionError` bên trong `recursion_fails(5000)` nên chương trình không bị dừng |
| Menu chính (1–5) | `choice` (`str`) | Chạy chức năng 1–4; chọn `5` in `Đã đăng xuất ví. Tạm biệt!` và thoát | Nhập ngoài `1..5` (`abc`, `7`, rỗng...): `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5.` |

## 2. Luồng chương trình

```plaintext
BƯỚC 1: Khởi tạo txs = make_txs() (6 giao dịch mẫu ban đầu).
BƯỚC 2: Vòng lặp chính (while True):
    2.1. Hiển thị menu 1..5 và đọc choice.
    2.2. Rẽ nhánh theo choice:
        - choice == "1" (Xem số dư & khoản chi lớn nhất):
            + Gọi balance(txs): nếu len(txs) <= 500 gọi net_rec(txs), ngược lại gọi net_loop(txs).
            + In dòng số dư kèm phương pháp tính và tổng số giao dịch.
            + Nếu len(txs) <= 500: gọi largest_spend(txs) để in khoản CHI lớn nhất.
        - choice == "2" (Nạp hoặc chi):
            + Hỏi loại giao dịch (NAP/CHI) và số tiền.
            + Gọi add_tx(txs, kind, amount) trong try/except ValueError; in mã mới hoặc thông báo lỗi.
        - choice == "3" (Nạp lịch sử dài):
            + Gán txs = make_txs() + make_big_txs(20000) và in tổng số giao dịch.
        - choice == "4" (Đo thực nghiệm):
            + Chạy benchmark((200, 400, 800)) bằng timeit, in bảng ms và kết quả recursion_fails(5000).
        - choice == "5" (Thoát):
            + In "Đã đăng xuất ví. Tạm biệt!" rồi break.
        - Khác:
            + In "Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5."
```

## 3. Call stack của net_rec

**Hình call stack với 3 giao dịch đầu** `txs = [["ZP001", "NAP", 500000], ["ZP002", "CHI", 45000], ["ZP003", "CHI", 120000]]`:
```plaintext
[Đỉnh Stack khi đạt độ sâu lớn nhất i = 3]
┌──────────────────────────────────────────────────────────┐
│ Khung 4: net_rec(txs, i=3) -> i >= 3 (cơ sở) -> trả 0    │
├──────────────────────────────────────────────────────────┤
│ Khung 3: net_rec(txs, i=2) -> chờ -120000 + net_rec(3)   │
├──────────────────────────────────────────────────────────┤
│ Khung 2: net_rec(txs, i=1) -> chờ  -45000 + net_rec(2)   │
├──────────────────────────────────────────────────────────┤
│ Khung 1: net_rec(txs, i=0) -> chờ +500000 + net_rec(1)   │
└──────────────────────────────────────────────────────────┘
Quay lui: 0 -> -120000 -> -165000 -> +335000
```

- **Số khung cùng lúc với `n` giao dịch và bộ nhớ phụ:** Dù đã truyền chỉ số `i` để không tạo lát cắt list mới, mỗi lời gọi chưa tính xong phép cộng vẫn phải nằm chờ trên Call Stack cho tới khi chạm `i == n`. Do đó tại thời điểm sâu nhất có **`n + 1` khung hàm (stack frames)** tồn tại đồng thời trên stack $\rightarrow$ độ phức tạp bộ nhớ phụ là **$O(n)$**.
- **`sys.getrecursionlimit()` trên máy đo:** **`1000`**.
  - Vì giới hạn mặc định chỉ cho phép tối đa khoảng `1.000` tầng lời gọi lồng nhau trên Python Call Stack, khi truyền `5.000` giao dịch (`net_rec` cần `5.001` khung lồng nhau), Python chặn lại ngay lập tức và ném `RecursionError: maximum recursion depth exceeded`.

## 4. Đệ quy và vòng lặp

**Phiên bản Python, máy đo:** `Python 3.12.11` trên Windows 11 (`AMD64 Family 25 Model 97 Stepping 2`).

| n | Đệ quy (ms) | Vòng lặp (ms) |
|---|---|---|
| 200 | `0.058` | `0.019` |
| 400 | `0.136` | `0.039` |
| 800 | `0.277` | `0.075` |

| Tiêu chí | Đệ quy (`net_rec`) | Vòng lặp (`net_loop`) |
|---|---|---|
| Thời gian | Chậm hơn khoảng **3–3,6 lần** (cùng $O(n)$ nhưng tốn chi phí tạo/hủy khung hàm mỗi bước) | Nhanh hơn rõ rệt ($O(n)$ với hằng số nhỏ, chỉ cập nhật biến cục bộ) |
| Bộ nhớ phụ | **$O(n)$** (tích lũy `n + 1` stack frames) | **$O(1)$** (chỉ giữ vài biến vô hướng `running_balance`, `tx`) |
| An toàn với lịch sử dài | **Không an toàn** — sập với `RecursionError` khi `n >= 1000` | **An toàn tuyệt đối** — xử lý mượt `20.000` hay `100.000` giao dịch |

**Vì sao không sửa bằng cách tăng giới hạn đệ quy (`sys.setrecursionlimit`)?**
1. **Nguy cơ sập cứng tiến trình (Stack Overflow cấp hệ điều hành):** Ngăn xếp C của luồng hệ điều hành (OS thread stack, đặc biệt trên Windows thường chỉ vài MB) có kích thước cố định; nếu nâng giới hạn Python lên hàng chục nghìn hay hàng trăm nghìn tầng, tiến trình Python có thể tràn bộ nhớ ngăn xếp C và bị hệ điều hành đóng đột ngột (*Segmentation fault / Stack overflow crash*) mà `try/except` không thể bắt được.
2. **Lãng phí RAM và chậm không cần thiết:** Mỗi khung hàm Python chiếm hàng trăm byte bộ nhớ và tốn thời gian cấp phát, trong khi bài toán cộng dồn tuần tự viết bằng vòng lặp vừa ngắn gọn, nhanh gấp hơn 3 lần, vừa chỉ dùng $O(1)$ bộ nhớ với mọi quy mô lịch sử giao dịch.
