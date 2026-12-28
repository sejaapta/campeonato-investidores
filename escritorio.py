"""Desenha o prédio do campeonato em um único arquivo HTML, sem usar a internet."""

import json
import time

MODELO = r"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Campeonato dos investidores</title>
<style>
:root{color-scheme:light;--ceu:#cfdcf2;--papel:#fff;--tinta:#1c2733;--tinta2:#55626f;--linha:#d5dce4;--predio:#17404b;--laje:#0f2d36;--lampada:#ffd166;--serie:#257de0;--outros:#b9c2cc;--bom:#0b6b3a;--ruim:#a62f2b}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--ceu:#141d33;--papel:#1b2540;--tinta:#eef2f8;--tinta2:#a9b5c6;--linha:#33405f;--predio:#1d4d5a;--laje:#0c262e;--serie:#5aa5f5;--outros:#52607d;--bom:#6fdc9f;--ruim:#ff9e93}}
*{box-sizing:border-box}body{margin:0;background:var(--ceu);color:var(--tinta);font:16px/1.5 "Segoe UI",system-ui,sans-serif}
h1,h2,h3,.placa,.aba{font-family:Bahnschrift,"DIN Alternate","Arial Narrow",sans-serif}
main{max-width:1180px;margin:0 auto;padding:36px 24px 72px}h1{font-size:40px;line-height:1.05;margin:0 0 6px;font-weight:600}h2{font-size:24px;margin:0 0 4px;font-weight:600}h3{font-size:17px;margin:18px 0 4px;font-weight:600}
p{margin:0 0 10px;max-width:68ch}.leve{color:var(--tinta2)}button{font:inherit;color:inherit;cursor:pointer}:focus-visible{outline:3px solid var(--serie);outline-offset:2px}
.abas{display:flex;gap:4px;margin:20px 0 0;flex-wrap:wrap}.aba{border:0;background:none;padding:8px 14px;font-size:17px;border-bottom:3px solid transparent;color:var(--tinta2)}.aba[aria-selected=true]{color:var(--tinta);border-color:var(--tinta)}
.aviso{background:var(--papel);border-left:6px solid var(--lampada);padding:12px 16px;margin:18px 0 0;max-width:none}.aviso.grave{border-color:var(--ruim)}
.vivo{display:flex;align-items:center;gap:12px;background:var(--laje);color:#fff;padding:12px 16px;margin:18px 0 0;font-size:17px;flex-wrap:wrap}.vivo i{width:12px;height:12px;border-radius:50%;background:#ff5a4d}.vivo.parado i{background:#9fb0bb}.vivo b{font-family:Bahnschrift,"DIN Alternate",sans-serif;font-weight:600}
@media (prefers-reduced-motion:no-preference){.vivo:not(.parado) i{animation:pisca 1.6s ease-in-out infinite}@keyframes pisca{50%{opacity:.25}}}
.fatos{list-style:none;margin:0;padding:0;max-height:460px;overflow-y:auto}.fatos li{display:grid;grid-template-columns:52px 1fr auto;gap:0 14px;padding:9px 0;border-top:1px solid var(--linha)}.fatos time{color:var(--tinta2);font-variant-numeric:tabular-nums}.fatos small{grid-column:2/-1;color:var(--tinta2);font-size:14px}
.cena{display:grid;grid-template-columns:minmax(0,1.65fr) minmax(300px,1fr);gap:32px;margin-top:26px;align-items:start}
.predio{background:var(--predio);padding:12px 12px 0;position:relative}.predio:before{content:"";display:block;height:16px;margin:-28px 34% 12px;background:var(--predio)}
.salas{display:grid;grid-template-columns:1fr 1fr;gap:0 12px}.sala{border:0;padding:0;background:none;text-align:left;display:block;width:100%}.sala svg{display:block;width:100%;height:auto}
.placa{background:var(--laje);color:#fff;display:grid;grid-template-columns:auto 1fr auto;gap:0 10px;align-items:baseline;padding:7px 10px 9px;margin-bottom:12px;font-size:17px}.placa b{font-weight:600}.placa .pos{color:var(--lampada)}.placa .ret{font-variant-numeric:tabular-nums}
.placa .ret.mais{color:#8fe3b0}.placa .ret.menos{color:#ffb8ad}.sala[aria-pressed=true] .placa{background:var(--lampada);color:#1c2733}.sala[aria-pressed=true] .placa *{color:#1c2733}
.terreo{background:var(--laje);margin:0 -12px;height:14px}
.ficha{background:var(--papel);padding:22px 24px}.ficha dl{display:grid;grid-template-columns:auto 1fr;gap:4px 16px;margin:12px 0;font-size:15px}.ficha dt{color:var(--tinta2)}.ficha dd{margin:0;text-align:right;font-variant-numeric:tabular-nums}
.ficha ul{list-style:none;margin:0;padding:0;font-size:14px}.ficha li{padding:7px 0;border-top:1px solid var(--linha);display:grid;grid-template-columns:1fr auto;gap:0 12px}.ficha li span:last-child:nth-child(3){grid-column:1/-1;color:var(--tinta2)}
.bom{color:var(--bom)}.ruim{color:var(--ruim)}section{margin-top:56px}.folha{background:var(--papel);padding:22px 24px}.gerente p{font-size:17px}
.rolar{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}th,td{padding:8px 9px;text-align:right;border-bottom:1px solid var(--linha);white-space:nowrap}th{color:var(--tinta2);font-weight:600}th:first-child,td:first-child{text-align:left;position:sticky;left:0;background:var(--papel)}
td.venceu{background:var(--lampada);color:#1c2733;font-weight:700}tr.indice td{color:var(--tinta2)}
#grafico svg{display:block;width:100%;height:auto;overflow:visible}#grafico text{fill:var(--tinta2);font-size:12px}#dica{position:fixed;pointer-events:none;background:var(--tinta);color:var(--papel);padding:8px 12px;font-size:13px;display:none;z-index:9;white-space:pre;line-height:1.45}
.regras{display:grid;grid-template-columns:1fr 1fr;gap:8px 40px}
@media (max-width:860px){main{padding:24px 14px 56px}h1{font-size:32px}.cena{grid-template-columns:minmax(0,1fr)}.regras{grid-template-columns:1fr}.predio{padding:8px 8px 0}.predio:before{margin:-24px 34% 8px}.salas{gap:0 8px}.placa{font-size:14px;grid-template-columns:auto 1fr;padding:6px 8px 8px;gap:0 6px}.placa .ret{grid-column:2}.terreo{margin:0 -8px}.ficha,.folha{padding:18px 16px}}
</style></head><body><main>
<h1>Campeonato dos investidores</h1><p class="leve" id="sub"></p><div class="abas" role="tablist" id="abas"></div><div id="vivo"></div><div id="avisos"></div>
<div class="cena"><div class="predio"><div class="salas" id="salas"></div><div class="terreo"></div></div><aside class="ficha" id="ficha" aria-live="polite"></aside></div>
<section id="hoje" hidden><div class="folha"><h2>Hoje no pregão</h2><div id="proximas"></div><ul class="fatos" id="fatos"></ul></div></section>
<section class="gerente"><h2>Recado do gerente</h2><div id="recado"></div></section>
<section id="corrida"><div class="folha"><h2>A corrida</h2><p class="leve">Saldo de cada um, em dólares fictícios. Clique em uma sala para destacar o investidor.</p><div id="grafico"></div></div></section>
<section id="semanal"><div class="folha"><h2>Placar por semana</h2><p class="leve">★ marca quem mais lucrou na semana. Sem estrela, ninguém ganhou pelo menos 0,1%.</p><div class="rolar"><table id="semanas"></table></div></div></section>
<section id="final"><div class="folha"><h2>Quem merece continuar no teste</h2><p class="leve">Ganhar a temporada não basta: é preciso cumprir os cinco itens. O prêmio é seguir para outra temporada, sempre com dinheiro fictício.</p><div class="rolar"><table id="criterios"></table></div></div></section>
<section><h2>As regras</h2><div class="regras">
<p>Todos começam com US$ 25 fictícios. Vence quem tiver mais lucro depois das taxas, não quem acertar mais vezes.</p>
<p>Todos olham o mercado a cada 5 minutos. A temporada tem 8 semanas, em 2 turnos de 4, com preços que ninguém conhecia quando as regras foram escritas.</p>
<p>O humor só reduz o risco. Com 2 perdas seguidas ou 5% abaixo do pico, o investidor entra em alerta e arrisca metade. Com 3 perdas seguidas, descansa até o fim do pregão seguinte.</p>
<p>Quem cai 20% sai da temporada. As regras são fixas e ainda não usam IA para decidir.</p>
</div><p class="leve" style="margin-top:14px">Projeto educativo, sem dinheiro real e sem ligação com corretora. Não é recomendação de investimento.</p></section>
</main><div id="dica"></div>
<script>
const virg=s=>s.replace(/(\d)\.(\d)/g,"$1,$2"),D=__DADOS__,$=i=>document.getElementById(i),pct=v=>v==null?"–":(v>=.0005?"+":v<=-.0005?"−":"")+Math.abs(v*100).toFixed(1).replace(".",",")+"%",usd=c=>"US$ "+(c/100).toFixed(2).replace(".",","),dm=d=>d.slice(8)+"/"+d.slice(5,7),dma=d=>dm(d)+"/"+d.slice(0,4),cor=v=>v>=.0005?"bom":v<=-.0005?"ruim":"";
const G={ // aparência de cada investidor
"Performance":{parede:"#e9b8a6",roupa:"#c8372d",cabelo:"#2b1c14",fala:"Mais rápido!"},
"Atencioso":{parede:"#c9d8b6",roupa:"#4d7a3a",cabelo:"#7a4a22",fala:"Li tudo hoje"},
"Conservador":{parede:"#b9c7da",roupa:"#2c3e63",cabelo:"#8c8f94",fala:"Metade em caixa"},
"Preguiçoso":{parede:"#e6d3a8",roupa:"#d98a1f",cabelo:"#4b3323",fala:"Semana que vem…"},
"Disciplinado":{parede:"#bcd9d6",roupa:"#1d7f7a",cabelo:"#15181c",fala:"Só sigo a regra"},
"Do contra":{parede:"#d3c0e0",roupa:"#6b3fa0",cabelo:"#a3482a",fala:"Caiu? Compro!"},
"Cético":{parede:"#cfcfcb",roupa:"#4a4f55",cabelo:"#d3b06a",fala:"Duvido"},
"Ansioso":{parede:"#f0c3d0",roupa:"#d23c77",cabelo:"#3b2417",fala:"E agora? E agora?"},
"Rompedor":{parede:"#e8c3a0",roupa:"#b5532a",cabelo:"#1f1a17",fala:"Rompeu, entrei!"},
"Relâmpago":{parede:"#f2df9b",roupa:"#e0a800",cabelo:"#5a3a1e",fala:"Já voltei"},
"Elástico":{parede:"#c6e0c4",roupa:"#2f8f5b",cabelo:"#8a4b2a",fala:"Vai voltar…"},
"Madrugador":{parede:"#f3cdb0",roupa:"#e2703a",cabelo:"#2a2a2a",fala:"Bom dia!"},
"Paciente":{parede:"#c9d3e6",roupa:"#5673a8",cabelo:"#9a9a9a",fala:"Ainda não…"},
"Coruja":{parede:"#a9b0d6",roupa:"#3b3f7a",cabelo:"#6b5a4a",fala:"Boa noite"},
"Caça-campeãs":{parede:"#e3cfa5",roupa:"#8a6a14",cabelo:"#3a2416",fala:"Só as melhores"},
"Tranquilo":{parede:"#c3ddd9",roupa:"#5fa39a",cabelo:"#caa46a",fala:"Sem pressa"},
"Meteorologista":{parede:"#bcd7ea",roupa:"#2b7bb0",cabelo:"#40302a",fala:"Vai abrir sol?"},
"Assalariado":{parede:"#d6d2c4",roupa:"#6d6a5c",cabelo:"#26201c",fala:"Caiu o salário!"},
"Maria vai":{parede:"#ecc6dc",roupa:"#b0408a",cabelo:"#7a3b1c",fala:"Todo mundo comprou"},
"Conselheiro":{parede:"#d2c8b8",roupa:"#5b4636",cabelo:"#e6e6e6",fala:"Vamos votar"}};
const HUMOR={normal:"Normal",alerta:"Em alerta: arrisca metade",descanso:"De descanso: não compra",fora:"Fora da temporada"};
function objetos(n){return{
"Performance":`<path d="M236 60v-14l8 6 6-10 6 10 8-6v14z" fill="#f4c542"/><rect x="230" y="60" width="40" height="4" fill="#7b4a36"/>`,
"Atencioso":`<g fill="#fff" stroke="#8aa074"><rect x="230" y="26" width="18" height="24"/><rect x="252" y="32" width="18" height="24"/></g><path d="M233 32h12M233 37h12M233 42h8M255 38h12M255 43h12" stroke="#8aa074" stroke-width="2"/>`,
"Conservador":`<rect x="232" y="28" width="36" height="34" fill="#6f7f97"/><circle cx="250" cy="45" r="9" fill="#d8dfe9"/><path d="M250 38v14M243 45h14" stroke="#4b5a72" stroke-width="2"/>`,
"Preguiçoso":`<rect x="230" y="30" width="40" height="28" fill="#8fc1d6"/><circle cx="260" cy="38" r="5" fill="#ffd166"/><path d="M230 58q10-12 20-4t20-2v6z" fill="#3f8a5a"/>`,
"Disciplinado":`<rect x="232" y="24" width="36" height="38" fill="#fff"/><path d="M237 33l3 3 5-6M237 44l3 3 5-6M237 55l3 3 5-6" fill="none" stroke="#1d7f7a" stroke-width="2"/><path d="M249 34h14M249 45h14M249 56h14" stroke="#b9c2cc" stroke-width="2"/>`,
"Do contra":`<g transform="rotate(180 250 44)"><rect x="231" y="28" width="38" height="32" fill="#fff" stroke="#6b3fa0" stroke-width="2"/><path d="M235 54l9-9 7 5 12-16" fill="none" stroke="#6b3fa0" stroke-width="2.5"/></g>`,
"Cético":`<text x="250" y="62" text-anchor="middle" font-size="44" font-weight="700" fill="#8d8f8c" font-family="Bahnschrift,sans-serif">?</text>`,
"Rompedor":`<path d="M232 52h36" stroke="#b5532a" stroke-width="3"/><path d="M236 62l10-6 8 2 10-28" fill="none" stroke="#1c2733" stroke-width="2.5"/>`,
"Relâmpago":`<path d="M254 24l-14 22h9l-5 18 16-24h-9z" fill="#e0a800"/>`,
"Elástico":`<path d="M234 30q8 8 0 16t0 16M250 30q8 8 0 16t0 16M266 30q8 8 0 16t0 16" fill="none" stroke="#2f8f5b" stroke-width="3"/>`,
"Madrugador":`<path d="M232 60a18 18 0 0 1 36 0z" fill="#f4a63a"/><path d="M250 34v-8M233 42l-6-6M267 42l6-6" stroke="#f4a63a" stroke-width="3"/>`,
"Paciente":`<circle cx="250" cy="44" r="17" fill="#fff" stroke="#5673a8" stroke-width="3"/><path d="M250 33v11l8 5" fill="none" stroke="#1c2733" stroke-width="2.5"/>`,
"Coruja":`<path d="M258 26a17 17 0 1 0 8 30a14 14 0 0 1-8-30z" fill="#fff3c4"/>`,
"Caça-campeãs":`<path d="M240 28h20v10q0 12-10 12t-10-12z" fill="#e0a800"/><path d="M250 50v8M242 61h16" stroke="#e0a800" stroke-width="4"/>`,
"Tranquilo":`<path d="M244 62h12l3-14h-18z" fill="#b5764a"/><path d="M250 48q-14-4-12-18 12 2 12 18 0-16 12-18 2 14-12 18" fill="#3f8a5a"/>`,
"Meteorologista":`<circle cx="258" cy="36" r="9" fill="#f4c542"/><path d="M234 56a8 8 0 0 1 3-15 11 11 0 0 1 21 3 7 7 0 0 1 1 12z" fill="#fff"/>`,
"Assalariado":`<rect x="232" y="28" width="36" height="34" fill="#fff"/><rect x="232" y="28" width="36" height="9" fill="#b3363a"/><text x="250" y="57" text-anchor="middle" font-size="17" font-weight="700" fill="#1c2733">30</text>`,
"Maria vai":`<g fill="#b0408a"><circle cx="238" cy="42" r="5"/><circle cx="250" cy="42" r="5"/><circle cx="262" cy="42" r="5"/><path d="M230 60q8-16 16 0zM242 60q8-16 16 0zM254 60q8-16 16 0z"/></g>`,
"Conselheiro":`<g fill="none" stroke="#5b4636" stroke-width="2.5"><path d="M250 28v32M240 61h20M234 34h32"/><path d="M234 34l-5 12h10zM266 34l-5 12h10z" fill="#d9c08a"/></g>`,
"Ansioso":[0,16,32].map(x=>`<path d="M${70+x} 101h10v9q-5 4-10 0z" fill="#fff"/><path d="M${80+x} 103q5 2 0 5" fill="none" stroke="#fff" stroke-width="2"/>`).join("")}[n]||""}
function pessoa(n,h,g){if(h==="fora")return`<rect x="106" y="84" width="46" height="26" fill="#b98a5a"/><path d="M106 84l8-8h46l-8 8z" fill="#d2a676"/><path d="M129 84v26" stroke="#94683d" stroke-width="3"/>`;
const dorme=h==="descanso",y=dorme?16:0,olhos=dorme||n==="Preguiçoso"?`<path d="M119 ${66}h8M135 ${66}h8" stroke="#1c2733" stroke-width="2.4" stroke-linecap="round"/>`:n==="Ansioso"?`<circle cx="123" cy="65" r="5" fill="#fff"/><circle cx="139" cy="65" r="5" fill="#fff"/><circle cx="123" cy="65" r="2.2" fill="#1c2733"/><circle cx="139" cy="65" r="2.2" fill="#1c2733"/>`:`<circle cx="123" cy="66" r="2.6" fill="#1c2733"/><circle cx="139" cy="66" r="2.6" fill="#1c2733"/>`;
const sobr=n==="Cético"?`<path d="M118 61l9 0M134 56l10 2" stroke="${g.cabelo}" stroke-width="2.6"/>`:h==="alerta"?`<path d="M118 58l9 3M144 58l-9 3" stroke="${g.cabelo}" stroke-width="2.4"/>`:"";
const boca=h==="alerta"?`<path d="M125 78q6-5 12 0" fill="none" stroke="#1c2733" stroke-width="2.2"/>`:dorme?`<circle cx="131" cy="77" r="2.6" fill="#1c2733"/>`:`<path d="M124 75q7 6 14 0" fill="none" stroke="#1c2733" stroke-width="2.2"/>`;
const cabelo={"Do contra":`<path d="M112 58q19-26 38 0l12 1v5h-50z" fill="${g.roupa}"/>`,"Ansioso":`<path d="M111 60l2-16 6 7 4-12 7 9 8-10 3 12 8-5 2 15q-20-12-40 0z" fill="${g.cabelo}"/>`,"Performance":`<path d="M111 60q0-20 20-21 20 0 20 21-8-9-20-9t-20 9z" fill="${g.cabelo}"/><path d="M110 62q0-26 21-26t21 26" fill="none" stroke="#1c2733" stroke-width="3"/><rect x="106" y="60" width="8" height="13" rx="3" fill="#1c2733"/>`}[n]||`<path d="M111 62q-2-23 20-23t20 23q-6-12-20-12t-20 12z" fill="${g.cabelo}"/>`;
const extra={"Conservador":`<g fill="none" stroke="#1c2733" stroke-width="1.8"><circle cx="123" cy="66" r="6.5"/><circle cx="139" cy="66" r="6.5"/><path d="M129.500 66h3"/></g>`,"Atencioso":`<g fill="none" stroke="#1c2733" stroke-width="1.8"><rect x="116" y="60" width="13" height="11"/><rect x="133" y="60" width="13" height="11"/></g>`}[n]||"";
return`<g transform="translate(0 ${y})"><path d="M98 118q2-30 33-30t33 30z" fill="${g.roupa}"/>${n==="Conservador"?'<path d="M131 89l-5 6 5 20 5-20z" fill="#b3363a"/>':""}<circle cx="131" cy="66" r="20" fill="#e9bd98"/>${cabelo}${olhos}${sobr}${extra}${boca}</g>${dorme?'<text x="160" y="58" font-size="15" font-weight="700" fill="#fff">zzz</text>':""}`}
function sala(p){const g=G[p.nome],h=p.humor,c=p.curva||[2500,2500],mi=Math.min(...c,2450),ma=Math.max(...c,2550),k=c.map((v,i)=>(i?"L":"M")+(187+i/Math.max(1,c.length-1)*46).toFixed(1)+" "+(103-(v-mi)/(ma-mi)*22).toFixed(1)).join("");
const luz={normal:"",alerta:'<rect width="300" height="150" fill="#e07b00" opacity=".22"/>',descanso:'<rect width="300" height="150" fill="#0a1a33" opacity=".5"/>',fora:'<rect width="300" height="150" fill="#0a1a33" opacity=".62"/>'}[h];
const fala=h==="normal"&&(p.posicao===1||p.sel)?g.fala:h==="alerta"?"Vou com calma":"";
return`<svg viewBox="0 0 300 150" aria-hidden="true"><rect width="300" height="150" fill="${g.parede}"/><rect y="128" width="300" height="22" fill="#8b6b4e"/><rect x="16" y="20" width="62" height="58" fill="#26375c"/><path d="M16 78V56h10v-12h12v18h8V38h12v24h8V50h12v28z" fill="#3e5588"/><path d="M47 20v58M16 49h62" stroke="#f3efe6" stroke-width="3"/><rect x="16" y="20" width="62" height="58" fill="none" stroke="#f3efe6" stroke-width="4"/>${objetos(p.nome).includes("101h10")?"":objetos(p.nome)}${pessoa(p.nome,h,g)}<rect x="56" y="110" width="200" height="8" fill="#5d4330"/><path d="M66 118v26M246 118v26" stroke="#5d4330" stroke-width="6"/>${p.nome==="Ansioso"?objetos(p.nome):""}<rect x="180" y="74" width="60" height="34" rx="2" fill="#10181f"/>${h==="fora"?"":`<path d="${k}" fill="none" stroke="#7fe0ff" stroke-width="2"/>`}<path d="M206 108h8v3h-8z" fill="#10181f"/>${luz}${h==="fora"?'<g><rect x="104" y="30" width="60" height="24" fill="#fff"/><text x="134" y="47" text-anchor="middle" font-size="15" font-weight="700" fill="#1c2733">Vaga</text></g>':""}${fala?`<g><rect x="${131-fala.length*3.7-8}" y="7" width="${fala.length*7.4+16}" height="22" rx="11" fill="#fff"/><text x="131" y="23" text-anchor="middle" font-size="13.500" fill="#1c2733" font-family="Segoe UI,sans-serif">${fala}</text></g>`:""}</svg>`}
let T,sel;const dica=$("dica");
function abrir(i){T=D.temporadas[i];if(!T.investidores.some(p=>p.nome===sel))sel=T.investidores[0].nome;if(abrir.antes!==i){sel=T.investidores[0].nome;abrir.antes=i}
const n=T.dias.length;[...$("abas").children].forEach((b,k)=>b.setAttribute("aria-selected",k===i));
$("sub").textContent=T.treino?`Pré-temporada: ${n} pregões passados, de ${dma(T.dias[0])} a ${dma(T.dias.at(-1))}. Serve de treino e não vale título.`:n?`${T.titulo}: semana ${T.semanas.at(-1).numero} de ${T.semanas_no_total}, com preços até ${dma(T.dias.at(-1))}.`:`${T.titulo}: começa em ${dma(T.inicio)} e vai até ${dma(T.fim)}.`;
const av=[],vem=D.temporadas.filter(t=>!t.treino&&!t.dias.length);if(T.treino&&vem.length)av.push(["",`${vem.map(t=>t.titulo).join(" e ")}: começa em ${dma(vem[0].inicio)} e vai até ${dma(vem[0].fim)}. As regras já estão registradas.`]);
if(T.regras_mudaram)av.push(["grave","As regras foram alteradas depois do registro. O resultado desta temporada não vale mais."]);if(T.precos_mudaram.length)av.push(["","A fonte corrigiu preços de semanas já encerradas: "+T.precos_mudaram.join("; ")+"."]);
$("avisos").replaceChildren(...av.map(([c,t])=>{const p=document.createElement("p");p.className="aviso "+c;p.textContent=t;return p}));
$("recado").replaceChildren(...T.recado.map(t=>{const p=document.createElement("p");p.textContent=t;return p}));
for(const s of["corrida","semanal","final"])$(s).hidden=!n;vivo();desenhar();if(n){tabelas()}}
function vivo(){const v=T.ao_vivo;$("vivo").replaceChildren();$("hoje").hidden=!v;if(!v)return;const a=v.estado==="aberto",d=document.createElement("div");d.className="vivo"+(a?"":" parado");d.append(document.createElement("i"));const b=document.createElement("b"),s=document.createElement("span");
b.textContent=(T.ensaio?"Ensaio: ":"")+(a?"pregão aberto":"pregão encerrado");s.textContent=(T.ensaio?`Repetição acelerada do dia ${dma(v.dia)}. `:"")+(a?`Preços das ${v.preco_de} de Brasília. Fecha às ${v.fecha}. A página pode levar alguns minutos para mostrar o que já aconteceu.`:T.ensaio?"":"O placar oficial sai em alguns minutos.");d.append(b,s);$("vivo").append(d);
if(!T.ensaio)$("sub").textContent=`${T.titulo}: semana ${T.semanas.at(-1).numero} de ${T.semanas_no_total}. Placar parcial, com dinheiro fictício.`;else $("sub").textContent="Dinheiro fictício e preços de um pregão que já aconteceu.";
const px=T.investidores.flatMap(p=>(p.pendentes||[]).map(o=>`${p.nome} vai ${o.tipo==="compra"?"comprar":"vender"} ${o.ativo}`)),q=document.createElement("p");q.textContent=px.length?`Nos próximos 5 minutos: ${px.join("; ")}.`:a?"Nenhuma ordem na fila.":"";$("proximas").replaceChildren(q);
$("fatos").replaceChildren(...(v.acontecimentos.length?v.acontecimentos.map(e=>{const l=document.createElement("li"),t=document.createElement("time"),x=document.createElement("span"),r=document.createElement("span"),m=document.createElement("small");t.textContent=e.hora;x.textContent=`${e.quem} ${e.tipo} ${e.ativo}`;
if(e.tipo==="comprou")r.textContent=usd(e.valor);else{r.className=cor(e.lucro);r.textContent=(e.lucro>0?"+":e.lucro<0?"−":"")+usd(Math.abs(e.lucro))}m.textContent=virg(e.motivo);l.append(t,x,r,m);return l}):[Object.assign(document.createElement("li"),{textContent:"Ninguém operou hoje até agora."})]))}
function desenhar(){const n=T.dias.length;$("salas").replaceChildren(...T.investidores.map((p,i)=>{const b=document.createElement("button");b.className="sala";b.type="button";b.setAttribute("aria-pressed",p.nome===sel);
b.setAttribute("aria-label",`${i+1}º ${p.nome}, ${usd(p.saldo)}, ${HUMOR[p.humor]}`);b.innerHTML=sala({...p,posicao:i+1,sel:p.nome===sel})+`<div class="placa"><span class="pos">${n?i+1+"º":""}</span><b>${p.nome}</b><span class="ret ${p.retorno>=.0005?"mais":p.retorno<=-.0005?"menos":""}">${n?pct(p.retorno):usd(p.saldo)}</span></div>`;
b.onclick=()=>{sel=p.nome;guardar();desenhar();if(innerWidth<=860)$("ficha").scrollIntoView({behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth",block:"start"});else $("salas").children[i].focus({preventScroll:true})};return b}));ficha();if(n)grafico()}
function ficha(){const p=T.investidores.find(x=>x.nome===sel),n=T.dias.length,ops=p.operacoes||[],ul=ops.slice(-5).reverse();
$("ficha").innerHTML=`<h2>${p.nome}</h2><p>${p.descricao}.</p><dl><dt>Saldo</dt><dd>${usd(p.saldo)}</dd>${n?`<dt>Resultado</dt><dd class="${cor(p.retorno)}">${pct(p.retorno)}</dd>${T.ao_vivo?`<dt>Hoje</dt><dd class="${cor(p.hoje)}">${pct(p.hoje)}</dd>`:""}<dt>Índice no período</dt><dd>${pct(T.spy.retorno)}</dd><dt>Humor</dt><dd>${HUMOR[p.humor]}</dd><dt>Maior queda</dt><dd>${pct(-p.maior_queda)}</dd><dt>Semanas vencidas</dt><dd>${p.titulos}</dd><dt>Operações encerradas</dt><dd>${ops.length}</dd><dt>Acertos</dt><dd>${ops.length?Math.round(100*ops.filter(o=>o.lucro>0).length/ops.length)+"%":"–"}</dd><dt>Taxas pagas</dt><dd>${usd(p.taxas)}</dd>`:""}</dl>`+(n?`<h3>Na carteira agora</h3>${p.abertas.length?`<ul>${p.abertas.map(a=>`<li><span>${a.ativo}, desde ${dm(a.desde)}</span><span class="${cor(a.valor-a.custo)}">${usd(a.valor)}</span><span>${virg(a.motivo)}</span></li>`).join("")}</ul>`:"<p>Nada comprado.</p>"}<h3>Últimas operações</h3>${ul.length?`<ul>${ul.map(o=>`<li><span>${o.ativo}, ${o.dia_compra===o.dia_venda?dm(o.dia_venda):dm(o.dia_compra)+" a "+dm(o.dia_venda)}</span><span class="${cor(o.lucro)}">${o.lucro>0?"+":o.lucro<0?"−":""}US$ ${(Math.abs(o.lucro)/100).toFixed(2).replace(".",",")}</span><span>Comprou: ${virg(o.motivo_compra)}. Vendeu: ${o.motivo_venda}.</span></li>`).join("")}</ul>`:"<p>Nenhuma ainda.</p>"}`:"<p>Pronto para o primeiro pregão.</p>")}
function grafico(){const largo=innerWidth>860,W=largo?1000:420,H=largo?300:260,E=34,R=largo?150:96,B=24,cs=T.investidores.map(p=>p.curva),S=T.spy.curva,v=[2500,...cs.flat(),...S],a=Math.floor(Math.min(...v)/100)*100,b=Math.ceil(Math.max(...v)/100)*100,N=T.dias.length,x=i=>E+i/Math.max(1,N-1)*(W-E-R),y=q=>H-B-(q-a)/(b-a)*(H-B-8),L=c=>c.length===1?`M${x(0)} ${y(c[0])}h4`:c.map((q,i)=>(i?"L":"M")+x(i).toFixed(1)+" "+y(q).toFixed(1)).join(""),P=T.investidores.find(p=>p.nome===sel),passo=(b-a)>600?200:100;
let g="";for(let q=a;q<=b;q+=passo)g+=`<line x1="${E}" x2="${W-R}" y1="${y(q)}" y2="${y(q)}" stroke="var(--linha)"/><text x="${E-6}" y="${y(q)+4}" text-anchor="end">${q/100}</text>`;
const cada=Math.ceil(T.semanas.length/(largo?6:3));T.semanas.forEach((s,i)=>{if(i%cada===0)g+=`<text x="${x(i?T.semanas[i-1].ultimo+1:0)}" y="${H-4}">${dm(s.de)}</text>`});
let y1=y(P.curva.at(-1)),y2=y(S.at(-1));if(Math.abs(y1-y2)<16){const m=(y1+y2)/2,d=y1<=y2?-8:8;y1=m+d;y2=m-d}
$("grafico").innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Saldo ao longo da temporada">${g}${T.investidores.filter(p=>p!==P).map(p=>`<path d="${L(p.curva)}" fill="none" stroke="var(--outros)" stroke-width="1.3"/>`).join("")}<path d="${L(S)}" fill="none" stroke="var(--tinta)" stroke-width="2"/><path d="${L(P.curva)}" fill="none" stroke="var(--serie)" stroke-width="3" stroke-linejoin="round"/><line id="mira" y1="8" y2="${H-B}" stroke="var(--tinta2)" visibility="hidden"/><rect x="${W-R+6}" y="${y1-2}" width="12" height="4" fill="var(--serie)"/><text x="${W-R+22}" y="${y1+4}" style="fill:var(--tinta);font-size:13px;font-weight:600">${P.nome}</text><rect x="${W-R+6}" y="${y2-1}" width="12" height="3" fill="var(--tinta)"/><text x="${W-R+22}" y="${y2+4}" style="fill:var(--tinta);font-size:13px">Índice (SPY)</text><rect id="alvo" x="${E}" width="${W-E-R}" height="${H}" fill="transparent"/></svg>`;
const z=$("alvo"),m=$("mira");z.onmousemove=e=>{const r=z.getBoundingClientRect(),i=Math.max(0,Math.min(N-1,Math.round((e.clientX-r.left)/r.width*(N-1))));m.setAttribute("x1",x(i));m.setAttribute("x2",x(i));m.setAttribute("visibility","visible");
dica.textContent=dma(T.dias[i])+"\n"+[...T.investidores.map(p=>[p.nome,p.curva[i]]),["Índice (SPY)",S[i]]].sort((p,q)=>q[1]-p[1]).map(([k,q])=>`${usd(q)}  ${k}`).join("\n");dica.style.display="block";dica.style.left=Math.min(e.clientX+16,innerWidth-dica.offsetWidth-8)+"px";dica.style.top=Math.max(4,Math.min(e.clientY-60,innerHeight-dica.offsetHeight-8))+"px"};z.onmouseleave=()=>{dica.style.display="none";m.setAttribute("visibility","hidden")}}
function tabelas(){const S=T.semanas,l=(p,c="")=>`<tr class="${c}"><td>${p.nome}</td>${S.map(s=>`<td class="${s.campeao===p.nome?"venceu":""}">${s.campeao===p.nome?"★ ":""}${pct(p.semanais[s.indice])}</td>`).join("")}<td><b>${pct(p.retorno)}</b></td></tr>`;
$("semanas").innerHTML=`<tr><th>Investidor</th>${S.map(s=>`<th>${dm(s.de)}</th>`).join("")}<th>Total</th></tr>`+T.investidores.map(p=>l(p)).join("")+l(T.spy,"indice");
const K=Object.keys(T.investidores[0].criterios);$("criterios").innerHTML=`<tr><th>Investidor</th>${K.map(k=>`<th style="white-space:normal;min-width:130px">${k}</th>`).join("")}</tr>`+T.investidores.map(p=>`<tr><td>${p.nome}</td>${K.map(k=>p.criterios[k]===null?`<td class="leve">Ainda não</td>`:p.criterios[k]?`<td class="bom">✓ Sim</td>`:`<td class="ruim">✗ Não</td>`).join("")}</tr>`).join("")}
D.temporadas.forEach((t,i)=>{const b=document.createElement("button");b.className="aba";b.type="button";b.setAttribute("role","tab");b.textContent=t.titulo;b.onclick=()=>{abrir(i);guardar()};$("abas").append(b)});
let antes=innerWidth>860;addEventListener("resize",()=>{if((innerWidth>860)!==antes){antes=!antes;if(T.dias.length)grafico()}});
const aoVivo=()=>!!D.temporadas[0].ao_vivo;
const guardar=()=>{try{sessionStorage.escolha=JSON.stringify([T.titulo,sel,aoVivo()])}catch{}};
let volta=null;try{volta=JSON.parse(sessionStorage.escolha||"null")}catch{}
if(volta&&volta[2]!==aoVivo())volta=null; // o pregão abriu ou fechou: mostra o que é mais importante agora
const qual=volta?D.temporadas.findIndex(t=>t.titulo===volta[0]):-1;abrir(qual>=0?qual:Math.max(0,D.temporadas.findIndex(t=>t.dias.length)));
if(qual>=0&&T.investidores.some(p=>p.nome===volta[1])){sel=volta[1];desenhar()}
const web=location.protocol.startsWith("http"),rec=D.temporadas[0].ao_vivo?.recarregar??(web?300:0);
if(rec)setTimeout(()=>{web?location.replace(location.pathname+"?t="+Date.now()):location.reload()},rec*1000);
</script></body></html>"""


def montar(pacote, destino):
    dados = json.dumps(pacote, ensure_ascii=False).replace("</", "<\\/")
    provisorio = destino.with_suffix(".tmp")
    provisorio.write_text(MODELO.replace("__DADOS__", dados), encoding="utf-8")
    for tentativa in range(10):         # o navegador pode estar lendo o arquivo neste instante
        try:
            provisorio.replace(destino)
            return
        except PermissionError:
            time.sleep(0.2)
    provisorio.replace(destino)
