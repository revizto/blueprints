(function bootConn(){
  tabsInit();
  syncFootBuild();
  syncReadBtn();
  const r=CONN_CHROME.init({openPanelWhenUndedicated:true});
  if(r&&r.bridge===false){
    connMsg("warn","<b>No MCP bridge in this host.</b> This page is not running inside Cowork, so no connector can be reached. Nothing is bundled: every figure comes from a live read of your own project.");
    try{ Tour.maybeAutoStart(); }catch(e){}
    return;
  }
  if(r&&r.consentRequired) return;   
  Tour.maybeAutoStart();
})();
