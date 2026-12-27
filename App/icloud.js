;(() => {
 const dialog=document.createElement('dialog')
 dialog.id='cloud'
 dialog.dataset.original=''
 dialog.setAttribute('aria-labelledby','cloudTitle')
 document.body.append(dialog)
 const el=id=>dialog.querySelector('#cloud'+id)
 const t=(de,en)=>uiText(de,en)
 const size=n=>n<1048576?(n/1024).toFixed(1)+' KiB':(n/1048576).toFixed(1)+' MiB'
 let state,number=0,offset=0,view='files',timer,pending=false
 const reasons={
  format:['Format oder Lesbarkeit prüfen','Check format or readability'],
  date:['Aufnahmedatum unklar','Capture date unclear'],
  pair:['Mögliches Live Photo','Possible Live Photo'],
  orphan:['Möglicher Live-Clip ohne Bild','Possible unpaired Live clip'],
  sidecar:['Begleitdatei','Sidecar'],link:['Link übersprungen','Link skipped'],
  empty:['Leere Datei','Empty file'],other:['Andere Datei übersprungen','Other file skipped'],
  large:['Größer als Paketlimit','Above batch limit'],duplicate:['Duplikat von','Duplicate of']
 }
 function build(){
  dialog.innerHTML=`
   <div class="row"><h2 class="grow" id="cloudTitle">${t('iCloud-Migration','iCloud migration')}</h2>
   <button id="cloudClose">${t('Schließen','Close')}</button></div>
   <p>${t('Originale bleiben erhalten. Fozzy erstellt lokale Kopien. Den Import in Apple Fotos führst du selbst durch.',
   'Originals stay in place. Fozzy creates local copies. You import them into Apple Photos yourself.')}</p>
   <fieldset id="cloudControls">
   <div class="row"><label for="cloudSource">${t('Quelle','Source')}</label>
   <input type="text" id="cloudSource"><button id="cloudPickSource">${t('Wählen','Browse')}</button>
   <label for="cloudLimit">${t('Paketgröße','Batch size')}</label>
   <select id="cloudLimit"><option value="512">512 MiB</option><option value="2048" selected>2 GiB</option><option value="5120">5 GiB</option><option value="10240">10 GiB</option></select>
   <button id="cloudScan" class="primary">${t('Prüfen','Scan')}</button></div>
   <small>${t('Liest alle Medien für SHA-256. Bei großen NAS-Archiven zuerst einen Jahresordner testen. Bis 500 Dateien je Paket, zusammengehörige Dateien bleiben beisammen.',
   'Reads media for SHA-256. Test one year first on large NAS archives. Up to 500 files per batch, keeping groups together.')}</small>
   <section id="cloudPlan" hidden>
    <p id="cloudSummary" class="summary"></p>
    <div class="row"><label for="cloudBatch">${t('Paket','Batch')}</label><select class="grow" id="cloudBatch"></select>
    <button id="cloudView"></button><button id="cloudCSV">CSV ↓</button></div>
    <div id="cloudRows"></div>
    <div class="row"><button id="cloudPrev">←</button><small id="cloudPage" class="grow"></small><button id="cloudNext">→</button></div>
    <div id="cloudOutput">
    <div class="row"><label for="cloudDest">${t('Lokales Ziel','Local destination')}</label><input id="cloudDest" type="text">
    <button id="cloudPickDest">${t('Wählen','Browse')}</button><button id="cloudExport" class="primary"></button></div>
    <p id="cloudFolder" class="mint"></p>
    <p id="cloudGuide"></p>
    <button id="cloudConfirm"></button>
    </div>
   </section>
   </fieldset>
   <p id="cloudAlert" role="status"></p><progress id="cloudProgress" hidden></progress>
   <button id="cloudStop" hidden>${t('Abbrechen','Cancel')}</button>`
  el('Source').value=$('path').value
  el('Close').onclick=()=>dialog.close()
  for(const name of ['Source','Dest'])el('Pick'+name).onclick=()=>safe(async()=>{
   const p=await call('pick')
   if(p)el(name).value=p
  })
  el('Scan').onclick=()=>safe(async()=>{
   if(state?.plan&&!confirm(t('Aktuellen Plan samt Importmarkierungen nach erfolgreicher Prüfung ersetzen? Alle Dateien bleiben erhalten.',
   'Replace the plan and its import marks after a successful scan? Files will stay in place.')))return
   number=offset=0;view='files'
   await run('cloudScan',{source:el('Source').value,mib:+el('Limit').value})
  })
  el('Batch').onchange=()=>{number=+el('Batch').value;offset=0;view='files';refresh()}
  el('View').onclick=()=>{offset=0;view=view==='files'?'issues':'files';refresh()}
  el('Next').onclick=()=>{offset+=30;refresh()}
  el('Prev').onclick=()=>{offset=Math.max(0,offset-30);refresh()}
  el('CSV').onclick=()=>safe(async()=>{
   const blob=await call('cloudCSV',{id:state.plan.id},true)
   const link=document.createElement('a')
   link.href=URL.createObjectURL(blob)
   link.download='Fozzy-iCloud.csv'
   link.click()
   setTimeout(()=>URL.revokeObjectURL(link.href),4000)
  })
  el('Stop').onclick=()=>safe(()=>call('cloudStop'))
  el('Export').onclick=()=>safe(async()=>{
   if(state.batch.folder&&!confirm(t('Eine weitere Kopie erstellen?','Create another copy?')))return
   await run('cloudExport',{dest:el('Dest').value})
  })
  el('Confirm').onclick=()=>safe(async()=>{
   if(!state.batch.confirmed&&!confirm(t('Hast du den Import bei Apple geprüft? Diese Markierung ist rein lokal.',
   'Have you verified the import at Apple? This is a local mark only.')))return
   await run('cloudConfirm',{confirmed:!state.batch.confirmed})
  })
 }
 async function safe(fn){
  try{await fn()}catch(e){el('Alert').textContent=e.message;el('Controls').disabled=false}
 }
 async function run(action,data){
  el('Controls').disabled=true
  await call(action,{...data,number,id:state?.plan?.id,folder:state?.batch?.folder})
  await refresh()
 }
 async function refresh(){
  clearTimeout(timer)
  if(pending)return
  pending=true
  await safe(async()=>{
   el('Controls').disabled=true
   const x=await call('cloudStatus',{number,offset,view})
   state=x
   const p=x.plan,b=x.batch
   el('Stop').hidden=el('Progress').hidden=!x.busy
   el('Plan').hidden=x.busy||!p
   if(x.busy){
    el('Alert').textContent=(x.phase==='cloudScan'?t('Prüfung','Scanning'):t('Kopieren','Copying'))+' · '+x.count+' · '+x.current
    if(dialog.open)timer=setTimeout(refresh,850)
    return
   }
   el('Controls').disabled=false
   el('Alert').textContent=x.error||(x.phase==='stopped'?t('Abgebrochen','Cancelled'):'')
   if(!p)return
   el('Source').value=p.source
   el('Limit').value=p.mib
   el('Summary').textContent=p.total+' '+t('Dateien','files')+' · '+size(p.size)+' · '+p.pairs+' '+t('mögliche Live Photos','possible Live Photos')+' · '+t('Duplikate','duplicates')+': '+p.duplicates+' · '+p.confirmed+'/'+p.batches+' '+t('Importe bestätigt','imports confirmed')
   const select=el('Batch')
   select.replaceChildren()
   for(let i=0;i<p.batches;i++)select.add(new Option(x.marks[i]+String(i+1),i))
   if(b){
    select.options[number].textContent=(number+1)+' / '+p.batches+' · '+(b.review?t('Prüfen','Review'):'Import')+' · '+b.count+' · '+size(b.size)+(b.confirmed?' ✓':'')
    select.value=number
   }
   el('View').textContent=view==='files'?t('Alle Hinweise','All notes')+' ('+p.issues+')':t('Paketinhalt','Batch contents')
   const rows=el('Rows')
   rows.replaceChildren()
   for(const row of x.rows){
    const line=document.createElement('div'),detail=document.createElement('span')
    line.append(document.createTextNode(row[0]),detail)
    detail.textContent=view==='issues'?t(...reasons[row[1]])+(row[2]?' · '+row[2]:''):size(row[1])+' · '+(row[4]||'—')
    rows.append(line)
   }
   el('Page').textContent=(view==='issues'?t('Gesamter Plan','Entire plan'):t('Paketinhalt','Batch contents'))+' · '+(x.length?offset+1:0)+'–'+(offset+x.rows.length)+' / '+x.length
   el('Prev').disabled=!offset
   el('Next').disabled=offset+30>=x.length
   el('Output').hidden=!b||view==='issues'
   if(!b)return
   el('Export').disabled=b.confirmed
   el('Export').textContent=b.folder?t('Erneut kopieren','Copy again'):t('Paket kopieren','Copy batch')
   el('Folder').textContent=b.folder?'SHA-256 ✓ · '+b.folder:''
   el('Guide').textContent=b.review?t('Prüfpaket separat sichten. Format, Begleitdateien oder Größe prüfen, bevor du Medien importierst.',
   'Review this batch separately. Check format, sidecars or size before importing.'):t('Nach dem Kopieren über Apple Fotos oder iCloud.com importieren. Datum und Live-Wiedergabe bei Apple prüfen. Eine Paarung ist nicht garantiert.',
   'After copying, import via Apple Photos or iCloud.com. Verify dates and Live playback at Apple. Pairing is not guaranteed.')
   el('Confirm').hidden=!b.folder
   el('Confirm').textContent=b.confirmed?t('Bestätigung zurücknehmen','Undo confirmation'):t('Import als geprüft markieren','Mark import verified')
  })
  pending=false
 }
 dialog.onclose=()=>clearTimeout(timer)
 $('cloudOpen').onclick=()=>{view='files';offset=0;build();dialog.showModal();refresh()}
})()
