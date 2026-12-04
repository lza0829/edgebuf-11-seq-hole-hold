#!/usr/bin/env python3
"""跳序冲补对撞：灌跳序帧与冲补一截交错撞空洞。

不变量（每轮都核）：
- 灌帧与冲补交错碰到空洞须失败闭：败方不得无搁置落云；
- 对撞后云落最大序不得越过缺序（缺 5 时云落最大序 ≤ 4）；
- 补齐缺序 5 后续冲须转绿（云落最大序 = 6）。
"""
from pathlib import Path
import os
import random
import sys
import tempfile
import threading
import time

根 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(根 / "backend"))
os.environ["数据目录"] = tempfile.mkdtemp(prefix="边缓对撞-")

from app.db import 连接  # noqa: E402
from app.modules import 边缓栈, 帧序空洞搁置  # noqa: E402

轮数 = int(sys.argv[1]) if len(sys.argv) > 1 else 12
缺序 = 5
失 = []


def 灌():
    闸.wait()
    time.sleep(random.random() * 0.01)
    c = 连接()
    try:
        果["灌"] = 帧序空洞搁置.灌跳序帧(c, 6)
    except Exception as e:  # noqa: BLE001
        果["灌错"] = str(e)
    finally:
        c.close()


def 冲():
    闸.wait()
    time.sleep(random.random() * 0.01)
    c = 连接()
    try:
        try:
            边缓栈.开补传窗(c)
        except Exception:  # noqa: BLE001
            pass
        果["冲"] = 边缓栈.冲补一截(c)
    except Exception as e:  # noqa: BLE001
        果["冲错"] = str(e)
    finally:
        c.close()


for 轮 in range(轮数):
    c = 连接()
    边缓栈.清场归零(c)
    边缓栈.灌一撮帧(c, 4)  # 预置序 4
    c.close()
    闸 = threading.Barrier(2)
    果 = {}
    甲 = threading.Thread(target=灌)
    乙 = threading.Thread(target=冲)
    甲.start()
    乙.start()
    甲.join()
    乙.join()

    c = 连接()
    洞 = 帧序空洞搁置.空洞情(c)
    if 洞["缺序"] != 缺序:
        失.append(f"轮{轮}: 缺序应为 {缺序}，实为 {洞['缺序']}")
    if not 洞["搁置"]:
        失.append(f"轮{轮}: 空洞无搁置证（灌帧侧未发证）")
    if 洞["云落最大序"] >= 缺序:
        失.append(f"轮{轮}: 云落最大序 {洞['云落最大序']} 越过缺序 {缺序}（败方无搁置落云）")
    if "灌错" in 果:
        失.append(f"轮{轮}: 灌跳序帧报错 {果['灌错']}")
    if "冲错" in 果 and "帧序空洞" not in 果["冲错"]:
        失.append(f"轮{轮}: 冲补报错 {果['冲错']}")

    # 补齐缺序 5 后才许继续冲
    帧序空洞搁置.补齐缺序(c, 缺序)
    try:
        边缓栈.开补传窗(c)
    except Exception:  # noqa: BLE001
        pass
    边缓栈.冲补一截(c)
    洞2 = 帧序空洞搁置.空洞情(c)
    if 洞2["云落最大序"] != 6 or 洞2["缺序"] != 0:
        失.append(f"轮{轮}: 补齐续冲未转绿（云落最大序 {洞2['云落最大序']}，缺序 {洞2['缺序']}）")
    c.close()

if 失:
    print("对撞失败：")
    for x in 失:
        print(" -", x)
    sys.exit(1)
print(f"对撞通过：{轮数} 轮交错，败方皆凭证搁置，云落最大序未越过缺序，补齐后续冲皆绿。")
