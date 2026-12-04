"""半截洞搁清残：半写残证拉起后禁假连续绿；清残函数单独可点，清残重发证后贯通转绿。"""
from pathlib import Path
import os
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["数据目录"] = str(ROOT / "data-hole")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.db import 连接  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_半截洞搁清残(client):
    client.post("/api/清场归零")
    client.post("/api/灌一撮帧", json={"条数": 4})
    client.post("/api/灌跳序帧", json={"到序": 6})
    # 模拟半写未提交：废掉正证，留一张半截残证（拉起后的残迹）
    c = 连接()
    c.execute("DELETE FROM 洞搁证")
    c.execute(
        "INSERT INTO 洞搁证(证号,环号,缺序,态,记时) VALUES(?,?,?,?,?)",
        ("洞搁-半截000002", "环-节甲", 5, "半截", "2026-01-01T00:00:00Z"),
    )
    c.commit()
    c.close()
    # 拉起后：残证禁假连续绿，云落最大序不得越过缺序
    client.post("/api/开补传窗", json={})
    r = client.post("/api/冲补一截", json={})
    assert r.status_code == 400
    assert "帧序空洞" in r.json()["detail"]
    云 = client.get("/api/列表/云落册").json()
    assert all(row["序"] < 5 for row in 云)
    # 半截洞搁清残：单独可点，残证清残留痕 + 空洞扫描重发正证
    r = client.post("/api/半截洞搁清残", json={})
    assert r.status_code == 200
    body = r.json()
    assert body["清残数"] == 1
    assert body["缺序"] == [5]
    证们 = client.get("/api/列表/洞搁证").json()
    残 = [z for z in 证们 if z["态"] == "清残"]
    搁 = [z for z in 证们 if z["态"] == "搁置中"]
    assert len(残) == 1 and 残[0]["证号"] == "洞搁-半截000002"
    assert len(搁) == 1 and 搁[0]["缺序"] == 5 and 搁[0]["证号"].startswith("洞搁")
    # 重发证后：冲补凭证搁置（缺序段仍不进云落）
    r = client.post("/api/冲补一截", json={})
    assert r.status_code == 200
    assert r.json()["搁置"] is True and r.json()["缺序"] == 5
    云 = client.get("/api/列表/云落册").json()
    assert max(row["序"] for row in 云) == 4
    # 补齐 5 后续冲转绿：空洞扫描、洞搁证与补传闸贯通
    client.post("/api/补齐缺序", json={"序": 5})
    client.post("/api/开补传窗", json={})
    client.post("/api/冲补一截", json={})
    k = client.get("/api/缓核对").json()
    assert k["核对位"] == "通过"
    assert k["云落最大序"] == 6 and k["缺序"] == 0
