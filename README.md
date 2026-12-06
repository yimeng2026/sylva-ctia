# CTIA — Clinical Trial Integrity Audit（临床试验智能审计平台）

可运行的研究诚信智能审计工程原型：**多信号融合 + 期刊内混杂控制 + 基率感知分诊**。
v0.2.0 · 生成 2026-12-04 · 零第三方依赖 · 离线可跑

## v0.2 新增（本轮，全部实测）
- **RBAC + 防篡改审计日志**（4 角色最小权限；hash 链式 append-only，篡改可检测，复用 FLORA lineage 思想）。
- **多模型在线编排**（gpt/claude/gemini/qwen 并发，median 集成 + 分歧 + 缺模型降级）。
- **EuropePMC 全文抽取 CARMA**（撤稿组全文可抽率 ~87%，远优于摘要级）。
- **CrossRef 撤稿交叉核对 + 增量监控**。
- 合规实验室页：`http://localhost:8770/lab.html`。四项**真实结果与两个负结果**见 **`FINDINGS.md`**（CARMA flag 无判别力、CrossRef 对历史撤稿 agreement=0、编排绝对分校准偏——均如实标注）。

演示账号（仅本机；`data/users.json`/`audit.jsonl` 不入库）：`admin/reviewer/auditor/viewer`，密码 `ctia-demo`（或设 `CTIA_DEMO_PASSWORD`）。

## 快速开始（Windows）
```powershell
# 方式一：一键（推荐）
.\start.ps1
# 方式二：手动
python build_dataset.py     # 从 data/audit_dataset.json 重建（改了脚本后）
python server.py 8770       # 起服务
# 浏览器打开 http://localhost:8770
```
`build_dataset.py` 需要 numpy（本机用 `$env:PYTHONPATH="D:\sylva_tools\python_libs"` 或 `pip install numpy`）。
`server.py` 只用标准库，**运行时无需 numpy / 外网**。

## 它做什么
输入：临床试验集合（内置 11 刊撤稿 RCT 金标，n≈778，含已缓存的多信号）。
输出：按“期刊内分位 + 融合风险分”排序的**人工复核队列**，每篇一张**可追溯证据卡片**，
并按真实撤稿率/复核预算给出**阈值、PPV、每命中复核数(NRR)**。

## 架构
```
modules/carma.py     统计取证：CARMA(n/SD, 含 CI→SD 反推) + 数值透明度   —— 确定性、离线
modules/ensemble.py  多信号融合：RIA+CARMA+注册/元数据 → final_risk + 期刊内百分位 + Tier
build_dataset.py     数据装配 + 分层 AUC / 基率曲线 → data/audit_dataset.json
server.py            标准库 REST API + 静态托管 (/api/summary|trials|trial/{id}|triage)
web/                 深色看板：KPI · 队列 · 证据卡 modal · 分诊台 · 可证伪性能面板
```

## 设计原则（为何可信，而非“又一个 AI 工具”）
1. **可证伪评估护甲**：内置期刊内分层 AUC（≈0.672, p=0.0003）与基率 PPV 曲线，把“能不能用”量化。
2. **混杂控制是方法学护城河**：元数据 AUC 0.979 是年份假象，年份匹配后 0.863 仍是期刊假象 →
   必须 within-journal 分层，真幅度≈0.70。
3. **基率诚实**：真实低撤稿率(π=1%)下 PPV 仅 ~2%、对阈值不敏感 → 明确“只作高先验子群的排序预筛，
   不作独立判定”，分诊台让用户自见预算代价。
4. **确定性 + 概率双轨**：CARMA/透明度可复算、可审计；LLM RIA 提供语义级判断，两者分列展示、不混黑箱。
5. **不臆造数据**：CARMA 摘要级覆盖≈8%，其余如实标 unknown（“需全文”），并报告覆盖率。

## 已验证（本机）
- `/api/summary` → n_trials=778, within_journal_auc=0.672, p=0.0003
- `/api/trials?tier=A` → 66 条，含 wjp/ria/final_risk/carma
- `/api/triage?pi=0.05&recall=0.8` → thr=88, PPV=0.103, NRR=9.8, 每千复核137
- `index.html` / `app.js` 静态 200

## 扩展路线（工程化 next）
- **全文 CARMA/表1 基线均衡**：接 PDF 全文抽取（UniProt/PDF parser）替换摘要近似 → 覆盖率大幅上升。
- **ClinicalTrials.gov 交叉核对**：NCT ↔ 发表 ↔ 结果回报合规（FDAAA 800）。
- **Retraction Watch 数据库**联动 + 增量监控。
- **多模型 RIA 在线编排**（key 池/重试/成本闸），把离线缓存换成按需 + 缓存混合。
- **RBAC + 审计日志**（谁复核、判定、依据），做成机构级合规工具。

## 免责
仅用于辅助研究者/期刊/机构的人工复核排序，不构成对任何研究“造假”的判定；
gold label 字段为演示/评估用，对真实新用户应隐藏。

## MCIA 并入（营销主张/器械层，v0.2 之后）

本仓新增**同族审计器 MCIA**，把可证伪纪律从"试验层"延伸到"营销主张层"，与 `sylva-sfra`（统计法证层）合成完整 RIA 三层。

```powershell
python modules/mcia.py selftest   # 自检（判出伪造/放行干净）
python modules/mcia.py device     # 5 例器械/临床主张审计表
```

- `modules/mcia.py` —— 主张/营销层审计器（纯 stdlib）。
- `data/mcia_device_claims.json` —— 质子重离子 / Neuralink / 医疗AI诊断 / CAR-T / NK回输 五例记录。
- `research/mcia-device-claims/MCIA_对外技术报告.md` —— 方法学 + 五例报告。
- 详见根目录 `MCIA-INTEGRATION.md`。registry 脊柱在 `yimeng2026/evidence-schema` main。

> 免责延续：仅辅助人工复核，不构成对任何研究/产品"造假"的判定；一律 Under Suspicion，可被一手证据翻案。
