"""帧序空洞搁置：入帧跳序出空洞 → 入帧侧单写洞搁证 → 补传闸凭证搁置，补齐缺序才续冲。

洞搁证唯一定在入帧侧落：灌跳序帧/灌一撮帧触发的空洞扫描，与半截洞搁清残的重扫，
同属入帧侧；补传闸（冲补一截）只核不写——双写即错。错码：帧序空洞。
"""
from __future__ import annotations

from app.modules.边缓栈 import _环, 情览, 摘要, 新号, 现在, 边缓异常

证前缀 = "洞搁"
错码 = "帧序空洞"


def 初始化(c) -> None:
    c.executescript(
        """
CREATE TABLE IF NOT EXISTS 洞搁证 (
  证号 TEXT PRIMARY KEY,
  环号 TEXT NOT NULL,
  缺序 INTEGER NOT NULL,
  态 TEXT NOT NULL DEFAULT '搁置中',
  记时 TEXT NOT NULL,
  补时 TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS 洞搁证_活证
  ON 洞搁证(环号, 缺序) WHERE 态 IN ('搁置中', '半截');
"""
    )


def 缺序们(c, 环号: str, 起序: int = 1, 止序: int | None = None) -> list[int]:
    """纯读扫描：入帧簿无行的序即空洞（只核不写，补传闸也走这里）。"""
    环 = _环(c, 环号)
    止 = 环["尾序"] if 止序 is None else min(止序, 环["尾序"])
    if 止 < 起序:
        return []
    rows = c.execute(
        "SELECT 序 FROM 入帧簿 WHERE 环号=? AND 序>=? AND 序<=?",
        (环号, 起序, 止),
    ).fetchall()
    有 = {r["序"] for r in rows}
    return [s for s in range(起序, 止 + 1) if s not in 有]


def 空洞扫描(c, 环号: str = "环-节甲") -> list[int]:
    """入帧侧发证：扫出空洞，为每个缺序补发洞搁证；半截残证先清残再重发。"""
    缺们 = 缺序们(c, 环号)
    for m in 缺们:
        证 = c.execute(
            "SELECT * FROM 洞搁证 WHERE 环号=? AND 缺序=? AND 态 IN ('搁置中','半截')",
            (环号, m),
        ).fetchone()
        if 证 and 证["态"] == "搁置中":
            continue
        if 证:  # 半截残证不算证：清残留痕，重发正证
            c.execute(
                "UPDATE 洞搁证 SET 态='清残', 补时=? WHERE 证号=?",
                (现在(), 证["证号"]),
            )
        c.execute(
            "INSERT INTO 洞搁证(证号,环号,缺序,态,记时) VALUES(?,?,?,?,?)",
            (新号(证前缀), 环号, m, "搁置中", 现在()),
        )
    return 缺们


def 灌跳序帧(c, 到序: int, 环号: str = "环-节甲") -> dict:
    """强制灌出指定序（预置序 4 后灌出 6）：跳过的序出空洞，入帧侧当场发证。"""
    环 = _环(c, 环号)
    节 = c.execute("SELECT * FROM 边节点 WHERE 节点号=?", (环["节点号"],)).fetchone()
    if not 节 or 节["态"] != "在线":
        raise 边缓异常("离线拒入帧")
    if 到序 <= 环["尾序"]:
        raise 边缓异常("跳序须过尾序")
    if 环["已用"] >= 环["容量"]:
        raise 边缓异常("满环拒新闸")
    帧号 = 新号("帧")
    ts = 现在()
    c.execute(
        "INSERT INTO 入帧簿(帧号,节点号,环号,序,载荷摘要,态,入时) VALUES(?,?,?,?,?,?,?)",
        (帧号, 环["节点号"], 环号, 到序, 摘要(f"{环['节点号']}:{到序}:{新号('载')}"), "在环", ts),
    )
    c.execute("UPDATE 缓环仓 SET 已用=已用+1, 尾序=? WHERE 环号=?", (到序, 环号))
    c.execute("UPDATE 水位钉 SET 悬空序=?, 钉时=? WHERE 环号=?", (到序, ts, 环号))
    缺们 = 空洞扫描(c, 环号)
    c.commit()
    证们 = [
        dict(r)
        for r in c.execute(
            "SELECT * FROM 洞搁证 WHERE 环号=? AND 态='搁置中' ORDER BY 缺序", (环号,)
        ).fetchall()
    ]
    return {"写入": {"帧号": 帧号, "序": 到序}, "空洞": 缺们, "证们": 证们, "情览": 情览(c)}


def 补齐缺序(c, 序: int, 环号: str = "环-节甲") -> dict:
    """晚到的缺序帧凭证入环：补齐缺序 5 后才许继续冲。"""
    环 = _环(c, 环号)
    证 = c.execute(
        "SELECT * FROM 洞搁证 WHERE 环号=? AND 缺序=? AND 态='搁置中'", (环号, 序)
    ).fetchone()
    if not 证:
        raise 边缓异常("无洞搁证可补")
    if c.execute("SELECT 1 FROM 入帧簿 WHERE 环号=? AND 序=?", (环号, 序)).fetchone():
        raise 边缓异常("序已有帧")
    if 环["已用"] >= 环["容量"]:
        raise 边缓异常("满环拒新闸")
    帧号 = 新号("帧")
    ts = 现在()
    c.execute(
        "INSERT INTO 入帧簿(帧号,节点号,环号,序,载荷摘要,态,入时) VALUES(?,?,?,?,?,?,?)",
        (帧号, 环["节点号"], 环号, 序, 摘要(f"{环['节点号']}:{序}:{新号('补')}"), "在环", ts),
    )
    c.execute("UPDATE 缓环仓 SET 已用=已用+1 WHERE 环号=?", (环号,))
    c.execute("UPDATE 洞搁证 SET 态='已补齐', 补时=? WHERE 证号=?", (ts, 证["证号"]))
    c.commit()
    return {"补齐": 序, "证号": 证["证号"], "情览": 情览(c)}


def 冲补前核(c, 环号: str, 起序: int, 止序: int) -> dict | None:
    """补传闸内侧只核不写：窗内有空洞必须核到搁置中证（环号、缺序、证号），否则失败闭。"""
    缺们 = 缺序们(c, 环号, 起序, 止序)
    if not 缺们:
        return None
    m = 缺们[0]
    证 = c.execute(
        "SELECT * FROM 洞搁证 WHERE 环号=? AND 缺序=? AND 态='搁置中'", (环号, m)
    ).fetchone()
    if not 证:
        raise 边缓异常(错码)
    return {"缺序": m, "证号": 证["证号"]}


def 空洞情(c, 环号: str = "环-节甲") -> dict:
    """悬空序徽与核证缺序的同源出口：缓情屏、缓核对都从这里取数。"""
    环 = c.execute("SELECT * FROM 缓环仓 WHERE 环号=?", (环号,)).fetchone()
    if not 环:
        return {
            "环号": 环号,
            "缺序": 0,
            "搁置": False,
            "证号": "",
            "悬空序": 0,
            "云落最大序": 0,
            "空洞警": False,
        }
    水 = c.execute("SELECT * FROM 水位钉 WHERE 环号=?", (环号,)).fetchone()
    缺们 = 缺序们(c, 环号)
    m = 缺们[0] if 缺们 else 0
    证 = None
    if m:
        证 = c.execute(
            "SELECT * FROM 洞搁证 WHERE 环号=? AND 缺序=? AND 态='搁置中'", (环号, m)
        ).fetchone()
    云落最大序 = c.execute(
        "SELECT COALESCE(MAX(序),0) FROM 云落册 WHERE 环号=?", (环号,)
    ).fetchone()[0]
    return {
        "环号": 环号,
        "缺序": m,
        "搁置": 证 is not None,
        "证号": 证["证号"] if 证 else "",
        "悬空序": 环["尾序"] if m else (水["悬空序"] if 水 else 0),
        "云落最大序": 云落最大序,
        "空洞警": m > 0,
    }


def 半截洞搁清残(c, 环号: str = "环-节甲") -> dict:
    """拉起后清半截残证：残证清残留痕，空洞扫描重发正证。单独可点。"""
    _环(c, 环号)
    残 = c.execute("SELECT * FROM 洞搁证 WHERE 环号=? AND 态='半截'", (环号,)).fetchall()
    for r in 残:
        c.execute(
            "UPDATE 洞搁证 SET 态='清残', 补时=? WHERE 证号=?",
            (现在(), r["证号"]),
        )
    缺们 = 空洞扫描(c, 环号)
    c.commit()
    证们 = [
        dict(r)
        for r in c.execute(
            "SELECT * FROM 洞搁证 WHERE 环号=? AND 态='搁置中' ORDER BY 缺序", (环号,)
        ).fetchall()
    ]
    return {"清残数": len(残), "缺序": 缺们, "证们": 证们, "情览": 情览(c)}


def 正例点验(c, 环号: str = "环-节甲") -> dict:
    """连续正例袋一键点验：清场→灌 4→跳 6→冲(搁)→补 5→续冲→核。会清场，仅作点验。"""
    from app.modules import 边缓栈

    步 = []
    边缓栈.清场归零(c)
    边缓栈.灌一撮帧(c, 4, 环号)
    跳 = 灌跳序帧(c, 6, 环号)
    步.append({"步": "灌跳序帧", "空洞": 跳["空洞"]})
    边缓栈.开补传窗(c, 环号)
    冲1 = 边缓栈.冲补一截(c, "", 环号)
    步.append({"步": "冲补一截", "落数": 冲1["落数"], "缺序": 冲1.get("缺序", 0)})
    情1 = 空洞情(c, 环号)
    连续袋绿 = (
        跳["空洞"] == [5]
        and 冲1.get("搁置") is True
        and 冲1["落数"] == 4
        and 情1["缺序"] == 5
        and 情1["搁置"] is True
        and 情1["云落最大序"] == 4
    )
    补 = 补齐缺序(c, 5, 环号)
    步.append({"步": "补齐缺序", "序": 补["补齐"], "证号": 补["证号"]})
    边缓栈.开补传窗(c, 环号)
    冲2 = 边缓栈.冲补一截(c, "", 环号)
    步.append({"步": "续冲", "落数": 冲2["落数"]})
    核 = 边缓栈.缓核对(c, 环号)
    情2 = 空洞情(c, 环号)
    补齐袋绿 = (
        冲2["落数"] == 2
        and 情2["缺序"] == 0
        and 情2["云落最大序"] == 6
        and 核["核对位"] == "通过"
    )
    return {
        "连续袋绿": 连续袋绿,
        "补齐袋绿": 补齐袋绿,
        "步": 步,
        "核对": 核,
        "情览": 情览(c),
    }
