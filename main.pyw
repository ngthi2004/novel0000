"""
main.pyw - NovelForge: Ứng dụng viết tiểu thuyết tập trung cho Windows.
"""

import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog

from ui_theme import THEMES, FONTS
from storage import ProjectStorage, count_words
from mindmap_canvas import MindMapPanel
from focus_guard import FocusGuardController
from idea_prompts import IdeaPromptsWindow
from workflow_engine import WorkflowPanel


CHAPTER_STATUSES = ["Ý tưởng", "Đang viết", "Bản nháp 1", "Hoàn thành"]


class NovelForgeApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("NovelForge — Không Gian Viết Tiểu Thuyết Tập Trung")
        self.root.geometry("1280x800")
        self.root.minsize(980, 640)

        self.storage = ProjectStorage()
        projects = self.storage.list_projects()
        if projects:
            self.storage.load_project(projects[0])
        else:
            self.storage.create_default_project("Tieu_Thuyet_Dau_Tay")

        theme_name = self.storage.data.get("settings", {}).get("theme", "Deep Focus (Tối dịu)")
        self.theme_name = theme_name if theme_name in THEMES else "Deep Focus (Tối dịu)"
        self.theme = THEMES[self.theme_name]

        self.zen_mode = False
        self.active_tab = "write"  # write | mindmap | workflow
        self.active_item_type = None  # "chapter" | "note"
        self.active_item_id = None
        self._last_saved_word_count = 0

        self.focus_guard = FocusGuardController(
            root=self.root,
            storage=self.storage,
            theme_getter=lambda: self.theme,
            on_return_to_write=self._on_return_from_guard,
        )

        self._build_ui()
        self._bind_shortcuts()
        self._load_initial_item()
        self._periodic_status_refresh()

    def _bind_shortcuts(self):
        self.root.bind("<F11>", lambda _e: self.toggle_zen_mode())
        self.root.bind("<Control-s>", lambda _e: self._save_current_editor(show_toast=True))
        self.root.bind("<Escape>", lambda _e: self.toggle_zen_mode(force=False) if self.zen_mode else None)

    def _build_ui(self):
        for w in self.root.winfo_children():
            w.destroy()

        t = self.theme
        self.root.configure(bg=t["bg"])

        # Top Bar
        self.topbar = tk.Frame(self.root, bg=t["sidebar_bg"], height=48, padx=12)
        self.topbar.pack(fill="x", side="top")

        tk.Label(
            self.topbar,
            text="✒️ NovelForge",
            font=("Segoe UI", 13, "bold"),
            bg=t["sidebar_bg"],
            fg=t["accent"],
        ).pack(side="left", padx=(0, 14))

        # Navigation tabs
        self.nav_btns = {}
        for key, label in [
            ("write", "📖 Chương & Ghi chú"),
            ("mindmap", "🧠 Sơ đồ Tư duy (Bút)"),
            ("workflow", "🧭 Lộ trình Tác giả"),
        ]:
            b = tk.Button(
                self.topbar,
                text=label,
                command=lambda k=key: self.switch_tab(k),
                bg=t["accent"] if self.active_tab == key else t["panel_bg"],
                fg=t["accent_fg"] if self.active_tab == key else t["fg"],
                font=("Segoe UI", 9, "bold"),
                relief="flat",
                padx=12,
                pady=6,
                cursor="hand2",
            )
            b.pack(side="left", padx=3, pady=6)
            self.nav_btns[key] = b

        tk.Button(
            self.topbar,
            text="💡 Phá Bí Ý Tưởng",
            command=self.open_prompts_window,
            bg=t["panel_bg"],
            fg=t["warning"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=6, pady=6)

        # Right controls
        tk.Button(
            self.topbar,
            text="🧘 Chế độ Tập trung (F11)",
            command=self.toggle_zen_mode,
            bg=t["panel_bg"],
            fg=t["fg"],
            font=("Segoe UI", 9),
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2",
        ).pack(side="right", padx=3, pady=6)

        self.guard_btn = tk.Button(
            self.topbar,
            text="🛡️ Ép buộc: TẮT",
            command=self.toggle_focus_guard,
            bg=t["panel_bg"],
            fg=t["fg_muted"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2",
        )
        self.guard_btn.pack(side="right", padx=3, pady=6)

        tk.Button(
            self.topbar,
            text="⚙️ Mục tiêu",
            command=self.open_goal_settings,
            bg=t["panel_bg"],
            fg=t["fg"],
            font=("Segoe UI", 9),
            relief="flat",
            padx=8,
            pady=6,
            cursor="hand2",
        ).pack(side="right", padx=3, pady=6)

        self.theme_var = tk.StringVar(value=self.theme_name)
        theme_combo = ttk.Combobox(
            self.topbar,
            textvariable=self.theme_var,
            values=list(THEMES.keys()),
            state="readonly",
            width=22,
        )
        theme_combo.pack(side="right", padx=6)
        theme_combo.bind("<<ComboboxSelected>>", self._on_theme_change)

        # Main Content Container
        self.content_area = tk.Frame(self.root, bg=t["bg"])
        self.content_area.pack(fill="both", expand=True)

        # Build 3 main views
        self._build_write_view()
        self.mindmap_panel = MindMapPanel(self.content_area, self.storage, t)
        self.workflow_panel = WorkflowPanel(self.content_area, self.storage, t, on_navigate=self._handle_workflow_nav)

        # Status Bar
        self.statusbar = tk.Frame(self.root, bg=t["sidebar_bg"], height=28, padx=14)
        self.statusbar.pack(fill="x", side="bottom")
        self.status_left = tk.Label(self.statusbar, text="", font=("Segoe UI", 9), bg=t["sidebar_bg"], fg=t["fg_muted"])
        self.status_left.pack(side="left", pady=4)
        self.status_right = tk.Label(self.statusbar, text="", font=("Segoe UI", 9), bg=t["sidebar_bg"], fg=t["accent"])
        self.status_right.pack(side="right", pady=4)

        self.switch_tab(self.active_tab)

    def _build_write_view(self):
        t = self.theme
        self.write_view = tk.Frame(self.content_area, bg=t["bg"])

        # Left Sidebar (Chapters + Folder/Note Manager)
        self.sidebar = tk.Frame(self.write_view, bg=t["sidebar_bg"], width=290)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Project Header
        proj_bar = tk.Frame(self.sidebar, bg=t["sidebar_bg"], padx=10, pady=8)
        proj_bar.pack(fill="x")
        tk.Label(
            proj_bar,
            text=self.storage.data.get("project_name", "Dự án"),
            font=("Segoe UI", 11, "bold"),
            bg=t["sidebar_bg"],
            fg=t["fg"],
        ).pack(side="left")
        tk.Button(
            proj_bar,
            text="Xuất .MD",
            command=self._export_novel,
            bg=t["panel_bg"],
            fg=t["fg"],
            font=("Segoe UI", 8),
            relief="flat",
            padx=6,
            pady=2,
            cursor="hand2",
        ).pack(side="right")

        # Section 1: Chapters
        ch_hdr = tk.Frame(self.sidebar, bg=t["panel_bg"], padx=10, pady=6)
        ch_hdr.pack(fill="x")
        tk.Label(ch_hdr, text="📚 DANH SÁCH CHƯƠNG", font=("Segoe UI", 9, "bold"), bg=t["panel_bg"], fg=t["accent"]).pack(side="left")
        tk.Button(ch_hdr, text="+ Chương", command=self._add_chapter, bg=t["accent"], fg=t["accent_fg"], font=("Segoe UI", 8, "bold"), relief="flat", padx=6, cursor="hand2").pack(side="right")

        ch_frame = tk.Frame(self.sidebar, bg=t["sidebar_bg"], height=190)
        ch_frame.pack(fill="x", padx=6, pady=4)
        ch_frame.pack_propagate(False)

        self.chapter_listbox = tk.Listbox(
            ch_frame,
            bg=t["editor_bg"],
            fg=t["fg"],
            selectbackground=t["select_bg"],
            selectforeground=t["fg"],
            relief="flat",
            highlightthickness=0,
            font=("Segoe UI", 9),
        )
        self.chapter_listbox.pack(fill="both", expand=True)
        self.chapter_listbox.bind("<<ListboxSelect>>", self._on_select_chapter)

        ch_tools = tk.Frame(self.sidebar, bg=t["sidebar_bg"], padx=6)
        ch_tools.pack(fill="x", pady=(0, 6))
        for txt, cmd in [("▲", lambda: self._move_chapter(-1)), ("▼", lambda: self._move_chapter(1)), ("Đổi tên", self._rename_chapter), ("Xóa", self._delete_chapter)]:
            tk.Button(ch_tools, text=txt, command=cmd, bg=t["panel_bg"], fg=t["fg_muted"], font=("Segoe UI", 8), relief="flat", padx=6, cursor="hand2").pack(side="left", padx=2)

        # Section 2: Folder & Note Manager
        note_hdr = tk.Frame(self.sidebar, bg=t["panel_bg"], padx=10, pady=6)
        note_hdr.pack(fill="x")
        tk.Label(note_hdr, text="🗂️ THƯ MỤC GHI CHÚ", font=("Segoe UI", 9, "bold"), bg=t["panel_bg"], fg=t["accent"]).pack(side="left")
        tk.Button(note_hdr, text="+ Note", command=self._add_note, bg=t["accent"], fg=t["accent_fg"], font=("Segoe UI", 8, "bold"), relief="flat", padx=6, cursor="hand2").pack(side="right")
        tk.Button(note_hdr, text="+ Thư mục", command=self._add_folder, bg=t["sidebar_bg"], fg=t["fg"], font=("Segoe UI", 8), relief="flat", padx=6, cursor="hand2").pack(side="right", padx=4)

        tree_frame = tk.Frame(self.sidebar, bg=t["sidebar_bg"], padx=6, pady=4)
        tree_frame.pack(fill="both", expand=True)

        self.note_tree = ttk.Treeview(tree_frame, show="tree", selectmode="browse")
        self.note_tree.pack(fill="both", expand=True)
        self.note_tree.bind("<<TreeviewSelect>>", self._on_select_tree_item)

        note_tools = tk.Frame(self.sidebar, bg=t["sidebar_bg"], padx=6, pady=6)
        note_tools.pack(fill="x")
        tk.Button(note_tools, text="Đổi tên", command=self._rename_tree_item, bg=t["panel_bg"], fg=t["fg_muted"], font=("Segoe UI", 8), relief="flat", padx=8, cursor="hand2").pack(side="left", padx=2)
        tk.Button(note_tools, text="Xóa mục chọn", command=self._delete_tree_item, bg=t["panel_bg"], fg=t["danger"], font=("Segoe UI", 8), relief="flat", padx=8, cursor="hand2").pack(side="right", padx=2)

        # Center Focused Editor Area
        self.editor_outer = tk.Frame(self.write_view, bg=t["bg"])
        self.editor_outer.pack(side="left", fill="both", expand=True)

        # Centered column for distraction-free reading/writing
        self.editor_col = tk.Frame(self.editor_outer, bg=t["editor_bg"], padx=36, pady=24)
        self.editor_col.pack(fill="both", expand=True, padx=40, pady=18)

        meta_bar = tk.Frame(self.editor_col, bg=t["editor_bg"])
        meta_bar.pack(fill="x", pady=(0, 8))

        self.title_var = tk.StringVar()
        self.title_entry = tk.Entry(
            meta_bar,
            textvariable=self.title_var,
            font=FONTS["editor_title"],
            bg=t["editor_bg"],
            fg=t["fg"],
            insertbackground=t["fg"],
            relief="flat",
        )
        self.title_entry.pack(side="left", fill="x", expand=True)

        self.status_var = tk.StringVar(value="Đang viết")
        self.status_combo = ttk.Combobox(meta_bar, textvariable=self.status_var, values=CHAPTER_STATUSES, state="readonly", width=13)
        self.status_combo.pack(side="right", padx=4)
        self.status_combo.bind("<<ComboboxSelected>>", lambda _e: self._save_current_editor())

        tk.Frame(self.editor_col, height=1, bg=t["border"]).pack(fill="x", pady=(4, 12))

        self.editor_text = tk.Text(
            self.editor_col,
            font=FONTS["editor"],
            bg=t["editor_bg"],
            fg=t["fg"],
            insertbackground=t["accent"],
            selectbackground=t["select_bg"],
            relief="flat",
            wrap="word",
            spacing1=4,
            spacing2=4,
            spacing3=8,
            undo=True,
        )
        self.editor_text.pack(fill="both", expand=True)
        self.editor_text.bind("<KeyRelease>", self._on_editor_key)

        self._refresh_sidebar_lists()

    def _refresh_sidebar_lists(self):
        self.chapter_listbox.delete(0, "end")
        for idx, ch in enumerate(self.storage.data.get("chapters", []), start=1):
            wc = count_words(ch.get("content", ""))
            self.chapter_listbox.insert("end", f"{idx}. {ch['title']}  ({wc} chữ)")

        for item in self.note_tree.get_children():
            self.note_tree.delete(item)

        folders = self.storage.data.get("folders", [])
        notes = self.storage.data.get("notes", [])

        for f in folders:
            parent_iid = f"folder_{f['parent_id']}" if f.get("parent_id") else ""
            if parent_iid and not self.note_tree.exists(parent_iid):
                parent_iid = ""
            self.note_tree.insert(parent_iid, "end", iid=f"folder_{f['id']}", text=f"📁 {f['name']}", open=True)

        for n in notes:
            parent_iid = f"folder_{n['folder_id']}" if self.note_tree.exists(f"folder_{n['folder_id']}") else ""
            self.note_tree.insert(parent_iid, "end", iid=f"note_{n['id']}", text=f"📝 {n['title']}")

    def _load_initial_item(self):
        chapters = self.storage.data.get("chapters", [])
        if chapters:
            self.chapter_listbox.selection_set(0)
            self._open_chapter(chapters[0]["id"])

    def _open_chapter(self, chapter_id: str):
        self._save_current_editor()
        ch = self.storage.get_chapter(chapter_id)
        if not ch:
            return
        self.active_item_type = "chapter"
        self.active_item_id = chapter_id
        self.title_var.set(ch["title"])
        self.status_var.set(ch.get("status", "Đang viết"))
        self.status_combo.pack(side="right", padx=4)
        self.editor_text.delete("1.0", "end")
        self.editor_text.insert("1.0", ch.get("content", ""))
        self._last_saved_word_count = count_words(ch.get("content", ""))
        self._update_status_bar()

    def _open_note(self, note_id: str):
        self._save_current_editor()
        n = self.storage.get_note(note_id)
        if not n:
            return
        self.active_item_type = "note"
        self.active_item_id = note_id
        self.title_var.set(n["title"])
        self.status_combo.pack_forget()
        self.editor_text.delete("1.0", "end")
        self.editor_text.insert("1.0", n.get("content", ""))
        self._last_saved_word_count = count_words(n.get("content", ""))
        self._update_status_bar()

    def _save_current_editor(self, show_toast: bool = False):
        if not self.active_item_id:
            return
        content = self.editor_text.get("1.0", "end-1c")
        title = self.title_var.get().strip() or "Không tiêu đề"
        new_wc = count_words(content)
        delta = max(0, new_wc - self._last_saved_word_count)
        self._last_saved_word_count = new_wc

        if self.active_item_type == "chapter":
            self.storage.record_words_written(delta)
            self.storage.update_chapter(
                self.active_item_id,
                title=title,
                status=self.status_var.get(),
                content=content,
            )
        elif self.active_item_type == "note":
            self.storage.update_note(self.active_item_id, title=title, content=content)

        if show_toast:
            self._refresh_sidebar_lists()
            self.status_right.config(text="✓ Đã lưu bản thảo")

    def _on_editor_key(self, _event=None):
        content = self.editor_text.get("1.0", "end-1c")
        wc = count_words(content)
        if abs(wc - self._last_saved_word_count) >= 5:
            self._save_current_editor()
        self._update_status_bar()

    def _on_select_chapter(self, _event=None):
        sel = self.chapter_listbox.curselection()
        if not sel:
            return
        chapters = self.storage.data.get("chapters", [])
        if sel[0] < len(chapters):
            self._open_chapter(chapters[sel[0]]["id"])

    def _on_select_tree_item(self, _event=None):
        sel = self.note_tree.selection()
        if not sel:
            return
        iid = sel[0]
        if iid.startswith("note_"):
            self._open_note(iid.replace("note_", "", 1))

    # --- CRUD Handlers ---
    def _add_chapter(self):
        title = simpledialog.askstring("Thêm Chương mới", "Tên chương:", parent=self.root)
        if title and title.strip():
            ch = self.storage.add_chapter(title.strip())
            self._refresh_sidebar_lists()
            self._open_chapter(ch["id"])

    def _rename_chapter(self):
        if self.active_item_type != "chapter" or not self.active_item_id:
            return
        new_t = simpledialog.askstring("Đổi tên chương", "Tên mới:", initialvalue=self.title_var.get(), parent=self.root)
        if new_t and new_t.strip():
            self.title_var.set(new_t.strip())
            self._save_current_editor(show_toast=True)

    def _move_chapter(self, direction: int):
        if self.active_item_type != "chapter" or not self.active_item_id:
            return
        self.storage.move_chapter(self.active_item_id, direction)
        self._refresh_sidebar_lists()

    def _delete_chapter(self):
        if self.active_item_type != "chapter" or not self.active_item_id:
            return
        if len(self.storage.data.get("chapters", [])) <= 1:
            messagebox.showwarning("Không thể xóa", "Cần giữ lại ít nhất 1 chương trong dự án.", parent=self.root)
            return
        if messagebox.askyesno("Xác nhận xóa", f"Xóa chương '{self.title_var.get()}'?", parent=self.root):
            self.storage.delete_chapter(self.active_item_id)
            self.active_item_id = None
            self._refresh_sidebar_lists()
            self._load_initial_item()

    def _add_folder(self):
        sel = self.note_tree.selection()
        parent_id = None
        if sel and sel[0].startswith("folder_"):
            parent_id = sel[0].replace("folder_", "", 1)
        name = simpledialog.askstring("Thư mục mới", "Tên thư mục:", parent=self.root)
        if name and name.strip():
            self.storage.add_folder(name.strip(), parent_id=parent_id)
            self._refresh_sidebar_lists()

    def _add_note(self):
        folders = self.storage.data.get("folders", [])
        if not folders:
            f = self.storage.add_folder("Ghi chú chung")
            folder_id = f["id"]
        else:
            sel = self.note_tree.selection()
            folder_id = folders[0]["id"]
            if sel:
                if sel[0].startswith("folder_"):
                    folder_id = sel[0].replace("folder_", "", 1)
                elif sel[0].startswith("note_"):
                    n = self.storage.get_note(sel[0].replace("note_", "", 1))
                    if n:
                        folder_id = n["folder_id"]
        title = simpledialog.askstring("Ghi chú mới", "Tiêu đề ghi chú:", parent=self.root)
        if title and title.strip():
            n = self.storage.add_note(folder_id, title.strip())
            self._refresh_sidebar_lists()
            self._open_note(n["id"])

    def _rename_tree_item(self):
        sel = self.note_tree.selection()
        if not sel:
            return
        iid = sel[0]
        if iid.startswith("folder_"):
            fid = iid.replace("folder_", "", 1)
            new_name = simpledialog.askstring("Đổi tên thư mục", "Tên mới:", parent=self.root)
            if new_name and new_name.strip():
                self.storage.rename_folder(fid, new_name.strip())
        elif iid.startswith("note_"):
            nid = iid.replace("note_", "", 1)
            new_name = simpledialog.askstring("Đổi tên ghi chú", "Tiêu đề mới:", parent=self.root)
            if new_name and new_name.strip():
                self.storage.update_note(nid, title=new_name.strip())
                if self.active_item_id == nid:
                    self.title_var.set(new_name.strip())
        self._refresh_sidebar_lists()

    def _delete_tree_item(self):
        sel = self.note_tree.selection()
        if not sel:
            return
        iid = sel[0]
        if messagebox.askyesno("Xác nhận xóa", "Bạn chắc chắn muốn xóa mục này?", parent=self.root):
            if iid.startswith("folder_"):
                self.storage.delete_folder(iid.replace("folder_", "", 1))
            elif iid.startswith("note_"):
                nid = iid.replace("note_", "", 1)
                self.storage.delete_note(nid)
                if self.active_item_id == nid:
                    self.active_item_id = None
                    self._load_initial_item()
            self._refresh_sidebar_lists()

    # --- Navigation, Zen Mode, Focus Guard, Prompts ---
    def switch_tab(self, tab_key: str):
        self._save_current_editor()
        self.active_tab = tab_key
        t = self.theme
        for k, btn in self.nav_btns.items():
            btn.config(bg=t["accent"] if k == tab_key else t["panel_bg"], fg=t["accent_fg"] if k == tab_key else t["fg"])

        self.write_view.pack_forget()
        self.mindmap_panel.pack_forget()
        self.workflow_panel.pack_forget()

        if tab_key == "write":
            self.write_view.pack(fill="both", expand=True)
        elif tab_key == "mindmap":
            self.mindmap_panel.pack(fill="both", expand=True)
            self.mindmap_panel.redraw_all()
        elif tab_key == "workflow":
            self.workflow_panel.refresh()
            self.workflow_panel.pack(fill="both", expand=True)

    def _handle_workflow_nav(self, target: str):
        if target == "write":
            self.switch_tab("write")
            if not self.zen_mode:
                self.toggle_zen_mode(force=True)
        elif target == "mindmap":
            self.switch_tab("mindmap")
        elif target == "notes":
            self.switch_tab("write")
        elif target == "prompts":
            self.open_prompts_window()
        elif target == "export":
            self._export_novel()

    def toggle_zen_mode(self, force: bool | None = None):
        self.zen_mode = (not self.zen_mode) if force is None else force
        if self.zen_mode:
            self.switch_tab("write")
            self.topbar.pack_forget()
            self.sidebar.pack_forget()
            self.editor_col.pack_configure(padx=160, pady=30)
            self.root.attributes("-fullscreen", True)
        else:
            self.root.attributes("-fullscreen", False)
            self.topbar.pack(fill="x", side="top", before=self.content_area)
            self.sidebar.pack(side="left", fill="y", before=self.editor_outer)
            self.editor_col.pack_configure(padx=40, pady=18)

    def toggle_focus_guard(self):
        t = self.theme
        if self.focus_guard.enabled:
            self.focus_guard.stop()
            self.guard_btn.config(text="🛡️ Ép buộc: TẮT", bg=t["panel_bg"], fg=t["fg_muted"])
        else:
            mins = int(self.storage.data.get("settings", {}).get("pomodoro_minutes", 25))
            self.focus_guard.start_pomodoro(mins)
            self.guard_btn.config(text="🛡️ Ép buộc: BẬT", bg=t["success"], fg="#FFFFFF")
        self._update_status_bar()

    def _on_return_from_guard(self):
        self.switch_tab("write")
        self.editor_text.focus_set()

    def open_prompts_window(self):
        def insert_to_chapter(text: str):
            self.switch_tab("write")
            if self.active_item_type != "chapter":
                chapters = self.storage.data.get("chapters", [])
                if chapters:
                    self._open_chapter(chapters[0]["id"])
            self.editor_text.insert("insert", text)
            self._save_current_editor(show_toast=True)

        def insert_to_note(title: str, content: str):
            folders = self.storage.data.get("folders", [])
            fid = folders[-1]["id"] if folders else self.storage.add_folder("Ý tưởng")["id"]
            n = self.storage.add_note(fid, title, content)
            self._refresh_sidebar_lists()
            self.switch_tab("write")
            self._open_note(n["id"])

        IdeaPromptsWindow(self.root, self.theme, insert_to_chapter, insert_to_note)

    def open_goal_settings(self):
        t = self.theme
        s = self.storage.data.setdefault("settings", {})
        dlg = tk.Toplevel(self.root)
        dlg.title("Cài đặt Mục tiêu & Ép buộc Tập trung")
        dlg.geometry("420x310")
        dlg.configure(bg=t["bg"])
        dlg.transient(self.root)
        dlg.grab_set()

        tk.Label(dlg, text="Mục tiêu chữ mỗi ngày:", bg=t["bg"], fg=t["fg"], font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(14, 2))
        goal_var = tk.IntVar(value=s.get("daily_word_goal", 500))
        tk.Entry(dlg, textvariable=goal_var, bg=t["editor_bg"], fg=t["fg"]).pack(fill="x", padx=16, ipady=4)

        tk.Label(dlg, text="Cảnh báo nếu rời sang ứng dụng khác quá (giây):", bg=t["bg"], fg=t["fg"], font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(10, 2))
        sec_var = tk.IntVar(value=s.get("distraction_seconds", 45))
        tk.Entry(dlg, textvariable=sec_var, bg=t["editor_bg"], fg=t["fg"]).pack(fill="x", padx=16, ipady=4)

        tk.Label(dlg, text="Thời lượng phiên Pomodoro (phút):", bg=t["bg"], fg=t["fg"], font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(10, 2))
        pomo_var = tk.IntVar(value=s.get("pomodoro_minutes", 25))
        tk.Entry(dlg, textvariable=pomo_var, bg=t["editor_bg"], fg=t["fg"]).pack(fill="x", padx=16, ipady=4)

        strict_var = tk.BooleanVar(value=s.get("strict_mode", True))
        tk.Checkbutton(
            dlg,
            text="Bật Chế độ Ép buộc Tuyệt đối (bắt gõ cam kết mới cho nghỉ)",
            variable=strict_var,
            bg=t["bg"],
            fg=t["warning"],
            selectcolor=t["editor_bg"],
        ).pack(anchor="w", padx=16, pady=12)

        def save_cfg():
            s["daily_word_goal"] = max(50, int(goal_var.get()))
            s["distraction_seconds"] = max(10, int(sec_var.get()))
            s["pomodoro_minutes"] = max(5, int(pomo_var.get()))
            s["strict_mode"] = bool(strict_var.get())
            self.storage.save()
            self._update_status_bar()
            dlg.destroy()

        tk.Button(dlg, text="Lưu cài đặt", command=save_cfg, bg=t["accent"], fg=t["accent_fg"], relief="flat", padx=16, pady=6).pack(pady=4)

    def _on_theme_change(self, _event=None):
        self._save_current_editor()
        self.theme_name = self.theme_var.get()
        self.theme = THEMES[self.theme_name]
        self.storage.data.setdefault("settings", {})["theme"] = self.theme_name
        self.storage.save()
        self._build_ui()
        if self.active_item_type == "chapter" and self.active_item_id:
            self._open_chapter(self.active_item_id)
        elif self.active_item_type == "note" and self.active_item_id:
            self._open_note(self.active_item_id)

    def _export_novel(self):
        self._save_current_editor()
        path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Xuất bản thảo tiểu thuyết",
            defaultextension=".md",
            filetypes=[("Markdown", "*.md"), ("Text", "*.txt")],
            initialfile=f"{self.storage.data.get('project_name', 'TieuThuyet')}.md",
        )
        if path:
            self.storage.export_novel_markdown(path)
            messagebox.showinfo("Thành công", f"Đã xuất bản thảo ra:\n{path}", parent=self.root)

    def _update_status_bar(self):
        cur_words = count_words(self.editor_text.get("1.0", "end-1c"))
        today_words = self.storage.get_today_words()
        goal = self.storage.data.get("settings", {}).get("daily_word_goal", 500)
        pomo_txt = ""
        if self.focus_guard.pomodoro_running:
            m, s = divmod(self.focus_guard.pomodoro_remaining, 60)
            pomo_txt = f"  |  ⏱️ Pomodoro: {m:02d}:{s:02d}"
        zen_hint = "  |  Nhấn F11 hoặc ESC để thoát Chế độ Tập trung" if self.zen_mode else ""
        self.status_left.config(
            text=f"Trang hiện tại: {cur_words} chữ  |  Hôm nay: {today_words}/{goal} chữ{pomo_txt}{zen_hint}"
        )

    def _periodic_status_refresh(self):
        self._update_status_bar()
        self.root.after(1000, self._periodic_status_refresh)


if __name__ == "__main__":
    root = tk.Tk()
    app = NovelForgeApp(root)
    root.mainloop()
