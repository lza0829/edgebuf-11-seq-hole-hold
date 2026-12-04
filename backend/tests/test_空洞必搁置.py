"""空洞必搁置绿：跳序出洞 → 洞搁证可核（环号、缺序、证号）→ 缺序段不进云落 → 补齐 5 才续冲。"""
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


def test_空洞必搁置(client):
    袋 = _料袋("seq_hole_hold")
    跳序 = 袋["连续袋"]["跳序"]
    缺 = 袋["空洞袋"]["缺序"][0]
    client.post("/api/清场归零")
    # 预置序 4 后强制灌出 6
    client.post("/api/灌一撮帧", json={"条数": len(袋["连续袋"]["灌序"])})
    r = client.post("/api/灌跳序帧", json={"到序": 跳序})
    assert r.status_code == 200
    assert r.json()["空洞"] == 袋["空洞袋"]["缺序"]
    # 发现空洞必须能核到搁置证：环号、缺序、证号
    证们 = [z for z in client.get("/api/列表/洞搁证").json() if z["态"] == "搁置中"]
    assert len(证们) == 1
    期望证 = 袋["洞搁证"]
    assert 证们[0]["环号"] == 期望证["环号"]
    assert 证们[0]["缺序"] == 期望证["缺序"]
    assert 证们[0]["证号"].startswith(期望证["证号前缀"])
    # 冲补：凭证搁置，缺序段不得进云落
    client.post("/api/开补传窗", json={})
    r = client.post("/api/冲补一截", json={})
    assert r.status_code == 200
    body = r.json()
    assert body["搁置"] is True
    assert body["缺序"] == 缺
    assert body["证号"] == 证们[0]["证号"]
    assert body["落数"] == 袋["持有期望"]["落数"]
    云 = client.get("/api/列表/云落册").json()
    assert {row["序"] for row in 云} == set(袋["连续袋"]["灌序"])
    # 缓核对吐环号、搁置有无、缺序、云落最大序；悬空序徽与核证缺序同源
    k = client.get("/api/缓核对").json()
    情 = client.get("/api/情览").json()
    持 = 袋["持有期望"]
    assert k["环号"] == 期望证["环号"]
    assert k["缺序"] == 持["缺序"] and k["搁置"] is True and k["空洞警"] is True
    assert k["云落最大序"] == 持["云落最大序"]
    assert 情["缺序"] == k["缺序"] and 情["悬空序"] == k["悬空序"]
    # 补齐缺序 5 后才许继续冲
    r = client.post("/api/补齐缺序", json={"序": 袋["补齐袋"]["补序"]})
    assert r.status_code == 200
    assert r.json()["证号"] == 证们[0]["证号"]
    client.post("/api/开补传窗", json={})
    r = client.post("/api/冲补一截", json={})
    assert r.status_code == 200
    assert r.json()["落数"] == 袋["正例期望"]["续冲落数"]
    正 = 袋["正例期望"]
    k = client.get("/api/缓核对").json()
    assert k["核对位"] == 正["核对位"]
    assert k["缺序"] == 正["缺序"] and k["搁置"] is False and k["空洞警"] is False
    assert k["云落最大序"] == 正["云落最大序"]
    云 = client.get("/api/列表/云落册").json()
    assert max(row["序"] for row in 云) == 跳序


def test_正例袋点验(client):
    """连续正例袋须绿可点验；补齐序 5 的正例袋单独绿。"""
    r = client.post("/api/正例点验", json={})
    assert r.status_code == 200
    body = r.json()
    assert body["连续袋绿"] is True
    assert body["补齐袋绿"] is True


def test_邻环空洞票禁串(client):
    """邻环空洞票禁串：甲环的洞搁证不能给乙环的缺序兜底。"""
    client.post("/api/清场归零")
    client.post("/api/灌一撮帧", json={"条数": 4})
    client.post("/api/灌跳序帧", json={"到序": 6})  # 甲环发证（缺 5）
    # 立邻环 环-节乙：同样缺 5，但乙环无证
    c = 连接()
    ts = "2026-01-01T00:00:00Z"
    c.execute(
        "INSERT INTO 缓环仓(环号,节点号,容量,已用,头序,尾序,建时) VALUES(?,?,?,?,?,?,?)",
        ("环-节乙", "节乙", 8, 5, 0, 6, ts),
    )
    c.execute(
        "INSERT INTO 水位钉(环号,已确认序,悬空序,钉时) VALUES(?,?,?,?)",
        ("环-节乙", 0, 6, ts),
    )
    for s in (1, 2, 3, 4, 6):
        c.execute(
            "INSERT INTO 入帧簿(帧号,节点号,环号,序,载荷摘要,态,入时) VALUES(?,?,?,?,?,?,?)",
            (f"帧-乙{s}", "节乙", "环-节乙", s, f"摘乙{s}", "在环", ts),
        )
    c.commit()
    c.close()
    r = client.post("/api/开补传窗", json={"环号": "环-节乙"})
    assert r.status_code == 200
    r = client.post("/api/冲补一截", json={"环号": "环-节乙"})
    assert r.status_code == 400
    assert "帧序空洞" in r.json()["detail"]
    云 = client.get("/api/列表/云落册").json()
    assert all(row["环号"] != "环-节乙" for row in 云)
    # 甲环的证仍在，未被串用
    证们 = [z for z in client.get("/api/列表/洞搁证").json() if z["态"] == "搁置中"]
    assert len(证们) == 1 and 证们[0]["环号"] == "环-节甲"
