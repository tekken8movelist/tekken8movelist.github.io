// The lookup uses every attack row. Only the heatmap needs a comparable parent and children.
function createTool(api) {
  'use strict';
  const {s, snapshot, main, prefix, fighters, language, escape:esc, icon, commit, pick} = api;
  const heights = ['H','M','L','?'];
  const bands = ['HM','ML','HL','HML'];
  const label = key => s.smHeights[heights.indexOf(key)];
  const roster = Object.keys(fighters);
  const groups = snapshot.branches;
  // U/F+4 and UF+4 are the same hold. They must never match a tap.
  const normalize = raw => raw.trim().replace(/\s+/g,'').replace(/，/g,',')
    .replace(/([udUD])\/([fbFB])/g,'$1$2').replace(/(^|,)([ud][fb]?|[fb]|[UD][FB]?|[FB])([1-4])/g,'$1$2+$3');
  const moves = Object.fromEntries(roster.map(id=>[id,snapshot.strings[id].map(
    ([cmd,shape,block,name,anchor,level])=>({cmd,shape,block,name,anchor,level,key:normalize(cmd)})
  )]));
  const maxHits = Math.max(...Object.values(moves).flat().map(row=>row.shape.length));
  const total = (id,band) => groups[id].filter(group=>!band || group.endings===band).length;
  const counts = Object.fromEntries(roster.map(k=>[k,bands.map(b=>total(k,b))]));
  const sorted = [...roster].sort((a,b)=>groups[b].length-groups[a].length ||
    fighters[a].en.localeCompare(fighters[b].en,'en'));
  const totals = bands.map((_,index)=>roster.reduce((sum,k)=>sum+counts[k][index],0));
  const groupTotal = totals.reduce((a,b)=>a+b,0);
  const modeTitles = {hits:s.smLookup,input:s.smByInput,map:s.smMap};
  const fmt = (template,data) => template.replace(/\{(\w+)\}/g,(_,k)=>data[k]);
  const signed = x => x==null?'—':String(x).replaceAll('-','−');
  const nGroups = n => n===1?s.smOne:fmt(s.smGroups,{n});
  const nMatches = (g,n) => n===1?s.smOnly:fmt(g===1?s.smCountOne:s.smCount,{g,n});
  const plainBlock = raw => /^[+-]?\d{1,3}$/.test(raw);
  const safeInput = (id,cmd) => !!cmd && moves[id].some(r=>r.key===cmd || r.key.startsWith(cmd+','));
  const heightText = (shape,level) => level===undefined ? [...shape].map(label).join(' → ') :
    level.replace(/(Throw|T)(?=No break|Break )/g,'$1 · ');
  const showLevels = (shape,level) => level!==undefined ? `<span class="sm-special">${esc(heightText(shape,level))}</span>` :
    `<span class="sm-hits" aria-label="${heightText(shape)}" role="img">${[...shape].map(x=>
      `<span class="sm-token sm-${x==='?'?'wild':x}" aria-hidden="true">${language==='en'?x:label(x)}</span>`).join('')}</span>`;
  const heightMax = Math.min(16,maxHits);
  let who,mode,hits,block,input,searchText,exact,band,invalid,expanded;
  let scrollTop=0, restoreGrid=false;

  function read(p) {
    const owner=p.get('fighter');
    who=roster.includes(owner)?owner:'law';
    const rawInput=p.get('input')||'';
    // URLSearchParams also decodes literal + signs in hand-written links.
    const withPlus=normalize(rawInput.replaceAll(' ','+'));
    const cmd=safeInput(who,withPlus)?withPlus:normalize(rawInput);
    const wanted=p.get('mode') || (cmd?'input':'hits');
    mode=Object.hasOwn(modeTitles,wanted)?wanted:'hits';
    const raw=(p.get('hits')??(owner?'':'ML')).toUpperCase();
    hits=/^[HML?]*$/.test(raw)&&raw.length<=heightMax?raw:'';
    const sourceBlock=(p.get('block')||'').trim().replace('−','-');
    block=plainBlock(sourceBlock)?String(Number(sourceBlock)):'';
    input=safeInput(who,cmd)?cmd:'';
    searchText=input;
    exact=p.get('exact')==='1';
    band=bands.includes(p.get('band'))&&total(who,p.get('band'))?p.get('band'):'';
    invalid=(p.has('fighter')&&owner!==who)||mode!==wanted||hits!==raw||!!(sourceBlock&&!block)||
      !!(cmd&&!input)||!!(p.get('band')&&!band)||p.has('exact')&&!['0','1'].includes(p.get('exact'))||
      ['fighter','mode','input','hits','block','band','exact'].some(key=>p.getAll(key).length>1);
    expanded=false;
    scrollTop=0;
    restoreGrid=mode==='map';
  }
  function params() {
    const p={fighter:who,mode};
    if(mode==='map'){
      if(band)p.band=band;
    }else{
      if(mode==='hits')p.hits=hits;
      if(mode==='input'&&safeInput(who,input))p.input=input;
      if(block!=='')p.block=block;
      if(exact)p.exact='1';
    }
    return p;
  }
  function context() {
    const first = mode==='input'?api.parse(input.split(',')[0]):null;
    const cmd=first||'df+2';
    return {from:who,to:who==='kazuya'?'king':'kazuya',cmd,
      list:[...new Set([cmd,'df+2','df+1','b+1','uf+4','d+4'])]};
  }
  function buttons(cmd) {
    const symbols={ps:['□','△','×','○'],xb:['X','Y','A','B']}[api.pad()];
    if(!symbols)return cmd;
    // Never rewrite direction holds or numeric qualifiers like "(2nd hit)".
    return normalize(cmd).split(',').map(part =>
      /^(?:[udfbUDFB]{1,2}\+)?[1-4](?:\+[1-4])*$/.test(part)?
        part.replace(/[1-4]/g,d=>symbols[+d-1]):part
    ).join(',');
  }
  function note(row) {
    if(who==='law'&&row.cmd==='b+2,3,4')return [s.smDSS,'Law-b+2,3,4'];
    if(who==='lars'&&row.cmd==='df+2')return [s.smLars,'Lars-df+2'];
    if(who==='kunimitsu'&&row.cmd==='MUS.4')return [s.smPush,'Kunimitsu-MUS.4'];
    if(who==='asuka'&&row.cmd==='db+4,1+4'&&row.block==='--3')return [s.smUnclear,'Asuka-db+4,1+4'];
    if(who==='rogerjr'&&row.cmd==='f,F+3+4'&&row.level==='—')return [s.smUnlisted,'Roger_Jr.-f,F+3+4'];
    return null;
  }

  function matches() {
    const lower=input.toLowerCase();
    const byCommand=mode==='input'&&safeInput(who,input);
    return moves[who].filter(row=>{
      if(block!=='' && (!plainBlock(row.block)||Number(row.block)!==Number(block)))return false;
      if(mode==='input'){
        if(!input)return true;
        if(row.key===input)return true;
        const moveName=row.name.replace(/\s+/g,'').toLowerCase();
        if(exact)return !byCommand && moveName===lower;
        if(byCommand)return row.key.startsWith(input+',');
        // Do not case-fold command notation. Localized names are case-insensitive.
        return row.key.startsWith(input)||moveName.includes(lower);
      }
      if(!hits)return true;
      if(row.shape==='?'||row.shape.length<hits.length||((exact||block!=='')&&row.shape.length!==hits.length))return false;
      return [...hits].every((c,i)=>c==='?'||row.shape[i]===c);
    });
  }
  function resultGroups() {
    const rows=matches();
    const known=new Map();
    const result=[];
    const counts=new Map();
    rows.forEach(r=>counts.set(r.cmd,(counts.get(r.cmd)||0)+1));
    for(const r of rows){
      if(counts.get(r.cmd)===1)known.set(r.cmd,r);
    }
    const ancestry=new Map();
    for(const r of rows) {
      let parent=r;
      let cmd=r.cmd;
      while(cmd.includes(',')){
        cmd=cmd.slice(0,cmd.lastIndexOf(','));
        const earlier=known.get(cmd);
        if(earlier&&earlier.shape!=='?'&&r.shape.startsWith(earlier.shape)&&earlier.shape.length<r.shape.length)parent=earlier;
      }
      if(!ancestry.has(parent)){
        const group={parent,children:[]};
        ancestry.set(parent,group);
        result.push(group);
      }
      if(r!==parent)ancestry.get(parent).children.push(r);
    }
    // Keep ambiguous or longer matches. Prefer actual stop rows with distinct next hits.
    const rank=g=>new Set(g.children.map(r=>r.shape[g.parent.shape.length])).size;
    result.sort((a,b)=>rank(b)-rank(a)||a.parent.shape.length-b.parent.shape.length);
    return {rows,result};
  }
  function source() {
    const fighter=fighters[who];
    return `<div class="sm-links"><a data-action="source" href="${fighter.file}#attacks">${s.smSource} ${icon('link')}</a>
      <a href="${esc(fighter.source)}" target="_blank" rel="noreferrer">${esc(fighter.name)} · Wavu ${icon('link')}</a></div>`;
  }
  function opponent(compact=false) {
    const f=fighters[who];
    return `<button type="button" class="sm-player${compact?' sm-mini':''}" style="--tone:${f.color}" data-sm-opponent aria-haspopup="dialog" title="${s.smChoose}">
      <img src="${prefix}avatars/${who}.webp" width="110" height="104" alt="" fetchpriority="high" draggable="false">
      <span><small>${s.smOpponent}</small><b>${esc(f.name)}</b>${language==='en'?'':'<em>'+esc(f.en)+'</em>'}</span>${icon('down')}</button>`;
  }
  function tabs() {
    return `<div class="sm-tabs" role="group" aria-label="${s.strings}">${Object.keys(modeTitles).map(key=>
      `<button type="button" data-sm-mode="${key}" aria-pressed="${mode===key}">${icon({hits:'branch',input:'find',map:'chart'}[key])}${modeTitles[key]}${key==='map'?'<small>'+roster.length+'</small>':''}</button>`
    ).join('')}</div>`;
  }
  function filters() {
    const pad=mode==='hits';
    return `<aside class="sm-sidebar panel">
      ${opponent()}
      <form class="sm-filters" id="sm-criteria">
        ${pad?`<div class="sm-labels"><label>${s.smOrder}</label>
          <button type="button" data-sm-undo ${!hits?'disabled':''}>${s.smUndo}</button></div>
          <div class="sm-path">${hits?showLevels(hits):'<span>'+s.smNoHits+'</span>'}</div>
          <div class="sm-buttons">${heights.map((x,i)=>`<button type="button" class="sm-${x==='?'?'wild':x}" data-sm-hit="${x}"
            ${hits.length>=heightMax?'disabled':''} title="${x==='?'?s.smAny:label(x)}">${x==='?'?s.smAny:label(x)}</button>`).join('')}</div>
          <p class="sm-help">${hits.length>=heightMax?s.smMax:s.smHitMatch}</p>`
        :`<label for="sm-input">${s.smInput}</label>
          <input id="sm-input" type="search" autocapitalize="off" spellcheck="false" autocomplete="off"
            placeholder="${s.smTry}" maxlength="96" value="${esc(searchText)}">
          <p class="sm-help">${s.smCmdHint}</p>`}
        <div class="sm-block"><label for="sm-block">${s.smBlock}</label>
          <div><input id="sm-block" inputmode="text" autocomplete="off" maxlength="5" spellcheck="false" value="${esc(block)}" aria-describedby="sm-error" placeholder="${s.smOptional}">
          <button type="submit" class="sm-go">${pad?s.smFilter:s.smButton}</button></div>
          <p id="sm-error" role="status"></p>
        </div>
        <div class="sm-labels"><label class="sm-check"><input type="checkbox" data-sm-exact ${exact||pad&&block!==''?'checked':''}
          ${pad&&block!==''?'disabled':''}> ${s.smExact}</label>
          <button type="button" data-sm-clear>${s.smClear}</button></div>
        <p class="sm-help sm-block-help">${s.smExactHelp}</p>
      </form>
    </aside>`;
  }
  function record(row,base='',follow=false,opener=false){
    const c=note(row);
    const readable=buttons(row.cmd);
    const pre=base&&row.cmd.startsWith(base+',')?buttons(base)+',':'';
    const inputPart=pre?`<span>${esc(pre)}</span>${esc(readable.slice(pre.length))}`:esc(readable);
    const link=fighters[who].file+'#'+row.anchor;
    const padText=readable!==row.cmd?'<small class="sm-original">'+esc(row.cmd)+'</small>':'';
    return `<div class="sm-record${follow?' sm-child':''}" data-sm-cmd="${esc(row.cmd)}">
      <div class="sm-cell">
        <a href="${link}" class="sm-move" data-action="source" title="${s.opening} · ${esc(row.cmd)}">
          <b><code>${inputPart}</code>${icon('link')}</b>${padText}<span>${esc(row.name)}</span>
        </a>
        ${showLevels(row.shape,row.level)}
        <div class="sm-block-value">${opener?'<small>'+s.smStop+'</small>':''}<strong class="sm-value">${esc(signed(row.block))}</strong></div>
      </div>
      ${c?`<p class="sm-conditional">${c[0]} <a href="${esc(fighters[who].source)}#${c[1]}" rel="noreferrer" target="_blank">${s.smRaw} ${icon('link')}</a></p>`:''}
      </div>`;
  }
  function headLine(){
    return `<div class="sm-linehead"><span>${s.moveName}</span><span>${s.level}</span><span>${s.smOnBlock}</span></div>`;
  }
  function inspectButton(cmd) {
    return `<button class="sm-inspect" data-sm-inspect="${esc(cmd)}">${s.smInspect} ${icon('next')}</button>`;
  }
  function tree(group) {
    const r=group.parent;
    const children=group.children;
    const isString=children.length>0;
    const inspect=mode==='map'||(mode==='input'&&input&&!safeInput(who,input))||
      (exact||block!=='')&&(mode==='hits'||input!==r.key||moves[who].some(v=>v.cmd.startsWith(r.cmd+',')));
    return `<section class="sm-tree panel">
      ${r.anchor?record(r,'',false,isString):`<div class="sm-record"><div class="sm-cell"><div class="sm-move"><b><code>${esc(buttons(r.cmd))}</code></b><span>${s.smNoStop}</span></div>${showLevels(r.shape)}<strong class="sm-value">—</strong></div></div>`}
      ${isString?`<div class="sm-stem"><span>${s.smNext} · ${children.length}</span></div>
        <div class="sm-follow">${children.map(c=>record(c,r.cmd,true)).join('')}</div>`:''}
      ${group.more?.length?`<details class="sm-more"><summary>${s.smMore} · ${group.more.length}</summary>${group.more.map(c=>record(c,r.cmd,true)).join('')}</details>`:''}
      ${inspect?inspectButton(r.cmd):''}
    </section>`;
  }
  function lookup() {
    const {rows,result}=resultGroups();
    const list=expanded?result:result.slice(0,10);
    const empty=`<div class="sm-empty panel">
      ${icon('find')}<h3>${s.smNoResults}</h3><p>${mode==='hits'?s.smEmpty:s.smCmdEmpty}</p>
      <button class="second" data-sm-clear>${s.smAll}</button></div>`;
    return `<div class="sm-work">
      ${filters()}
      <section class="sm-output" aria-labelledby="sm-title">
        <div class="sm-section"><h2 id="sm-title">${s.smResults}</h2>
          <span role="status" class="sm-count">${nMatches(result.length,rows.length)}</span></div>
        ${mode==='input'&&input&&!safeInput(who,input)?'<p class="sm-help">'+s.smFree+'</p>':''}
        ${rows.length?headLine()+list.map(tree).join(''):empty}
        ${result.length>10?`<button class="sm-grow second" data-sm-grow>${expanded?s.smFewer:fmt(s.smShowAll,{n:result.length-10})}</button>`:''}
        <p class="sm-help sm-limit">${s.smBase}</p>
        ${source()}
      </section>
    </div>`;
  }
  function heatGrid() {
    const headers=s.smBands.map((text,i)=>`<th scope="col">${text}<span>${totals[i]}</span></th>`).join('');
    const table=sorted.map(id=>{
      const f=fighters[id];
      const cell=(key,n,label)=>{
        const shade=n<2?'a':n<4?'b':n<7?'c':'d';
        const active=id===who&&key===band;
        return `<td><button data-sm-row="${id}" data-sm-band="${key}" class="sm-tile ${key&&n?'sm-tile-'+shade:''}"
          ${!n?'disabled':''} aria-pressed="${active}" aria-label="${esc(f.name)} · ${label} · ${nGroups(n)}">${n||'—'}</button></td>`;
      };
      return `<tr class="${who===id?'sm-current':''}" data-sm-id="${id}">
        <th scope="row"><button data-sm-row="${id}" data-sm-band="">
          <img width="30" height="30" alt="" loading="lazy" src="${prefix}avatars/${id}.webp">${esc(f.name)}
        </button></th>${bands.map((k,i)=>cell(k,counts[id][i],s.smBands[i])).join('')}${cell('',groups[id].length,s.smAllGroups)}</tr>`;
    }).join('');
    return `<div class="sm-grid-panel">
      <div class="sm-section"><h2>${s.smHeatTitle}</h2></div>
      <p class="sm-help">${fmt(s.smRange,{n:groupTotal})}</p>
      <div id="sm-grid" tabindex="0" role="region" aria-label="${s.smMap}">
       <table><thead><tr><th scope="col">${s.fighter}<span>${roster.length}</span></th>${headers}<th scope="col">${s.smTotal}<span>${groupTotal}</span></th></tr></thead>
       <tbody>${table}</tbody></table>
      </div>
      <p class="sm-help">${s.smDefinitions} ${s.smHeatHelp}</p>
    </div>`;
  }
  function heatBranches(){
    return groups[who].filter(b=>!band||b.endings===band).map(b=>{
      const entries=moves[who], parent=entries.find(r=>r.cmd===b.cmd&&r.block===b.stop);
      return {
        parent:parent||{cmd:b.cmd,shape:b.pattern,block:null},
        children:b.children.map(i=>entries[i]), more:b.more.map(i=>entries[i]),
      };
    });
  }
  function map() {
    const list=heatBranches();
    return `<div class="sm-global">
      ${heatGrid()}
      <div class="sm-output" id="sm-detail">
        ${opponent(true)}
        <div class="sm-section" id="sm-selected" tabindex="-1">
          <h2>${band?s.smBands[bands.indexOf(band)]:s.smAllGroups} · ${nGroups(list.length)}</h2>
          ${band?`<button data-sm-all>${s.smAllGroups}</button>`:''}
          <button data-sm-top>${s.smRoster} ↑</button>
        </div>
        ${headLine()}${list.map(tree).join('')}
        <p class="sm-help sm-limit">${s.smBase}</p>
        ${source()}
      </div>
    </div>`;
  }
  function render(){
    return `<div class="sm">
      <div class="sm-modebar">${tabs()}
        <button class="sm-reset" data-sm-reset aria-label="${s.smReset}" title="${s.smReset}">${icon('rotate')}<span>${s.smReset}</span></button></div>
      ${invalid?`<p class="unsupported">${s.smBad}</p>`:''}
      ${mode==='map'?map():lookup()}
    </div>`;
  }
  function afterRender(){
    const grid=main.querySelector('#sm-grid');
    if(!grid)return;
    grid.scrollTop=scrollTop;
    if(restoreGrid){
      const row=grid.querySelector(`[data-sm-id="${who}"]`);
      const r=row.getBoundingClientRect(),container=grid.getBoundingClientRect();
      if(r.top<container.top+58||r.bottom>container.bottom)
        grid.scrollTop+=r.top-container.top-container.height/2;
      restoreGrid=false;
    }
  }
  function summary(){
    const f=fighters[who];
    const lines=[f.name];
    if(mode==='map'){
      lines.push(s.smMap, ...s.smBands.map((b,i)=>b+' · '+nGroups(counts[who][i])));
      for(const group of heatBranches()) {
        lines.push('',group.parent.cmd+' · '+heightText(group.parent.shape)+' · '+signed(group.parent.block));
        for(const row of group.children) {
          lines.push('  '+row.cmd+' · '+heightText(row.shape)+' · '+signed(row.block));
          if(note(row))lines.push(note(row)[0]);
        }
      }
    }else{
      if(mode==='input'&&input&&!safeInput(who,input))return f.name+'\n'+s.smFree;
      if(mode==='hits'&&hits)lines.push(s.smFrom+' · '+heightText(hits));
      if(mode==='input'&&input)lines.push(input);
      if(block!=='')lines.push(s.smBlock+' '+signed(block));
      const {rows,result}=resultGroups();
      lines.push(nMatches(result.length,rows.length),'',s.smOnBlock+' · '+s.moveName);
      for(const r of result.flatMap(g=>[g.parent,...g.children]).slice(0,10)){
        lines.push(r.cmd+' · '+heightText(r.shape,r.level)+' · '+signed(r.block)+' · '+r.name);
        if(note(r))lines.push(note(r)[0]);
      }
      if(rows.length>10)lines.push('…');
    }
    return [...lines,'',s.smBase,f.source].join('\n');
  }
  function update(focus,action='filter',message=null) {
    invalid=false;
    scrollTop=main.querySelector('#sm-grid')?.scrollTop||0;
    const data=mode==='map'?null:resultGroups();
    const title=data?nMatches(data.result.length,data.rows.length):nGroups(total(who,band));
    commit(action,focus,message||fighters[who].name+' · '+title);
  }
  function choose(id) {
    who=id;
    if(!total(id,band))band='';
    if(mode==='map')restoreGrid=true;
    expanded=false;
    update('[data-sm-opponent]');
  }
  function resetInputs() {
    hits='';block='';input='';searchText='';exact=false;expanded=false;
  }
  function setForm() {
    const number=main.querySelector('#sm-block');
    const raw=number.value.trim().replace('−','-');
    if(raw&&!plainBlock(raw)){
      main.querySelector('#sm-error').textContent=s.smWrong;
      number.setAttribute('aria-invalid','true');
      number.focus();
      return false;
    }
    block=raw?String(Number(raw)):'';
    if(mode==='input'){
      searchText=main.querySelector('#sm-input').value.trim();
      input=normalize(searchText);
    }
    return true;
  }
  main.addEventListener('submit',e=>{
    if(e.target.id!=='sm-criteria')return;
    e.preventDefault();
    if(!setForm())return;
    expanded=false;
    update('.sm-go');
  });
  main.addEventListener('change',e=>{
    if(!e.target.matches('[data-sm-exact]'))return;
    if(!setForm()){e.target.checked=exact;return;}
    exact=e.target.checked;
    expanded=false;
    update('[data-sm-exact]');
  });
  main.addEventListener('click',e=>{
    const btn=e.target.closest('button');
    if(!btn||btn.disabled||!btn.closest('.sm'))return;
    const d=btn.dataset;
    if(d.smMode){
      if(mode===d.smMode)return;
      mode=d.smMode;
      restoreGrid=mode==='map';
      block='';exact=false;expanded=false;
      update(`[data-sm-mode="${mode}"]`);
    }else if('smOpponent' in d) {
      pick(who,s.smChoose,choose);
    }else if(d.smHit && hits.length<heightMax) {
      if(!setForm())return;
      hits+=d.smHit;expanded=false;
      update(hits.length<heightMax?`[data-sm-hit="${d.smHit}"]`:'[data-sm-undo]');
    }else if('smUndo' in d){
      hits=hits.slice(0,-1);expanded=false;
      update(hits?'[data-sm-undo]':'[data-sm-hit="H"]');
    }else if('smClear' in d) {
      resetInputs();
      update(mode==='input'?'#sm-input':'[data-sm-clear]');
    }else if('smReset' in d){
      resetInputs(); who='law'; mode='hits';hits='ML';band='';
      update('[data-sm-reset]');
    }else if('smGrow' in d){
      expanded=!expanded;
      update(null,'filter');
      const target=expanded ? main.querySelectorAll('.sm-tree')[10]:main.querySelector('.sm-section');
      target?.scrollIntoView({block:'start'});
      target?.querySelector('a')?.focus({preventScroll:true});
    }else if(d.smRow) {
      who=d.smRow;band=d.smBand;
      api.emit('heatmap');
      const selector=`td button[data-sm-row="${who}"][data-sm-band="${band}"]`;
      update(selector);
      if(innerWidth<=900){
        main.querySelector('#sm-detail').scrollIntoView({block:'start'});
        main.querySelector('#sm-selected').focus({preventScroll:true});
      }
    }else if('smAll' in d) {
      band='';
      update('#sm-selected');
    }else if('smTop' in d){
      main.querySelector('.sm-grid-panel').scrollIntoView({block:'start'});
      main.querySelector('#sm-grid').focus({preventScroll:true});
    }else if(d.smInspect) {
      resetInputs();mode='input';input=normalize(d.smInspect);searchText=input;
      update('[data-sm-mode="input"]');
      main.querySelector('.sm-modebar').scrollIntoView({block:'start'});
    }
  });
  return {read,params,render,context,summary,afterRender};
}
