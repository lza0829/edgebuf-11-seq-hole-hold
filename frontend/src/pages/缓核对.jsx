import React, { useEffect, useState } from "react";
import { api } from "../api.js";

export default function 缓核对() {
  const [k, setK] = useState(null);
  const [验, set验] = useState(null);
  const [错, set错] = useState("");
  const 刷 = () => api("/api/缓核对").then(setK).catch((e) => set错(e.message));
  useEffect(() => { 刷(); }, []);
  const 半截 = async () => {
    set错("");
    try {
      await api("/api/半截清缓", { method: "POST", body: "{}" });
      刷();
    } catch (e) { set错(e.message); }
  };
  const 点验 = async () => {
    set错("");
    try {
      set验(await api("/api/正例点验", { method: "POST", body: "{}" }));
      刷();
    } catch (e) { set错(e.message); }
  };
  return (
    <div className="卡">
      <h2>缓核对</h2>
      <div className="行">
        <button className="珀" onClick={刷}>再核一次</button>
        <button className="珀" onClick={点验}>正例点验</button>
        <button className="次" onClick={半截}>半截清缓</button>
      </div>
      {错 && <div className="错">{错}</div>}
      {验 && (
        <div className={验.连续袋绿 && 验.补齐袋绿 ? "好" : "错"}>
          正例点验：连续袋绿 {String(验.连续袋绿)} · 补齐袋绿 {String(验.补齐袋绿)}
        </div>
      )}
      {k && (
        <ul className="徽">
          <li><b>{k.核对位}</b><span>核对位</span></li>
          <li><b>{k.环号}</b><span>环号</span></li>
          <li><b>{String(k.环占用对齐)}</b><span>环占用对齐</span></li>
          <li><b>{String(k.水位未越尾)}</b><span>水位未越尾</span></li>
          <li><b>{String(k.半截脏)}</b><span>半截脏</span></li>
          <li><b>{k.缺序}</b><span>缺序</span></li>
          <li><b>{String(k.搁置)}</b><span>搁置</span></li>
          <li><b>{k.证号}</b><span>证号</span></li>
          <li><b>{k.云落最大序}</b><span>云落最大序</span></li>
          <li><b>{k.悬空序}</b><span>悬空序</span></li>
          <li><b>{String(k.空洞警)}</b><span>空洞警</span></li>
          <li><b>{String(k.洞漏)}</b><span>洞漏</span></li>
          <li><b>{k.云落行}</b><span>云落行</span></li>
        </ul>
      )}
    </div>
  );
}
