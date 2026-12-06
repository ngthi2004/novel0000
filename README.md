# NovelForge — Ứng dụng Viết Tiểu Thuyết Tập Trung cho Windows

NovelForge là ứng dụng desktop dành cho Windows (viết bằng Python + Tkinter + Win32 API), chạy **ngay lập tức không cần cài thêm thư viện ngoài**.

## Tính năng chính
1. **Trình quản lý Thư mục & Ghi chú (`Folder & Note Manager`)**: Tạo cây thư mục (Thế giới, Nhân vật, Cốt truyện, Ý tưởng...) và ghi chú tự do, tự động lưu cục bộ.
2. **Trình quản lý Chương (`Chapter Manager`)**: Tạo, sắp xếp thứ tự lên/xuống, theo dõi trạng thái (`Ý tưởng`, `Đang viết`, `Bản nháp 1`, `Hoàn thành`), đếm chữ trực tiếp và xuất bản thảo `.md` / `.txt`.
3. **Sơ đồ Tư duy & Vẽ Bút Cảm Ứng (`Mind Map & Stylus Ink`)**: Hỗ trợ 3 mẫu sơ đồ (Cốt truyện, Tuyến nhân vật, Dòng thời gian), kéo-thả Node, nối dây có nhãn, kết hợp **Bút vẽ cảm ứng / Bút nhớ / Tẩy nét** tương thích Windows Ink.
4. **Trình Giám sát & Chế độ Ép buộc (`Focus Guard`)**: Sử dụng Windows API kiểm tra cửa sổ đang mở. Nếu bạn lỡ chuyển sang ứng dụng khác (trình duyệt, mạng xã hội, game...) quá số giây quy định khi chưa đạt mục tiêu chữ, cửa sổ nhắc nhở sẽ bật lên trên cùng hỏi bạn có tiếp tục muốn viết truyện không (Chế độ Ép buộc yêu cầu gõ câu cam kết nếu muốn xin nghỉ 5 phút).
5. **Bộ Câu Hỏi Phá Bí Ý Tưởng (`Idea Prompts`)**: 5 bộ câu hỏi chuyên sâu (Nhân vật, Nút thắt, Giác quan, Xung đột, Hội thoại) giúp trả lời nhanh và chèn thẳng vào Chương hoặc Ghi chú.
6. **Giao diện Tập trung (`Zen Mode - F11`)**: 3 bảng màu dịu mắt (*Deep Focus*, *Warm Sepia*, *Minimal Slate*) và chế độ toàn màn hình ẩn toàn bộ thanh công cụ.
7. **Lộ trình Tác giả (`Author Workflow`)**: Quy trình 5 bước từ *Hạt giống → Nhân vật → Sơ đồ → Viết chặng nhỏ → Biên tập*, kèm Kim chỉ nam (Logline) và chuỗi ngày viết (Streak) để không bị mất hướng hay bỏ cuộc sớm.

## Cách chạy trên Windows
1. Cài đặt **Python 3.10+** (nếu máy chưa có, tải tại python.org — mặc định đã có sẵn `tkinter`).
2. Giải nén thư mục `NovelForge` và nhấp đúp **`run_app.bat`**.
3. *(Tùy chọn)* Nếu muốn đóng gói thành file `.exe` chạy không cần Python, nhấp đúp **`build_exe.bat`**.
