"""
洛克王国 18 系属性克制表（2026-04-07 更新）
行 = 受击方（防御），列 = 攻击方
"""

from __future__ import annotations

# 系别顺序（对应矩阵行列索引）
TYPES = [
    "普通", "草", "火", "水", "光", "地", "冰", "龙", "电",
    "毒", "虫", "武", "翼", "萌", "幽", "恶", "机械", "幻",
]

# 18×18 克制矩阵: chart[受击方索引][攻击方索引]
# ×2 = 2.0,  ×0.5 = 0.5,  ×1 = 1.0
CHART = [
    #  普 草 火 水 光 地 冰 龙 电 毒 虫 武 翼 萌 幽 恶 机械 幻
    [ 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 1,.5, 1, 1, 1],  # 普通
    [ 1, 1, 2,.5,.5,.5, 2, 1,.5, 2, 2, 1, 2, 1, 1, 1, 1, 1],  # 草
    [ 1,.5, 1, 2, 1, 2,.5, 1, 1, 1,.5, 1, 1,.5, 1, 1,.5, 1],  # 火
    [ 1, 2,.5, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 1, 1,.5, 1],  # 水
    [ 1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2,.5, 1,.5],  # 光
    [.5, 2,.5, 2, 1, 1, 2, 1,.5,.5, 1, 2,.5, 1, 1, 1, 2, 1],  # 地
    [ 1, 1, 2,.5,.5, 2,.5, 1, 1, 1, 1, 2, 1, 1, 1, 1, 2, 1],  # 冰
    [ 1,.5,.5,.5, 1, 1, 2, 2,.5, 1, 1, 1,.5, 2, 1, 1, 1, 1],  # 龙
    [ 1, 1, 1, 1, 1, 2, 1, 1,.5, 1, 1, 1,.5, 1, 1, 1,.5, 1],  # 电
    [ 1,.5, 1, 1, 1, 2, 1, 1, 1,.5,.5,.5, 1,.5, 1, 2, 1, 2],  # 毒
    [ 1,.5, 2, 1, 1, 1, 1, 1, 1, 1, 1,.5, 2, 1, 1, 1, 1, 1],  # 虫
    [ 1, 1, 1, 1, 1,.5, 1, 1, 1, 1,.5, 1, 2, 2, 1,.5, 1, 2],  # 武
    [ 1,.5, 1, 1, 1, 1, 2, 1, 2, 1,.5,.5, 1, 1, 1, 1, 1, 1],  # 翼
    [ 1, 1, 1, 1, 1, 1, 1, 1, 1, 2,.5,.5, 1, 1, 1, 2, 2, 1],  # 萌
    [.5, 1, 1, 1, 2, 1, 1, 1, 1,.5,.5,.5, 1, 1, 2, 2, 1, 1],  # 幽
    [ 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 2, 2, 1, 2,.5,.5, 1, 1],  # 恶
    [.5,.5, 2, 2, 1, 1,.5,.5, 1,.5,.5, 2,.5,.5, 1, 1,.5,.5],  # 机械
    [ 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2,.5, 1, 1, 2, 1, 1,.5],  # 幻
]


def get_effectiveness(attack_type: str, defend_type: str) -> float:
    """
    查询攻击方 → 受击方的克制系数

    Returns:
        2.0 (克制), 0.5 (抗性), 1.0 (普通)
    """
    try:
        atk_idx = TYPES.index(attack_type)
        def_idx = TYPES.index(defend_type)
        return CHART[def_idx][atk_idx]
    except ValueError:
        return 1.0


def get_all_effectiveness(attack_types: list[str], defend_types: list[str]) -> float:
    """
    双属性 → 双属性的最终系数（各项相乘）

    例: 火/格斗 → 草/冰
       火→草=2, 火→冰=2, 格斗→草=1, 格斗→冰=2
       取最大倍数? 还是取乘积?
       按常见规则: 攻击方每个属性对防御方每个属性分别计算后取最大效果
       但这里使用标准乘积规则(各项独立，取乘积)

    Returns:
        最终克制系数
    """
    if not attack_types or not defend_types:
        return 1.0
    result = 1.0
    for atk in attack_types:
        for df in defend_types:
            result *= get_effectiveness(atk, df)
    return result


def get_max_effectiveness(attack_types: list[str], defend_types: list[str]) -> float:
    """攻击方每个属性对防御方每个属性取最大值"""
    if not attack_types or not defend_types:
        return 1.0
    best = 0.0
    for atk in attack_types:
        for df in defend_types:
            e = get_effectiveness(atk, df)
            if e > best:
                best = e
    return best if best > 0 else 1.0


def type_label(mult: float) -> str:
    """系数 → 中文标签"""
    if mult >= 2.0:
        return "×2 克制"
    elif mult <= 0.5:
        return "×0.5 抗性"
    return "×1 普通"


# ── 四象限视角（供 UI 展示用） ──

def attack_advantages(attack_types: list[str]) -> list[tuple[str, float]]:
    """攻击方能克制的系别列表（倍率 > 1）"""
    result = []
    for df_type in TYPES:
        mult = get_max_effectiveness(attack_types, [df_type])
        if mult > 1.0:
            result.append((df_type, mult))
    return sorted(result, key=lambda x: -x[1])


def attack_disadvantages(attack_types: list[str]) -> list[tuple[str, float]]:
    """攻击方被抗的系别列表（倍率 < 1）"""
    result = []
    for df_type in TYPES:
        mult = get_max_effectiveness(attack_types, [df_type])
        if mult < 1.0:
            result.append((df_type, mult))
    return sorted(result, key=lambda x: x[1])


def defense_weaknesses(defend_types: list[str]) -> list[tuple[str, float]]:
    """受击方被克的系别列表（倍率 > 1）"""
    result = []
    for atk_type in TYPES:
        mult = get_max_effectiveness(atk_type, defend_types)
        if mult > 1.0:
            result.append((atk_type, mult))
    return sorted(result, key=lambda x: -x[1])


def defense_resistances(defend_types: list[str]) -> list[tuple[str, float]]:
    """受击方抗性的系别列表（倍率 < 1）"""
    result = []
    for atk_type in TYPES:
        mult = get_max_effectiveness(atk_type, defend_types)
        if mult < 1.0:
            result.append((atk_type, mult))
    return sorted(result, key=lambda x: x[1])
