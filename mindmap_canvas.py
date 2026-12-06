"""
mindmap_canvas.py - Trình tạo sơ đồ tư duy cốt truyện, tuyến nhân vật & vẽ tự do hỗ trợ bút cảm ứng (Windows Ink / Stylus).
"""

import math
import uuid
import tkinter as tk
from tkinter import ttk, simpledialog, messagebox


NODE_CATEGORIES = {
    "Cốt lõi": "#6C8EEF",
    "Nhân vật": "#E57373",
    "Sự kiện": "#FFB74D",
    "Địa điểm": "#81C784",
    "Bí mật / Twist": "#BA68C8",
}

TEMPLATES = {
    "Cốt truyện (Mind Map)": {
        "nodes": [
            {"id": "t_root", "x": 450, "y": 270, "title": "Chủ đề Trung tâm", "category": "Cốt lõi", "note": ""},
            {"id": "t_1", "x": 200, "y": 150, "title": "Nhân vật chính", "category": "Nhân vật", "note": ""},
            {"id": "t_2", "x": 700, "y": 150, "title": "Biến cố mở đầu", "category": "Sự kiện", "note": ""},
            {"id": "t_3", "x": 200, "y": 390, "title": "Thế giới / Luật lệ", "category": "Địa điểm", "note": ""},
            {"id": "t_4", "x": 700, "y": 390, "title": "Cao trào & Kết", "category": "Bí mật / Twist", "note": ""},
        ],
        "edges": [
            {"from": "t_root", "to": "t_1", "label": "Chính"},
            {"from": "t_root", "to": "t_2", "label": "Khởi phát"},
            {"from": "t_root", "to": "t_3", "label": "Bối cảnh"},
            {"from": "t_root", "to": "t_4", "label": "Hướng tới"},
        ],
    },
    "Tuyến nhân vật (Character Web)": {
        "nodes": [
            {"id": "c_mc", "x": 450, "y": 270, "title": "Nhân vật Chính", "category": "Nhân vật", "note": ""},
            {"id": "c_ally", "x": 200, "y": 180, "title": "Đồng minh / Tri kỷ", "category": "Nhân vật", "note": ""},
            {"id": "c_mentor", "x": 200, "y": 360, "title": "Người dẫn dắt", "category": "Nhân vật", "note": ""},
            {"id": "c_antag", "x": 720, "y": 270, "title": "Phản diện chính", "category": "Bí mật / Twist", "note": ""},
        ],
        "edges": [
            {"from": "c_mc", "to": "c_ally", "label": "Tin tưởng"},
            {"from": "c_mc", "to": "c_mentor", "label": "Học hỏi"},
            {"from": "c_mc", "to": "c_antag", "label": "Đối đầu"},
            {"from": "c_ally", "to": "c_antag", "label": "Bí mật liên hệ?"},
        ],
    },
    "Dòng thời gian (Plot Timeline)": {
        "nodes": [
            {"id": "p_1", "x": 120, "y": 260, "title": "1. Thế giới bình thường", "category": "Địa điểm", "note": ""},
            {"id": "p_2", "x": 310, "y": 260, "title": "2. Biến cố mở đầu", "category": "Sự kiện", "note": ""},
            {"id": "p_3", "x": 500, "y": 260, "title": "3. Bước ngoặt giữa", "category": "Bí mật / Twist", "note": ""},
            {"id": "p_4", "x": 690, "y": 260, "title": "4. Khủng hoảng", "category": "Sự kiện", "note": ""},
            {"id": "p_5", "x": 880, "y": 260, "title": "5. Cao trào & Kết", "category": "Cốt lõi", "note": ""},
        ],
        "edges": [
            {"from": "p_1", "to": "p_2", "label": "→"},
            {"from": "p_2", "to": "p_3", "label": "→"},
            {"from": "p_3", "to": "p_4", "label": "→"},
            {"from": "p_4", "to": "p_5", "label": "→"},
        ],
    },
}


class MindMapPanel(tk.Frame):
    def __init__(self, master, storage, theme: dict):
        super().__init__(master, bg=theme["bg"])
        self.storage = storage
        self.theme = theme

        self.tool_mode = "select"  # select | add_node | connect | pen | highlighter | eraser
        self.pen_color = "#FFD54F"
        self.pen_width = 3

        self._selected_node_id = None
        self._connect_source_id = None
        self._drag_data = {"node_id": None, "x": 0, "y": 0}
        self._pan_data = {"active": False, "x": 0, "y": 0}
        self._current_stroke = None
        self._stroke_canvas_ids = []

        self._build_ui()
        self.redraw_all()

    def _build_ui(self):
        t = self.theme
        toolbar = tk.Frame(self, bg=t["sidebar_bg"], padx=10, pady=8)
        toolbar.pack(fill="x")

        # Mode buttons
        self.mode_buttons = {}
        tools = [
            ("select", "✋ Chọn / Kéo"),
            ("add_node", "➕ Thêm Node"),
            ("connect", "🔗 Nối dây"),
            ("pen", "✒️ Bút vẽ (Stylus)"),
            ("highlighter", "🖍️ Bút nhớ"),
            ("eraser", "🧹 Tẩy nét"),
        ]
        for key, label in tools:
            btn = tk.Button(
                toolbar,
                text=label,
                command=lambda k=key: self.set_tool(k),
                bg=t["panel_bg"],
                fg=t["fg"],
                relief="flat",
                padx=9,
                pady=4,
                font=("Segoe UI", 9, "bold"),
                cursor="hand2",
            )
            btn.pack(side="left", padx=2)
            self.mode_buttons[key] = btn

        # Pen color & width
        sep = tk.Frame(toolbar, width=2, bg=t["border"])
        sep.pack(side="left", fill="y", padx=8)

        tk.Label(toolbar, text="Màu bút:", bg=t["sidebar_bg"], fg=t["fg_muted"], font=("Segoe UI", 9)).pack(side="left")
        for col in ("#FFD54F", "#64B5F6", "#EF5350", "#81C784", "#FFFFFF"):
            b = tk.Button(
                toolbar,
                bg=col,
                width=2,
                relief="flat",
                command=lambda c=col: self._set_pen_color(c),
                cursor="hand2",
            )
            b.pack(side="left", padx=2)

        self.width_var = tk.IntVar(value=3)
        tk.Scale(
            toolbar,
            from_=2,
            to=12,
            orient="horizontal",
            variable=self.width_var,
            command=lambda v: setattr(self, "pen_width", int(v)),
            bg=t["sidebar_bg"],
            fg=t["fg"],
            highlightthickness=0,
            length=70,
            showvalue=False,
        ).pack(side="left", padx=4)

        # Right side controls: Template & Actions
        right = tk.Frame(toolbar, bg=t["sidebar_bg"])
        right.pack(side="right")

        self.template_var = tk.StringVar(value="Cốt truyện (Mind Map)")
        tpl_combo = ttk.Combobox(
            right,
            textvariable=self.template_var,
            values=list(TEMPLATES.keys()),
            state="readonly",
            width=24,
        )
        tpl_combo.pack(side="left", padx=4)
        tk.Button(
            right,
            text="Áp dụng mẫu",
            command=self._apply_template,
            bg=t["panel_bg"],
            fg=t["fg"],
            relief="flat",
            padx=8,
            pady=4,
            cursor="hand2",
        ).pack(side="left", padx=2)
        tk.Button(
            right,
            text="Hoàn tác nét",
            command=self._undo_ink,
            bg=t["panel_bg"],
            fg=t["fg"],
            relief="flat",
            padx=8,
            pady=4,
            cursor="hand2",
        ).pack(side="left", padx=2)
        tk.Button(
            right,
            text="Xóa Node chọn",
            command=self._delete_selected_node,
            bg=t["danger"],
            fg="#FFFFFF",
            relief="flat",
            padx=8,
            pady=4,
            cursor="hand2",
        ).pack(side="left", padx=2)

        # Hint bar
        self.hint_lbl = tk.Label(
            self,
            text="Mẹo: Kéo chuột phải để di chuyển bảng vẽ | Nhấp đúp vào Node để sửa nội dung | Hỗ trợ bút cảm ứng Windows Ink ở chế độ Bút vẽ.",
            bg=t["panel_bg"],
            fg=t["fg_muted"],
            font=("Segoe UI", 9),
            anchor="w",
            padx=12,
            pady=4,
        )
        self.hint_lbl.pack(fill="x")

        # Main Canvas
        self.canvas = tk.Canvas(
            self,
            bg=t["canvas_bg"],
            highlightthickness=0,
            cursor="arrow",
        )
        self.canvas.pack(fill="both", expand=True)

        self.canvas.bind("<ButtonPress-1>", self._on_left_down)
        self.canvas.bind("<B1-Motion>", self._on_left_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_left_up)
        self.canvas.bind("<Double-Button-1>", self._on_double_click)
        self.canvas.bind("<ButtonPress-3>", self._on_pan_start)
        self.canvas.bind("<B3-Motion>", self._on_pan_move)
        self.canvas.bind("<ButtonRelease-3>", self._on_pan_end)
        self.canvas.bind("<Configure>", lambda _e: self._draw_grid())

        self.set_tool("select")

    def set_tool(self, mode: str):
        self.tool_mode = mode
        self._connect_source_id = None
        t = self.theme
        for k, btn in self.mode_buttons.items():
            if k == mode:
                btn.config(bg=t["accent"], fg=t["accent_fg"])
            else:
                btn.config(bg=t["panel_bg"], fg=t["fg"])

        cursors = {
            "select": "arrow",
            "add_node": "crosshair",
            "connect": "hand2",
            "pen": "pencil",
            "highlighter": "pencil",
            "eraser": "dotbox",
        }
        self.canvas.config(cursor=cursors.get(mode, "arrow"))

    def _set_pen_color(self, col: str):
        self.pen_color = col
        if self.tool_mode not in ("pen", "highlighter"):
            self.set_tool("pen")

    def _mm_data(self) -> dict:
        return self.storage.data.setdefault("mindmap", {"nodes": [], "edges": [], "ink_strokes": []})

    def _draw_grid(self):
        self.canvas.delete("grid")
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        step = 40
        col = self.theme["grid_line"]
        for x in range(0, w + step, step):
            self.canvas.create_line(x, 0, x, h, fill=col, tags="grid")
        for y in range(0, h + step, step):
            self.canvas.create_line(0, y, w, y, fill=col, tags="grid")
        self.canvas.tag_lower("grid")

    def redraw_all(self):
        self.canvas.delete("all")
        self._draw_grid()
        mm = self._mm_data()
        node_map = {n["id"]: n for n in mm.get("nodes", [])}

        # Draw edges
        for edge in mm.get("edges", []):
            n1 = node_map.get(edge["from"])
            n2 = node_map.get(edge["to"])
            if not n1 or not n2:
                continue
            self.canvas.create_line(
                n1["x"],
                n1["y"],
                n2["x"],
                n2["y"],
                fill=self.theme["fg_muted"],
                width=2,
                arrow=tk.LAST,
                smooth=True,
                tags=("edge",),
            )
            if edge.get("label"):
                mx, my = (n1["x"] + n2["x"]) / 2, (n1["y"] + n2["y"]) / 2
                self.canvas.create_text(
                    mx,
                    my - 10,
                    text=edge["label"],
                    fill=self.theme["fg_muted"],
                    font=("Segoe UI", 8, "italic"),
                    tags=("edge",),
                )

        # Draw nodes
        for n in mm.get("nodes", []):
            self._draw_node(n)

        # Draw ink strokes
        for idx, stroke in enumerate(mm.get("ink_strokes", [])):
            pts = stroke.get("points", [])
            if len(pts) >= 4:
                self.canvas.create_line(
                    *pts,
                    fill=stroke.get("color", "#FFD54F"),
                    width=stroke.get("width", 3),
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                    smooth=True,
                    stipple="gray50" if stroke.get("highlighter") else "",
                    tags=("ink", f"ink_{idx}"),
                )

    def _draw_node(self, node: dict):
        x, y = node["x"], node["y"]
        w, h = 156, 56
        cat_col = NODE_CATEGORIES.get(node.get("category", "Cốt lõi"), self.theme["accent"])
        is_sel = (node["id"] == self._selected_node_id) or (node["id"] == self._connect_source_id)
        outline_col = "#FFFFFF" if is_sel else cat_col
        outline_w = 3 if is_sel else 2

        tag = f"node_{node['id']}"
        self.canvas.create_rectangle(
            x - w / 2,
            y - h / 2,
            x + w / 2,
            y + h / 2,
            fill=self.theme["panel_bg"],
            outline=outline_col,
            width=outline_w,
            tags=("node", tag),
        )
        # Category top bar
        self.canvas.create_rectangle(
            x - w / 2,
            y - h / 2,
            x + w / 2,
            y - h / 2 + 16,
            fill=cat_col,
            outline="",
            tags=("node", tag),
        )
        self.canvas.create_text(
            x,
            y - h / 2 + 8,
            text=node.get("category", "Cốt lõi"),
            fill="#121417",
            font=("Segoe UI", 7, "bold"),
            tags=("node", tag),
        )
        self.canvas.create_text(
            x,
            y + 7,
            text=node.get("title", "Node"),
            fill=self.theme["fg"],
            font=("Segoe UI", 9, "bold"),
            width=w - 14,
            justify="center",
            tags=("node", tag),
        )

    def _find_node_at(self, x: float, y: float) -> dict | None:
        for n in reversed(self._mm_data().get("nodes", [])):
            if abs(x - n["x"]) <= 78 and abs(y - n["y"]) <= 28:
                return n
        return None

    def _on_left_down(self, event):
        x, y = event.x, event.y
        if self.tool_mode == "select":
            node = self._find_node_at(x, y)
            self._selected_node_id = node["id"] if node else None
            if node:
                self._drag_data = {"node_id": node["id"], "x": x, "y": y}
            self.redraw_all()

        elif self.tool_mode == "add_node":
            title = simpledialog.askstring("Thêm Node", "Tên nút ý tưởng / sự kiện:", parent=self)
            if title and title.strip():
                node = {
                    "id": "n_" + str(uuid.uuid4())[:8],
                    "x": x,
                    "y": y,
                    "title": title.strip(),
                    "category": "Sự kiện",
                    "note": "",
                }
                self._mm_data().setdefault("nodes", []).append(node)
                self._selected_node_id = node["id"]
                self.storage.save()
                self.redraw_all()

        elif self.tool_mode == "connect":
            node = self._find_node_at(x, y)
            if not node:
                self._connect_source_id = None
                self.redraw_all()
                return
            if self._connect_source_id is None:
                self._connect_source_id = node["id"]
                self.redraw_all()
            else:
                if self._connect_source_id != node["id"]:
                    label = simpledialog.askstring("Nhãn kết nối", "Mối liên hệ (có thể bỏ trống):", parent=self) or ""
                    self._mm_data().setdefault("edges", []).append(
                        {"from": self._connect_source_id, "to": node["id"], "label": label.strip()}
                    )
                    self.storage.save()
                self._connect_source_id = None
                self.redraw_all()

        elif self.tool_mode in ("pen", "highlighter"):
            is_hl = self.tool_mode == "highlighter"
            self._current_stroke = {
                "color": self.pen_color,
                "width": (self.pen_width * 4) if is_hl else self.pen_width,
                "highlighter": is_hl,
                "points": [x, y],
            }

        elif self.tool_mode == "eraser":
            self._erase_near(x, y)

    def _on_left_drag(self, event):
        x, y = event.x, event.y
        if self.tool_mode == "select" and self._drag_data["node_id"]:
            dx = x - self._drag_data["x"]
            dy = y - self._drag_data["y"]
            self._drag_data["x"] = x
            self._drag_data["y"] = y
            for n in self._mm_data().get("nodes", []):
                if n["id"] == self._drag_data["node_id"]:
                    n["x"] += dx
                    n["y"] += dy
                    break
            self.redraw_all()

        elif self.tool_mode in ("pen", "highlighter") and self._current_stroke:
            pts = self._current_stroke["points"]
            last_x, last_y = pts[-2], pts[-1]
            if math.hypot(x - last_x, y - last_y) >= 2.0:
                pts.extend([x, y])
                self.canvas.create_line(
                    last_x,
                    last_y,
                    x,
                    y,
                    fill=self._current_stroke["color"],
                    width=self._current_stroke["width"],
                    capstyle=tk.ROUND,
                    stipple="gray50" if self._current_stroke["highlighter"] else "",
                    tags=("ink_live",),
                )

        elif self.tool_mode == "eraser":
            self._erase_near(x, y)

    def _on_left_up(self, _event):
        if self.tool_mode == "select" and self._drag_data["node_id"]:
            self._drag_data["node_id"] = None
            self.storage.save()

        elif self.tool_mode in ("pen", "highlighter") and self._current_stroke:
            if len(self._current_stroke["points"]) >= 4:
                self._mm_data().setdefault("ink_strokes", []).append(self._current_stroke)
                self.storage.save()
            self._current_stroke = None
            self.redraw_all()

    def _erase_near(self, x: float, y: float, radius: float = 18.0):
        strokes = self._mm_data().get("ink_strokes", [])
        kept = []
        changed = False
        for s in strokes:
            pts = s.get("points", [])
            hit = False
            for i in range(0, len(pts), 2):
                if math.hypot(pts[i] - x, pts[i + 1] - y) <= radius:
                    hit = True
                    break
            if hit:
                changed = True
            else:
                kept.append(s)
        if changed:
            self._mm_data()["ink_strokes"] = kept
            self.storage.save()
            self.redraw_all()

    def _on_double_click(self, event):
        node = self._find_node_at(event.x, event.y)
        if not node:
            return
        self._edit_node_dialog(node)

    def _edit_node_dialog(self, node: dict):
        t = self.theme
        dlg = tk.Toplevel(self)
        dlg.title("Chỉnh sửa Node")
        dlg.geometry("380x260")
        dlg.configure(bg=t["bg"])
        dlg.transient(self)
        dlg.grab_set()

        tk.Label(dlg, text="Tiêu đề:", bg=t["bg"], fg=t["fg"], font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(12, 2))
        title_var = tk.StringVar(value=node.get("title", ""))
        tk.Entry(dlg, textvariable=title_var, bg=t["editor_bg"], fg=t["fg"], insertbackground=t["fg"]).pack(fill="x", padx=14, ipady=4)

        tk.Label(dlg, text="Phân loại:", bg=t["bg"], fg=t["fg"], font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(10, 2))
        cat_var = tk.StringVar(value=node.get("category", "Cốt lõi"))
        ttk.Combobox(dlg, textvariable=cat_var, values=list(NODE_CATEGORIES.keys()), state="readonly").pack(fill="x", padx=14)

        tk.Label(dlg, text="Ghi chú ngắn:", bg=t["bg"], fg=t["fg"], font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(10, 2))
        note_var = tk.StringVar(value=node.get("note", ""))
        tk.Entry(dlg, textvariable=note_var, bg=t["editor_bg"], fg=t["fg"], insertbackground=t["fg"]).pack(fill="x", padx=14, ipady=4)

        def save_node():
            node["title"] = title_var.get().strip() or node["title"]
            node["category"] = cat_var.get()
            node["note"] = note_var.get()
            self.storage.save()
            self.redraw_all()
            dlg.destroy()

        tk.Button(dlg, text="Lưu thay đổi", command=save_node, bg=t["accent"], fg=t["accent_fg"], relief="flat", padx=14, pady=6).pack(pady=14)

    def _on_pan_start(self, event):
        self._pan_data = {"active": True, "x": event.x, "y": event.y}

    def _on_pan_move(self, event):
        if not self._pan_data["active"]:
            return
        dx = event.x - self._pan_data["x"]
        dy = event.y - self._pan_data["y"]
        self._pan_data["x"] = event.x
        self._pan_data["y"] = event.y
        mm = self._mm_data()
        for n in mm.get("nodes", []):
            n["x"] += dx
            n["y"] += dy
        for s in mm.get("ink_strokes", []):
            pts = s.get("points", [])
            for i in range(0, len(pts), 2):
                pts[i] += dx
                pts[i + 1] += dy
        self.redraw_all()

    def _on_pan_end(self, _event):
        if self._pan_data["active"]:
            self._pan_data["active"] = False
            self.storage.save()

    def _undo_ink(self):
        strokes = self._mm_data().get("ink_strokes", [])
        if strokes:
            strokes.pop()
            self.storage.save()
            self.redraw_all()

    def _delete_selected_node(self):
        if not self._selected_node_id:
            return
        mm = self._mm_data()
        mm["nodes"] = [n for n in mm.get("nodes", []) if n["id"] != self._selected_node_id]
        mm["edges"] = [
            e for e in mm.get("edges", []) if e["from"] != self._selected_node_id and e["to"] != self._selected_node_id
        ]
        self._selected_node_id = None
        self.storage.save()
        self.redraw_all()

    def _apply_template(self):
        tpl_name = self.template_var.get()
        tpl = TEMPLATES.get(tpl_name)
        if not tpl:
            return
        if not messagebox.askyesno(
            "Áp dụng mẫu sơ đồ",
            f"Áp dụng mẫu '{tpl_name}' sẽ thay thế các Node hiện tại trên bảng vẽ (nét vẽ bút vẫn giữ nguyên). Tiếp tục?",
            parent=self,
        ):
            return
        mm = self._mm_data()
        mm["mode"] = tpl_name
        mm["nodes"] = [dict(n) for n in tpl["nodes"]]
        mm["edges"] = [dict(e) for e in tpl["edges"]]
        self.storage.save()
        self.redraw_all()
