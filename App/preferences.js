const language=$('language')
language.value=lang
language.onchange=async()=>{
 await call('language',{value:language.value})
 lang=language.value
 locale=lang==='en'?'en-US':'de-DE'
 translateAll()
}
function uiText(de,en){return lang==='en'?en:de}
$('options').onclick=async()=>{
 const cfg=await call('updateSettings')
 $('autoUpdate').checked=cfg.auto;$('repo').value=cfg.repo
 $('uHint').textContent=uiText('Nur ein vertrauenswürdiges öffentliches Projekt eintragen. Downloads einschließlich Beta-Versionen werden mit dem SHA-256-Wert von GitHub geprüft und unter Daten/Updates abgelegt. Das ZIP wird nicht gestartet.','Only use a trusted public repository. Downloads including betas are checked against the GitHub SHA-256 digest and saved in Daten/Updates. The ZIP is never launched.')
 $('uLabel').textContent=uiText('Beim Start automatisch prüfen und herunterladen','Check and download automatically on startup')
 $('prefs').showModal()
}
$('uClose').onclick=()=>$('prefs').close()
async function update(check,automatic=false){
 const state=$('uState')
 try{
 $('uSave').disabled=$('uCheck').disabled=true
 if(!automatic)await call('updateSave',{repo:$('repo').value,auto:$('autoUpdate').checked})
 if(!check){state.textContent=uiText('Gespeichert','Saved');return}
 state.textContent=uiText('Prüfe …','Checking …')
 const r=await call('updateCheck',{automatic})
 state.textContent=r.tag?uiText('Update liegt bereit · ','Update ready · ')+r.path:uiText('Keine neuere passende Version gefunden.','No newer compatible release found.')
 if(r.tag)$('options').textContent='Updates •'
 }catch(e){state.textContent=e.message;if(automatic)$('options').textContent='Updates !'}
 finally{$('uSave').disabled=$('uCheck').disabled=false}
}
$('uSave').onclick=()=>update(false)
$('uCheck').onclick=()=>update(true)
call('updateSettings').then(cfg=>{if(cfg.auto)update(true,true)})
