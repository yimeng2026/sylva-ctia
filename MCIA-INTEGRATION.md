# MCIA 并入说明 — RIA 三层合流

本仓 `sylva-ctia` 是 **临床试验诚信审计平台（试验层）**。本次并入把 **MCIA（营销主张/器械层）**
作为同族审计器挂进来，并与 `sylva-sfra`（统计法证层）形成**完整 RIA 三层**：

| 层 | 对象 | 仓/模块 | 共同 DNA |
|---|---|---|---|
| 试验层 | RCT 设计/统计/撤稿信号 | **sylva-ctia**：`modules/carma.py` + `ensemble.py` | 多信号融合·期刊内混杂控制·基率 PPV·KILL |
| 统计法证层 | GRIM/statcheck 是否有判别力 | **sylva-sfra**：`grim.py` 等 | 匹配随机零模型·配对 bootstrap·BH·自我否证 |
| **主张/营销层** | 高值医疗技术"宣称" | **本目录**：`modules/mcia.py` | 锚点结构·两分判据·基率·必然失败句·证据分级 |

## 新增内容（全部增量，不改既有代码）
- `modules/mcia.py` —— MCIA 审计器（纯 stdlib，与 server 端零依赖一致）。
- `data/mcia_device_claims.json` —— 5 条器械/临床主张审计记录（源：`evidence-schema` main `registry/device109-skeleton.json`）。
- `research/mcia-device-claims/MCIA_对外技术报告.md` —— 方法学 + 五例对外技术报告。

## 运行
```powershell
python modules/mcia.py selftest   # 自检 2/2（判出伪造、放行干净）
python modules/mcia.py device     # 打印 5 例审计表（产品层/宣称层/锚点自洽/必然失败句）
python modules/mcia.py --live     # 对真实 NCT/DOI 做在线核验（失败降级 unverified，不臆造）
```

## 两分判据（MCIA 的核心，区别于 CTIA 的"信号分诊"）
- **分支 A｜真产品 + 营销越界（OVERCLAIM）**：技术真实已获批，但宣传丢基率/越适应证/偷换概念。
  → 质子重离子、Neuralink、医疗AI诊断、CAR-T。
- **分支 B｜产品未获批 + 涉嫌违规（NOT_APPROVED / FABRICATED_OR_UNSUBSTANTIATED）**：连产品都缺锚点。
  → NK/CIK/GP96 回输（除 CAR-T 外无免疫细胞产品获批常规收费临床）。

> 与 CTIA/SFRA 的**互补点**：CTIA/SFRA 审"数据/试验是否可信"，MCIA 审"宣称是否越出证据边界"。
> 三层同用一套可证伪纪律，但对象不同层，故分开裁、互相引用不重复实现。

## 权威数据源与出处
- registry（5 claims，含 product/marketing/必然失败句/证据档/一手来源）在 `yimeng2026/evidence-schema` main。
- 逐案 docs 16–21、对外报告 docs/21；本仓为**运行/展示位**，evidence-schema 为**记录脊柱**。
- 状态一律 **Under Suspicion**，附必然失败句，可被一手证据翻案。不构成对任何产品"造假"的判定。
