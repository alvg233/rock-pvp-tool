# 洛克王国 PvP 实时工具

基于种族值、个体值、性格修正实时计算精灵能力值，反推一击秒杀所需最小显示威力。

![Platform](https://img.shields.io/badge/platform-Windows-blue)
![Python](https://img.shields.io/badge/python-3.10+-green)
![License](https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-orange)

## 功能

- 🔍 **精灵搜索** — 名称 / 编号 / 拼音首字母实时过滤，465 条数据 347 种精灵
- 📊 **能力值计算** — 种族值 + 个体值(0~10) + 性格(×1.2) → 六维实际面板
- ⚔ **一击秒杀反推** — 输入攻击类型(物理/魔法)，自动算出所需最小显示威力
- 🎚 **血量百分比** — 拖动滑块模拟残血场景
- 🧮 **威力计算器** — 手动输入任意显示威力，实时显示伤害和 HP 占比
- 📋 **18 系克制表** — 双属性攻防关系一目了然
- 💾 **配置保存** — 个体/性格一键保存，下次填入自动恢复
- 🎨 **双主题** — 暖米色 / 深色模式

## 预览

```
┌────────────┬──────────────┬──┬──────────────┐
│  精灵搜索   │  攻击精灵     │⇄│  被攻击精灵   │
│  搜索框     │  图片 种族值  │  │  图片 种族值  │
│  结果列表   │  个体 性格    │  │  个体 性格    │
│ [填入攻击] │  [清空]      │  │  血量% ──    │
│ [填入防御] │              │  │  [清空]      │
├────────────┴──────────────┴──┴──────────────┤
│  战斗计算：系别关系 | 先手判定 | 秒杀威力     │
│  威力计算器：输入威力 → 伤害 / HP%          │
└─────────────────────────────────────────────┘
```

## 本地运行

### 环境要求
- Python 3.10+
- Windows 10+

### 安装

```bash
git clone https://github.com/alvg233/rock-pvp-tool.git
cd rock-pvp-tool
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### 依赖

| 库 | 用途 |
|---|------|
| Pillow | WebP 精灵图片加载 |
| pypinyin | 汉字拼音首字母检索 |

## 项目结构

```
rock-pvp-tool/
├── main.py              # 主窗口 UI + 能力值/秒杀计算
├── pet_data.py           # 精灵 dataclass + 内存数据库 + 拼音检索
├── type_chart.py         # 18×18 系别克制矩阵
├── data/
│   └── pets.json         # 465 条精灵数据（种族值/属性/进化链/图片路径）
├── sprites/              # 精灵图片（WebP 格式）
├── requirements.txt      # Python 依赖
├── LICENSE               # CC BY-NC-SA 4.0
└── README.md
```

## 数据说明

- 精灵数据 (`data/pets.json`) 来源于洛克王国官方公开信息
- 18 系克制表更新于 2026-04-07
- 精灵图片版权归原游戏方所有

## 公式

### 能力值

```
HP   = round(1.7 × (种族 + 3 × 个体) + 70) + 100
其他  = round((1.1 × (种族 + 3 × 个体) + 10) × 性格) + 50
```

- 个体值：勾选 = 10，未勾选 = 0
- 性格：选中项 ×1.2，其余 ×1.0（HP 恒为 1.0）

### 伤害 / 秒杀

```
伤害 = floor( round(攻击 × 显示威力 × 等级系数) / 防御 )
等级系数 = (60 × 0.45 + 10) / 41
```

二分搜索 1~1000 找到伤害 ≥ 敌方 HP 的最小显示威力。

## 开源协议

本项目采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 协议。

- ✅ **可以**：个人使用、学习参考、非商业分享、二次创作（需同样协议）
- ❌ **不可以**：任何商业用途、售卖、付费服务的一部分

精灵图片版权归原游戏方所有，本项目仅作学习交流使用。

## 贡献

欢迎提交 Issue 和 Pull Request：

- 🐛 报告数据错误或公式问题
- 📊 补充精灵数据 / 更新克制表
- ✨ 功能改进建议

## 致谢

- 洛克王国 © 腾讯
- [pypinyin](https://github.com/mozillazg/python-pinyin)
- [Pillow](https://python-pillow.org/)
