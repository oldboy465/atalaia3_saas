#include "WebInterface.h"
#include "SecurityManager.h"
#include "PrivacyManager.h"
#include "Sensors.h"
#include "Actuators.h"
#include "Diagnostics.h"
#include "Storage.h"
#include "NetworkManager.h"
#include "LocationManager.h"
#include "DataAnalytics.h"
#include "DataExporter.h"
#include "ReportManager.h"
#include "EventManager.h"
#include "AtalaiaModel.h"
#include "SaaSClient.h"
#include <LittleFS.h>
#include <ArduinoJson.h>

static String extractBearerOrArgToken() {
  if (server.hasHeader("Authorization")) {
    String auth = server.header("Authorization");
    if (auth.startsWith("Bearer ")) {
      return auth.substring(7);
    }
  }
  if (server.hasHeader("X-Auth-Token")) {
    return server.header("X-Auth-Token");
  }
  if (server.hasArg("token")) {
    return server.arg("token");
  }
  return "";
}

static bool requireAdminAuth() {
  String ip = server.client().remoteIP().toString();
  String tok = extractBearerOrArgToken();
  if (validateWebSession(tok, ip)) {
    return true;
  }
  logSystemEvent(EVT_SECURITY, 1,
                 "Requisicao administrativa sem sessao valida bloqueada.",
                 "WEB_API");
  server.sendHeader("Cache-Control", "no-store");
  server.sendHeader("Connection", "close");
  server.send(401, "application/json; charset=utf-8",
              "{\"ok\":false,\"error\":\"Autenticacao administrativa requerida\"}");
  return false;
}

static void sendJson(int code, const String& jsonStr) {
  server.sendHeader("Cache-Control", "no-store");
  server.sendHeader("X-Content-Type-Options", "nosniff");
  server.sendHeader("Connection", "close");
  server.send(code, "application/json; charset=utf-8", jsonStr);
}

static const char* contentTypeForPath(const String& path) {
  if (path.endsWith(".html")) return "text/html; charset=utf-8";
  if (path.endsWith(".css"))  return "text/css; charset=utf-8";
  if (path.endsWith(".js"))   return "application/javascript; charset=utf-8";
  if (path.endsWith(".json")) return "application/json; charset=utf-8";
  if (path.endsWith(".svg"))  return "image/svg+xml";
  return "text/plain; charset=utf-8";
}

static bool serveStaticAsset(const String& path) {
  String clean = path.startsWith("/") ? path.substring(1) : path;
  if (!isSafeFilename(clean)) {
    server.sendHeader("Connection", "close");
    server.send(403, "text/plain; charset=utf-8", "Acesso negado");
    return true;
  }
  String fsPath = "/" + clean;
  if (!LittleFS.exists(fsPath)) return false;
  File f = LittleFS.open(fsPath, "r");
  if (!f) return false;

  size_t fileSz = f.size();
  server.sendHeader("Cache-Control", "no-store");
  server.sendHeader("X-Content-Type-Options", "nosniff");
  server.sendHeader("Connection", "close");
  server.setContentLength(fileSz);
  server.streamFile(f, contentTypeForPath(fsPath));
  f.close();
  return true;
}

static void handleRoot() {
  if (serveStaticAsset("/index.html")) return;

  static const char FULL_EMBEDDED_HTML[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0" />
  <title>ATALAIA 3 — V6.0 SAAS</title>
  <style>
    :root{--bg:#070d19;--panel:#0f172a;--panel2:#1e293b;--border:#334155;--txt:#f1f5f9;--muted:#94a3b8;--acc:#38bdf8;--ok:#10b981;--warn:#f59e0b;--err:#ef4444}
    *{box-sizing:border-box;margin:0;padding:0}
    body{background:var(--bg);color:var(--txt);font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;line-height:1.45}
    .wrap{max-width:1280px;margin:auto;padding:14px}
    header{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:12px 16px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px}
    h1{font-size:1.15rem;color:var(--acc)}
    small{color:var(--muted)}
    .tabs{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px}
    .tab{background:var(--panel);color:var(--txt);border:1px solid var(--border);border-radius:8px;padding:7px 11px;font-size:.8rem;cursor:pointer}
    .tab.active{background:rgba(56,189,248,.16);border-color:var(--acc);color:var(--acc);font-weight:700}
    .sec{display:none}.sec.active{display:block}
    .kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:10px;margin-bottom:14px}
    .kpi{background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:12px}
    .kpi .l{font-size:.72rem;color:var(--muted);text-transform:uppercase}
    .kpi .v{font-size:1.3rem;font-weight:800;margin-top:3px}
    .kpi .s{font-size:.74rem;color:var(--muted);margin-top:3px}
    .card{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:15px;margin-bottom:14px}
    .card h2{font-size:1rem;margin-bottom:10px}
    .grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}
    .box{background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:9px 11px}
    .box span{display:block;font-size:.72rem;color:var(--muted)}
    .box strong{font-size:.92rem}
    .row{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
    button{background:var(--panel2);color:var(--txt);border:1px solid var(--border);border-radius:8px;padding:8px 12px;font-size:.82rem;font-weight:600;cursor:pointer}
    button:hover{border-color:var(--acc)}
    button.pri{background:#0369a1;border-color:var(--acc)}
    button.ok{background:#065f46;border-color:var(--ok)}
    button.warn{background:#78350f;border-color:var(--warn)}
    button.err{background:#7f1d1d;border-color:var(--err)}
    input,select{background:var(--bg);color:var(--txt);border:1px solid var(--border);border-radius:8px;padding:8px 10px;font-size:.85rem}
    table{width:100%;border-collapse:collapse;font-size:.8rem}
    th,td{padding:7px 8px;border-bottom:1px solid var(--border);text-align:left}
    #toast{position:fixed;bottom:16px;right:16px;background:var(--panel2);border:1px solid var(--acc);padding:10px 14px;border-radius:10px;font-size:.82rem;display:none;z-index:99}
  </style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>ATALAIA 3 — V6.0 SAAS</h1>
      <small id="metaLine">Sincronizando...</small>
    </div>
    <div class="row" style="margin:0">
      <span class="box" style="padding:5px 10px"><strong id="riskPill">RISCO: NORMAL</strong></span>
      <span class="box" style="padding:5px 10px"><strong id="authPill">VISITANTE</strong></span>
      <input type="password" id="loginPass" placeholder="Senha admin" style="width:140px" />
      <button class="pri" onclick="doLogin()">Entrar</button>
    </div>
  </header>

  <div class="tabs" id="tabs">
    <button class="tab active" data-t="dash">1. Dashboard</button>
    <button class="tab" data-t="clima">2. Clima</button>
    <button class="tab" data-t="ar">3. Qualidade do Ar</button>
    <button class="tab" data-t="est">4. Estatísticas</button>
    <button class="tab" data-t="serie">5. Séries Temporais</button>
    <button class="tab" data-t="evt">6. Eventos</button>
    <button class="tab" data-t="alm">7. Alarmes</button>
    <button class="tab" data-t="led">8. LEDs</button>
    <button class="tab" data-t="aud">9. Áudio</button>
    <button class="tab" data-t="esp">10. Saúde ESP32</button>
    <button class="tab" data-t="net">11. Conectividade</button>
    <button class="tab" data-t="loc">12. Localização</button>
    <button class="tab" data-t="db">13. Banco de Dados</button>
    <button class="tab" data-t="exp">14. Exportações</button>
    <button class="tab" data-t="cfg">15. Configurações</button>
    <button class="tab" data-t="sec">16. Segurança</button>
  </div>

  <section class="sec active" id="sec-dash">
    <div class="kpis">
      <div class="kpi"><div class="l">Temperatura</div><div class="v" id="kT">--.- °C</div><div class="s" id="kTs">DHT22 D4</div></div>
      <div class="kpi"><div class="l">Umidade</div><div class="v" id="kH">--.- %</div><div class="s">Relativa</div></div>
      <div class="kpi"><div class="l">MQ-135 (D34)</div><div class="v" id="kM">-.--</div><div class="s" id="kMs">Rs/R0</div></div>
      <div class="kpi"><div class="l">Orvalho / Sens.</div><div class="v" id="kD">--.- °C</div><div class="s" id="kDs">Sens.: --.- °C</div></div>
      <div class="kpi"><div class="l">SW-520D (D23)</div><div class="v" id="kMv">ESTÁVEL</div><div class="s" id="kCls">AMBIENTE_ESTAVEL</div></div>
      <div class="kpi"><div class="l">Uptime / Heap</div><div class="v" id="kUp">0 s</div><div class="s" id="kHp">Heap: --- KB</div></div>
      <div class="kpi"><div class="l">Rede / Banco</div><div class="v" id="kWf">AP</div><div class="s" id="kSt">0 / 4320</div></div>
    </div>
    <div class="card">
      <h2>Leituras Recentes</h2>
      <div class="grid2" id="bDashList"></div>
    </div>
  </section>

  <section class="sec" id="sec-clima"><div class="card" id="bClima"></div></section>
  <section class="sec" id="sec-ar"><div class="card" id="bAr"></div></section>
  <section class="sec" id="sec-est">
    <div class="card">
      <h2>Estatística Descritiva e Séries Temporais</h2>
      <div class="row" style="margin-bottom:10px">
        <select id="stVar"><option value="0">Temperatura</option><option value="1">Umidade</option><option value="3">MQ-135 Rs/R0</option></select>
        <select id="stWin"><option value="600">10 min</option><option value="1800">30 min</option><option value="3600" selected>1 hora</option><option value="10800">3 horas</option><option value="21600">6 horas</option><option value="43200">12 horas</option></select>
        <button class="pri" onclick="loadStats()">Calcular</button>
      </div>
      <div class="grid2" id="bEst"></div>
    </div>
  </section>
  <section class="sec" id="sec-serie"><div class="card"><h2>Séries Temporais</h2><div class="grid2" id="bSerie"></div></div></section>
  <section class="sec" id="sec-evt"><div class="card"><h2>Eventos</h2><table><thead><tr><th>ID</th><th>Up</th><th>Cat</th><th>Sev</th><th>Desc</th></tr></thead><tbody id="tbEvt"></tbody></table></div></section>
  <section class="sec" id="sec-alm">
    <div class="card">
      <h2>Alarme SW-520D (D23)</h2>
      <div class="grid2" id="bAlm"></div>
      <div class="row">
        <button class="ok" onclick="cmdAlarm('arm')">Ativar</button>
        <button class="warn" onclick="cmdAlarm('disarm')">Desarmar</button>
        <button class="err" onclick="cmdAlarm('mute')">Silenciar Buzzer</button>
        <button class="ok" onclick="cmdAlarm('unmute')">Reativar Buzzer</button>
        <button onclick="cmdAlarm('pattern',{pattern:0})">Padrão Ambulância</button>
        <button onclick="cmdAlarm('pattern',{pattern:1})">Padrão Regressiva</button>
        <button onclick="cmdAlarm('test',{type:'ambulance'})">Testar Ambulância</button>
        <button onclick="cmdAlarm('test',{type:'countdown'})">Testar Regressiva</button>
      </div>
    </div>
  </section>
  <section class="sec" id="sec-led">
    <div class="card">
      <h2>Controle Independente de LEDs</h2>
      <div class="row">
        <button onclick="cmdLed('green',0,180)">Verde Auto</button>
        <button onclick="cmdLed('green',1,220)">Verde ON</button>
        <button onclick="cmdLed('blue',0,220)">Azul Auto</button>
        <button onclick="cmdLed('blue',1,220)">Azul ON</button>
        <button onclick="cmdLed('red',0,255)">Vermelho Auto</button>
        <button onclick="cmdLed('red',6,255)">Vermelho Alarme</button>
      </div>
    </div>
  </section>
  <section class="sec" id="sec-aud">
    <div class="card">
      <h2>Controle de Áudio (Buzzer D14)</h2>
      <div class="row">
        <button onclick="cmdAlarm('test',{type:'short'})">Bip Curto</button>
        <button onclick="cmdAlarm('test',{type:'long'})">Bip Longo</button>
        <button onclick="cmdAlarm('test',{type:'ambulance'})">Teste Ambulância</button>
        <button onclick="cmdAlarm('test',{type:'countdown'})">Teste Regressiva</button>
        <button class="err" onclick="cmdAlarm('mute')">Silenciar</button>
        <button class="ok" onclick="cmdAlarm('unmute')">Reativar</button>
      </div>
    </div>
  </section>
  <section class="sec" id="sec-esp"><div class="card" id="bEsp"></div></section>
  <section class="sec" id="sec-net">
    <div class="card" id="bNet"></div>
    <div class="card">
      <h2>Configurar Wi-Fi STA</h2>
      <div class="row">
        <button class="pri" onclick="scanWifi()">Escanear Redes</button>
        <input type="text" id="wSsid" placeholder="SSID" />
        <input type="password" id="wPass" placeholder="Senha" />
        <button class="ok" onclick="connWifi()">Conectar e Salvar</button>
        <button class="warn" onclick="forgetWifi()">Esquecer</button>
      </div>
      <div class="row" id="scanBox"></div>
    </div>
  </section>
  <section class="sec" id="sec-loc"><div class="card" id="bLoc"></div></section>
  <section class="sec" id="sec-db">
    <div class="card">
      <h2>Banco de Dados (4.320 amostras = 12h @ 10s)</h2>
      <div class="grid2" id="bDb"></div>
      <div class="row">
        <button onclick="location.href='/api/export/json?limit=250'">Exportar JSON</button>
        <button onclick="location.href='/api/export/csv?limit=500'">Exportar CSV</button>
        <button class="err" onclick="clearDb()">Limpar Banco</button>
      </div>
    </div>
  </section>
  <section class="sec" id="sec-exp">
    <div class="card">
      <h2>Exportações</h2>
      <div class="row">
        <button class="pri" onclick="location.href='/api/export/json?limit=250'">Baixar JSON</button>
        <button class="pri" onclick="location.href='/api/export/csv?limit=500'">Baixar CSV</button>
      </div>
    </div>
  </section>
  <section class="sec" id="sec-cfg">
    <div class="card">
      <h2>Configurações</h2>
      <div class="grid2">
        <input type="text" id="cStation" placeholder="ID Estação" />
        <input type="number" id="cGas" placeholder="Limiar Gás PPM" value="800" />
        <input type="number" id="cTemp" placeholder="Temp Crítica °C" value="50" />
        <select id="cPriv"><option value="0">Público</option><option value="1">Demonstração</option><option value="2" selected>Técnico</option><option value="3">Administrativo</option></select>
      </div>
      <div class="row"><button class="ok" onclick="saveCfg()">Salvar</button></div>
    </div>
  </section>
  <section class="sec" id="sec-sec">
    <div class="card">
      <h2>Segurança</h2>
      <div class="row">
        <input type="password" id="pCur" placeholder="Senha atual" />
        <input type="password" id="pNew" placeholder="Nova senha (mín 8)" />
        <button class="warn" onclick="chgPass()">Alterar Senha</button>
        <button onclick="doLogout()">Sair</button>
      </div>
    </div>
  </section>
</div>
<div id="toast"></div>
<script>
let tok = sessionStorage.getItem('a3_tok') || '';
let lastTel = null;
function toast(m){const e=document.getElementById('toast');e.textContent=m;e.style.display='block';clearTimeout(window._tt);window._tt=setTimeout(()=>e.style.display='none',2800)}
function setAuth(){const p=document.getElementById('authPill');p.textContent=tok?'ADMIN':'VISITANTE';p.style.color=tok?'#10b981':'#94a3b8'}
async function doLogin(){const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({password:document.getElementById('loginPass').value})});const j=await r.json();if(j.ok){tok=j.token;sessionStorage.setItem('a3_tok',tok);setAuth();toast('Autenticado')}else toast(j.error||'Falha')}
async function doLogout(){await fetch('/api/auth/logout',{method:'POST',headers:{Authorization:'Bearer '+tok}});tok='';sessionStorage.removeItem('a3_tok');setAuth()}
async function pAuth(u,p){const h={'Content-Type':'application/x-www-form-urlencoded'};if(tok)h['Authorization']='Bearer '+tok;const r=await fetch(u,{method:'POST',headers:h,body:new URLSearchParams(p)});const j=await r.json();toast(j.message||j.error||'OK');poll()}
async function gAuth(u){const h={};if(tok)h['Authorization']='Bearer '+tok;return await (await fetch(u,{headers:h,cache:'no-store'})).json()}
function kv(a){return a.map(([k,v])=>`<div class="box"><span>${k}</span><strong>${v}</strong></div>`).join('')}
document.querySelectorAll('.tab').forEach(b=>b.onclick=()=>{document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));b.classList.add('active');document.querySelectorAll('.sec').forEach(s=>s.classList.remove('active'));document.getElementById('sec-'+b.dataset.t).classList.add('active');if(b.dataset.t==='est')loadStats();if(b.dataset.t==='serie')loadSerie()});
async function loadSerie(){const j=await gAuth('/api/series?limit=16');if(!Array.isArray(j.series))return;const h=kv(j.series.slice(-8).map(x=>[`#${x.seq} (${x.up}s)`,`${Number(x.t).toFixed(1)}°C | ${Number(x.h).toFixed(0)}% | Rs/R0 ${Number(x.mq_r).toFixed(2)}`]));document.getElementById('bDashList').innerHTML=h;document.getElementById('bSerie').innerHTML=h}
async function loadStats(){const v=document.getElementById('stVar').value,w=document.getElementById('stWin').value;const s=await gAuth(`/api/analytics?var=${v}&window=${w}`);if(!s.stats_avail){document.getElementById('bEst').innerHTML='<div class="box"><span>Aviso</span><strong>Amostras insuficientes</strong></div>';return}document.getElementById('bEst').innerHTML=kv([['Média',Number(s.mean).toFixed(2)],['Mediana',Number(s.median).toFixed(2)],['Mín / Máx',`${Number(s.min).toFixed(1)} / ${Number(s.max).toFixed(1)}`],['DP Amostral',Number(s.std_samp).toFixed(2)],['DP Populacional',Number(s.std_pop).toFixed(2)],['Q1 / Q3 / IIQ',`${Number(s.q1).toFixed(1)} / ${Number(s.q3).toFixed(1)} / ${Number(s.iqr).toFixed(1)}`],['Tendência',`${s.trend} (${Number(s.slope_min).toFixed(3)}/m)`],['Correlação T x U',`r=${Number(s.corr_tu_r).toFixed(2)} | ρ=${Number(s.corr_tu_rho).toFixed(2)}`]])}
function cmdAlarm(a,e={}){pAuth('/api/alarm',{action:a,...e})}
function cmdLed(led,mode,pwm){pAuth('/api/led',{led,mode,pwm})}
async function scanWifi(){const r=await gAuth('/api/wifi/scan');if(!r.ok)return toast(r.error||'Falha');document.getElementById('scanBox').innerHTML=(r.networks||[]).map(n=>`<button onclick="document.getElementById('wSsid').value='${n.ssid.replace(/'/g,"\\'")}'">${n.ssid} (${n.rssi}dBm)</button>`).join('')}
function connWifi(){pAuth('/api/wifi/connect',{ssid:document.getElementById('wSsid').value,password:document.getElementById('wPass').value})}
function forgetWifi(){pAuth('/api/wifi/forget',{ssid:document.getElementById('wSsid').value})}
async function clearDb(){if(!confirm('Limpar banco?'))return;pAuth('/api/storage/clear',{confirm:'YES'})}
function saveCfg(){pAuth('/api/config',{station_id:document.getElementById('cStation').value,gas_thresh:document.getElementById('cGas').value,temp_crit:document.getElementById('cTemp').value,privacy_mode:document.getElementById('cPriv').value})}
function chgPass(){pAuth('/api/config',{cur_pass:document.getElementById('pCur').value,new_pass:document.getElementById('pNew').value})}
async function poll(){try{const d=await(await fetch('/api/telemetry',{cache:'no-store'})).json();lastTel=d;document.getElementById('metaLine').textContent=`${d.station_id} • Sessão #${d.session_id} • ${d.datetime}`;document.getElementById('riskPill').textContent='RISCO: '+d.risk_name;document.getElementById('kT').textContent=Number(d.temperature).toFixed(1)+' °C';document.getElementById('kTs').textContent=`${d.dht_model} D4 • ${Number(d.temp_rate_min).toFixed(2)} °C/m`;document.getElementById('kH').textContent=Number(d.humidity).toFixed(1)+' %';document.getElementById('kM').textContent=Number(d.mq_ratio).toFixed(2);document.getElementById('kMs').textContent=`Est. exp.: ${Number(d.mq_ppm_est).toFixed(0)} (ADC ${d.mq_raw})`;document.getElementById('kD').textContent=Number(d.dew_point).toFixed(1)+' °C';document.getElementById('kDs').textContent='Sens.: '+Number(d.heat_index).toFixed(1)+' °C';document.getElementById('kMv').textContent=d.tilt_active?'ALARME 5s!':(d.tilt_logic?'LOW(1)':'HIGH(0)');document.getElementById('kCls').textContent=d.classifier;document.getElementById('kUp').textContent=d.uptime_sec+' s';document.getElementById('kHp').textContent='Heap: '+Math.round(d.free_heap/1024)+' KB';document.getElementById('kWf').textContent=d.sta_connected?'ONLINE':'AP LOCAL';document.getElementById('kSt').textContent=`${d.storage_used} / ${d.storage_cap}`;document.getElementById('bClima').innerHTML='<h2>Clima</h2><div class="grid2">'+kv([['Temp',Number(d.temperature).toFixed(2)+' °C'],['Umidade',Number(d.humidity).toFixed(2)+' %'],['Sensação Térmica',Number(d.heat_index).toFixed(2)+' °C'],['Ponto de Orvalho',Number(d.dew_point).toFixed(2)+' °C'],['Delta T-Orvalho',Number(d.dew_spread).toFixed(2)+' °C'],['Conforto',d.comfort_status]])+'</div>';document.getElementById('bAr').innerHTML='<h2>MQ-135 (Estimativa Experimental)</h2><div class="grid2">'+kv([['ADC',d.mq_raw],['Tensão D34',Number(d.mq_voltage).toFixed(3)+' V'],['Rs',Number(d.mq_rs_kohm).toFixed(2)+' kΩ'],['Rs/R0',Number(d.mq_ratio).toFixed(3)],['Estimativa Exp.',Number(d.mq_ppm_est).toFixed(1)],['Calibração',d.mq_cal_status]])+'</div>';document.getElementById('bEsp').innerHTML='<h2>Saúde ESP32</h2><div class="grid2">'+kv([['CPU',d.cpu_mhz+' MHz'],['Temp Interna CPU',Number(d.cpu_temp).toFixed(1)+' °C'],['Heap Livre',d.free_heap+' B'],['Mín Heap',d.min_free_heap+' B'],['LittleFS',`${d.fs_used_bytes}/${d.fs_total_bytes} B`],['Reset',d.reset_reason]])+'</div>';document.getElementById('bNet').innerHTML='<h2>Conectividade</h2><div class="grid2">'+kv([['STA',d.sta_connected?'SIM':'NÃO'],['SSID',d.wifi_ssid],['RSSI',d.wifi_rssi],['IP STA',d.local_ip],['IP AP',d.ap_ip],['Clientes AP',d.ap_clients]])+'</div>';document.getElementById('bLoc').innerHTML='<h2>Localização Aproximada</h2><div class="grid2">'+kv([['Local Estimado',d.location_place],['Cidade',d.location_city],['Coordenadas',d.location_coords],['Método / Precisão',`${d.location_method} (${d.location_accuracy})`],['Atualização',d.location_updated],['Estado',d.location_stale?'DESATUALIZADO':'ATUALIZADO']])+'</div>';document.getElementById('bAlm').innerHTML=kv([['Estado SW-520D',d.tilt_logic?'LOW(1)':'HIGH(0)'],['Janela 5s Ativa',d.tilt_active?'SIM':'NÃO'],['Armado',d.tilt_armed?'SIM':'NÃO'],['Padrão',d.tilt_pattern===1?'REGRESSIVA':'AMBULÂNCIA'],['Alterações',d.tilt_events],['Tempo Acum.',d.tilt_accum_sec+' s'],['Buzzer Mudo',d.buzzer_muted?'SIM':'NÃO']]);document.getElementById('bDb').innerHTML=kv([['Registros',`${d.storage_used} / ${d.storage_cap}`],['Válidas',d.storage_valid],['Inválidas',d.storage_invalid],['Exportações',d.storage_exports],['Limpezas',d.storage_clears]]);document.getElementById('tbEvt').innerHTML=(d.events||[]).map(e=>`<tr><td>#${e.id}</td><td>${e.up}s</td><td>${e.cat}</td><td>${e.sev}</td><td>${e.desc}</td></tr>`).join('');loadSerie()}catch(_){}}
setAuth();poll();setInterval(poll,4000);
</script>
</body>
</html>
)rawliteral";
  server.sendHeader("Cache-Control", "no-store");
  server.sendHeader("Connection", "close");
  server.send(200, "text/html; charset=utf-8", FPSTR(FULL_EMBEDDED_HTML));
}

static void handleApiLogin() {
  String ip = server.client().remoteIP().toString();
  if (isClientRateLimited(ip)) {
    sendJson(429, "{\"ok\":false,\"error\":\"Muitas tentativas. Aguarde 3 minutos.\"}");
    return;
  }
  String pass = server.arg("password");
  String token;
  if (attemptWebLogin(pass, ip, token)) {
    JsonDocument doc;
    doc["ok"] = true;
    doc["token"] = token;
    doc["ttl_sec"] = WEB_SESSION_TTL_MS / 1000UL;
    String out;
    serializeJson(doc, out);
    sendJson(200, out);
  } else {
    sendJson(401, "{\"ok\":false,\"error\":\"Senha administrativa invalida\"}");
  }
}

static void handleApiLogout() {
  String tok = extractBearerOrArgToken();
  revokeWebSession(tok);
  sendJson(200, "{\"ok\":true,\"message\":\"Sessao encerrada\"}");
}

static void handleApiTelemetry() {
  SystemHealth h = getSystemHealth();
  StorageDiagnostics sd = getStorageDiagnostics();
  EnvironmentalIndicators env = computeEnvironmentalIndicators(3600);
  Mq135Indicators mq = computeMq135Indicators(3600);
  TiltMonitorState tm = getTiltMonitorState();
  const GeoLocationData& g = getLocationData();

  JsonDocument doc;
  doc["station_id"]     = sysCfg.stationId;
  doc["firmware"]       = FIRMWARE_VERSION_STR;
  doc["session_id"]     = currentSessionId;
  doc["datetime"]       = formatCurrentDateTimeOrUptime();
  doc["sample_seq"]     = currentData.sample_seq;
  doc["unix_timestamp"] = currentData.unix_timestamp;
  doc["uptime_sec"]     = currentData.uptime_sec;

  doc["temperature"]    = currentData.temperature;
  doc["humidity"]       = currentData.humidity;
  doc["heat_index"]     = currentData.heat_index;
  doc["dew_point"]      = currentData.dew_point;
  doc["dew_spread"]     = env.dewSpreadC;
  doc["temp_rate_min"]  = currentData.temp_rate_minute;
  doc["comfort_status"] = env.comfortStatus;
  doc["condensation_risk"]= env.condensationRisk;

  doc["mq_raw"]         = currentData.mq135_raw;
  doc["mq_voltage"]     = currentData.mq135_voltage;
  doc["mq_rs_kohm"]     = currentData.mq135_rs_kohm;
  doc["mq_ratio"]       = currentData.mq135_ratio;
  doc["mq_ppm_est"]     = currentData.mq135_ppm_est;
  doc["mq_baseline"]    = mq.baselineRatio;
  doc["mq_dev_pct"]     = mq.deviationFromBaselinePct;
  doc["mq_cal_status"]  = mq.calibrationQuality;
  doc["mq_certified"]   = false;

  doc["mq2_raw"]        = currentData.mq2_raw;
  doc["mq2_voltage"]    = currentData.mq2_voltage;
  doc["mq2_rs_kohm"]    = currentData.mq2_rs_kohm;
  doc["mq2_ratio"]      = currentData.mq2_ratio;
  doc["mq2_ppm_est"]    = currentData.mq2_ppm_est;
  doc["mq2_cal"]        = sysCfg.mq2Calibrated;
  doc["servo_angle"]    = getServoAngle();
  doc["servo_pulse_us"] = getServoLastPulseUs();
  doc["servo_trim_us"]  = sysCfg.servoTrimUs;
  doc["servo_auto"]     = sysCfg.servoAutoAlertSweep;
  doc["ldr_raw"]        = currentData.ldr_raw;
  doc["ldr_voltage"]    = currentData.ldr_voltage;
  doc["ldr_pct"]        = currentData.ldr_pct;
  doc["ldr_lux_est"]    = currentData.ldr_lux_est;

  doc["tilt_active"]    = tm.active;
  doc["tilt_logic"]     = tm.rawLogicState;
  doc["tilt_events"]    = tm.eventCount;
  doc["tilt_repeated"]  = tm.repeatedEventCount;
  doc["tilt_accum_sec"] = tm.accumulatedDurationSec;
  doc["tilt_rem_ms"]    = tm.alarmRemainingMs;
  doc["tilt_pattern"]   = sysCfg.tiltAlarmPattern;
  doc["tilt_armed"]     = sysCfg.tiltAlarmArmed;
  doc["collection_beep"]= sysCfg.collectionBeepEnabled;
  doc["tilt_sound"]     = sysCfg.tiltSoundEnabled;
  doc["night_mute"]     = sysCfg.nightMuteEnabled;
  doc["buzzer_muted"]   = isBuzzerSilenced();

  doc["risk_level"]     = currentData.risk_level;
  doc["risk_name"]      = getRiskLevelName((RiskLevel)currentData.risk_level);
  doc["classifier"]     = AtalaiaModel::getStateName((ClassifierState)currentData.classifier_state);
  doc["data_quality"]   = currentData.data_quality;
  doc["dht_model"]      = getDhtTypeLabel();

  doc["cpu_mhz"]        = h.cpuFreqMHz;
  doc["cpu_temp"]       = h.cpuTemperature;
  doc["free_heap"]      = h.freeHeap;
  doc["min_free_heap"]  = h.minFreeHeap;
  doc["max_alloc_heap"] = h.maxAllocHeap;
  doc["heap_frag_pct"]  = h.heapFragmentation;
  doc["reset_reason"]   = h.resetReason;
  doc["boot_count"]     = h.bootCount;

  doc["storage_cap"]    = sd.capacityRecords;
  doc["storage_used"]   = sd.storedRecords;
  doc["storage_valid"]  = sd.validCount;
  doc["storage_invalid"]= sd.invalidCount;
  doc["storage_exports"]= sd.exportCount;
  doc["storage_clears"] = sd.clearCount;
  doc["fs_used_bytes"]  = h.fsUsedBytes;
  doc["fs_total_bytes"] = h.fsTotalBytes;

  doc["privacy_mode"]   = getPrivacyModeLabel(getPrivacyMode());
    const SaaSSyncStats& ss = getSaaSSyncStats();
  doc["saas_online"]    = ss.cloudOnline;
  doc["saas_sent"]      = ss.sentCount;
  doc["saas_fails"]     = ss.failCount;
  doc["saas_latency_ms"]= ss.lastLatencyMs;
  doc["saas_cmds"]      = ss.commandsExecuted;
  doc["saas_http_code"] = ss.lastHttpCode;
  doc["sta_connected"]  = h.staConnected;
  doc["ap_active"]      = h.apActive;
  doc["ap_clients"]     = h.apClientsCount;
  doc["wifi_rssi"]      = formatProtectedSsid(String(h.wifiRssi) + " dBm");
  doc["wifi_ssid"]      = formatProtectedSsid(WiFi.SSID());
  doc["local_ip"]       = formatProtectedIp(WiFi.localIP().toString());
  doc["ap_ip"]          = formatProtectedIp(WiFi.softAPIP().toString());
  doc["mac_addr"]       = formatProtectedMac(WiFi.macAddress());

  if (canExposeLocation() && g.hasValidFix) {
    doc["location_place"]   = g.placeName;
    doc["location_city"]    = g.city;
    doc["location_region"]  = g.region;
    doc["location_country"] = g.country;
    doc["location_coords"]  = String(g.latitude, 4) + ", " + String(g.longitude, 4);
    doc["location_stale"]   = g.isStale;
    doc["location_source"]  = g.source;
    doc["location_method"]  = g.method;
    doc["location_accuracy"]= g.accuracyLabel;
    doc["location_updated"] = g.lastUpdateText;
  } else {
    doc["location_place"]   = formatProtectedLocationName("");
    doc["location_city"]    = formatProtectedLocationName("");
    doc["location_coords"]  = formatProtectedCoords("", "");
    doc["location_stale"]   = g.isStale;
    doc["location_source"]  = "Protegido / Indisponivel";
    doc["location_method"]  = "IP Geolocation";
    doc["location_accuracy"]= "Aproximada";
    doc["location_updated"] = g.lastUpdateText;
  }

  JsonArray evArr = doc["events"].to<JsonArray>();
  StructuredEvent evs[12];
  int nEv = queryEvents(evs, 12, -1, 0);
  for (int i = 0; i < nEv; i++) {
    JsonObject eo = evArr.add<JsonObject>();
    eo["id"]   = evs[i].id;
    eo["up"]   = evs[i].uptimeSec;
    eo["cat"]  = getEventCategoryName((EventCategory)evs[i].category);
    eo["sev"]  = getEventSeverityName(evs[i].severity);
    eo["src"]  = evs[i].source;
    eo["desc"] = evs[i].description;
  }

  String out;
  serializeJson(doc, out);
  sendJson(200, out);
}

static void handleApiAnalytics() {
  uint32_t winSec = server.hasArg("window") ? (uint32_t)server.arg("window").toInt() : 3600U;
  int varIdx = server.hasArg("var") ? server.arg("var").toInt() : 0;
  AnalyticsVariable var = (AnalyticsVariable)constrain(varIdx, 0, 12);

  DescriptiveStats st = computeDescriptiveStats(var, winSec);
  TimeSeriesMetrics ts = computeTimeSeriesMetrics(var, winSec);
  AssociationMetrics assocTU = computeAssociation(VAR_TEMPERATURE, VAR_HUMIDITY, winSec);
  AssociationMetrics assocTG = computeAssociation(VAR_TEMPERATURE, VAR_MQ135_RATIO, winSec);
  AssociationMetrics assocUG = computeAssociation(VAR_HUMIDITY, VAR_MQ135_RATIO, winSec);

  JsonDocument doc;
  doc["window_sec"] = winSec;
  doc["var"]        = (int)var;
  doc["stats_avail"]= st.available;
  doc["mean"]       = st.mean;
  doc["median"]     = st.median;
  doc["min"]        = st.minVal;
  doc["max"]        = st.maxVal;
  doc["range"]      = st.rangeVal;
  doc["std_samp"]   = st.sampleStdDev;
  doc["std_pop"]    = st.popStdDev;
  doc["var_samp"]   = st.sampleVariance;
  doc["var_pop"]    = st.popVariance;
  doc["cv_pct"]     = st.coeffVariationPct;
  doc["q1"]         = st.q1;
  doc["q3"]         = st.q3;
  doc["iqr"]        = st.iqr;
  doc["p5"]         = st.p5;
  doc["p25"]        = st.p25;
  doc["p50"]        = st.p50;
  doc["p75"]        = st.p75;
  doc["p95"]        = st.p95;
  doc["skewness"]   = st.skewness;
  doc["kurtosis"]   = st.kurtosis;
  doc["se_mean"]    = st.stdErrorMean;
  doc["ci95_low"]   = st.ci95Lower;
  doc["ci95_high"]  = st.ci95Upper;

  doc["ts_avail"]   = ts.available;
  doc["trend"]      = ts.trendLabel;
  doc["slope_min"]  = ts.linearSlopePerMin;
  doc["ema"]        = ts.ema;
  doc["peaks"]      = ts.peaksCount;
  doc["valleys"]    = ts.valleysCount;
  doc["abrupt"]     = ts.abruptChangesCount;
  doc["anomalies"]  = ts.anomaliesCount;
  doc["stability"]  = ts.stabilityIndexPct;

  doc["corr_tu_r"]  = assocTU.available ? assocTU.pearsonR : 0.0f;
  doc["corr_tu_rho"]= assocTU.available ? assocTU.spearmanRho : 0.0f;
  doc["corr_tg_r"]  = assocTG.available ? assocTG.pearsonR : 0.0f;
  doc["corr_ug_r"]  = assocUG.available ? assocUG.pearsonR : 0.0f;

  String out;
  serializeJson(doc, out);
  sendJson(200, out);
}

static void handleApiSeries() {
  int maxPts = server.hasArg("limit") ? server.arg("limit").toInt() : 60;
  maxPts = constrain(maxPts, 1, 90);
  SensorData* buf = (SensorData*)malloc(sizeof(SensorData) * maxPts);
  int n = buf ? readRecentSamples(buf, maxPts) : 0;

  JsonDocument doc;
  JsonArray arr = doc["series"].to<JsonArray>();
  if (buf && n > 0) {
    for (int i = 0; i < n; i++) {
      JsonObject o = arr.add<JsonObject>();
      o["seq"]  = buf[i].sample_seq;
      o["up"]   = buf[i].uptime_sec;
      o["t"]    = buf[i].temperature;
      o["h"]    = buf[i].humidity;
      o["mq_r"] = buf[i].mq135_ratio;
      o["mq_e"] = buf[i].mq135_ppm_est;
      o["mq2_r"]= buf[i].mq2_ratio;
      o["mq2_e"]= buf[i].mq2_ppm_est;
      o["srv"]  = buf[i].servo_angle;
      o["ldr"]  = buf[i].ldr_pct;
      o["ldr_v"]= buf[i].ldr_voltage;
      o["dp"]   = buf[i].dew_point;
      o["hi"]   = buf[i].heat_index;
      o["tilt"] = buf[i].tilt_state;
      o["risk"] = buf[i].risk_level;
      o["rssi"] = buf[i].wifi_rssi;
      o["heap"] = buf[i].free_heap;
    }
  }
  if (buf) free(buf);

  String out;
  serializeJson(doc, out);
  sendJson(200, out);
}

static void handleApiExportJson() {
  int lim = server.hasArg("limit") ? server.arg("limit").toInt() : 250;
  uint32_t win = server.hasArg("window") ? (uint32_t)server.arg("window").toInt() : 0U;
  streamJsonExportToHttp(win, lim);
}

static void handleApiExportCsv() {
  int lim = server.hasArg("limit") ? server.arg("limit").toInt() : 500;
  uint32_t win = server.hasArg("window") ? (uint32_t)server.arg("window").toInt() : 0U;
  char sep = 0;
  if (server.hasArg("sep") && server.arg("sep").length() > 0) {
    sep = server.arg("sep")[0];
  }
  streamCsvExportToHttp(win, lim, sep);
}

static void handleApiStorageClear() {
  if (!requireAdminAuth()) return;
  if (server.arg("confirm") != "YES") {
    sendJson(400, "{\"ok\":false,\"error\":\"Confirmacao explicita (confirm=YES) obrigatoria para limpar o banco\"}");
    return;
  }
  bool ok = clearRingBufferStorage(true);
  sendJson(ok ? 200 : 500,
           ok ? "{\"ok\":true,\"message\":\"Banco de dados limpo\"}"
              : "{\"ok\":false,\"error\":\"Falha ao limpar banco\"}");
}

static void handleApiAlarmControl() {
  if (!requireAdminAuth()) return;
  String act = server.arg("action");
  if (act == "arm") {
    setTiltAlarmArmed(true);
    sendJson(200, "{\"ok\":true,\"message\":\"Alarme SW-520D armado\"}");
  } else if (act == "disarm") {
    setTiltAlarmArmed(false);
    sendJson(200, "{\"ok\":true,\"message\":\"Alarme SW-520D desarmado\"}");
  } else if (act == "mute") {
    silenceAllBuzzerNow();
    sendJson(200, "{\"ok\":true,\"message\":\"Buzzer silenciado\"}");
  } else if (act == "unmute") {
    clearTemporaryMute();
    setAlarmsAudioEnabled(true);
    setMasterSound(true);
    sendJson(200, "{\"ok\":true,\"message\":\"Buzzer reativado\"}");
  } else if (act == "pattern") {
    int p = server.arg("pattern").toInt();
    setTiltAlarmPattern((p == 1) ? TILT_PAT_COUNTDOWN : TILT_PAT_AMBULANCE);
    sendJson(200, "{\"ok\":true,\"message\":\"Padrao de inclinacao atualizado\"}");
  } else if (act == "test") {
    String t = server.arg("type");
    if (t == "ambulance") triggerAudioTest(SR_TEST_AMBULANCE, 3200);
    else if (t == "countdown") triggerAudioTest(SR_TEST_COUNTDOWN, 3800);
    else if (t == "gas") triggerAudioTest(SR_TEST_GAS, 2500);
    else if (t == "long") triggerAudioTest(SR_TEST_LONG_BEEP, 900);
    else triggerAudioTest(SR_TEST_SHORT_BEEP, 250);
    sendJson(200, "{\"ok\":true,\"message\":\"Teste de audio executado\"}");
  } else {
    sendJson(400, "{\"ok\":false,\"error\":\"Acao invalida\"}");
  }
}

static void handleApiLedControl() {
  if (!requireAdminAuth()) return;
  String led = server.arg("led");
  int mode = server.arg("mode").toInt();
  uint8_t pwm = (uint8_t)constrain(server.arg("pwm").toInt(), 0, 255);
  if (led == "green") {
    setLedGreenMode((LedGreenMode)mode, pwm, sysCfg.ledGreenBlinkMs);
  } else if (led == "blue") {
    setLedBlueMode((LedBlueMode)mode, pwm);
  } else if (led == "red") {
    setLedRedMode((LedRedMode)mode, pwm);
  } else {
    sendJson(400, "{\"ok\":false,\"error\":\"LED invalido\"}");
    return;
  }
  saveSystemConfig();
  sendJson(200, "{\"ok\":true,\"message\":\"LED atualizado\"}");
}

static void handleApiWifiScan() {
  if (!requireAdminAuth()) return;
  int n = startWifiScanBlocking();
  JsonDocument doc;
  doc["ok"] = true;
  doc["count"] = n;
  JsonArray arr = doc["networks"].to<JsonArray>();
  for (int i = 0; i < n; i++) {
    ScannedWifiNetwork net;
    if (getScannedNetwork(i, net)) {
      JsonObject o = arr.add<JsonObject>();
      o["ssid"] = net.ssid;
      o["rssi"] = net.rssi;
      o["ch"]   = net.channel;
      o["open"] = net.isOpen;
      o["auth"] = net.authLabel;
    }
  }
  String out;
  serializeJson(doc, out);
  sendJson(200, out);
}

static void handleApiWifiConnect() {
  if (!requireAdminAuth()) return;
  String ssid = sanitizeTextInput(server.arg("ssid"), 32);
  String pass = server.arg("password");
  if (ssid.length() == 0) {
    sendJson(400, "{\"ok\":false,\"error\":\"SSID obrigatorio\"}");
    return;
  }
  bool ok = connectToWifiNetwork(ssid, pass, true);
  sendJson(200, ok ? "{\"ok\":true,\"message\":\"Conectado com sucesso\"}"
                   : "{\"ok\":false,\"error\":\"Falha na conexao STA\"}");
}

static void handleApiWifiForget() {
  if (!requireAdminAuth()) return;
  String ssid = sanitizeTextInput(server.arg("ssid"), 32);
  bool ok = forgetWifiNetwork(ssid);
  sendJson(200, ok ? "{\"ok\":true,\"message\":\"Rede removida\"}"
                   : "{\"ok\":false,\"error\":\"Rede nao encontrada\"}");
}

static void handleApiConfigSave() {
  if (!requireAdminAuth()) return;
  if (server.hasArg("station_id")) {
    String st = sanitizeTextInput(server.arg("station_id"), 22);
    if (st.length() > 0) strlcpy(sysCfg.stationId, st.c_str(), sizeof(sysCfg.stationId));
  }
  if (server.hasArg("gas_thresh")) {
    float g = server.arg("gas_thresh").toFloat();
    if (g >= 50.0f && g <= 4900.0f) sysCfg.gasAlertThresholdPpm = g;
  }
  if (server.hasArg("temp_crit")) {
    float tc = server.arg("temp_crit").toFloat();
    if (tc >= 20.0f && tc <= 85.0f) sysCfg.tempCriticalC = tc;
  }
  if (server.hasArg("debounce_ms")) {
    uint32_t db = (uint32_t)server.arg("debounce_ms").toInt();
    if (db >= 10 && db <= 2000) sysCfg.tiltDebounceMs = db;
  }
  if (server.hasArg("stabilize_ms")) {
    uint32_t sb = (uint32_t)server.arg("stabilize_ms").toInt();
    if (sb >= 500 && sb <= 60000) sysCfg.tiltStabilizeMs = sb;
  }
  if (server.hasArg("tilt_armed")) {
    String ta = server.arg("tilt_armed");
    setTiltAlarmArmed(ta == "1" || ta == "true" || ta == "on");
  }
  if (server.hasArg("collection_beep")) {
    String cb = server.arg("collection_beep");
    setCollectionBeepEnabled(cb == "1" || cb == "true" || cb == "on");
  }
  if (server.hasArg("privacy_mode")) {
    int pm = server.arg("privacy_mode").toInt();
    setPrivacyMode((PrivacyMode)constrain(pm, 0, 3));
  }
  if (server.hasArg("csv_sep")) {
    String s = server.arg("csv_sep");
    if (s == "comma") sysCfg.csvSeparator = ',';
    else if (s == "tab") sysCfg.csvSeparator = '\t';
    else sysCfg.csvSeparator = ';';
  }
  if (server.hasArg("remote_ep")) {
    String ep = sanitizeTextInput(server.arg("remote_ep"), 120);
    strlcpy(sysCfg.remoteEndpoint, ep.c_str(), sizeof(sysCfg.remoteEndpoint));
    sysCfg.remoteTelemetryEnabled = (ep.length() > 0);
  }
  if (server.hasArg("new_pass") && server.hasArg("cur_pass")) {
    updateAdminPassword(server.arg("cur_pass"), server.arg("new_pass"));
  }
  if (server.hasArg("saas_ep") && server.hasArg("saas_key")) {
    updateSaasCredentials(server.arg("saas_ep"), server.arg("saas_key"));
  }

  saveSystemConfig();
  sendJson(200, "{\"ok\":true,\"message\":\"Configuracoes salvas\"}");
}

void initWebInterface() {
  server.on("/", HTTP_GET, handleRoot);
  server.on("/index.html", HTTP_GET, handleRoot);
  server.on("/style.css", HTTP_GET, []() {
    if (!serveStaticAsset("/style.css")) {
      server.sendHeader("Connection", "close");
      server.send(404, "text/plain; charset=utf-8", "style.css nao encontrado no LittleFS");
    }
  });
  server.on("/styles.css", HTTP_GET, []() {
    if (!serveStaticAsset("/style.css")) {
      server.sendHeader("Connection", "close");
      server.send(404, "text/plain; charset=utf-8", "style.css nao encontrado no LittleFS");
    }
  });
  server.on("/app.js", HTTP_GET, []() {
    if (!serveStaticAsset("/app.js")) {
      server.sendHeader("Connection", "close");
      server.send(404, "text/plain; charset=utf-8", "app.js nao encontrado no LittleFS");
    }
  });

  server.on("/api/auth/login", HTTP_POST, handleApiLogin);
  server.on("/api/auth/logout", HTTP_POST, handleApiLogout);
  server.on("/api/fast", HTTP_GET, []() {
    String j = "{";
    j += "\"uptime_ms\":" + String(millis()) + ",";
    j += "\"temperature\":" + String(currentData.temperature, 2) + ",";
    j += "\"humidity\":" + String(currentData.humidity, 2) + ",";
    j += "\"dew_point\":" + String(currentData.dew_point, 2) + ",";
    j += "\"mq_raw\":" + String(currentData.mq135_raw) + ",";
    j += "\"mq_voltage\":" + String(currentData.mq135_voltage, 3) + ",";
    j += "\"mq_ratio\":" + String(currentData.mq135_ratio, 3) + ",";
    j += "\"mq_ppm_est\":" + String(currentData.mq135_ppm_est, 1) + ",";
    j += "\"mq2_raw\":" + String(currentData.mq2_raw) + ",";
    j += "\"mq2_voltage\":" + String(currentData.mq2_voltage, 3) + ",";
    j += "\"mq2_ratio\":" + String(currentData.mq2_ratio, 3) + ",";
    j += "\"mq2_ppm_est\":" + String(currentData.mq2_ppm_est, 1) + ",";
    j += "\"ldr_raw\":" + String(currentData.ldr_raw) + ",";
    j += "\"ldr_voltage\":" + String(currentData.ldr_voltage, 3) + ",";
    j += "\"ldr_pct\":" + String(currentData.ldr_pct, 1) + ",";
    j += "\"ldr_lux_est\":" + String(currentData.ldr_lux_est, 1) + ",";
    j += "\"tilt_active\":" + String(currentData.tilt_state) + ",";
    j += "\"servo_angle\":" + String(getServoAngle()) + ",";
    j += "\"free_heap\":" + String(ESP.getFreeHeap()) + ",";
    j += "\"risk_name\":\"" + String(getRiskLevelName((RiskLevel)currentData.risk_level)) + "\"";
    j += "}";
    sendJson(200, j);
  });
  server.on("/api/telemetry", HTTP_GET, handleApiTelemetry);
  server.on("/api/analytics", HTTP_GET, handleApiAnalytics);
  server.on("/api/series", HTTP_GET, handleApiSeries);
  server.on("/api/export/json", HTTP_GET, handleApiExportJson);
  server.on("/api/export/csv", HTTP_GET, handleApiExportCsv);
  server.on("/api/storage/clear", HTTP_POST, handleApiStorageClear);
  server.on("/api/alarm", HTTP_POST, handleApiAlarmControl);
  server.on("/api/led", HTTP_POST, handleApiLedControl);
  server.on("/api/servo", HTTP_POST, []() {
    if (!requireAdminAuth()) return;
    if (server.arg("sweep") == "1") {
      triggerServoSweepTest(3200);
      sendJson(200, "{\"ok\":true,\"message\":\"Varredura Servo SG90 (D13) iniciada\"}");
      return;
    }
    if (server.hasArg("auto_alert")) {
      bool en = (server.arg("auto_alert") == "1" || server.arg("auto_alert") == "true");
      setServoAutoAlertEnabled(en);
      saveSystemConfig();
      sendJson(200, "{\"ok\":true,\"message\":\"Modo automatico SG90 atualizado\"}");
      return;
    }
    if (server.hasArg("trim_us")) {
      setServoTrimUs((int16_t)server.arg("trim_us").toInt());
      saveSystemConfig();
      sendJson(200, "{\"ok\":true,\"message\":\"Trim Servo SG90 (D13) atualizado\"}");
      return;
    }
    uint8_t ang = (uint8_t)constrain(server.arg("angle").toInt(), 0, 180);
    sysCfg.servoDefaultAngle = ang;
    setServoAngle(ang, true);
    saveSystemConfig();
    sendJson(200, "{\"ok\":true,\"message\":\"Servo SG90 posicionado em " + String(ang) + " graus\"}");
  });
  server.on("/api/wifi/scan", HTTP_GET, handleApiWifiScan);
  server.on("/api/wifi/connect", HTTP_POST, handleApiWifiConnect);
  server.on("/api/wifi/forget", HTTP_POST, handleApiWifiForget);
  server.on("/api/config", HTTP_POST, handleApiConfigSave);

  auto portalOk = []() {
    server.sendHeader("Connection", "close");
    server.send(204, "text/plain; charset=utf-8", "");
  };
  server.on("/generate_204", HTTP_GET, portalOk);
  server.on("/hotspot-detect.html", HTTP_GET, handleRoot);
  server.on("/fwlink", HTTP_GET, handleRoot);

  server.onNotFound([]() {
    String uri = server.uri();
    if (!serveStaticAsset(uri)) {
      handleRoot();
    }
  });

  server.begin();
  logSystemEvent(EVT_SYSTEM, 0,
                 "Servidor HTTP embarcado iniciado na porta 80.",
                 "WEB");
}

void handleWebInterfaceNonBlocking() {
  server.handleClient();
}
