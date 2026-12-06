"""
storage.py - Quản lý lưu trữ cục bộ cho dự án tiểu thuyết, thư mục ghi chú, chương, sơ đồ tư duy và tiến độ workflow.
"""

import json
import os
import uuid
from datetime import date, datetime


DEFAULT_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "projects")


def now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def count_words(text: str) -> int:
    if not text or not text.strip():
        return 0
    return len(text.strip().split())


class ProjectStorage:
    def __init__(self, data_dir: str = DEFAULT_DATA_DIR):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.current_project_path = None
        self.data = {}

    def list_projects(self) -> list[str]:
        os.makedirs(self.data_dir, exist_ok=True)
        projects = []
        for entry in sorted(os.listdir(self.data_dir)):
            p_file = os.path.join(self.data_dir, entry, "project.json")
            if os.path.isfile(p_file):
                projects.append(entry)
        return projects

    def create_default_project(self, name: str = "Tieu_Thuyet_Dau_Tay") -> dict:
        safe_name = "".join(c if c.isalnum() or c in ("_", "-", " ") else "_" for c in name).strip() or "Project"
        proj_dir = os.path.join(self.data_dir, safe_name)
        os.makedirs(proj_dir, exist_ok=True)

        f_world = str(uuid.uuid4())[:8]
        f_char = str(uuid.uuid4())[:8]
        f_plot = str(uuid.uuid4())[:8]
        f_ideas = str(uuid.uuid4())[:8]

        n1 = str(uuid.uuid4())[:8]
        n2 = str(uuid.uuid4())[:8]
        c1 = str(uuid.uuid4())[:8]

        self.data = {
            "project_name": name,
            "created_at": now_iso(),
            "updated_at": now_iso(),
            "settings": {
                "theme": "Deep Focus (Tối dịu)",
                "daily_word_goal": 500,
                "distraction_seconds": 45,
                "strict_mode": True,
                "pomodoro_minutes": 25,
            },
            "stats": {
                "streak_days": 1,
                "last_write_date": date.today().isoformat(),
                "daily_words": {date.today().isoformat(): 0},
            },
            "workflow": {
                "current_stage": 0,
                "premise": "",
                "genre": "",
                "target_total_words": 50000,
                "checked_items": [],
            },
            "folders": [
                {"id": f_world, "name": "Thế giới & Bối cảnh", "parent_id": None},
                {"id": f_char, "name": "Hồ sơ Nhân vật", "parent_id": None},
                {"id": f_plot, "name": "Cốt truyện & Nút thắt", "parent_id": None},
                {"id": f_ideas, "name": "Ý tưởng rời & Câu hỏi", "parent_id": None},
            ],
            "notes": [
                {
                    "id": n1,
                    "folder_id": f_char,
                    "title": "Nhân vật chính - Phác thảo",
                    "content": "# Nhân vật chính\n\n- **Tên:** \n- **Mục tiêu lớn nhất:** \n- **Nỗi sợ sâu kín:** \n- **Khuyết điểm chí mạng:** \n",
                    "updated_at": now_iso(),
                },
                {
                    "id": n2,
                    "folder_id": f_world,
                    "title": "Quy luật Thế giới",
                    "content": "# Bối cảnh chính\n\nGhi chú về thời đại, không gian, luật lệ xã hội hoặc phép thuật/công nghệ.\n",
                    "updated_at": now_iso(),
                },
            ],
            "chapters": [
                {
                    "id": c1,
                    "title": "Chương 1: Khởi đầu",
                    "status": "Đang viết",
                    "target_words": 1500,
                    "content": "",
                    "updated_at": now_iso(),
                }
            ],
            "mindmap": {
                "mode": "Cốt truyện (Mind Map)",
                "nodes": [
                    {
                        "id": "node_root",
                        "x": 420,
                        "y": 260,
                        "title": "Trung tâm Cốt truyện",
                        "category": "Cốt lõi",
                        "note": "Chủ đề chính của tiểu thuyết",
                    },
                    {
                        "id": "node_mc",
                        "x": 180,
                        "y": 150,
                        "title": "Nhân vật chính",
                        "category": "Nhân vật",
                        "note": "Động lực & thay đổi",
                    },
                    {
                        "id": "node_inciting",
                        "x": 660,
                        "y": 150,
                        "title": "Biến cố mở đầu",
                        "category": "Sự kiện",
                        "note": "Điều phá vỡ thế cân bằng",
                    },
                ],
                "edges": [
                    {"from": "node_root", "to": "node_mc", "label": "Xoay quanh"},
                    {"from": "node_root", "to": "node_inciting", "label": "Khởi phát"},
                ],
                "ink_strokes": [],
            },
        }
        self.current_project_path = os.path.join(proj_dir, "project.json")
        self.save()
        return self.data

    def load_project(self, folder_name: str) -> dict:
        p_file = os.path.join(self.data_dir, folder_name, "project.json")
        with open(p_file, "r", encoding="utf-8") as f:
            self.data = json.load(f)
        self.current_project_path = p_file
        self._update_streak_on_open()
        return self.data

    def _update_streak_on_open(self):
        stats = self.data.setdefault("stats", {})
        today = date.today().isoformat()
        last_date = stats.get("last_write_date")
        if last_date and last_date != today:
            try:
                delta = (date.fromisoformat(today) - date.fromisoformat(last_date)).days
                if delta > 1:
                    stats["streak_days"] = 0
            except ValueError:
                pass
        stats.setdefault("daily_words", {})
        stats["daily_words"].setdefault(today, 0)

    def record_words_written(self, delta_words: int):
        if delta_words <= 0:
            return
        stats = self.data.setdefault("stats", {})
        today = date.today().isoformat()
        last_date = stats.get("last_write_date")
        if last_date != today:
            if last_date:
                try:
                    gap = (date.fromisoformat(today) - date.fromisoformat(last_date)).days
                    stats["streak_days"] = (stats.get("streak_days", 0) + 1) if gap == 1 else 1
                except ValueError:
                    stats["streak_days"] = 1
            else:
                stats["streak_days"] = 1
            stats["last_write_date"] = today
        daily = stats.setdefault("daily_words", {})
        daily[today] = daily.get(today, 0) + delta_words

    def get_today_words(self) -> int:
        today = date.today().isoformat()
        return self.data.get("stats", {}).get("daily_words", {}).get(today, 0)

    def get_total_chapter_words(self) -> int:
        return sum(count_words(ch.get("content", "")) for ch in self.data.get("chapters", []))

    def save(self):
        if not self.current_project_path:
            return
        self.data["updated_at"] = now_iso()
        tmp_path = self.current_project_path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, self.current_project_path)

    # --- Folder CRUD ---
    def add_folder(self, name: str, parent_id: str | None = None) -> dict:
        folder = {"id": str(uuid.uuid4())[:8], "name": name.strip(), "parent_id": parent_id}
        self.data.setdefault("folders", []).append(folder)
        self.save()
        return folder

    def rename_folder(self, folder_id: str, new_name: str):
        for f in self.data.get("folders", []):
            if f["id"] == folder_id:
                f["name"] = new_name.strip()
                break
        self.save()

    def delete_folder(self, folder_id: str):
        to_delete = {folder_id}
        changed = True
        while changed:
            changed = False
            for f in self.data.get("folders", []):
                if f.get("parent_id") in to_delete and f["id"] not in to_delete:
                    to_delete.add(f["id"])
                    changed = True
        self.data["folders"] = [f for f in self.data.get("folders", []) if f["id"] not in to_delete]
        self.data["notes"] = [n for n in self.data.get("notes", []) if n.get("folder_id") not in to_delete]
        self.save()

    # --- Note CRUD ---
    def add_note(self, folder_id: str, title: str, content: str = "") -> dict:
        note = {
            "id": str(uuid.uuid4())[:8],
            "folder_id": folder_id,
            "title": title.strip(),
            "content": content,
            "updated_at": now_iso(),
        }
        self.data.setdefault("notes", []).append(note)
        self.save()
        return note

    def get_note(self, note_id: str) -> dict | None:
        for n in self.data.get("notes", []):
            if n["id"] == note_id:
                return n
        return None

    def update_note(self, note_id: str, title: str | None = None, content: str | None = None):
        for n in self.data.get("notes", []):
            if n["id"] == note_id:
                if title is not None:
                    n["title"] = title.strip()
                if content is not None:
                    n["content"] = content
                n["updated_at"] = now_iso()
                break
        self.save()

    def delete_note(self, note_id: str):
        self.data["notes"] = [n for n in self.data.get("notes", []) if n["id"] != note_id]
        self.save()

    # --- Chapter CRUD ---
    def add_chapter(self, title: str, target_words: int = 1500) -> dict:
        ch = {
            "id": str(uuid.uuid4())[:8],
            "title": title.strip(),
            "status": "Ý tưởng",
            "target_words": target_words,
            "content": "",
            "updated_at": now_iso(),
        }
        self.data.setdefault("chapters", []).append(ch)
        self.save()
        return ch

    def get_chapter(self, chapter_id: str) -> dict | None:
        for ch in self.data.get("chapters", []):
            if ch["id"] == chapter_id:
                return ch
        return None

    def update_chapter(self, chapter_id: str, **kwargs):
        for ch in self.data.get("chapters", []):
            if ch["id"] == chapter_id:
                for k, v in kwargs.items():
                    if k in ("title", "status", "target_words", "content"):
                        ch[k] = v
                ch["updated_at"] = now_iso()
                break
        self.save()

    def move_chapter(self, chapter_id: str, direction: int):
        chapters = self.data.get("chapters", [])
        idx = next((i for i, c in enumerate(chapters) if c["id"] == chapter_id), None)
        if idx is None:
            return
        new_idx = idx + direction
        if 0 <= new_idx < len(chapters):
            chapters[idx], chapters[new_idx] = chapters[new_idx], chapters[idx]
            self.save()

    def delete_chapter(self, chapter_id: str):
        self.data["chapters"] = [c for c in self.data.get("chapters", []) if c["id"] != chapter_id]
        self.save()

    def export_novel_markdown(self, export_path: str):
        lines = [f"# {self.data.get('project_name', 'Tiểu thuyết')}\n"]
        premise = self.data.get("workflow", {}).get("premise", "")
        if premise:
            lines.append(f"> {premise}\n")
        for ch in self.data.get("chapters", []):
            lines.append(f"\n---\n\n## {ch['title']}\n")
            lines.append(ch.get("content", "").strip() + "\n")
        with open(export_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
