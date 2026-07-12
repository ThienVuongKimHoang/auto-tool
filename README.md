# ⚡ Auto Tool — Auto Click & Auto Key

Tool GUI đơn giản, tiếng Việt, hỗ trợ **tự động click chuột** và **tự động nhấn phím** (a, b, c, d, e, space, enter...).

## Cách chạy

**Cách 1 — Nhấp đúp:** mở file `chay_tool.command` (lần đầu có thể phải chuột phải → Open).

**Cách 2 — Terminal:**
```bash
cd ~/auto_tool
python3 auto_tool.py
```

## ⚠️ Cấp quyền (bắt buộc trên macOS)

Lần đầu chạy, macOS sẽ chặn việc điều khiển chuột/bàn phím. Vào:

**System Settings → Privacy & Security → Accessibility** → bật cho **Terminal** (hoặc app bạn dùng để chạy).

Nếu phím tắt F6/F7 không hoạt động, bật thêm ở **Input Monitoring** cho Terminal.

## Phím tắt toàn cục

| Phím | Chức năng |
|------|-----------|
| **F6** | Bật/Tắt Auto Click |
| **F7** | Bật/Tắt Auto Key |
| **F8** | Bật/Tắt Multi (nhiều phím song song) |
| **Esc** | Dừng tất cả |

Phím tắt dùng được cả khi cửa sổ tool không được focus — tiện khi bạn đang ở app/game khác.

## Tính năng

### 🖱 Auto Click
- Khoảng thời gian: phút / giây / mili-giây
- Nút chuột: Trái / Phải / Giữa
- Kiểu: click đơn / click đúp
- Số lần: vô hạn hoặc số lần cụ thể
- Vị trí: tại con trỏ hiện tại **hoặc** tọa độ cố định (X, Y)
- Nút "📍 Lấy vị trí chuột (sau 3 giây)" để bắt tọa độ nhanh

### ⌨ Auto Key
- Nhập phím: `abcde` hoặc `a,b,c,d,e` hoặc `space,enter`, `w,a,s,d`...
- Chế độ:
  - **Tuần tự**: a → b → c → d → e → a ...
  - **Ngẫu nhiên**: chọn ngẫu nhiên trong danh sách
  - **Đồng thời**: nhấn tất cả phím mỗi nhịp
- Khoảng thời gian: giây / mili-giây
- Số lần: vô hạn hoặc số lần cụ thể

### 🎯 Multi
Nhiều phím chạy **song song**, mỗi phím có **chu kỳ riêng độc lập**.
- Mỗi phím = 1 dòng, chạy trên luồng riêng.
- VD: A mỗi `5s`, B mỗi `10s` → trong 10 giây: **A nhấn 2 lần, B nhấn 1 lần**.
- Nhập `a,b,c` cùng lúc → tạo 3 dòng riêng cùng chu kỳ.
- Nhấp đúp 1 dòng để **Bật ✅ / Tắt ⬜** tạm thời.
- Bấm **▶ Chạy tất cả (F8)** để chạy đồng thời.

## Lưu ý
- Đặt khoảng thời gian quá nhỏ (vài mili-giây) có thể khiến máy phản hồi chậm. Luôn nhớ **Esc** để dừng.
- Tool này để tự động hóa tác vụ lặp lại / test. Hãy dùng đúng mục đích và tuân thủ quy định của ứng dụng bạn đang thao tác.
