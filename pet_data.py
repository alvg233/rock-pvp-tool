"""
洛克王国精灵数据系统
dataclass 定义、JSON 持久化、内存索引、进化链查询
支持同 ID 多形态（首领化/异色等）通过 sprite_path 唯一标识
"""

import sys
import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from pypinyin import pinyin, Style

# ── Windows UTF-8 ─────────────────────────────────────────
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# ── 全局常量 ──────────────────────────────────────────────
STAT_KEYS = ["hp", "attack", "defense", "sp_attack", "sp_defense", "speed"]
STAT_NAMES = ["体力", "攻击", "防御", "特攻", "特防", "速度"]

# ── 项目路径 ──────────────────────────────────────────────
import sys as _sys
if getattr(_sys, 'frozen', False):
    BASE_DIR = Path(_sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "pets.json"


# ═══════════════════════════════════════════════════════════
# Pet dataclass
# ═══════════════════════════════════════════════════════════

@dataclass
class Pet:
    """精灵数据对象"""
    id: int
    name: str
    types: List[str]
    hp: int
    attack: int
    defense: int
    sp_attack: int
    sp_defense: int
    speed: int
    evolves_from: Optional[int] = None
    evolves_to: List[int] = field(default_factory=list)
    sprite_path: str = ""

    @property
    def total_stats(self) -> int:
        return self.hp + self.attack + self.defense + self.sp_attack + self.sp_defense + self.speed

    @property
    def is_initial(self) -> bool:
        return self.evolves_from is None

    @property
    def is_terminal(self) -> bool:
        return len(self.evolves_to) == 0


# ═══════════════════════════════════════════════════════════
# JSON 序列化
# ═══════════════════════════════════════════════════════════

def pet_to_dict(pet: Pet) -> dict:
    return asdict(pet)

def dict_to_pet(d: dict) -> Pet:
    return Pet(
        id=d["id"],
        name=d["name"],
        types=d.get("types", []),
        hp=d["hp"],
        attack=d["attack"],
        defense=d["defense"],
        sp_attack=d["sp_attack"],
        sp_defense=d["sp_defense"],
        speed=d["speed"],
        evolves_from=d.get("evolves_from"),
        evolves_to=d.get("evolves_to", []),
        sprite_path=d.get("sprite_path", ""),
    )


# ═══════════════════════════════════════════════════════════
# PetDatabase — 内存数据库（支持同 ID 多形态）
# ═══════════════════════════════════════════════════════════

# 拼音首字母 — 通过 pypinyin 自动映射所有汉字


class PetDatabase:
    """精灵内存数据库 — 支持同 ID 多形态（通过 sprite_path 唯一标识）"""

    def __init__(self, path: Path = DATA_PATH):
        with open(path, "r", encoding="utf-8") as f:
            raw_list: list = json.load(f)

        self._pets: List[Pet] = []          # 全部精灵（含重复 ID）
        self._by_id: Dict[int, List[Pet]] = {}  # id → 形态列表

        for item in raw_list:
            pet = dict_to_pet(item)
            self._pets.append(pet)
            self._by_id.setdefault(pet.id, []).append(pet)

    @property
    def count(self) -> int:
        return len(self._pets)

    @property
    def distinct_count(self) -> int:
        return len(self._by_id)

    def get(self, pet_id: int) -> Optional[Pet]:
        """返回该 ID 的第一个形态"""
        lst = self._by_id.get(pet_id, [])
        return lst[0] if lst else None

    def get_all(self, pet_id: int) -> List[Pet]:
        """返回该 ID 的全部形态"""
        return self._by_id.get(pet_id, [])

    def get_by_sprite(self, sprite_path: str) -> Optional[Pet]:
        """通过 sprite_path 精确查找"""
        for p in self._pets:
            if p.sprite_path == sprite_path:
                return p
        return None

    def search(self, text: str) -> List[Pet]:
        """综合搜索：名称子串 / ID 模糊 / 拼音子串 / 纯数字 ID 包含"""
        if not text or not text.strip():
            return sorted(self._pets, key=lambda p: (p.id, p.name))

        q = text.strip().lower()

        # 1) 纯数字 → ID 包含匹配；有前导零 → 精确 ID
        if q.isdigit():
            if text.startswith("0"):
                # 001 → 精确匹配 id=1
                pid = int(q)
                return sorted(self._by_id.get(pid, []), key=lambda p: p.name)
            # 1 → 匹配 id 包含 "1" 的所有 (1, 10, 11, 21, 131...)
            results = [p for p in self._pets if q in str(p.id)]
            return sorted(results, key=lambda p: (p.id, p.name))

        # 2) 中文子串 + 拼音子串（合并去重，避免中文命中跳过后跳过拼音）
        name_hits = {p.sprite_path: p for p in self._pets if q in p.name.lower()}
        pinyin_hits = {p.sprite_path: p for p in self._pets
                       if q in self._pinyin_initials(p.name)}
        merged = {**pinyin_hits, **name_hits}  # 中文优先覆盖
        results = list(merged.values())

        return sorted(results, key=lambda p: (p.id, p.name))

    def _pinyin_initials(self, name: str) -> str:
        """提取名称的拼音首字母串，如 '魔力猫' → 'mlm'"""
        items = pinyin(name, style=Style.FIRST_LETTER)
        return "".join(item[0].lower() for item in items)

    def chain(self, pet_id: int) -> List[Pet]:
        p = self.get(pet_id)
        if not p:
            return []
        # 简单线性: id → id+1 → id+2 (如果存在且相同进化链)
        # 当前数据无进化链，直接返回自身
        return [p]

    def tree(self, pet_id: int) -> dict:
        p = self.get(pet_id)
        return {"pet": p, "branches": []} if p else {}

    def related(self, pet_id: int) -> List[Pet]:
        p = self.get(pet_id)
        return [p] if p else []
