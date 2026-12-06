"""
idea_prompts.py - Bộ câu hỏi phá bí ý tưởng (Anti-Writer's Block) giúp tác giả khai thông mạch truyện.
"""

import tkinter as tk
from tkinter import ttk, messagebox


PROMPT_PACKS = {
    "1. Khai thác Nhân vật sâu sắc": [
        "Nhân vật này đang che giấu bí mật gì mà nếu lộ ra, mọi thứ họ trân trọng sẽ sụp đổ?",
        "Điều gì khiến họ thức giấc lúc 3 giờ sáng với nỗi ân hận hoặc sợ hãi?",
        "Họ sẵn sàng làm điều tàn nhẫn hoặc ích kỷ nào để bảo vệ mục tiêu của mình?",
        "Nếu bị tước đi thế mạnh lớn nhất ngay lúc này, họ sẽ xoay xở bằng cách nào?",
        "Ai là người duy nhất có thể khiến nhân vật này mất bình tĩnh chỉ bằng một câu nói?",
        "Thói quen nhỏ nào của họ vô tình tiết lộ quá khứ mà họ muốn chôn giấu?",
    ],
    "2. Tháo gỡ Nút thắt Cốt truyện": [
        "Điều tồi tệ nhất (nhưng hoàn toàn hợp lý) có thể ập xuống ngay sau cảnh này là gì?",
        "Nếu nhân vật chính vừa đưa ra quyết định sai lầm, hậu quả dây chuyền sẽ lan rộng ra sao?",
        "Có nhân vật phụ nào đang âm thầm hưởng lợi từ mâu thuẫn hiện tại không?",
        "Nếu một lời nói dối từ 2 chương trước bị phanh phui ngay bây giờ thì sao?",
        "Làm thế nào để tăng gấp đôi áp lực thời gian (deadline/nguy hiểm) cho cảnh này?",
        "Cảnh này có thể kết thúc bằng một câu hỏi mở hoặc cú lật (twist) nhỏ nào?",
    ],
    "3. Gợi tả Bối cảnh & Giác quan": [
        "Không gian này có mùi vị gì đặc trưng (mùi mưa ẩm, khói thuốc, gỗ mục, nước hoa cũ)?",
        "Âm thanh nền nào đang lặp đi lặp lại khiến bầu không khí trở nên căng thẳng hoặc cô đơn?",
        "Ánh sáng trong cảnh đang chiếu từ đâu và nó che khuất điều gì trong bóng tối?",
        "Một đồ vật nhỏ bé, tưởng chừng vô dụng trong phòng có thể kể câu chuyện gì về chủ nhân?",
        "Thời tiết hoặc nhiệt độ lúc này tác động thế nào đến tâm trạng và cử chỉ nhân vật?",
    ],
    "4. Xung đột & Cao trào": [
        "Trong cảnh này, hai nhân vật muốn hai thứ đối lập nhau hoàn toàn — cụ thể là gì?",
        "Cái giá đắt nhất mà nhân vật phải trả nếu muốn chiến thắng ở chặng này là gì?",
        "Đâu là ranh giới đạo đức mà nhân vật từng thề sẽ không bao giờ bước qua?",
        "Sự phản bội hoặc hiểu lầm nào sẽ gây tổn thương sâu sắc nhất vào đúng khoảnh khắc này?",
        "Nếu nhân vật chọn im lặng thay vì bùng nổ, sự im lặng đó mang thông điệp gì?",
    ],
    "5. Hội thoại Sắc bén (Subtext)": [
        "Nhân vật A đang hỏi một đằng, nhưng thực chất muốn thăm dò điều gì ở Nhân vật B?",
        "Điều gì cả hai người đều biết rõ nhưng tuyệt đối không dám nói thẳng ra thành lời?",
        "Nếu cắt bỏ hết những câu chào hỏi xã giao, câu thoại đầu tiên đầy sức nặng sẽ là gì?",
        "Nhân vật nào đang nắm quyền kiểm soát cuộc trò chuyện, và câu nói nào làm đảo ngược thế cờ?",
        "Hành động cơ thể nào (gõ ngón tay, né ánh mắt, rót trà) diễn đạt cảm xúc tốt hơn lời thoại?",
    ],
}


class IdeaPromptsWindow(tk.Toplevel):
    def __init__(self, master, theme: dict, on_insert_to_chapter, on_insert_to_note):
        super().__init__(master)
        self.theme = theme
        self.on_insert_to_chapter = on_insert_to_chapter
        self.on_insert_to_note = on_insert_to_note
        self.title("Kho Câu Hỏi Phá Bí Ý Tưởng")
        self.geometry("780x560")
        self.configure(bg=theme["bg"])
        self.transient(master)

        self._current_pack = list(PROMPT_PACKS.keys())[0]
        self._current_q_idx = 0
        self._build_ui()
        self._render_question()

    def _build_ui(self):
        t = self.theme
        header = tk.Frame(self, bg=t["sidebar_bg"], pady=10, padx=16)
        header.pack(fill="x")
        tk.Label(
            header,
            text="Bộ Câu Hỏi Phá Bí Ý Tưởng",
            font=("Segoe UI", 14, "bold"),
            bg=t["sidebar_bg"],
            fg=t["fg"],
        ).pack(side="left")
        tk.Label(
            header,
            text="Trả lời nhanh 2–3 câu để khơi thông mạch truyện",
            font=("Segoe UI", 9),
            bg=t["sidebar_bg"],
            fg=t["fg_muted"],
        ).pack(side="right")

        body = tk.Frame(self, bg=t["bg"], padx=16, pady=12)
        body.pack(fill="both", expand=True)

        # Category selector
        top_row = tk.Frame(body, bg=t["bg"])
        top_row.pack(fill="x", pady=(0, 10))
        tk.Label(top_row, text="Chủ đề:", font=("Segoe UI", 10, "bold"), bg=t["bg"], fg=t["fg"]).pack(side="left")

        self.pack_var = tk.StringVar(value=self._current_pack)
        combo = ttk.Combobox(
            top_row,
            textvariable=self.pack_var,
            values=list(PROMPT_PACKS.keys()),
            state="readonly",
            width=42,
        )
        combo.pack(side="left", padx=10)
        combo.bind("<<ComboboxSelected>>", self._on_pack_changed)

        self.counter_lbl = tk.Label(top_row, text="", font=("Segoe UI", 9), bg=t["bg"], fg=t["fg_muted"])
        self.counter_lbl.pack(side="right")

        # Question card
        q_card = tk.Frame(body, bg=t["panel_bg"], highlightbackground=t["border"], highlightthickness=1, padx=16, pady=16)
        q_card.pack(fill="x", pady=(0, 12))

        self.q_label = tk.Label(
            q_card,
            text="",
            font=("Georgia", 13, "bold"),
            bg=t["panel_bg"],
            fg=t["accent"],
            wraplength=700,
            justify="left",
        )
        self.q_label.pack(anchor="w")

        nav_row = tk.Frame(q_card, bg=t["panel_bg"])
        nav_row.pack(fill="x", pady=(12, 0))
        tk.Button(
            nav_row,
            text="← Câu trước",
            command=self._prev_q,
            bg=t["sidebar_bg"],
            fg=t["fg"],
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
        ).pack(side="left")
        tk.Button(
            nav_row,
            text="Câu tiếp theo →",
            command=self._next_q,
            bg=t["accent"],
            fg=t["accent_fg"],
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
        ).pack(side="left", padx=8)

        # Answer area
        tk.Label(
            body,
            text="Câu trả lời / Ý tưởng vừa nảy ra:",
            font=("Segoe UI", 10, "bold"),
            bg=t["bg"],
            fg=t["fg"],
        ).pack(anchor="w", pady=(0, 4))

        self.answer_text = tk.Text(
            body,
            font=("Georgia", 12),
            bg=t["editor_bg"],
            fg=t["fg"],
            insertbackground=t["fg"],
            relief="flat",
            highlightbackground=t["border"],
            highlightthickness=1,
            padx=12,
            pady=10,
            wrap="word",
            height=10,
        )
        self.answer_text.pack(fill="both", expand=True)

        # Action buttons
        btn_row = tk.Frame(body, bg=t["bg"], pady=10)
        btn_row.pack(fill="x")
        tk.Button(
            btn_row,
            text="Chèn vào Chương đang viết",
            command=lambda: self._insert("chapter"),
            bg=t["accent"],
            fg=t["accent_fg"],
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
        ).pack(side="left")
        tk.Button(
            btn_row,
            text="Lưu thành Ghi chú mới",
            command=lambda: self._insert("note"),
            bg=t["panel_bg"],
            fg=t["fg"],
            font=("Segoe UI", 10),
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=10)

    def _on_pack_changed(self, _event=None):
        self._current_pack = self.pack_var.get()
        self._current_q_idx = 0
        self._render_question()

    def _prev_q(self):
        qs = PROMPT_PACKS[self._current_pack]
        self._current_q_idx = (self._current_q_idx - 1) % len(qs)
        self._render_question()

    def _next_q(self):
        qs = PROMPT_PACKS[self._current_pack]
        self._current_q_idx = (self._current_q_idx + 1) % len(qs)
        self._render_question()

    def _render_question(self):
        qs = PROMPT_PACKS[self._current_pack]
        self.q_label.config(text=qs[self._current_q_idx])
        self.counter_lbl.config(text=f"Câu {self._current_q_idx + 1} / {len(qs)}")

    def _insert(self, target: str):
        ans = self.answer_text.get("1.0", "end").strip()
        if not ans:
            messagebox.showwarning("Chưa có nội dung", "Hãy viết vài dòng câu trả lời trước khi chèn.", parent=self)
            return
        q = PROMPT_PACKS[self._current_pack][self._current_q_idx]
        formatted = f"\n[Gợi ý: {q}]\n{ans}\n"
        if target == "chapter":
            self.on_insert_to_chapter(formatted)
        else:
            self.on_insert_to_note(f"Ý tưởng: {self._current_pack}", f"# {q}\n\n{ans}\n")
        self.answer_text.delete("1.0", "end")
        self._next_q()
