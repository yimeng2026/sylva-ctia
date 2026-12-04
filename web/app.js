const $=id=>document.getElementById(id);
const api=p=>fetch(p).then(r=>r.json());
const pct=x=>x==null?'—':(x*100).toFixed(1).replace(/\.0$/,'')+'%';
const fmt=(x,d=1)=>x==null?'—':(+x).toFixed(d).replace(/\.0+$/,'');
const DOM={retraction_risk:'撤稿风险',registration:'注册合规',ethics:'伦理',author_group:'作者/单位',methods:'方法学',results:'结果一致性'};
let state={tier:'',journal:'',q:'',sort:'risk',offset:0,limit:25,total:0};

async function boot(){
  const s=await api('/api/summary');
  renderKpi(s); renderPerf(s); renderBrz(s.evaluation.base_rate_frontier);
  const js=Object.keys(s.journals).sort((a,b)=>s.journals[b].n-s.journals[a].n);
  $('jr').innerHTML='<option value="">全部期刊</option>'+js.map(j=>`<option value="${j}">${j} (${s.journals[j].n})</option>`).join('');
  drawFrontier(s.evaluation.base_rate_frontier);
  loadTrials();
}
function kpi(k,v,cls='',sub=''){return `<div class="kpi ${cls}"><div class="k">${k}</div><div class="v">${v}${sub?` <small>${sub}</small>`:''}</div></div>`;}
function renderKpi(s){
  const e=s.evaluation,sum=s.summary;
  const cov=( (sum.carma_flags.plausible||0)+(sum.carma_flags.suspicious||0) )/e.n_scored;
  $('kpis').innerHTML=
    kpi('审计试验数', e.n_scored,'hi','/ '+s.meta.n_trials)+
    kpi('覆盖期刊', e.n_journals,'','撤稿高发刊')+
    kpi('期刊内 AUC', fmt(e.within_journal_auc_ria,3),'good',`p=${e.p_auc_ria}`)+
    kpi('A 级优先复核', (sum.tiers.A||0),'bad','Top 分位')+
    kpi('CARMA 可疑', sum.suspicious_carma,'warn',`覆盖${pct(cov)}`)+
    kpi('命中真值阳性', e.n_pos,'','负样本 '+e.n_neg);
}
function renderPerf(s){
  const e=s.evaluation;
  $('perf').innerHTML=`
   <div class="pc"><div class="kk">期刊内分层 AUC（RIA）</div><div class="vv">${fmt(e.within_journal_auc_ria,3)}</div><div class="cx">vs 随机 p=${e.p_auc_ria}（控混杂）</div></div>
   <div class="pc"><div class="kk">融合风险分 AUC</div><div class="vv">${fmt(e.within_journal_auc_final,3)}</div><div class="cx">RIA+CARMA+透明度</div></div>
   <div class="pc"><div class="kk">池化元数据基线</div><div class="vv">~0.45</div><div class="cx">年份/期刊假象被剥除后塌至机会</div></div>
   <div class="pc"><div class="kk">跨模型 RQ1</div><div class="vv">0.60–0.72</div><div class="cx">gpt/gemini/claude/qwen 均显著</div></div>`;
}
function renderBrz(brz){
  let h='<tr><th>撤稿率 π</th><th>PPV@召回80</th><th>PPV@召回50</th></tr>';
  for(const k in brz){const r=brz[k];h+=`<tr><td>${(k*100).toFixed(k<0.01?1:0)}%</td><td>${pct(r['ppv@r80'])}</td><td>${pct(r['ppv@r50'])}</td></tr>`;}
  $('brz').querySelector('tbody').innerHTML=h;
}
function drawFrontier(brz){
  const cv=$('fcurve');if(!cv)return;const c=cv.getContext('2d');const W=cv.width,H=cv.height;
  c.clearRect(0,0,W,H);const ks=Object.keys(brz).map(Number).sort((a,b)=>a-b);
  const pl=34,pr=10,pt=12,pb=22,gx0=pl,gx1=W-pr,gy0=pt,gy1=H-pb;
  const maxp=Math.max(...ks);const xmax=Math.log10(maxp*10);
  const x=p=>gx0+(Math.log10(p*100)+Math.log10(0.5))/ (Math.log10(maxp*100)) *(gx1-gx0);
  const y=v=>gy1-v*(gy1-gy0);
  c.strokeStyle='#28344f';c.strokeRect(gx0,gy0,gx1-gx0,gy1-gy0);
  c.fillStyle='#93a4c4';c.font='10px system-ui';c.fillText('1',gx0-16,gy0+6);c.fillText('0',gx0-14,gy1+4);
  // r80 line
  function line(key,color){c.strokeStyle=color;c.lineWidth=2;c.beginPath();let f=0;
    ks.forEach(p=>{const v=brz[p][key]||0;const X=x(p),Y=y(v);if(!f++)c.moveTo(X,Y);else c.lineTo(X,Y);});c.stroke();
    ks.forEach(p=>{const X=x(p),Y=y(brz[p][key]||0);c.fillStyle=color;c.beginPath();c.arc(X,Y,2.4,0,7);c.fill();});}
  line('ppv@r80','#f0a04b');line('ppv@r50','#4f8cff');
  c.fillStyle='#f0a04b';c.fillText('— 召回80',gx1-64,gy0+12);
  c.fillStyle='#4f8cff';c.fillText('— 召回50',gx1-64,gy0+26);
}
async function loadTrials(){
  const p=new URLSearchParams({tier:state.tier,journal:state.journal,q:state.q,sort:state.sort,limit:state.limit,offset:state.offset});
  const d=await api('/api/trials?'+p);state.total=d.total;
  $('qCount').textContent=d.total+' 条';
  $('tbl').querySelector('tbody').innerHTML=d.items.map(t=>`
    <tr data-id="${t.pmid}">
      <td><span class="tier t${t.tier}">${t.tier}</span></td>
      <td>${t.wjp!=null?t.wjp+'%':'—'}</td>
      <td>${t.ria!=null?t.ria:'—'}</td>
      <td class="${t.carma_flag==='suspicious'?'cm-susp':t.carma_flag==='plausible'?'cm-ok':'cm-unk'}">${t.carma!=null?t.carma:'·'}</td>
      <td><b>${t.final_risk!=null?t.final_risk:'—'}</b></td>
      <td class="l">${esc(t.title)}<br><span class="muted">${esc(t.journal)} ${t.year||''} · PMID ${t.pmid}</span></td>
      <td>${t.label?`<span class="badge ${t.label==='problematic'?'pos':'neg'}">${t.label==='problematic'?'撤稿':'未撤'}</span>`:''}</td>
    </tr>`).join('');
  [...$('tbl').querySelectorAll('tbody tr')].forEach(r=>r.onclick=()=>openTrial(r.dataset.id));
  const pg=Math.floor(state.offset/state.limit)+1, np=Math.max(1,Math.ceil(d.total/state.limit));
  $('pg').textContent=`第 ${pg} / ${np} 页`;
}
function esc(s){return (s||'').replace(/[&<>"]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]));}
async function openTrial(pmid){
  const t=await api('/api/trial/'+pmid);if(t.error)return;
  const sg=t.signals,d=sg.domains||{},cm=sg.carma;
  const vcls=t.tier==='A'?'bad':t.tier==='B'?'warn':'ok';
  const vtxt={A:'A 级 · 期刊内最高分位，优先人工复核',B:'B 级 · 建议纳入复核队列',C:'C 级 · 抽查',D:'D 级 · 风险较低'}[t.tier];
  let domHtml='';for(const k in DOM){const val=d[k];domHtml+=`<div class="dom"><div class="dn">${DOM[k]}</div><div class="bar"><i style="width:${val==null?0:(val/3*100)}%"></i></div><div>${val==null?'—':val+'/3'}</div></div>`;}
  $('mContent').innerHTML=`<div class="ev">
    <div class="verdict ${vcls}"><b>${t.tier} 级</b> · ${vtxt}</div>
    <h2>${esc(t.title)}</h2>
    <div class="meta">${esc(t.journal)} · ${t.year||''} · PMID ${t.pmid}${t.doi?' · DOI '+t.doi:''}</div>
    <div class="score-hero">
      <div><div class="big" style="color:var(--${t.tier==='A'?'bad':t.tier==='B'?'warn':'acc'})">${t.final_risk!=null?t.final_risk:'—'}<small>/100</small></div><div class="muted">融合风险分</div></div>
      <div><div class="big">${t.signals.ria_score!=null?t.signals.ria_score:'—'}</div><div class="muted">LLM RIA</div></div>
      <div><div class="big">${t.within_journal_percentile!=null?t.within_journal_percentile+'%':'—'}</div><div class="muted">期刊内百分位</div></div>
    </div>
    <h3>结构化领域评分（0–3）</h3>
    <div class="domains">${domHtml}</div>
    <div class="rat">🧠 LLM 理由：${esc(sg.rationale)||'—'}<br><span class="muted">判定：${sg.decision||'—'} · 裸判对照：${sg.bare_score!=null?sg.bare_score:'—'}</span></div>
    <h3>统计取证 · CARMA</h3>
    <div class="grid2">
      <div class="f"><div class="fk">CARMA_proxy</div><b>${cm.carma!=null?cm.carma:'unknown（需全文）'}</b> <span class="${cm.flag==='suspicious'?'cm-susp':cm.flag==='plausible'?'cm-ok':'cm-unk'}">${cm.flag}</span></div>
      <div class="f"><div class="fk">样本量 n（解析）</div>${cm.n!=null?cm.n:'—'}　<span class="muted">SD来源:${cm.sd_source||'无'}</span></div>
      <div class="f"><div class="fk">数值透明度</div>${cm.transparency}/3</div>
      <div class="f"><div class="fk">注册号 NCT</div>${cm.nct?('✓ '+cm.nct):'摘要未提及'}</div>
    </div>
    <p class="muted" style="margin-top:10px">${esc(cm.note)}</p>
    <div class="links" style="margin-top:14px">
      ${t.doi?`<a target="_blank" href="https://doi.org/${t.doi}">DOI ↗</a>`:''}
      ${cm.nct?`<a target="_blank" href="https://clinicaltrials.gov/study/${cm.nct}">ClinicalTrials.gov ↗</a>`:''}
      <a target="_blank" href="https://pubmed.ncbi.nlm.nih.gov/${t.pmid}">PubMed ↗</a>
    </div>
    ${t.label?`<div class="muted" style="margin-top:14px;padding-top:10px;border-top:1px solid var(--line)">（金标真值：${t.label==='problematic'?'已撤稿问题研究':'未被撤研究'} — 演示用，不参与对真实新用户展示）</div>`:''}
  </div>`;
  $('modal').classList.add('on');
}

// wire
$('tierSeg').onclick=e=>{const b=e.target.closest('button');if(!b)return;[...$('tierSeg').children].forEach(x=>x.classList.remove('on'));b.classList.add('on');state.tier=b.dataset.t;state.offset=0;loadTrials();};
$('jr').onchange=e=>{state.journal=e.target.value;state.offset=0;loadTrials();};
let qt;$('q').oninput=e=>{clearTimeout(qt);qt=setTimeout(()=>{state.q=e.target.value.trim();state.offset=0;loadTrials();},250);};
$('prev').onclick=()=>{if(state.offset>0){state.offset=Math.max(0,state.offset-state.limit);loadTrials();}};
$('next').onclick=()=>{if(state.offset+state.limit<state.total){state.offset+=state.limit;loadTrials();}};
$('mClose').onclick=()=>$('modal').classList.remove('on');
$('modal').onclick=e=>{if(e.target.id==='modal')$('modal').classList.remove('on');};
async function updTriage(){
  const pi=+$('pi').value/100,rc=+$('rc').value/100;
  $('piV').textContent=(+$('pi').value)+'%';$('rcV').textContent=(+$('rc').value)+'%';
  const t=await api(`/api/triage?pi=${pi}&recall=${rc}`);
  $('tri').innerHTML=`
   <div class="t"><div class="kk">阈值</div><div class="vv">${t.threshold??'—'}</div></div>
   <div class="t"><div class="kk">实际召回</div><div class="vv">${pct(t.recall)}</div></div>
   <div class="t"><div class="kk">PPV</div><div class="vv" style="color:${t.ppv>=.5?'var(--ok)':t.ppv>=.2?'var(--warn)':'var(--bad)'}">${pct(t.ppv)}</div></div>
   <div class="t"><div class="kk">每千筛查复核</div><div class="vv">${t.per_1000_reviewed??'—'}</div></div>
   <div class="t"><div class="kk">每命中复核NRR</div><div class="vv">${t.NRR??'∞'}</div></div>
   <div class="t"><div class="kk">标记率</div><div class="vv">${pct(t.flagrate)}</div></div>`;
}
$('pi').oninput=updTriage;$('rc').oninput=updTriage;
boot().then(updTriage);
