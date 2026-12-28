"""Gera o painel em um único arquivo HTML, que abre em qualquer navegador."""

import json

MODELO = r"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Simulador de investidores</title>
<style>
:root{color-scheme:light;--fundo:#fff;--texto:#191919;--texto2:#666;--grade:#e6e6e6;--serie:#257de0;--apoio:#a3a3a3;--bom:#006c10;--ruim:#b3282a}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--fundo:#191919;--texto:#efefef;--texto2:#9c9c9c;--grade:#333;--serie:#338ced;--apoio:#7d7d7d;--bom:#3ccf52;--ruim:#f08384}}
*{box-sizing:border-box}body{margin:0;background:var(--fundo);color:var(--texto);font:16px/1.5 system-ui,"Segoe UI",sans-serif}
main{max-width:1080px;margin:0 auto;padding:40px 24px 64px}h1{font-size:28px;line-height:1.2;margin:0 0 8px}h2{font-size:20px;margin:48px 0 4px}
p{margin:0 0 16px;max-width:70ch}.sub{color:var(--texto2)}
.resumo{font-size:18px}.legenda{display:flex;gap:20px;color:var(--texto2);font-size:14px;margin:8px 0 12px;flex-wrap:wrap}
.legenda i{display:inline-block;width:14px;height:10px;border-radius:2px;margin-right:6px}.legenda i.l{height:2px;vertical-align:middle}
.barras{display:grid;grid-template-columns:max-content 1fr;gap:6px 16px;align-items:center;font-size:15px}
.trilho{position:relative;height:24px}.barra{position:absolute;top:4px;height:16px}.zero{position:absolute;top:-3px;bottom:-3px;width:1px;background:var(--apoio)}
.valor{position:absolute;top:1px;font-size:14px;font-variant-numeric:tabular-nums;white-space:nowrap}
.mini{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:28px 24px}.mini section{display:flex;flex-direction:column}.mini svg{margin-top:auto}.mini h3{font-size:15px;margin:0}.mini .sub{font-size:13px;margin:0 0 6px;min-height:39px}
svg{display:block;width:100%;height:auto;overflow:visible}svg text{fill:var(--texto2);font-size:11px}
.rolar{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{padding:8px 10px;border-bottom:1px solid var(--grade);text-align:right;white-space:nowrap}th{font-weight:600;color:var(--texto2)}th:first-child,td:first-child{text-align:left}
.criterios th,.criterios td{text-align:center;white-space:normal}.criterios th:first-child,.criterios td:first-child{text-align:left}.sim{color:var(--bom)}.nao{color:var(--ruim)}
#dica{position:fixed;pointer-events:none;background:var(--texto);color:var(--fundo);padding:6px 10px;border-radius:6px;font-size:13px;display:none;z-index:9;white-space:nowrap}
</style></head><body><main>
<h1>Quem se saiu melhor com US$ 25 fictícios?</h1><p class="sub" id="periodo"></p><p class="resumo" id="resumo"></p>
<h2>Retorno de cada conta</h2><p class="sub">Depois de taxas e da piora de preço ao comprar e vender.</p>
<div class="legenda"><span><i style="background:var(--serie)"></i>Perfis de investidor</span><span><i style="background:var(--apoio)"></i>Referências</span></div><div class="barras" id="barras"></div>
<h2>Evolução do saldo, perfil por perfil</h2>
<div class="legenda"><span><i class="l" style="background:var(--serie)"></i>Perfil</span><span><i class="l" style="background:var(--apoio)"></i>Comprar e segurar SPY</span></div><div class="mini" id="mini"></div>
<h2>Passou nos critérios?</h2><p class="sub">Definidos antes do teste. É preciso passar em todos para seguir para a próxima fase.</p><div class="rolar"><table class="criterios" id="criterios"></table></div>
<h2>Todos os números</h2><div class="rolar"><table id="tabela"></table></div>
<p class="sub" style="margin-top:16px">"Escolha x sorteio" mostra em quantos % das vezes o perfil superou alguém que fez as mesmas operações com ações sorteadas; 50% é o esperado sem habilidade. "Sem a trava" é o retorno se o perfil não parasse ao cair 20%.</p>
<h2>Cuidados ao ler</h2>
<p>Isto é passado, não previsão. As 30 ações foram escolhidas entre empresas que são grandes hoje, o que favorece todos os perfis e o operador aleatório. Dividendos não entram na conta. As regras ainda são fixas: a IA não decidiu nada aqui.</p>
</main><div id="dica"></div>
<script>
const D=__DADOS__;
const $=i=>document.getElementById(i),pct=(v,c=1)=>(v>0?"+":v<0?"−":"")+Math.abs(v*100).toFixed(c).replace(".",",")+"%",usd=c=>"US$ "+(c/100).toFixed(2).replace(".",",");
const data=d=>d.split("-").reverse().join("/"),dica=$("dica");
const mostra=(e,t)=>{dica.textContent=t;dica.style.display="block";const w=dica.offsetWidth;dica.style.left=Math.max(4,Math.min(e.clientX+14,innerWidth-w-8))+"px";dica.style.top=Math.max(4,e.clientY-40)+"px"},some=()=>dica.style.display="none";
const I=D.investidores,R=D.referencias,spy=R[0],A=D.aleatorio;
$("periodo").textContent=`${D.dias.length} pregões, de ${data(D.dias[0])} a ${data(D.dias.at(-1))}. Nenhum dinheiro real foi usado.`;
const ok=I.filter(p=>p.aprovado),melhores=I.filter(p=>p.retorno>spy.retorno).length;
$("resumo").textContent=(ok.length?`Passaram em todos os critérios: ${ok.map(p=>p.nome).join(", ")}. `:"Nenhum perfil passou em todos os critérios. ")+(melhores?`${melhores} de ${I.length} renderam mais que comprar e segurar o SPY (${pct(spy.retorno)}).`:`Nenhum rendeu mais que comprar e segurar o SPY (${pct(spy.retorno)}).`);
const L=[...I.map(p=>({n:p.nome,v:p.retorno,s:p.saldo_final,c:"--serie",d:p.descricao})),...R.map(p=>({n:p.nome,v:p.retorno,s:p.saldo_final,c:"--apoio",d:p.descricao})),{n:"Aleatório (mediana)",v:A.mediana,s:2500*(1+A.mediana),c:"--apoio",d:`${A.contas} contas que sorteiam a ação e o horário`}].sort((a,b)=>b.v-a.v);
const mi=Math.min(0,...L.map(x=>x.v)),ma=Math.max(0,...L.map(x=>x.v)),folga=(ma-mi)*(innerWidth<600?.4:.13),lo=mi-folga,T=ma+folga-lo,X=v=>(v-lo)/T*100;
for(const x of L){const n=document.createElement("div");n.textContent=x.n;const t=document.createElement("div");t.className="trilho";const neg=x.v<0;
t.innerHTML=`<div class="barra" style="left:${X(Math.min(0,x.v))}%;width:${Math.abs(x.v)/T*100}%;background:var(${x.c});border-radius:${neg?"4px 0 0 4px":"0 4px 4px 0"}"></div><div class="zero" style="left:${X(0)}%"></div><div class="valor" style="${neg?`right:${100-X(x.v)}%;padding-right:8px`:`left:${X(x.v)}%;padding-left:8px`}">${pct(x.v)}</div>`;
t.onmousemove=e=>mostra(e,`${x.n}: ${usd(x.s)}. ${x.d}`);t.onmouseleave=some;$("barras").append(n,t)}
const W=250,H=130,E=26,B=18,cs=D.curvas[spy.nome],N=D.dias.length,todos=[...I.flatMap(p=>D.curvas[p.nome]),...cs],y0=Math.floor(Math.min(...todos)/500)*500,y1=Math.ceil(Math.max(...todos)/500)*500;
const px=i=>E+i/(N-1)*(W-E),py=v=>H-B-(v-y0)/(y1-y0)*(H-B-6),cam=c=>c.map((v,i)=>(i?"L":"M")+px(i).toFixed(1)+" "+py(v).toFixed(1)).join("");
const anos=D.dias.map((d,i)=>[d.slice(0,4),i]).filter(([a],i)=>i&&a!==D.dias[i-1].slice(0,4)),marcas=[];for(let v=y0;v<=y1;v+=1000)marcas.push(v);
for(const p of I){const c=D.curvas[p.nome],q=document.createElement("section"),fz=p.congelado_em?D.dias.indexOf(p.congelado_em):-1;
q.innerHTML=`<h3></h3><p class="sub"></p><svg viewBox="0 0 ${W} ${H}" role="img">${marcas.map(v=>`<line x1="${E}" x2="${W}" y1="${py(v)}" y2="${py(v)}" stroke="var(--grade)"/><text x="${E-5}" y="${py(v)+4}" text-anchor="end">${v/100}</text>`).join("")}${anos.map(([a,i])=>`<text x="${px(i)}" y="${H-3}">${a}</text>`).join("")}<path d="${cam(cs)}" fill="none" stroke="var(--apoio)" stroke-width="1.5"/><path d="${cam(c)}" fill="none" stroke="var(--serie)" stroke-width="2" stroke-linejoin="round"/>${fz>=0?`<circle cx="${px(fz)}" cy="${py(c[fz])}" r="4" fill="var(--serie)" stroke="var(--fundo)" stroke-width="2"/>`:""}<line class="mira" y1="4" y2="${H-B}" stroke="var(--texto2)" visibility="hidden"/><rect x="${E}" y="0" width="${W-E}" height="${H}" fill="transparent"/></svg>`;
q.querySelector("h3").textContent=p.nome;q.querySelector("p").textContent=p.descricao+(fz>=0?`. Parou em ${data(p.congelado_em)}, ao cair 20%.`:".");
const s=q.querySelector("svg"),m=q.querySelector(".mira");s.setAttribute("aria-label",`${p.nome}: saldo final ${usd(p.saldo_final)}`);
s.onmousemove=e=>{const b=s.getBoundingClientRect(),i=Math.max(0,Math.min(N-1,Math.round(((e.clientX-b.left)/b.width*W-E)/(W-E)*(N-1))));m.setAttribute("x1",px(i));m.setAttribute("x2",px(i));m.setAttribute("visibility","visible");mostra(e,`${data(D.dias[i])}: ${usd(c[i])}, SPY ${usd(cs[i])}`)};
s.onmouseleave=()=>{m.setAttribute("visibility","hidden");some()};$("mini").append(q)}
const K=Object.keys(I[0].criterios);
$("criterios").innerHTML=`<tr><th>Perfil</th>${K.map(k=>`<th>${k}</th>`).join("")}</tr>`+I.map(p=>`<tr><td>${p.nome}</td>${K.map(k=>k.includes("sorteadas")&&p.gemeos===null?`<td class="sub">Não se aplica</td>`:p.criterios[k]?`<td class="sim">✓ Sim</td>`:`<td class="nao">✗ Não</td>`).join("")}</tr>`).join("");
$("tabela").innerHTML="<tr><th>Conta</th><th>Final</th><th>Retorno</th><th>1ª metade</th><th>2ª metade</th><th>Maior queda</th><th>Operações</th><th>Acertos</th><th>Taxas</th><th>Escolha x sorteio</th><th>Sem a trava</th></tr>"+[...I,...R].map(p=>`<tr><td>${p.nome}</td><td>${usd(p.saldo_final)}</td><td>${pct(p.retorno)}</td><td>${pct(p.metade_1)}</td><td>${pct(p.metade_2)}</td><td>${pct(-p.maior_queda)}</td><td>${p.operacoes}</td><td>${p.acertos===null?"–":Math.round(p.acertos*100)+"%"}</td><td>${usd(p.taxas)}</td><td>${p.gemeos===null?"–":Math.round(p.gemeos)+"%"}</td><td>${pct(p.retorno_sem_trava)}</td></tr>`).join("");
</script></body></html>"""


def montar(pacote, destino):
    dados = json.dumps(pacote, ensure_ascii=False).replace("</", "<\\/")
    destino.write_text(MODELO.replace("__DADOS__", dados), encoding="utf-8")
