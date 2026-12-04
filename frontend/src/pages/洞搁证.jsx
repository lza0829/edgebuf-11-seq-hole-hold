import React, { useEffect, useState } from "react";
import { api } from "../api.js";

export default function 洞搁证() {
  const [证, set证] = useState([]);
  const [帧, set帧] = useState([]);
  const [云, set云] = useState([]);
  const [环们, set环们] = useState([]);
  const [环号, set环号] = useState("环-节甲");
  const [到序, set到序] = useState(6);
  const [补序, set补序] = useState(5);
  const [错, set错] = useState("");
  const 刷 = async () => {
    const [z, r, y, h] = await Promise.all([
      api("/api/列表/洞搁证"),
      api("/api/列表/入帧簿"),
      api("/api/列表/云落册"),
      api("/api/列表/缓环仓"),
    ]);
    set证(z); set帧(r); set云(y); set环们(h);
  };
  useEffect(() => { 刷().catch((e) => set错(e.message)); }, []);
  const 跑 = async (path, body) => {
    set错("");
    try {
      await api(path, { method: "POST", body: JSON.stringify(body || {}) });
      await 刷();
    } catch (e) { set错(e.message); }
  };
  // 样张按环号过滤空洞行
  const 证行 = 证.filter((z) => z.环号 === 环号);
  const 帧图 = {};
  帧.filter((r) => r.环号 === 环号).forEach((r) => { 帧图[r.序] = r; });
  const 云图 = {};
  云.filter((r) => r.环号 === 环号).forEach((r) => { 云图[r.序] = r; });
  const 环 = 环们.find((h) => h.环号 === 环号);
  const 尾 = 环 ? 环.尾序 : 0;
  const 样张 = [];
  for (let s = 1; s <= 尾; s++) 样张.push({ 序: s, 帧: 帧图[s], 落: 云图[s] });
  return (
    <div className="卡">
      <h2>洞搁证</h2>
      <div className="行">
        <button className="珀" onClick={() => 跑("/api/灌跳序帧", { 到序: Number(到序), 环号 })}>灌跳序帧</button>
        <input className="序框" value={到序} onChange={(e) => set到序(e.target.value)} />
        <button className="珀" onClick={() => 跑("/api/补齐缺序", { 序: Number(补序), 环号 })}>补齐缺序</button>
        <input className="序框" value={补序} onChange={(e) => set补序(e.target.value)} />
        <button className="次" onClick={() => 跑("/api/半截洞搁清残", { 环号 })}>半截洞搁清残</button>
        <button className="次" onClick={() => 刷().catch((e) => set错(e.message))}>刷新</button>
        <label>环号
          <input className="序框" value={环号} onChange={(e) => set环号(e.target.value)} list="环们" />
        </label>
        <datalist id="环们">{环们.map((h) => <option key={h.环号} value={h.环号} />)}</datalist>
      </div>
      {错 && <div className="错">{错}</div>}
      <h2>洞搁证（证号与缺序同屏）</h2>
      <table>
        <thead><tr><th>证号</th><th>环号</th><th>缺序</th><th>态</th><th>记时</th><th>补时</th></tr></thead>
        <tbody>
          {证行.map((z) => (
            <tr key={z.证号}>
              <td>{z.证号}</td><td>{z.环号}</td><td>{z.缺序}</td><td>{z.态}</td>
              <td>{z.记时}</td><td>{z.补时 || "—"}</td>
            </tr>
          ))}
          {证行.length === 0 && <tr><td colSpan="6">该环无洞搁证</td></tr>}
        </tbody>
      </table>
      <h2>序态样张（缺序列与云落列分色）</h2>
      <table>
        <thead><tr><th>序</th><th>入帧态</th><th>缺序</th><th>云落</th></tr></thead>
        <tbody>
          {样张.map((r) => (
            <tr key={r.序}>
              <td>{r.序}</td>
              <td>{r.帧 ? r.帧.态 : "无帧"}</td>
              <td className="缺列">{r.帧 ? "—" : "缺"}</td>
              <td className="落列">{r.落 ? r.落.落号 : "—"}</td>
            </tr>
          ))}
          {样张.length === 0 && <tr><td colSpan="4">该环暂无序</td></tr>}
        </tbody>
      </table>
    </div>
  );
}
