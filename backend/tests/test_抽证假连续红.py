"""抽证假连续红：洞搁证被抽走/半写残证时，跳序不得当连续落云，必须失败闭（错码 帧序空洞）。"""
from pathlib import Path
import json
import os
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["数据目录"] = str(ROOT / "data-hole")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.db import 连接, 预置目录  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _料袋(名):
    return json.loads((预置目录 / 名 / "料袋.json").read_text(encoding="utf-8"))


def _布跳序(序们=(1, 2, 3, 4, 6), 环号="环-节甲", 节点号="节甲"):
    """直连布洞：入帧簿写入 1-4 与 6，缺 5，尾序抬到 6（不经过灌跳序帧，故无证）。"""
    c = 连接()
    ts = "2026-01-01T00:00:00Z"
    for s in 序们:
        c.execute(
            "INSERT INTO 入帧簿(帧号,节点号,环号,序,载荷摘要,态,入时) VALUES(?,?,?,?,?,?,?)",
            (f"帧-布{环号}-{s}", 节点号, 环号, s, f"摘{s}", "在环", ts),
        )
    c.execute("UPDATE 缓环仓 SET 已用=?, 尾序=? WHERE 环号=?", (len(序们), max(序们), 环号))
    c.execute("UPDATE 水位钉 SET 悬空序=? WHERE 环号=?", (max(序们), 环号))
    c.commit()
    c.close()


def _抽证():
    """抽证：把洞搁证抽走一张不留（底座无此表时容忍，照样红）。"""
    c = 连接()
    try:
        c.execute("DELETE FROM 洞搁证")
        c.commit()
    except Exception:
        c.rollback()
    finally:
        c.close()


def test_抽证冲补必红(client):
    袋 = _料袋("seq_hole_leak")
    缺 = 袋["空洞袋"]["缺序"][0]
    client.post("/api/清场归零")
    _布跳序(tuple(袋["连续袋"]["灌序"]) + (袋["连续袋"]["跳序"],))
    _抽证()
    r = client.post("/api/开补传窗", json={})
    assert r.status_code == 200
    r = client.post("/api/冲补一截", json={})
    # 无搁置证却把跳序当连续落即错：必须 400 + 错码 帧序空洞
    assert r.status_code == 400
    assert 袋["期望"]["错码"] in r.json()["detail"]
    # 失败闭：一帧未落，云落最大序不得越过缺序
    云 = client.get("/api/列表/云落册").json()
    assert len(云) == 袋["期望"]["落数"]
    assert all(row["序"] < 缺 for row in 云)
    # 缓情屏同源报警：缺序、未搁置、空洞警
    情 = client.get("/api/情览").json()
    assert 情["缺序"] == 缺
    assert 情["搁置"] is False
    assert 情["空洞警"] is True
    k = client.get("/api/缓核对").json()
    assert k["核对位"] == "未过"
    assert k["缺序"] == 情["缺序"]  # 核证缺序与悬空序徽同源


def test_半写证拉起禁假连续绿(client):
    """搁置证半写未提交，拉起后残证不算证：冲补照样失败闭。"""
    袋 = _料袋("seq_hole_leak")
    缺 = 袋["空洞袋"]["缺序"][0]
    client.post("/api/清场归零")
    _布跳序(tuple(袋["连续袋"]["灌序"]) + (袋["连续袋"]["跳序"],))
    c = 连接()
    c.execute(
        "INSERT INTO 洞搁证(证号,环号,缺序,态,记时) VALUES(?,?,?,?,?)",
        ("洞搁-半截000001", "环-节甲", 缺, "半截", "2026-01-01T00:00:00Z"),
    )
    c.commit()
    c.close()
    client.post("/api/开补传窗", json={})
    r = client.post("/api/冲补一截", json={})
    assert r.status_code == 400
    assert 袋["期望"]["错码"] in r.json()["detail"]
    云 = client.get("/api/列表/云落册").json()
    assert all(row["序"] < 缺 for row in 云)
