"""
workflow_engine.py - Chế độ Lộ trình Tác giả (Author Workflow) 5 bước giúp không mất định hướng và duy trì động lực.
"""

import tkinter as tk
from tkinter import ttk
from storage import count_words


WORKFLOW_STAGES = [
    {
        "id": "stage_1",
        "title": "Bước 1: Hạt giống & Định hướng (Premise)",
        "subtitle": "Chốt ý tưởng lõi trong 1–2 câu để không bị lạc đề giữa chừng.",
        "tip": "Mẹo giữ lửa: Đừng cố hoàn hảo ngay từ đầu. Chỉ cần biết 'Ai muốn gì' và 'Điều gì cản trở họ'.",
        "tasks": [
            ("s1_logline", "Viết 1 câu tóm tắt cốt truyện (Logline) ở ô bên dưới"),
            ("s1_genre", "Xác định thể loại & tông giọng chủ đạo (trinh thám, kỳ ảo, đời thường...)"),
            ("s1_ending", "Phác thảo sơ bộ cảm giác/hướng kết thúc mà bạn muốn hướng tới"),
        ],
        "action_label": "Mở Ghi chú Ý tưởng",
        "action_target": "notes",
    },
    {
        "id": "stage_2",
        "title": "Bước 2: Nhân vật & Thế giới (World & Cast)",
        "subtitle": "Tạo điểm tựa vững chắc trước khi viết chương dài.",
        "tip": "Mẹo giữ lửa: Chỉ cần 3 nhân vật trụ cột có mục tiêu rõ ràng là đủ bắt đầu.",
        "tasks": [
            ("s2_mc", "Hoàn thiện hồ sơ Nhân vật chính (Mục tiêu, Nỗi sợ, Khuyết điểm)"),
            ("s2_antag", "Xác định Nhân vật đối kháng / Lực cản chính"),
            ("s2_world", "Ghi chú 3–5 quy luật hoặc đặc trưng không thể phá vỡ của bối cảnh"),
        ],
        "action_label": "Dùng Bộ Câu Hỏi Nhân vật",
        "action_target": "prompts",
    },
    {
        "id": "stage_3",
        "title": "Bước 3: Sơ đồ Cốt truyện (Story Mapping)",
        "subtitle": "Nhìn toàn cảnh câu chuyện bằng sơ đồ tư duy hoặc bút cảm ứng.",
        "tip": "Mẹo giữ lửa: Thấy được bức tranh tổng thể sẽ triệt tiêu cảm giác 'không biết viết gì tiếp'.",
        "tasks": [
            ("s3_inciting", "Đặt Biến cố mở đầu (Inciting Incident) trên Sơ đồ tư duy"),
            ("s3_midpoint", "Xác định Bước ngoặt giữa truyện (Midpoint)"),
            ("s3_climax", "Nối các tuyến nhân vật tới Cao trào (Climax)"),
        ],
        "action_label": "Mở Sơ đồ Tư duy",
        "action_target": "mindmap",
    },
    {
        "id": "stage_4",
        "title": "Bước 4: Viết Nháp Theo Chặng Nhỏ (Micro-Sprint)",
        "subtitle": "Chia nhỏ mục tiêu thành từng phiên 300–500 chữ, bật Focus Guard để giữ kỷ luật.",
        "tip": "Mẹo giữ lửa: Bản nháp đầu tiên được quyền tệ! Cấm vừa viết vừa sửa câu chữ quá kỹ.",
        "tasks": [
            ("s4_ch1", "Hoàn thành Chương 1 theo mục tiêu chữ đề ra"),
            ("s4_streak", "Duy trì chuỗi viết tối thiểu 3 ngày liên tiếp"),
            ("s4_focus", "Bật Chế độ Ép buộc (Focus Guard) trong ít nhất 1 phiên 25 phút"),
        ],
        "action_label": "Vào Trang Viết Tập Trung (Zen)",
        "action_target": "write",
    },
    {
        "id": "stage_5",
        "title": "Bước 5: Biên tập & Hoàn thiện (Revision)",
        "subtitle": "Rà soát lỗ hổng logic, nhịp độ và cảm xúc từng chương.",
        "tip": "Mẹo giữ lửa: Đọc lại bản nháp như một độc giả mới, đánh dấu chỗ chùng nhịp để cắt hoặc thêm xung đột.",
        "tasks": [
            ("s5_holes", "Kiểm tra lại các câu hỏi bỏ ngỏ và lỗ hổng logic giữa các chương"),
            ("s5_pacing", "Cắt bỏ các đoạn miêu tả thừa làm chậm cao trào"),
            ("s5_export", "Xuất bản thảo hoàn chỉnh ra file .md / .txt"),
        ],
        "action_label": "Xuất Bản Thảo",
        "action_target": "export",
    },
]


class WorkflowPanel(tk.Frame):
    def __init__(self, master, storage, theme: dict, on_navigate):
        super().__init__(master, bg=theme["bg"])
        self.storage = storage
        self.theme = theme
        self.on_navigate = on_navigate
        self.check_vars = {}
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        t = self.theme
        # Top Progress Banner
        self.banner = tk.Frame(self, bg=t["sidebar_bg"], padx=20, pady=16)
        self.banner.pack(fill="x")

        title_row = tk.Frame(self.banner, bg=t["sidebar_bg"])
        title_row.pack(fill="x")
        tk.Label(
            title_row,
            text="Lộ Trình Tác Giả (Author Workflow)",
            font=("Segoe UI", 16, "bold"),
            bg=t["sidebar_bg"],
            fg=t["fg"],
        ).pack(side="left")

        self.streak_lbl = tk.Label(
            title_row,
            text="",
            font=("Segoe UI", 11, "bold"),
            bg=t["sidebar_bg"],
            fg=t["warning"],
        )
        self.streak_lbl.pack(side="right")

        self.progress_lbl = tk.Label(
            self.banner,
            text="",
            font=("Segoe UI", 10),
            bg=t["sidebar_bg"],
            fg=t["fg_muted"],
        )
        self.progress_lbl.pack(anchor="w", pady=(6, 4))

        self.progress_bar = ttk.Progressbar(self.banner, mode="determinate", maximum=100)
        self.progress_bar.pack(fill="x", pady=(2, 0))

        # Premise anchor bar
        premise_box = tk.Frame(self, bg=t["panel_bg"], padx=16, pady=12, highlightbackground=t["border"], highlightthickness=1)
        premise_box.pack(fill="x", padx=20, pady=12)

        tk.Label(
            premise_box,
            text="Kim chỉ nam (Logline 1 câu để không bao giờ lạc hướng):",
            font=("Segoe UI", 10, "bold"),
            bg=t["panel_bg"],
            fg=t["accent"],
        ).pack(anchor="w")

        row = tk.Frame(premise_box, bg=t["panel_bg"])
        row.pack(fill="x", pady=(6, 0))
        self.premise_var = tk.StringVar()
        self.premise_entry = tk.Entry(
            row,
            textvariable=self.premise_var,
            font=("Georgia", 11),
            bg=t["editor_bg"],
            fg=t["fg"],
            insertbackground=t["fg"],
            relief="flat",
        )
        self.premise_entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        tk.Button(
            row,
            text="Lưu Kim chỉ nam",
            command=self._save_premise,
            bg=t["accent"],
            fg=t["accent_fg"],
            relief="flat",
            padx=12,
            pady=5,
            cursor="hand2",
        ).pack(side="right")

        # Scrollable stages list
        canvas = tk.Canvas(self, bg=t["bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self.stages_frame = tk.Frame(canvas, bg=t["bg"])
        self.stages_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.stages_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True, padx=(20, 0), pady=(0, 16))
        scrollbar.pack(side="right", fill="y", pady=(0, 16))

        self._render_stages()

    def _render_stages(self):
        t = self.theme
        for w in self.stages_frame.winfo_children():
            w.destroy()
        self.check_vars.clear()

        checked = set(self.storage.data.get("workflow", {}).get("checked_items", []))

        for idx, stage in enumerate(WORKFLOW_STAGES):
            card = tk.Frame(
                self.stages_frame,
                bg=t["panel_bg"],
                highlightbackground=t["border"],
                highlightthickness=1,
                padx=16,
                pady=14,
            )
            card.pack(fill="x", pady=8, padx=(0, 12))

            top = tk.Frame(card, bg=t["panel_bg"])
            top.pack(fill="x")
            tk.Label(
                top,
                text=stage["title"],
                font=("Segoe UI", 12, "bold"),
                bg=t["panel_bg"],
                fg=t["fg"],
            ).pack(side="left")

            tk.Button(
                top,
                text=stage["action_label"] + " →",
                command=lambda target=stage["action_target"]: self.on_navigate(target),
                bg=t["accent"],
                fg=t["accent_fg"],
                font=("Segoe UI", 9, "bold"),
                relief="flat",
                padx=10,
                pady=4,
                cursor="hand2",
            ).pack(side="right")

            tk.Label(
                card,
                text=stage["subtitle"],
                font=("Segoe UI", 9),
                bg=t["panel_bg"],
                fg=t["fg_muted"],
            ).pack(anchor="w", pady=(2, 8))

            for task_id, task_text in stage["tasks"]:
                var = tk.BooleanVar(value=(task_id in checked))
                self.check_vars[task_id] = var
                cb = tk.Checkbutton(
                    card,
                    text=task_text,
                    variable=var,
                    command=lambda tid=task_id, v=var: self._toggle_task(tid, v.get()),
                    bg=t["panel_bg"],
                    fg=t["fg"],
                    selectcolor=t["editor_bg"],
                    activebackground=t["panel_bg"],
                    activeforeground=t["fg"],
                    font=("Segoe UI", 10),
                    anchor="w",
                )
                cb.pack(fill="x", pady=2)

            tk.Label(
                card,
                text=f"💡 {stage['tip']}",
                font=("Segoe UI", 9, "italic"),
                bg=t["panel_bg"],
                fg=t["success"],
                wraplength=760,
                justify="left",
            ).pack(anchor="w", pady=(8, 0))

    def _save_premise(self):
        self.storage.data.setdefault("workflow", {})["premise"] = self.premise_var.get().strip()
        self.storage.save()
        self.refresh()

    def _toggle_task(self, task_id: str, is_checked: bool):
        wf = self.storage.data.setdefault("workflow", {})
        items = set(wf.get("checked_items", []))
        if is_checked:
            items.add(task_id)
        else:
            items.discard(task_id)
        wf["checked_items"] = sorted(items)
        self.storage.save()
        self.refresh()

    def refresh(self):
        wf = self.storage.data.get("workflow", {})
        self.premise_var.set(wf.get("premise", ""))
        total_tasks = sum(len(s["tasks"]) for s in WORKFLOW_STAGES)
        done_tasks = len(set(wf.get("checked_items", [])))
        pct = int((done_tasks / total_tasks) * 100) if total_tasks else 0

        total_words = self.storage.get_total_chapter_words()
        today_words = self.storage.get_today_words()
        daily_goal = self.storage.data.get("settings", {}).get("daily_word_goal", 500)
        streak = self.storage.data.get("stats", {}).get("streak_days", 0)

        self.progress_bar["value"] = pct
        self.progress_lbl.config(
            text=f"Hoàn thành lộ trình: {done_tasks}/{total_tasks} mốc ({pct}%)  |  Hôm nay: {today_words}/{daily_goal} chữ  |  Tổng bản thảo: {total_words:,} chữ"
        )
        self.streak_lbl.config(text=f"🔥 Chuỗi viết: {streak} ngày")
