"""
洛克王国 PvP 实时工具 — 暖色 · 无边框 · 四栏战斗
"""

import math, json, tkinter as tk
from tkinter import ttk
from pathlib import Path
from PIL import Image, ImageTk
from pet_data import PetDatabase, Pet, STAT_KEYS
from type_chart import (get_effectiveness, type_label,
                        attack_advantages, defense_weaknesses)

S_UI = ["体力","物攻","物防","魔攻","魔防","速度"]

# PyInstaller 打包后 _MEIPASS 指向 _internal 目录
import sys as _sys
if getattr(_sys, 'frozen', False):
    BASE = Path(_sys._MEIPASS)
else:
    BASE = Path(__file__).resolve().parent
CONFIG_PATH = BASE/"data"/"configs.json"
SETTINGS_PATH = BASE/"data"/"settings.json"

def _load_settings() -> dict:
    """加载全局设置"""
    if not SETTINGS_PATH.exists(): return {}
    try:
        with open(SETTINGS_PATH,"r",encoding="utf-8") as f:
            return json.load(f)
    except: return {}

def _save_settings(s:dict):
    """保存全局设置"""
    SETTINGS_PATH.parent.mkdir(parents=True,exist_ok=True)
    with open(SETTINGS_PATH,"w",encoding="utf-8") as f:
        json.dump(s,f,ensure_ascii=False,indent=2)

# ── 双主题 ──
THEMES = {
    "warm": {"BG":"#ebe4d8","BG2":"#f3efe8","BG3":"#fdfbf7","TX":"#3d3226","TX_D":"#9b8b7a",
        "HL":"#d6cfc2","AC_atk":"#c0392b","AC_def":"#2980b9","AC_srch":"#6d5d4b","AC_btl":"#5d4037"},
    "dark": {"BG":"#1a1a24","BG2":"#22222f","BG3":"#2a2a3a","TX":"#d0d0d8","TX_D":"#8888aa",
        "HL":"#333350","AC_atk":"#e06050","AC_def":"#5090d0","AC_srch":"#8899aa","AC_btl":"#b0a0c0"},
}
CFG = {"theme":"warm","level":60,"max_power":1000,"iv_val":10,"nat_mult":1.2,
       "hp_a":1.7,"hp_b":3,"hp_c":70,"hp_d":100,"st_a":1.1,"st_b":3,"st_c":10,"st_d":50,
       "img_size":96,"auto_atk_diff":20,"speed_iv_thresh":120,"atk_iv_diff":10,"bar_purple":120}

# 从持久化设置加载主题
_stored=_load_settings()
if "theme" in _stored: CFG["theme"]=_stored["theme"]

# ═══════════════════════════════════════════════════════════
_t=THEMES.get(CFG.get("theme","warm"),THEMES["warm"])
BG=_t["BG"]; BG2=_t["BG2"]; BG3=_t["BG3"]; TX=_t["TX"]; TX_D=_t["TX_D"]; HL=_t["HL"]
AC={"atk":_t["AC_atk"],"def":_t["AC_def"],"srch":_t["AC_srch"],"btl":_t["AC_btl"],"hp":"#27ae60"}

TCOL = {"普通":"#b8b0a0","草":"#4caf50","火":"#e53935","水":"#1e88e5","光":"#fbc02d",
        "地":"#8d6e63","冰":"#4dd0e1","龙":"#8e24aa","电":"#fb8c00","毒":"#ab47bc",
        "虫":"#8bc34a","武":"#607d8b","翼":"#90caf9","萌":"#f48fb1","幽":"#5e35b1",
        "恶":"#37474f","机械":"#b0bec5","幻":"#e040fb"}
def _lc(): return (CFG["level"]*0.45+10)/41

NATS = [("无",None),("加物攻","attack"),("加物防","defense"),
        ("加魔攻","sp_attack"),("加魔防","sp_defense"),("加速度","speed"),
        ("加体力","hp")]
NAT_HINT = {"attack":"物攻×1.2","defense":"物防×1.2","sp_attack":"魔攻×1.2",
            "sp_defense":"魔防×1.2","speed":"速度×1.2","hp":"体力×1.2"}

PET_CONFIGS:dict = {}  # 精灵保存配置

def _load_pet_configs() -> dict:
    """加载精灵配置 {sprite_path: {iv:[...], nat:str}}"""
    if not CONFIG_PATH.exists(): return {}
    try:
        with open(CONFIG_PATH,"r",encoding="utf-8") as f:
            return json.load(f)
    except: return {}

def save_configs(cfg:dict):
    """保存精灵配置，按id排序"""
    CONFIG_PATH.parent.mkdir(parents=True,exist_ok=True)
    # 按sprite_path中的id排序
    def _sort_key(kv):
        sp=kv[0]
        try: return int(sp.split("_")[0]) if "_" in sp else 9999
        except: return 9999
    sorted_cfg = dict(sorted(cfg.items(), key=_sort_key))
    with open(CONFIG_PATH,"w",encoding="utf-8") as f:
        json.dump(sorted_cfg,f,ensure_ascii=False,indent=2)

# ═══════════════════════════════════════════════════════════
def calc_hp(b,i,n=1.0): return round((CFG["hp_a"]*(b+CFG["hp_b"]*i)+CFG["hp_c"])*n)+CFG["hp_d"]
def calc_st(b,i,n=1.0): return round((CFG["st_a"]*(b+CFG["st_b"]*i)+CFG["st_c"])*n)+CFG["st_d"]

def calc_all(pet,iv_map,nk):
    nm={k:(CFG["nat_mult"] if k==nk else 1.0) for k in STAT_KEYS}
    iv=CFG["iv_val"]
    return {k:(calc_hp(b,iv if iv_map.get(k) else 0,nm[k]) if k=="hp"
              else calc_st(b,iv if iv_map.get(k) else 0,nm[k]))
            for k,b in [(k,getattr(pet,k)) for k in STAT_KEYS]}

def min_power(atk,df,hp):
    LC=_lc(); MP=CFG["max_power"]
    def dmg(p): return math.floor(round(atk*p*LC)/max(df,1))
    if dmg(MP)<hp: return None
    lo,hi=1,MP
    while lo<hi:
        m=(lo+hi)//2
        if dmg(m)>=hp: hi=m
        else: lo=m+1
    return lo

def power_damage(atk,df,pwr):
    return math.floor(round(atk*pwr*_lc())/max(df,1))

def reverse_attack(dmg,df,pwr):
    """反推攻击力：给定伤害、防御、威力，返回攻击力范围 (min,max) 或 None"""
    if dmg<=0 or pwr<=0: return None
    LC=_lc(); df=max(df,1)
    def _d(a): return math.floor(round(a*pwr*LC)/df)
    lo,hi=1,9999
    while lo<hi:
        m=(lo+hi)//2
        if _d(m)>=dmg: hi=m
        else: lo=m+1
    if _d(lo)!=dmg: return None
    lo2,hi2=lo,9999
    while lo2<hi2:
        m=(lo2+hi2+1)//2
        if _d(m)<=dmg: lo2=m
        else: hi2=m-1
    return (lo,lo2)

def precalc_scenarios(pet,iv_val,nat_mult):
    """预计算精灵所有属性的4种加成场景"""
    r={}
    for key,base in [("attack",pet.attack),("sp_attack",pet.sp_attack),
                      ("defense",pet.defense),("sp_defense",pet.sp_defense),
                      ("speed",pet.speed)]:
        r[key]={
            "none":calc_st(base,0,1.0),
            "iv":calc_st(base,iv_val,1.0),
            "nat":calc_st(base,0,nat_mult),
            "both":calc_st(base,iv_val,nat_mult),
        }
    r["hp"]={"none":calc_hp(pet.hp,0),"iv":calc_hp(pet.hp,iv_val)}
    return r

def auto_type(pet):
    d=CFG["auto_atk_diff"]
    if pet.attack>=pet.sp_attack+d: return "物理"
    if pet.sp_attack>=pet.attack+d: return "魔法"
    return "物理"

# ═══════════════════════════════════════════════════════════
def load_img(path):
    for full in [BASE/"sprites"/Path(path).name, BASE/path]:
        if not full.exists(): continue
        try:
            sz=CFG["img_size"]; im=Image.open(full); im=im.resize((sz,sz),Image.LANCZOS)
            return ImageTk.PhotoImage(im,master=tk._default_root)
        except: continue
    return None

# ═══════════════════════════════════════════════════════════
def L(parent,text,fg=TX,sz=10,b=False,anc=tk.W,bg=BG2,**kw):
    return tk.Label(parent,text=text,bg=bg,fg=fg,
                    font=("Microsoft YaHei",sz,"bold" if b else "normal"),
                    anchor=anc,**kw)
def badge(parent,t):
    c=TCOL.get(t,TX_D)
    return tk.Label(parent,text=t,bg=c,fg="#fff" if c!="#fbc02d" else TX,
                    font=("Microsoft YaHei",9,"bold"),padx=5,pady=1)

# ═══════════════════════════════════════════════════════════
# 个体开关 — Button 组（选中=深色底白字 UN选中=浅底深字）
# ═══════════════════════════════════════════════════════════
class IVToggles(tk.Frame):
    def __init__(self,parent,accent,on_change):
        super().__init__(parent,bg=BG2)
        self.accent=accent; self.on_change=on_change
        self.st={k:False for k in STAT_KEYS}; self.btns={}
        for k,lb in zip(STAT_KEYS,S_UI):
            b=tk.Label(self,text=lb,bg=BG3,fg=TX,
                       font=("Microsoft YaHei",9),padx=8,pady=4,
                       relief=tk.FLAT,cursor="hand2")
            b.pack(side=tk.LEFT,padx=1,pady=1)
            b.bind("<Button-1>",lambda e,k=k: self._tap(k))
            b.bind("<Enter>",lambda e,b=b: b.config(bg=HL) if b.cget("bg") not in (self.accent,) else None)
            b.bind("<Leave>",lambda e,b=b,k=k: self._restore(b))
            self.btns[k]=b

    def _restore(self,btn):
        for k,b in self.btns.items():
            if b is btn:
                if self.st[k]: btn.config(bg=self.accent,fg="#fff")
                else: btn.config(bg=BG3,fg=TX)
                return

    def _tap(self,k):
        if self.st[k]: self.st[k]=False
        else:
            if sum(1 for v in self.st.values() if v)>=3: return
            self.st[k]=True
        for key in STAT_KEYS:
            if self.st[key]: self.btns[key].config(bg=self.accent,fg="#fff")
            else: self.btns[key].config(bg=BG3,fg=TX)
        if self.on_change: self.on_change()

    def set_on(self,k):
        if sum(1 for v in self.st.values() if v)>=3 and not self.st[k]: return
        self.st[k]=True
        self.btns[k].config(bg=self.accent,fg="#fff")

    def all_off(self):
        for k in STAT_KEYS: self.st[k]=False; self.btns[k].config(bg=BG3,fg=TX)

    def get(self): return dict(self.st)


# ═══════════════════════════════════════════════════════════
class SearchPanel:
    def __init__(self,parent,db,on_atk,on_def,on_preview=None):
        self.db=db; self._on_atk=on_atk; self._on_def=on_def; self._on_preview=on_preview
        self._sel=None; self._res=[]

        f=tk.Frame(parent,bg=BG); f.pack(fill=tk.BOTH,expand=True,padx=3,pady=3)

        L(f,"精灵搜索",fg=AC["srch"],sz=12,b=True,bg=BG).pack(anchor=tk.W)

        self.sv=tk.StringVar()
        self.sv.trace_add("write",lambda *_:self._search())
        tk.Entry(f,textvariable=self.sv,bg=BG3,fg=TX,insertbackground=TX,
                 font=("Microsoft YaHei",11),relief=tk.FLAT).pack(fill=tk.X,ipady=4,pady=(3,0))

        self.cnt=L(f,f"共 {db.count} 条",fg=TX_D,sz=9,bg=BG)
        self.cnt.pack(fill=tk.X)

        lf=tk.Frame(f,bg=BG3); lf.pack(fill=tk.BOTH,expand=True,pady=3)
        self.lb=tk.Listbox(lf,bg=BG3,fg=TX,selectbackground=AC["srch"],
                           selectforeground="#fff",font=("Microsoft YaHei",10),
                           relief=tk.FLAT,bd=0,highlightthickness=0)
        sb=tk.Scrollbar(lf,orient=tk.VERTICAL,command=self.lb.yview,bg=BG)
        self.lb.config(yscrollcommand=sb.set)
        self.lb.pack(side=tk.LEFT,fill=tk.BOTH,expand=True)
        sb.pack(side=tk.RIGHT,fill=tk.Y)
        self.lb.bind("<MouseWheel>",lambda e:self.lb.yview_scroll(-1*(e.delta//120),"units"))
        self.lb.bind("<<ListboxSelect>>",self._sel_cb)

        bf=tk.Frame(f,bg=BG); bf.pack(fill=tk.X,pady=(3,0))
        self.ba=tk.Button(bf,text="▸ 填入攻击方",bg=AC["atk"],fg="#fff",
                          font=("Microsoft YaHei",12,"bold"),relief=tk.FLAT,
                          activebackground=AC["atk"],command=self._fa)
        self.ba.pack(fill=tk.X,pady=1,ipady=8)
        self.bb=tk.Button(bf,text="▸ 填入防御方",bg=AC["def"],fg="#fff",
                          font=("Microsoft YaHei",12,"bold"),relief=tk.FLAT,
                          activebackground=AC["def"],command=self._fb)
        self.bb.pack(fill=tk.X,pady=1,ipady=8)
        self._tgl(False); self._search()

    def _tgl(self,on):
        s=tk.NORMAL if on else tk.DISABLED; self.ba.config(state=s); self.bb.config(state=s)

    def _search(self):
        self._res=self.db.search(self.sv.get())
        self.lb.delete(0,tk.END)
        for p in self._res:
            star=" ★" if p.sprite_path in PET_CONFIGS else ""
            self.lb.insert(tk.END,f"#{p.id:03d}  {p.name}{star}")
        self.cnt.config(text=f"匹配 {len(self._res)} / {self.db.count} 条")
        self._sel=None; self._tgl(False)

    def _sel_cb(self,event=None):
        s=self.lb.curselection()
        if not s: return
        i=s[0]
        if i<len(self._res):
            self._sel=self._res[i].sprite_path; self._tgl(True)
            if self._on_preview: self._on_preview(self._sel)

    def _fa(self):
        if self._sel: self._on_atk(self._sel)
    def _fb(self):
        if self._sel: self._on_def(self._sel)


# ═══════════════════════════════════════════════════════════
class PetPanel:
    def __init__(self,parent,db,side,accent,on_change=None):
        self.db=db; self.side=side; self.accent=accent; self.on_change=on_change
        self.pet=None; self._pv=False; self._img=None; self._chain=set()

        self.nat=tk.StringVar(value="无")

        f=tk.Frame(parent,bg=BG); f.pack(fill=tk.BOTH,expand=True,padx=4,pady=4); self.f=f

        title="攻击精灵" if side=="atk" else "被攻击精灵"
        title_row=tk.Frame(f,bg=BG); title_row.pack(fill=tk.X)
        L(title_row,title,fg=accent,sz=13,b=True,bg=BG).pack(side=tk.LEFT)
        if side=="def":
            gear=tk.Label(title_row,text="⚙",bg=BG,fg=TX_D,
                          font=("Microsoft YaHei",13),cursor="hand2")
            gear.pack(side=tk.RIGHT,padx=(0,4))
            gear.bind("<Button-1>",lambda e:SettingsWindow(f.winfo_toplevel()))
            gear.bind("<Enter>",lambda e: gear.config(fg=AC["btl"]))
            gear.bind("<Leave>",lambda e: gear.config(fg=TX_D))

        # 图片+名称 (无边框色块)
        c=tk.Frame(f,bg=BG2); c.pack(fill=tk.X,pady=(4,0))
        sz=CFG["img_size"]; sc=tk.Frame(c,bg=BG3,width=sz+6,height=sz+6); sc.pack(side=tk.LEFT,padx=(8,10),pady=8)
        sc.pack_propagate(False)
        self.sp_lbl=tk.Label(sc,bg=BG3); self.sp_lbl.place(relx=0.5,rely=0.5,anchor=tk.CENTER)
        inf=tk.Frame(c,bg=BG2); inf.pack(side=tk.LEFT,fill=tk.X,expand=True,pady=8)
        self.lb_name=L(inf,"(未选择)",sz=14,b=True,bg=BG2)
        self.lb_name.pack(anchor=tk.W)
        self.ty_row=tk.Frame(inf,bg=BG2); self.ty_row.pack(fill=tk.X,pady=(3,0))
        self.lb_sum=L(inf,"",fg=TX_D,sz=9,bg=BG2); self.lb_sum.pack(anchor=tk.W)

        # 种族值
        self.st_c=tk.Frame(f,bg=BG2); self.st_c.pack(fill=tk.X,pady=(4,0))

        # 个体
        ivc=tk.Frame(f,bg=BG2); ivc.pack(fill=tk.X,pady=(4,0))
        L(ivc,"个体加成 (≤3):",fg=TX_D,sz=9,bg=BG2).pack(anchor=tk.W,padx=8,pady=(8,2))
        self.iv_tg=IVToggles(ivc,accent,on_change=lambda:self._render())
        self.iv_tg.pack(fill=tk.X,padx=8,pady=(0,8))

        # 性格 — 用 OptionMenu
        nc=tk.Frame(f,bg=BG2); nc.pack(fill=tk.X,pady=(4,0))
        nr=tk.Frame(nc,bg=BG2); nr.pack(fill=tk.X,padx=8,pady=8)
        L(nr,"性格:",fg=TX_D,sz=9,bg=BG2).pack(side=tk.LEFT)
        self.nat_om=tk.OptionMenu(nr,self.nat,"无",*[n[0] for n in NATS if n[0]!="无"],
                                   command=lambda e:self._on_nat())
        self.nat_om.config(bg=BG3,fg=TX,font=("Microsoft YaHei",10),
                           relief=tk.FLAT,activebackground=BG3,highlightthickness=0)
        self.nat_om["menu"].config(bg=BG3,fg=TX,font=("Microsoft YaHei",10),
                                    activebackground=AC["srch"],activeforeground="#fff")
        self.nat_om.pack(side=tk.LEFT,padx=6)
        self.nat_hint=L(nr,"",fg=accent,sz=10,b=True,bg=BG2); self.nat_hint.pack(side=tk.LEFT,padx=8)
        # 保存按钮
        self._save_btn=tk.Label(nr,text="存",bg=BG2,fg=TX_D,font=("Microsoft YaHei",10),cursor="hand2")
        self._save_btn.pack(side=tk.RIGHT,padx=(0,4))
        self._save_btn.bind("<Button-1>",lambda e:self._save_config())
        self._save_btn.bind("<Enter>",lambda e:self._save_btn.config(fg=accent))
        self._save_btn.bind("<Leave>",lambda e:self._save_btn.config(fg=TX_D))

        # 防御方血量
        if side=="def":
            hc=tk.Frame(f,bg=BG2); hc.pack(fill=tk.X,pady=(4,0))
            hr=tk.Frame(hc,bg=BG2); hr.pack(fill=tk.X,padx=8,pady=8)
            self.hp_var=tk.IntVar(value=100)
            L(hr,"血量%:",fg=TX_D,sz=9,bg=BG2).pack(side=tk.LEFT)
            self.hp_sc=tk.Scale(hr,from_=1,to=100,orient=tk.HORIZONTAL,
                                 variable=self.hp_var,bg=BG2,fg=TX,highlightthickness=0,
                                 bd=0)
            self.hp_sc.bind("<ButtonRelease-1>",lambda e:self._on_hp_release())
            self.hp_sc.pack(side=tk.LEFT,padx=6,fill=tk.X,expand=True)
            self.hp_lbl=L(hr,"100%",fg=accent,sz=11,b=True,bg=BG2,width=10)
            self.hp_lbl.pack(side=tk.LEFT)

        # 清空 — 始终锚定面板底部
        bf=tk.Frame(f,bg=BG); bf.pack(side=tk.BOTTOM,fill=tk.X,pady=(4,0))
        tk.Button(bf,text="清空",bg="#b0a090",fg="#fff",font=("Microsoft YaHei",9),
                  relief=tk.FLAT,activebackground="#b0a090",
                  command=self.clear).pack(side=tk.RIGHT,ipadx=12,ipady=4)

        self._show_empty()
        if side=="def": self.hp_sc.config(state=tk.DISABLED)

    def _save_config(self):
        """保存当前个体+性格配置"""
        if self.pet is None: return
        sp=self.pet.sprite_path
        iv_keys=[k for k in STAT_KEYS if self.iv_tg.get().get(k)]
        PET_CONFIGS[sp]={"iv":iv_keys,"nat":self.nat.get()}
        save_configs(PET_CONFIGS)
        self._render()
        self._save_btn.config(fg=self.accent)

    def _apply_defaults(self,pet):
        # 有保存配置则优先使用
        saved=PET_CONFIGS.get(pet.sprite_path)
        if saved:
            self.iv_tg.all_off()
            for k in saved.get("iv",[]): self.iv_tg.set_on(k)
            self.nat.set(saved.get("nat","无"))
            self.nat_hint.config(text=NAT_HINT.get(saved.get("nat",""),""))
            return
        self.iv_tg.all_off()
        self.iv_tg.set_on("hp")
        # 物攻/魔攻差距 >10 才默认个体，双刀精灵不预设
        diff = abs(pet.attack - pet.sp_attack)
        if diff > CFG["atk_iv_diff"]:
            if pet.attack >= pet.sp_attack: self.iv_tg.set_on("attack")
            else: self.iv_tg.set_on("sp_attack")
        if pet.speed >= CFG["speed_iv_thresh"]:
            self.iv_tg.set_on("speed"); self.nat.set("加速度")
        else: self.nat.set("无")
        self.nat_hint.config(text="")

    def set_pet(self,sp):
        pet=self.db.get_by_sprite(sp)
        if pet is None: return
        nc={p.sprite_path for p in self.db.get_all(pet.id)}
        oc=getattr(self,"_chain",set())
        if not oc or (oc and nc!=oc): self._apply_defaults(pet)
        self._chain=nc; self.pet=pet; self._pv=False
        if self.side=="def": self.hp_var.set(100); self.hp_sc.config(state=tk.NORMAL)
        self._render()

    def preview(self,sp):
        # 仅预览模式或空面板时可切换
        if self.pet is not None and not self._pv: return
        pet=self.db.get_by_sprite(sp)
        if pet is None: return
        self.pet=pet; self._pv=True
        if self.side=="def": self.hp_sc.config(state=tk.NORMAL)
        self._render(silent=True)  # 预览不触发战斗刷新

    def clear(self):
        self.pet=None; self._chain=set(); self._pv=False; self._img=None
        self.iv_tg.all_off(); self.nat.set("无"); self.nat_hint.config(text="")
        if self.side=="def": self.hp_var.set(100); self.hp_sc.config(state=tk.DISABLED)
        self._show_empty(); self._notify()

    def get_hp_pct(self): return self.hp_var.get()/100.0 if self.side=="def" else 1.0

    def _show_empty(self):
        self.lb_name.config(text="(未选择)"); self.lb_sum.config(text="")
        for w in self.ty_row.winfo_children(): w.destroy()
        for w in self.st_c.winfo_children(): w.destroy()
        self.sp_lbl.config(image="",bg=BG3)

    def _render(self, silent=False):
        pet=self.pet
        if pet is None: self._show_empty(); return
        tag=" [预览]" if self._pv else ""
        star=" ★" if pet.sprite_path in PET_CONFIGS else ""
        self.lb_name.config(text=f"#{pet.id:03d} {pet.name}{star}{tag}")
        self.lb_sum.config(text=f"种族值 ∑{pet.total_stats}")
        # 保存按钮状态
        saved=PET_CONFIGS.get(pet.sprite_path)
        self._save_btn.config(fg=self.accent if saved else TX_D)
        s=load_img(pet.sprite_path)
        if s: self._img=s; self.sp_lbl.config(image=s,bg=BG)
        else: self.sp_lbl.config(image="",bg=BG3)
        for w in self.ty_row.winfo_children(): w.destroy()
        for t in pet.types: badge(self.ty_row,t).pack(side=tk.LEFT,padx=(0,4))
        iv_map=self.iv_tg.get()
        nk=self._nat_key()
        stats=calc_all(pet,iv_map,nk)
        for w in self.st_c.winfo_children(): w.destroy()
        bases=[pet.hp,pet.attack,pet.defense,pet.sp_attack,pet.sp_defense,pet.speed]
        mx=max(bases) if bases else 1
        for i,key in enumerate(STAT_KEYS):
            row=tk.Frame(self.st_c,bg=BG2); row.pack(fill=tk.X,padx=8,pady=1)
            L(row,S_UI[i],sz=9,width=4,bg=BG2).pack(side=tk.LEFT)
            L(row,str(bases[i]).rjust(3),sz=9,bg=BG2).pack(side=tk.LEFT)
            bar_w=80; bar_h=6
            bar=tk.Canvas(row,width=bar_w,height=bar_h,bg=BG2,highlightthickness=0)
            bar.pack(side=tk.LEFT,padx=4); w=int(bases[i]/mx*bar_w)
            bar_color = "#9c27b0" if bases[i]>CFG["bar_purple"] else self.accent
            if w: bar.create_rectangle(0,0,w,bar_h,fill=bar_color,outline="")
            im=" ★" if iv_map.get(key) else ""
            nm=1.2 if (nk==key) else 1.0; ns=f" ×{nm:.1f}" if nm!=1.0 else ""
            L(row,f"→{stats[key]}{im}{ns}",
              fg="#8d6e63" if iv_map.get(key) else TX,sz=9,b=True,bg=BG2).pack(side=tk.LEFT,padx=(6,0))
        if self.side=="def":
            hp_r=stats["hp"]; pct=self.hp_var.get()
            self.hp_lbl.config(text=f"{pct}% {int(hp_r*pct/100)}")
        if not silent:
            self._notify()

    def _nat_key(self):
        for n in NATS:
            if n[0]==self.nat.get(): return n[1]
        return None

    def _on_nat(self):
        key=self._nat_key()
        self.nat_hint.config(text=NAT_HINT.get(key,"") if key else "")
        self._render()

    def _on_hp_release(self):
        """滑块松手后才刷新（拖动过程中不触发）"""
        hp_r = self.get_stats()
        if hp_r:
            pct = self.hp_var.get()
            self.hp_lbl.config(text=f"{pct}% {int(hp_r['hp']*pct/100)}")
        self._notify()

    def _notify(self):
        if self.on_change: self.on_change()

    def get_stats(self):
        if self.pet is None: return None
        return calc_all(self.pet,self.iv_tg.get(),self._nat_key())

    def get_off(self,phys):
        s=self.get_stats()
        return s["attack"] if phys else s["sp_attack"] if s else None

    def get_def(self,phys):
        s=self.get_stats()
        return s["defense"] if phys else s["sp_defense"] if s else None


# ═══════════════════════════════════════════════════════════
# 战斗面板 — 四栏
# ═══════════════════════════════════════════════════════════
class BattlePanel:
    def __init__(self,parent,atk_p,def_p):
        self.atk=atk_p; self.df=def_p
        self.atk_type=tk.StringVar(value="物理")

        self._atk_btns={}
        f=tk.Frame(parent,bg=BG2); f.pack(fill=tk.BOTH,expand=True,padx=6,pady=4); self.f=f

        # 顶栏
        h=tk.Frame(f,bg=BG2); h.pack(fill=tk.X)
        L(h,"战斗计算",fg=AC["btl"],sz=13,b=True,bg=BG2).pack(side=tk.LEFT)
        L(h,"  攻击类型:",fg=TX_D,sz=10,bg=BG2).pack(side=tk.LEFT,padx=(10,0))
        # 攻击类型切换 — 按钮式（无圆点）
        for txt,val in [("物理","物理"),("魔法","魔法")]:
            b=tk.Label(h,text=txt,bg=BG3,fg=TX,
                       font=("Microsoft YaHei",10,"bold"),padx=14,pady=4,
                       cursor="hand2")
            b.pack(side=tk.LEFT,padx=3)
            b.bind("<Button-1>",lambda e,v=val:self.atk_type.set(v) or self.refresh())
            b.bind("<Enter>",lambda e,b=b:b.config(bg=HL) if b["bg"]!=AC["btl"] else None)
            b.bind("<Leave>",lambda e,b=b:b.config(bg=AC["btl"] if self.atk_type.get()==val else BG3,
                                                    fg="#fff" if self.atk_type.get()==val else TX))
            self._atk_btns[val]=b
        self.atk_type.trace_add("write",lambda *_:self._update_atk_btns())
        self._update_atk_btns()
        tk.Button(h,text="刷新",bg="#b0a090",fg="#fff",font=("Microsoft YaHei",9),
                  relief=tk.FLAT,activebackground="#b0a090",
                  command=self.refresh).pack(side=tk.RIGHT,ipadx=10,ipady=4)

        # 四栏
        cols=tk.Frame(f,bg=BG2); cols.pack(fill=tk.BOTH,expand=True,pady=(4,0))
        for i in range(4): cols.grid_columnconfigure(i,weight=1)
        cols.grid_rowconfigure(0,weight=1)

        self.c1=tk.Frame(cols,bg=BG2); self.c1.grid(row=0,column=0,sticky="nsew",padx=(0,2))
        self.c2=tk.Frame(cols,bg=BG2); self.c2.grid(row=0,column=1,sticky="nsew",padx=2)
        self.c3=tk.Frame(cols,bg=BG2); self.c3.grid(row=0,column=2,sticky="nsew",padx=2)
        self.c4=tk.Frame(cols,bg=BG2); self.c4.grid(row=0,column=3,sticky="nsew",padx=(2,0))

        # 威力输入(右栏) — 防抖
        self.pwr_var=tk.StringVar(value="")
        self._pwr_job=None
        self.pwr_var.trace_add("write",lambda *_:self._debounce_pwr())

        # C4 反推输入
        self.rev_dmg=tk.StringVar(value="")
        self.rev_pwr=tk.StringVar(value="")

        # 预计算缓存
        self._pre_atk=None
        self._pre_def=None

        self._refresh_job=None
        self._ph()

    def _debounce_pwr(self):
        if self._pwr_job: self.f.after_cancel(self._pwr_job)
        self._pwr_job=self.f.after(100,self._calc_power)

    def _ph(self):
        for c in [self.c1,self.c2,self.c3,self.c4]:
            for w in c.winfo_children(): w.destroy()
        L(self.c1,"请填入攻击方和防御方精灵",fg=TX_D,sz=11,anc=tk.CENTER,bg=BG2).pack(expand=True)

    def _card(self,parent):
        return tk.Frame(parent,bg=BG3)

    def refresh(self):
        self._refresh_now()

    def _refresh_now(self):
        for c in [self.c1,self.c2,self.c3,self.c4]:
            for w in c.winfo_children(): w.destroy()
        C1=self.c1; C2=self.c2; C3=self.c3; C4=self.c4

        ap=self.atk.pet; dp=self.df.pet
        if not ap or not dp: self._ph(); return
        ast=self.atk.get_stats(); dst=self.df.get_stats()
        if ast is None or dst is None: self._ph(); return
        phys=self.atk_type.get()=="物理"
        aa=self.atk.get_off(phys); dd=self.df.get_def(phys)
        dh_full=dst["hp"]; dh_pct=self.df.get_hp_pct()
        dh=max(1,int(dh_full*dh_pct))
        al="物攻" if phys else "魔攻"; dl="物防" if phys else "魔防"
        sa=ast["speed"]; sd=dst["speed"]

        # 预计算攻击方/防御方所有加成场景
        self._pre_atk=precalc_scenarios(ap,CFG["iv_val"],CFG["nat_mult"])
        self._pre_def=precalc_scenarios(dp,CFG["iv_val"],CFG["nat_mult"])

        # ═══ C1: 系别 + 能力 ═══
        # 系别
        ts=self._card(C1); ts.pack(fill=tk.BOTH,expand=True,pady=(0,3))
        L(ts,"系别关系",fg=AC["btl"],sz=11,b=True,bg=BG3).pack(anchor=tk.W,padx=8,pady=(8,4))
        inn=tk.Frame(ts,bg=BG3); inn.pack(fill=tk.X,padx=8,pady=(0,8))
        if ap.types and dp.types:
            for at in ap.types:
                for dt in dp.types:
                    m=get_effectiveness(at,dt)
                    c="#c0392b" if m>=2.0 else ("#2980b9" if m<=0.5 else TX_D)
                    L(inn,f"  {at} → {dt}: {type_label(m)}",fg=c,sz=11,bg=BG3).pack(anchor=tk.W)
            adv=attack_advantages(ap.types)
            if adv:
                q=tk.Frame(inn,bg=BG3); q.pack(fill=tk.X,pady=(6,0))
                L(q,"克制: ",fg="#c0392b",sz=10,b=True,bg=BG3).pack(side=tk.LEFT)
                L(q,", ".join(t for t,_ in adv[:10]),fg=TX_D,sz=10,bg=BG3).pack(side=tk.LEFT)
            wk=defense_weaknesses(dp.types)
            if wk:
                q=tk.Frame(inn,bg=BG3); q.pack(fill=tk.X)
                L(q,"防御方弱点: ",fg="#2980b9",sz=10,b=True,bg=BG3).pack(side=tk.LEFT)
                L(q,", ".join(t for t,_ in wk[:10]),fg=TX_D,sz=10,bg=BG3).pack(side=tk.LEFT)

        # 能力对比
        tbl=self._card(C1); tbl.pack(fill=tk.X,pady=(0,3))
        if phys:
            cols=[("体力",ast["hp"],dst["hp"]),("物攻",ast["attack"],dst["attack"]),
                  ("物防",ast["defense"],dst["defense"]),("速度",sa,sd)]
        else:
            cols=[("体力",ast["hp"],dst["hp"]),("魔攻",ast["sp_attack"],dst["sp_attack"]),
                  ("魔防",ast["sp_defense"],dst["sp_defense"]),("速度",sa,sd)]
        for c,(t,_,_) in enumerate(cols):
            L(tbl,t,fg=TX_D,sz=9,bg=BG3).grid(row=0,column=c+1,padx=6,pady=(8,3))
        L(tbl,ap.name,fg=AC["atk"],sz=10,b=True,bg=BG3).grid(row=1,column=0,padx=8,sticky=tk.W)
        for c,(_,va,_) in enumerate(cols):
            L(tbl,str(va),fg=AC["atk"],sz=10,b=True,bg=BG3).grid(row=1,column=c+1,padx=8)
        L(tbl,dp.name,fg=AC["def"],sz=10,b=True,bg=BG3).grid(row=2,column=0,padx=8,sticky=tk.W)
        for c,(_,_,vd) in enumerate(cols):
            L(tbl,str(vd),fg=AC["def"],sz=10,b=True,bg=BG3).grid(row=2,column=c+1,padx=8,pady=(0,8))

        # ═══ C2: 先手 + 秒杀 ═══
        sr=self._card(C2); sr.pack(fill=tk.X,pady=(0,3))
        L(sr,"先手判定",fg=TX,sz=11,b=True,bg=BG3).pack(anchor=tk.W,padx=8,pady=(8,4))
        if sa>sd: t=f"攻击方 {ap.name} 先手! ({sa}>{sd})"; c=AC["atk"]
        elif sd>sa: t=f"防御方 {dp.name} 先手! ({sd}>{sa})"; c=AC["def"]
        else: t=f"速度相同 ({sa})，随机"; c=AC["btl"]
        L(sr,t,fg=c,sz=12,b=True,bg=BG3).pack(anchor=tk.W,padx=8,pady=(0,8))

        ds=self._card(C2); ds.pack(fill=tk.X,pady=(0,3))
        L(ds,f"一击秒杀 ({al}→{dl})",fg=TX,sz=11,b=True,bg=BG3).pack(anchor=tk.W,padx=8,pady=(8,4))
        i2=tk.Frame(ds,bg=BG3); i2.pack(fill=tk.X,padx=8,pady=(0,8))
        if aa is None or dd is None:
            L(i2,"数据不完整",fg=TX_D,sz=10,bg=BG3).pack(anchor=tk.W)
        else:
            L(i2,f"{al}:{aa} → {dl}:{dd}",fg=TX_D,sz=10,bg=BG3).pack(anchor=tk.W)
            L(i2,f"防御方HP: {dh} ({dh_full}×{dh_pct:.0%})",fg=AC["def"],sz=11,bg=BG3).pack(anchor=tk.W,pady=(4,0))
            mp=min_power(aa,dd,dh)
            if mp is None:
                L(i2,f"即使威力{CFG['max_power']}也无法秒杀",fg="#c0392b",sz=12,b=True,bg=BG3).pack(anchor=tk.W,pady=(6,0))
            else:
                L(i2,"所需最小显示威力:",fg=TX,sz=10,bg=BG3).pack(anchor=tk.W,pady=(6,0))
                L(i2,f"{mp}",fg=AC["atk"],sz=20,b=True,bg=BG3).pack(anchor=tk.W)
                dmg=power_damage(aa,dd,mp); ov=dmg-dh
                L(i2,f"该威力伤害: {dmg} (溢出 {ov})",fg=TX_D,sz=10,bg=BG3).pack(anchor=tk.W)

        # ═══ C3: 威力计算器 ═══
        pw=self._card(C3); pw.pack(fill=tk.BOTH,expand=True,pady=(0,3))
        L(pw,"填入威力计算",fg=AC["btl"],sz=11,b=True,bg=BG3).pack(anchor=tk.W,padx=8,pady=(8,4))
        i3=tk.Frame(pw,bg=BG3); i3.pack(fill=tk.X,padx=8,pady=(0,8))

        L(i3,f"攻击类型: {al}→{dl}",fg=TX_D,sz=9,bg=BG3).pack(anchor=tk.W)
        L(i3,f"攻击: {aa}  防御: {dd}",fg=TX_D,sz=9,bg=BG3).pack(anchor=tk.W,pady=(2,0))

        pf=tk.Frame(i3,bg=BG3); pf.pack(fill=tk.X,pady=(8,0))
        L(pf,"显示威力:",fg=TX,sz=10,bg=BG3).pack(side=tk.LEFT)
        tk.Entry(pf,textvariable=self.pwr_var,bg=BG3,fg=TX,insertbackground=TX,
                 font=("Microsoft YaHei",12,"bold"),width=6,relief=tk.FLAT,
                 highlightbackground=HL,highlightthickness=1).pack(side=tk.LEFT,padx=6,ipady=4)

        self.pwr_result=tk.Frame(i3,bg=BG3)
        self.pwr_result.pack(fill=tk.X,pady=(8,0))
        self._calc_power()

        # ═══ C4: 反推攻击 ═══
        rv=self._card(C4); rv.pack(fill=tk.BOTH,expand=True,pady=(0,3))
        L(rv,"反推攻击数值",fg=AC["btl"],sz=11,b=True,bg=BG3).pack(anchor=tk.W,padx=8,pady=(8,4))
        i4=tk.Frame(rv,bg=BG3); i4.pack(fill=tk.X,padx=8,pady=(0,8))

        L(i4,f"攻击类型: {al}→{dl}",fg=TX_D,sz=9,bg=BG3).pack(anchor=tk.W)
        L(i4,f"防御方{dl}: {dd}",fg=TX_D,sz=9,bg=BG3).pack(anchor=tk.W,pady=(2,0))

        # 伤害输入
        df4=tk.Frame(i4,bg=BG3); df4.pack(fill=tk.X,pady=(8,0))
        L(df4,"造成伤害:",fg=TX,sz=10,bg=BG3).pack(side=tk.LEFT)
        tk.Entry(df4,textvariable=self.rev_dmg,bg=BG3,fg=TX,insertbackground=TX,
                 font=("Microsoft YaHei",12,"bold"),width=5,relief=tk.FLAT,
                 highlightbackground=HL,highlightthickness=1).pack(side=tk.LEFT,padx=4,ipady=4)

        # 威力输入
        pf4=tk.Frame(i4,bg=BG3); pf4.pack(fill=tk.X,pady=(4,0))
        L(pf4,"显示威力:",fg=TX,sz=10,bg=BG3).pack(side=tk.LEFT)
        tk.Entry(pf4,textvariable=self.rev_pwr,bg=BG3,fg=TX,insertbackground=TX,
                 font=("Microsoft YaHei",12,"bold"),width=5,relief=tk.FLAT,
                 highlightbackground=HL,highlightthickness=1).pack(side=tk.LEFT,padx=4,ipady=4)

        # 计算按钮
        tk.Button(i4,text="计算",bg=AC["btl"],fg="#fff",
                  font=("Microsoft YaHei",10,"bold"),relief=tk.FLAT,
                  activebackground=AC["btl"],padx=12,pady=2,
                  command=lambda:self._calc_reverse(phys,dd,al,dl)).pack(pady=(8,0))

        # 结果区
        self.rev_result=tk.Frame(i4,bg=BG3)
        self.rev_result.pack(fill=tk.X,pady=(8,0))

    def _update_atk_btns(self):
        sel=self.atk_type.get()
        for val,btn in self._atk_btns.items():
            if val==sel: btn.config(bg=AC["btl"],fg="#fff")
            else: btn.config(bg=BG3,fg=TX)

    def _calc_power(self):
        for w in self.pwr_result.winfo_children(): w.destroy()
        try: pwr=int(self.pwr_var.get())
        except: L(self.pwr_result,"输入整数威力值",fg=TX_D,sz=9,bg=BG3).pack(anchor=tk.W); return

        ap=self.atk.pet; dp=self.df.pet
        if not ap or not dp: return
        ast=self.atk.get_stats(); dst=self.df.get_stats()
        if ast is None or dst is None: return
        phys=self.atk_type.get()=="物理"
        aa=self.atk.get_off(phys); dd=self.df.get_def(phys)
        dh_full=dst["hp"]; dh_pct=self.df.get_hp_pct(); dh=max(1,int(dh_full*dh_pct))
        if aa is None or dd is None: return

        dmg=power_damage(aa,dd,pwr)
        pct_full=min(100,int(dmg/dh_full*100))  # 始终以最大HP为100%
        ohko="✓ 一击秒杀!" if dmg>=dh else f"差 {dh-dmg} HP"
        c=AC["atk"] if dmg>=dh else "#c0392b"
        L(self.pwr_result,f"伤害: {dmg}  ({pct_full}% 最大HP)",fg=c,sz=13,b=True,bg=BG3).pack(anchor=tk.W)
        L(self.pwr_result,ohko,fg=c,sz=10,bg=BG3).pack(anchor=tk.W,pady=(2,0))

        # 以当前血量判断秒杀
        mp=min_power(aa,dd,dh)
        if mp:
            L(self.pwr_result,f"(当前血量需≥{mp}威力秒杀)",fg=TX_D,sz=9,bg=BG3).pack(anchor=tk.W,pady=(4,0))
        # 以最大血量判断秒杀
        mp_full=min_power(aa,dd,dh_full)
        if mp_full and mp_full!=mp:
            L(self.pwr_result,f"(满血需≥{mp_full}威力秒杀)",fg=TX_D,sz=9,bg=BG3).pack(anchor=tk.W)

    def _calc_reverse(self,phys,dd,al,dl):
        """反推攻击力并对照预计算数值进行推测"""
        for w in self.rev_result.winfo_children(): w.destroy()
        try:
            dmg=int(self.rev_dmg.get())
            pwr=int(self.rev_pwr.get())
        except:
            L(self.rev_result,"请输入整数伤害和威力",fg=TX_D,sz=9,bg=BG3).pack(anchor=tk.W)
            return
        if dmg<=0 or pwr<=0:
            L(self.rev_result,"伤害和威力须>0",fg=TX_D,sz=9,bg=BG3).pack(anchor=tk.W)
            return
        r=reverse_attack(dmg,dd,pwr)
        if r is None:
            L(self.rev_result,f"无法反推：无攻击力可造成伤害{dmg}",fg="#c0392b",sz=10,bg=BG3).pack(anchor=tk.W)
            return
        atk_lo,atk_hi=r
        # 显示反推结果
        if atk_lo==atk_hi:
            L(self.rev_result,f"反推{al}: {atk_lo}",fg=AC["atk"],sz=14,b=True,bg=BG3).pack(anchor=tk.W)
        else:
            L(self.rev_result,f"反推{al}: {atk_lo} ~ {atk_hi}",fg=AC["atk"],sz=14,b=True,bg=BG3).pack(anchor=tk.W)
        # 对照预计算数值
        if self._pre_atk is None: return
        atk_key="attack" if phys else "sp_attack"
        pre=self._pre_atk.get(atk_key,{})
        L(self.rev_result,"",fg=TX_D,sz=4,bg=BG3).pack()
        L(self.rev_result,f"攻击方{al}可能数值:",fg=TX_D,sz=9,bg=BG3).pack(anchor=tk.W,pady=(4,0))
        labels=[("无加成","none"),("仅个体","iv"),("仅性格","nat"),("个体+性格","both")]
        matched=[]
        for lbl,key in labels:
            val=pre.get(key)
            if val is None: continue
            in_range=atk_lo<=val<=atk_hi
            mark=" ✓" if in_range else ""
            c=AC["atk"] if in_range else TX_D
            L(self.rev_result,f"  {lbl}: {val}{mark}",fg=c,sz=10,b=in_range,bg=BG3).pack(anchor=tk.W)
            if in_range: matched.append(lbl)
        L(self.rev_result,"",fg=TX_D,sz=2,bg=BG3).pack()
        if matched:
            L(self.rev_result,f"推测: {' / '.join(matched)}",fg=AC["atk"],sz=11,b=True,bg=BG3).pack(anchor=tk.W)
        else:
            mid=(atk_lo+atk_hi)/2
            best=min(labels,key=lambda x:abs(pre.get(x[1],0)-mid))
            lbl,key=best
            L(self.rev_result,f"推测: 接近 {lbl} (偏差{mid-pre[key]:+.0f})",fg="#e67e22",sz=10,bg=BG3).pack(anchor=tk.W)


# ═══════════════════════════════════════════════════════════
# 设置窗口
# ═══════════════════════════════════════════════════════════
class SettingsWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("设置与更多"); self.configure(bg=BG2)
        self.resizable(False,False); self.transient(parent); self.grab_set()
        self.geometry("540x420")

        # 左栏
        left=tk.Frame(self,bg=BG,width=110); left.pack(side=tk.LEFT,fill=tk.Y)
        left.pack_propagate(False)
        self._pages={}; self._frames={}; self._inners={}
        nav=tk.Listbox(left,bg=BG3,fg=TX,selectbackground=AC["btl"],
                       selectforeground="#fff",font=("Microsoft YaHei",11),
                       relief=tk.FLAT,bd=0,highlightthickness=0,exportselection=False)
        nav.pack(fill=tk.BOTH,expand=True,padx=4,pady=8)
        for key,label in [("disp","显示"),("help","使用说明"),("about","关于")]:
            nav.insert(tk.END,f"  {label}")
            self._pages[nav.size()-1]=key
        nav.bind("<<ListboxSelect>>",self._on_nav)
        nav.bind("<MouseWheel>",lambda e: nav.yview_scroll(-1*(e.delta//120),"units"))
        nav.selection_set(0)

        # 右栏 — 每页一个可滚动容器
        right=tk.Frame(self,bg=BG2); right.pack(side=tk.LEFT,fill=tk.BOTH,expand=True)
        for key in ["disp","help","about"]:
            outer=tk.Frame(right,bg=BG2)
            cv=tk.Canvas(outer,bg=BG2,highlightthickness=0)
            sb=tk.Scrollbar(outer,orient=tk.VERTICAL,command=cv.yview)
            inner=tk.Frame(cv,bg=BG2)
            inner.bind("<Configure>",lambda e,cv=cv: cv.configure(scrollregion=cv.bbox("all")))
            win=cv.create_window((0,0),window=inner,anchor=tk.NW)
            cv.configure(yscrollcommand=sb.set)
            # 让内部frame宽度跟随canvas
            def _on_cv_conf(cv=cv,win=win):
                cv.itemconfig(win,width=cv.winfo_width())
            cv.bind("<Configure>",lambda e,cv=cv,fn=_on_cv_conf: fn())
            # 鼠标滚轮
            def _on_wheel(e,cv=cv):
                cv.yview_scroll(-1*(e.delta//120),"units")
            cv.bind("<MouseWheel>",_on_wheel)
            cv.pack(side=tk.LEFT,fill=tk.BOTH,expand=True)
            sb.pack(side=tk.RIGHT,fill=tk.Y)
            self._frames[key]=outer
            self._inners[key]=inner
        self._build_disp(); self._build_help(); self._build_about()
        self._frames["disp"].pack(fill=tk.BOTH,expand=True,padx=4,pady=4)

    def _on_nav(self,e):
        sel=self._nav().curselection()
        if not sel: return
        key=self._pages.get(sel[0])
        for k,f in self._frames.items(): f.pack_forget()
        self._frames[key].pack(fill=tk.BOTH,expand=True,padx=4,pady=4)

    def _nav(self):
        for w in self.winfo_children():
            if isinstance(w,tk.Frame):
                for c in w.winfo_children():
                    if isinstance(c,tk.Listbox): return c

    def _build_disp(self):
        f=self._inners["disp"]
        L(f,"主题配色",fg=AC["btl"],sz=12,b=True,bg=BG2).pack(anchor=tk.W,pady=(0,12))
        self._theme_var=tk.StringVar(value=CFG.get("theme","warm"))
        for val,label in [("warm","◆ 暖米色"),("dark","◇ 深色模式")]:
            b=tk.Label(f,text=label,bg=BG3,fg=TX,font=("Microsoft YaHei",11),padx=16,pady=8,cursor="hand2")
            b.pack(fill=tk.X,pady=3)
            b.bind("<Button-1>",lambda e,v=val: self._theme_var.set(v) or self._update_theme_btns())
            b.bind("<Enter>",lambda e,b=b: b.config(bg=HL))
            b.bind("<Leave>",lambda e,b=b,v=val: b.config(bg=AC["btl"] if self._theme_var.get()==v else BG3,
                        fg="#fff" if self._theme_var.get()==v else TX))
            setattr(self,f"_tbtn_{val}",b)
        self._update_theme_btns()
        L(f,"",sz=8,bg=BG2).pack()
        L(f,"切换主题后需重启生效",fg=TX_D,sz=9,bg=BG2).pack(anchor=tk.W)
        bf=tk.Frame(f,bg=BG2); bf.pack(side=tk.BOTTOM,fill=tk.X,pady=(20,0))
        tk.Button(bf,text="保存并退出",bg=AC["btl"],fg="#fff",
                  font=("Microsoft YaHei",10,"bold"),relief=tk.FLAT,
                  activebackground=AC["btl"],padx=20,pady=6,
                  command=self._save).pack(side=tk.RIGHT)

    def _update_theme_btns(self):
        sel=self._theme_var.get()
        for v in ["warm","dark"]:
            b=getattr(self,f"_tbtn_{v}",None)
            if b:
                if v==sel: b.config(bg=AC["btl"],fg="#fff")
                else: b.config(bg=BG3,fg=TX)

    def _build_help(self):
        f=self._inners["help"]
        L(f,"使用说明",fg=AC["btl"],sz=12,b=True,bg=BG2).pack(anchor=tk.W,pady=(0,8))
        tips = [
            (">> 搜索","输入名称/编号/拼音首字母搜索精灵，选中后点击填入按钮"),
            ("*  保存配置","调整个体和性格后点击存盘按钮即可保存，下次填入自动恢复，已保存精灵带★标记"),
            ("<> 互换","点击交换按钮交换攻击方与防御方，个体/性格/血量一并互换算"),
            ("[] 默认值","填入精灵自动预设：体力个体✓、攻向个体✓（双刀差值≤10跳过）、速度≥120预设速度个体+性格"),
            ("-- 血量","防御方面板拖动滑块调整当前血量%，秒杀计算基于百分比血量"),
            ("** 攻击类型","物攻≥魔攻+20自动选物理，反之选魔法，也可手动切换"),
            ("## 主题","显示页切换暖米色/深色模式，重启后生效"),
            ("== 威力计算","C3输入任意显示威力，实时显示伤害和HP%占比；C4反推攻击力"),
            ("!! 重要提示","游戏中的「显示威力」已包含增益/减益修正和系别克制倍率，本工具默认不做这些计算。请用户自行根据增益等级和系别关系反推实际基础威力，再填入工具进行伤害估算。"),
        ]
        for title,desc in tips:
            L(f,title,fg=TX,sz=10,b=True,bg=BG2).pack(anchor=tk.W,pady=(8,0))
            L(f,desc,fg=TX_D,sz=9,bg=BG2,wraplength=380,justify=tk.LEFT).pack(anchor=tk.W,pady=(1,0))

    def _build_about(self):
        f=self._inners["about"]
        L(f,"洛克王国 PvP 实时工具",fg=AC["btl"],sz=14,b=True,bg=BG2).pack(anchor=tk.W,pady=(0,4))
        L(f,"版本 1.1  ·  2026-06-27",fg=TX_D,sz=10,bg=BG2).pack(anchor=tk.W)
        L(f,"",sz=4,bg=BG2).pack()
        L(f,"基于种族值、个体值、性格修正实时计算能力值，",fg=TX,sz=10,bg=BG2).pack(anchor=tk.W)
        L(f,"反推一击秒杀所需最小显示威力。",fg=TX,sz=10,bg=BG2).pack(anchor=tk.W)
        L(f,"",sz=4,bg=BG2).pack()
        L(f,"数据: pets.json (465条/347种)",fg=TX_D,sz=9,bg=BG2).pack(anchor=tk.W)
        L(f,"克制表: 18×18矩阵 (2026-04-07)",fg=TX_D,sz=9,bg=BG2).pack(anchor=tk.W)
        L(f,"拼音: pypinyin  图片: Pillow+WebP",fg=TX_D,sz=9,bg=BG2).pack(anchor=tk.W)
        L(f,"",sz=8,bg=BG2).pack()
        L(f,"仅供洛克王国PvP参考，数据来源于公开信息。",fg=TX_D,sz=9,bg=BG2).pack(anchor=tk.W)

    def _save(self):
        CFG["theme"]=self._theme_var.get()
        _save_settings({"theme":CFG["theme"]})
        self.destroy()


# ═══════════════════════════════════════════════════════════
class App:
    def __init__(self):
        self.root=tk.Tk()
        self.root.title("洛克王国 PvP 实时工具")
        self.root.geometry("1540x880")
        self.root.configure(bg=BG)
        self.root.minsize(1300,700)
        self.root.update_idletasks()
        sw=self.root.winfo_screenwidth(); sh=self.root.winfo_screenheight()
        self.root.geometry(f"1540x880+{(sw-1540)//2}+{(sh-880)//2}")

        self.db=PetDatabase()
        global PET_CONFIGS; PET_CONFIGS=_load_pet_configs()

        # ── 左右分栏 ──
        body=tk.Frame(self.root,bg=BG); body.pack(fill=tk.BOTH,expand=True)

        # 左侧：原有全部内容
        left=tk.Frame(body,bg=BG); left.pack(side=tk.LEFT,fill=tk.BOTH,expand=True)

        top=tk.Frame(left,bg=BG)
        top.pack(fill=tk.BOTH,expand=True,padx=(4,0),pady=(4,0))
        top.grid_columnconfigure(0,minsize=220)
        top.grid_columnconfigure(1,weight=1)
        top.grid_columnconfigure(2,minsize=34)
        top.grid_columnconfigure(3,weight=1)
        top.grid_rowconfigure(0,weight=1)

        sf=tk.Frame(top,bg=BG,width=220); sf.grid(row=0,column=0,sticky="nsew",padx=(0,2))
        sf.grid_propagate(False)
        self.search=SearchPanel(sf,self.db,self._set_atk,self._set_def,
                                 on_preview=self._preview_atk)

        af=tk.Frame(top,bg=BG); af.grid(row=0,column=1,sticky="nsew",padx=2)
        self.atk_panel=PetPanel(af,self.db,"atk",AC["atk"],
                                 on_change=lambda:self._on_change())

        swf=tk.Frame(top,bg=BG); swf.grid(row=0,column=2,sticky="ns")
        swf.grid_rowconfigure(0,weight=1); swf.grid_rowconfigure(1,weight=1); swf.grid_rowconfigure(2,weight=1)
        tk.Button(swf,text="⇄",bg=AC["btl"],fg="#fff",font=("Microsoft YaHei",12,"bold"),
                  relief=tk.FLAT,activebackground=AC["btl"],
                  command=self._swap).grid(row=1,column=0,padx=1,ipadx=6,ipady=14)

        df=tk.Frame(top,bg=BG); df.grid(row=0,column=3,sticky="nsew",padx=(2,0))
        self.def_panel=PetPanel(df,self.db,"def",AC["def"],
                                 on_change=lambda:self._on_change())

        bottom=tk.Frame(left,bg=BG2,height=370); bottom.pack(fill=tk.X,side=tk.BOTTOM,padx=4,pady=(4,4))
        bottom.pack_propagate(False)
        self.battle=BattlePanel(bottom,self.atk_panel,self.def_panel)

        self.status=L(left,
                      f" 就绪 | {self.db.distinct_count}种 {self.db.count}形态",
                      fg=TX_D,sz=9,bg=BG)
        self.status.pack(fill=tk.X,side=tk.BOTTOM,padx=4,pady=(0,2))

        # ── 右侧：对战备忘录 ──
        memo_w=180
        memo_frame=tk.Frame(body,bg=BG2,width=memo_w)
        memo_frame.pack(side=tk.RIGHT,fill=tk.Y,padx=(2,4),pady=4)
        memo_frame.pack_propagate(False)

        # 标题栏 + 清空按钮
        mh=tk.Frame(memo_frame,bg=BG2); mh.pack(fill=tk.X,pady=(6,4))
        L(mh,"对战备忘录",fg=AC["btl"],sz=11,b=True,bg=BG2).pack(side=tk.LEFT,padx=(8,0))
        tk.Button(mh,text="清空",bg="#b0a090",fg="#fff",
                  font=("Microsoft YaHei",9),relief=tk.FLAT,
                  activebackground="#b0a090",padx=8,pady=2,
                  command=self._clear_memo).pack(side=tk.RIGHT,padx=(0,8))

        # 文本框 + 滚动条
        mtf=tk.Frame(memo_frame,bg=BG2); mtf.pack(fill=tk.BOTH,expand=True,padx=4,pady=(0,6))
        self.memo_text=tk.Text(mtf,bg=BG3,fg=TX,insertbackground=TX,
                                font=("Microsoft YaHei",10),wrap=tk.WORD,
                                relief=tk.FLAT,highlightthickness=0,
                                padx=8,pady=8,width=16)
        memo_sb=tk.Scrollbar(mtf,orient=tk.VERTICAL,command=self.memo_text.yview)
        self.memo_text.configure(yscrollcommand=memo_sb.set)
        self.memo_text.pack(side=tk.LEFT,fill=tk.BOTH,expand=True)
        memo_sb.pack(side=tk.RIGHT,fill=tk.Y)

        # 加载已保存的备忘录
        memo_content=_load_settings().get("memo","")
        if memo_content:
            self.memo_text.insert("1.0",memo_content)

        # 保存：输入防抖 + 关闭时保存
        self._memo_job=None
        self.memo_text.bind("<KeyRelease>",lambda e:self._debounce_memo())
        self.root.protocol("WM_DELETE_WINDOW",self._on_close)

    def _debounce_memo(self):
        if self._memo_job: self.root.after_cancel(self._memo_job)
        self._memo_job=self.root.after(300,self._save_memo)

    def _save_memo(self):
        content=self.memo_text.get("1.0","end-1c")
        s=_load_settings(); s["memo"]=content; _save_settings(s)

    def _clear_memo(self):
        self.memo_text.delete("1.0",tk.END)
        self._save_memo()

    def _on_close(self):
        self._save_memo()
        self.root.destroy()

    def _on_change(self): self.battle.refresh()

    def _preview_atk(self,sp):
        self.atk_panel.preview(sp)
        # 预览不触发战斗刷新，仅同步攻击类型
        pet=self.db.get_by_sprite(sp)
        if pet: self.battle.atk_type.set(auto_type(pet))

    def _set_atk(self,sp):
        self.atk_panel.set_pet(sp)
        pet=self.db.get_by_sprite(sp)
        if pet: self.battle.atk_type.set(auto_type(pet))
        self.battle.refresh()
        if self.atk_panel.pet: self.status.config(text=f" 攻击方: {self.atk_panel.pet.name}")

    def _set_def(self,sp):
        self.def_panel.set_pet(sp)
        # 防御方更换时也确保攻击类型正确
        if self.atk_panel.pet: self.battle.atk_type.set(auto_type(self.atk_panel.pet))
        self.battle.refresh()
        if self.def_panel.pet: self.status.config(text=f" 防御方: {self.def_panel.pet.name}")

    def _swap(self):
        ap=self.atk_panel.pet; dp=self.def_panel.pet
        a_st=self.atk_panel.iv_tg.get(); d_st=self.def_panel.iv_tg.get()
        a_nat=self.atk_panel.nat.get(); d_nat=self.def_panel.nat.get()
        a_hp=self.def_panel.hp_var.get()

        self.atk_panel.clear(); self.def_panel.clear()

        if dp:
            self.atk_panel.set_pet(dp.sprite_path)
            for k in STAT_KEYS:
                if d_st.get(k): self.atk_panel.iv_tg.set_on(k)
            self.atk_panel.nat.set(d_nat); self.atk_panel._render()
            self.battle.atk_type.set(auto_type(dp))
        if ap:
            self.def_panel.set_pet(ap.sprite_path)
            for k in STAT_KEYS:
                if a_st.get(k): self.def_panel.iv_tg.set_on(k)
            self.def_panel.nat.set(a_nat); self.def_panel.hp_var.set(a_hp)
            self.def_panel._render()
        self.battle.refresh()
        self.status.config(text=" 已互换攻击方 ↔ 防御方")


def main(): App().root.mainloop()

if __name__=="__main__": main()
