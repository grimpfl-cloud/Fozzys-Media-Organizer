const language=$('language')
language.value=lang
language.onchange=async()=>{
 await call('language',{value:language.value})
 lang=language.value
 locale=lang==='en'?'en-US':'de-DE'
 translateAll()
}
function uiText(de,en){return lang==='en'?en:de}
let offered=null,canInstall=false,installing=false
function clearOffer(){
 offered=null
 $('uDownload').hidden=$('uInstall').hidden=true
 $('notes').textContent=$('uState').textContent=''
 $('options').textContent='Updates'
}
$('channel').onchange=clearOffer
$('options').onclick=async()=>{
 const cfg=await call('updateSettings')
 canInstall=cfg.installable
 $('uInstall').hidden=!canInstall||!offered
 $('uInstall').textContent=uiText('Jetzt aktualisieren','Update now')
 $('autoUpdate').checked=cfg.auto
 $('repo').value=cfg.repo
 $('channel').value=cfg.channel
 $('channel').options[0].textContent=uiText('Stabil','Stable')
 $('channel').options[1].textContent=uiText('Stabil + Beta','Stable + Beta')
 $('installed').textContent=uiText('Installiert · ','Installed · ')+cfg.installed
 $('uHint').textContent=canInstall?uiText('„Jetzt aktualisieren“ prüft das Paket, sichert die bisherige Version und startet die App neu. Einstellungen und Quarantäne bleiben erhalten.','Update now verifies the package, backs up the current version and restarts the app. Settings and quarantine are preserved.'):uiText('Downloads werden mit SHA-256 geprüft. Installiere das Paket anschließend selbst.','Downloads are verified with SHA-256. Install the package manually afterwards.')
 $('uLabel').textContent=uiText('Beim Start nach Updates suchen','Check for updates at startup')
 $('uDownload').textContent=uiText('Herunterladen','Download')
 $('prefs').showModal()
}
$('uClose').onclick=()=>$('prefs').close()
async function update(check,automatic=false,download=null){
 const state=$('uState')
 const busy=value=>{for(const id of ['uSave','uCheck','uDownload','uInstall','autoUpdate','channel'])$(id).disabled=value}
 busy(true)
 try{
 if(!automatic)await call('updateSave',{channel:$('channel').value,auto:$('autoUpdate').checked})
 if(!check){state.textContent=uiText('Gespeichert','Saved');return}
 clearOffer()
 state.textContent=download?uiText('Lade und prüfe Paket …','Downloading and verifying …'):uiText('Prüfe …','Checking …')
 const r=await call('updateCheck',{automatic,download})
 if(r.path){offered=r.tag;$('uInstall').hidden=!canInstall;state.textContent=uiText('Geprüft und gespeichert · ','Verified and saved · ')+r.path;return}
 if(!r.tag){state.textContent=uiText('Keine neuere passende Version gefunden.','No newer compatible release found.');return}
 offered=r.tag
 $('options').textContent='Updates •'
 $('notes').textContent=r.notes
 state.textContent=r.tag+' · '+size(r.size)
 $('uDownload').hidden=false
 $('uInstall').hidden=!canInstall
 }catch(e){state.textContent=e.message;if(automatic)$('options').textContent='Updates !'}
 finally{busy(false)}
}
$('uSave').onclick=()=>update(false)
$('uCheck').onclick=()=>update(true)
$('uDownload').onclick=()=>{if(offered)update(true,false,offered)}
$('prefs').addEventListener('cancel',e=>{if(installing)e.preventDefault()})
$('uInstall').onclick=async()=>{
 if(!offered||!canInstall||installing)return
 const controls=$('prefs').querySelectorAll('button,select,input')
 const state=$('uState')
 installing=true
 controls.forEach(n=>n.disabled=true)
 try{
  state.textContent=uiText('Prüfe Download und erstelle Sicherung …','Verifying download and backing up …')
  const result=await call('updateInstall',{tag:offered,confirmed:true})
  state.textContent=uiText('Neustart … Sicherung unter ','Restarting … Backup in ')+result.backup
 }catch(e){
  state.textContent=e.message
  installing=false
  controls.forEach(n=>n.disabled=false)
 }
}
call('updateReady').then(()=>call('updateSettings')).then(cfg=>{if(cfg.auto)update(true,true)})
$('exitLinux').textContent=uiText('Beenden','Quit')
$('exitLinux').onclick=async()=>{
 try{await call('quit');document.body.textContent=uiText('Beendet. Du kannst diesen Tab schließen.','Stopped. You can close this tab.')}
 catch(e){msg(e.message)}
}
