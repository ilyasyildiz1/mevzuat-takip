'use strict';
const $=s=>document.querySelector(s);
const el=(ad,sinif,yazi)=>{const e=document.createElement(ad);if(sinif)e.className=sinif;if(yazi!=null)e.textContent=yazi;return e};
const AY=['Ocak','Şubat','Mart','Nisan','Mayıs','Haziran','Temmuz','Ağustos','Eylül','Ekim','Kasım','Aralık'];
const ANAHTAR='kalite-takip';
const bugun=()=>{const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`};
const gunYaz=t=>new Date(t+'T12:00:00').toLocaleDateString('tr-TR',{day:'numeric',month:'long',year:t.slice(0,4)===bugun().slice(0,4)?undefined:'numeric'});

// D: {plan:{belge,yillar}, kayit:{yil:{isId:{yuva:{plan,yapildi,not,ay}}}}, kd:{yil:{isId:true}}, baslangic, yedek}
// yuva: merkez plandaki ay için "m5", sonradan eklenen iş için "e<zaman>"
let D=oku(),yil,ay=new Date().getMonth()+1,bolum='',gorunum='ay',acik=null;

function oku(){try{return JSON.parse(localStorage.getItem(ANAHTAR))||{}}catch{return {}}}
function yaz(){
  try{localStorage.setItem(ANAHTAR,JSON.stringify(D));return true}
  catch{alert('Kayıt telefona yazılamadı. Telefonda yer açıp yeniden deneyin.');return false}
}
const isleri=()=>D.plan.yillar[yil].faaliyetler;
const kayitlari=id=>D.kayit?.[yil]?.[id]||{};
const kdMi=id=>!!D.kd?.[yil]?.[id];
function kayitYaz(id,yuva,k){
  const y=((D.kayit??={})[yil]??={}),f=(y[id]??={});
  if(k)f[yuva]=k;else delete f[yuva];
  if(!Object.keys(f).length)delete y[id];
}
// Bir işin yıl içindeki bütün yapılışları. Planlanan tarih başka aya alınmışsa iş o ayda görünür.
function yuvalar(f){
  const k=kayitlari(f.id),l=f.aylar.map(a=>['m'+a,a]);
  for(const [y,v] of Object.entries(k))if(!l.some(x=>x[0]===y))l.push([y,v.ay||+y.slice(1)]);
  return l.map(([yuva,a])=>{const v=k[yuva]||{};const p=v.plan?.startsWith(yil+'-')?+v.plan.slice(5,7):a;return {f,yuva,merkez:yuva[0]==='m'&&f.aylar.includes(a)?a:null,ay:p,...v,ilkAy:a}});
}
const secili=()=>isleri().filter(f=>!bolum||f.bolum===bolum);
const kalir=x=>!x.yapildi&&!kdMi(x.f.id);
function gecikti(x){
  if(!kalir(x))return false;
  const b=bugun();
  return x.plan?x.plan<b:`${yil}-${String(x.ay).padStart(2,'0')}`<b.slice(0,7);
}

function satir(x,ayYaz){
  const {f}=x,kd=kdMi(f.id),d=el('div','is'+(x.yapildi?' yapildi':'')+(kd?' kd':'')+(gecikti(x)?' gecikti':''));
  const o=el('button','onay');o.type='button';o.append(el('i','',x.yapildi?'✓':''));o.disabled=kd;
  o.setAttribute('aria-label',(x.yapildi?'Onayı kaldır: ':'Yapıldı olarak onayla: ')+f.ad);o.setAttribute('aria-pressed',!!x.yapildi);
  o.onclick=()=>onayla(x);
  const a=el('button','ac');a.type='button';a.onclick=()=>pencereAc(x);
  const b=el('b');if(f.renk){const r=el('i','renk');r.style.background=f.renk;b.append(r)}
  b.append((f.kod?f.kod+' ':'')+f.ad);a.append(b);
  const p=[];
  if(kd)p.push('Kapsam dışı');
  else if(x.yapildi)p.push(x.yapildi==='√'?'Yapıldı':'Yapıldı: '+gunYaz(x.yapildi));
  else if(x.plan)p.push('Planlanan: '+gunYaz(x.plan));
  else p.push('Tarih verilmedi');
  if(ayYaz)p.push(AY[x.ay-1]);
  if(x.merkez&&x.merkez!==x.ay)p.push('merkez planda '+AY[x.merkez-1]);
  if(!x.merkez)p.push('sonradan eklendi');
  const s=el('span',gecikti(x)?'gec':'',(gecikti(x)?'Gecikti. ':'')+p.join(', '));
  a.append(s);if(x.not)a.append(el('span','',x.not));
  d.append(o,a);return d;
}
function grupla(kap,l,ayYaz){
  let b='';for(const x of l){if(!bolum&&x.f.bolum!==b){b=x.f.bolum;kap.append(el('h2','',b))}kap.append(satir(x,ayYaz))}
}

function ciz(){
  const var_=!!D.plan;$('#bos').hidden=var_;$('#dolu').hidden=!var_;$('#yil').hidden=!var_;
  if(!var_)return;
  const yillar=Object.keys(D.plan.yillar).sort();
  if(!yillar.includes(yil)){const y=bugun().slice(0,4);yil=yillar.includes(y)?y:yillar.at(-1)}
  $('#yil').replaceChildren(...yillar.map(y=>{const o=el('option','',y);o.selected=y===yil;return o}));
  const t=D.plan.yillar[yil].taslak;$('#taslak').hidden=!t;$('#taslak').textContent=`${yil} merkez planı henüz yayımlanmadı. Bu sayfa önceki yılın aylarından üretilmiş taslaktır.`;
  const bs=[...new Set(isleri().map(f=>f.bolum))];if(!bs.includes(bolum))bolum='';
  $('#konular').replaceChildren(...['',...bs].map(b=>{const d=el('button','',b||'Tümü');d.type='button';d.setAttribute('aria-pressed',b===bolum);d.onclick=()=>{bolum=b;ayarla()};return d}));
  for(const b of document.querySelectorAll('.ikili button'))b.setAttribute('aria-pressed',b.dataset.g===gorunum);
  $('#aylik').hidden=gorunum!=='ay';$('#lejant').hidden=gorunum==='ay';
  const l=$('#isler');l.replaceChildren();
  gorunum==='ay'?ayCiz(l):yilCiz(l);
  $('#yedekbilgi').textContent=D.yedek?`Son yedek: ${gunYaz(D.yedek)}. Kayıtlar yalnızca bu telefonda.`:'Henüz yedek alınmadı. Kayıtlar yalnızca bu telefonda; telefon değişirse yedekten geri yüklenir.';
}
function ayCiz(l){
  const hepsi=secili().flatMap(yuvalar);
  $('#aylar').replaceChildren(...AY.map((ad,i)=>{
    const x=hepsi.filter(h=>h.ay===i+1&&!kdMi(h.f.id)),y=x.filter(h=>h.yapildi).length;
    const b=el('button','',ad.slice(0,3));b.type='button';b.append(el('small','',x.length?`${y}/${x.length}`:'yok'));
    b.setAttribute('aria-label',`${ad}, ${x.length} işin ${y} tanesi yapıldı`);b.setAttribute('aria-pressed',ay===i+1);
    b.onclick=()=>{ay=i+1;ciz()};return b}));
  const x=hepsi.filter(h=>h.ay===ay),say=x.filter(h=>!kdMi(h.f.id)),y=say.filter(h=>h.yapildi).length;
  $('#ozet').textContent=say.length?`${AY[ay-1]}: ${say.length} işin ${y} tanesi yapıldı`:`${AY[ay-1]} ayında iş yok`;
  grupla(l,x,false);
  const buAy=bugun().slice(0,7),secAy=`${yil}-${String(ay).padStart(2,'0')}`;
  const kalan=say.filter(kalir);
  if(secAy<buAy&&kalan.length>1){
    const b=el('button','dgm',`Kalan ${kalan.length} işi yapıldı say`);b.type='button';
    b.onclick=()=>{if(!confirm(`${AY[ay-1]} ayında${bolum?' '+bolum+' bölümünde':''} kalan ${kalan.length} iş tarihsiz (√) olarak yapıldı işaretlenecek. Onaylıyor musunuz?`))return;
      const once=structuredClone(D.kayit);for(const k of kalan)kaydet(k,{yapildi:'√'});if(yaz())bildir(`${kalan.length} iş onaylandı`,()=>{D.kayit=once});ciz()};
    l.append(b);
  }
  // Takip başlamadan önceki aylar "gecikti" listesini doldurmasın.
  if(secAy===buAy){
    const e=hepsi.filter(h=>h.ay<ay&&kalir(h)&&(`${yil}-${String(h.ay).padStart(2,'0')}`>=D.baslangic||h.plan));
    if(e.length){l.append(el('h2','','Önceki aylardan kalan'));const eski=bolum;for(const h of e)l.append(satir(h,true))}
  }
  const tarihsiz=secili().filter(f=>!f.aylar.length&&!yuvalar(f).length);
  if(tarihsiz.length){l.append(el('h2','','Merkez planda ayı olmayanlar'));
    for(const f of tarihsiz){const d=el('div','is'),a=el('button','ac');a.type='button';a.append(el('b','',(f.kod?f.kod+' ':'')+f.ad),el('span','',[f.siklik,f.planNotu].filter(Boolean).join('. ')||'Tarih vermek için dokunun'));a.onclick=()=>yeniIs(f,ay);d.append(a);l.append(d)}}
}
function yilCiz(l){
  let b='';
  for(const f of secili()){
    if(!bolum&&f.bolum!==b){b=f.bolum;l.append(el('h2','',b))}
    const d=el('div','yil'+(kdMi(f.id)?' kd':'')),t=el('b');if(f.renk){const r=el('i','renk');r.style.background=f.renk;t.append(r)}
    t.append((f.kod?f.kod+' ':'')+f.ad+(kdMi(f.id)?' (KD)':''));const g=el('div'),y=yuvalar(f);
    AY.forEach((ad,i)=>{
      const x=y.filter(h=>h.ay===i+1),h=x.find(kalir)||x[0],c=el('button');c.type='button';
      c.textContent=!h?ad[0]:h.yapildi?(h.yapildi==='√'?'✓':+h.yapildi.slice(8)):h.plan?+h.plan.slice(8):ad[0];
      if(h)c.className=h.yapildi?'ok':h.plan?'plan':'var';
      c.setAttribute('aria-label',`${f.ad}, ${ad}: `+(!h?'iş yok, eklemek için dokunun':h.yapildi?'yapıldı':h.plan?'planlandı '+gunYaz(h.plan):'merkez planda, tarih verilmedi'));
      c.onclick=()=>h?pencereAc(h):yeniIs(f,i+1);g.append(c)});
    d.append(t,g);l.append(d);
  }
}

function kaydet(x,degisen){
  const k={...(kayitlari(x.f.id)[x.yuva]||{}),...degisen};
  if(x.yuva[0]==='e')k.ay=x.ilkAy;
  for(const a of ['plan','yapildi','not'])if(!k[a])delete k[a];
  kayitYaz(x.f.id,x.yuva,Object.keys(k).length?k:null);
}
function onayla(x){
  const once=structuredClone(D.kayit||{});
  if(x.yapildi){kaydet(x,{yapildi:null});if(yaz())bildir('Onay kaldırıldı',()=>{D.kayit=once});ciz();return}
  // Geçmiş ayda bugünün tarihini varsaymak yanlış kayıt olur; tarihi sor.
  if(`${yil}-${String(x.ay).padStart(2,'0')}`!==bugun().slice(0,7)){pencereAc(x,true);return}
  const t=bugun();kaydet(x,{yapildi:t});
  if(yaz())bildir('Yapıldı: '+gunYaz(t),()=>{D.kayit=once},()=>pencereAc({...x,yapildi:t}));ciz();
}
let geriAl=null,duzelt=null,sure;
function bildir(m,geri,duz){
  $('#bildiri span').textContent=m;geriAl=geri;duzelt=duz;$('#duzelt').hidden=!duz;$('#bildiri').hidden=false;
  clearTimeout(sure);sure=setTimeout(()=>$('#bildiri').hidden=true,8000);
}
$('#geri').onclick=()=>{$('#bildiri').hidden=true;geriAl?.();yaz();ciz()};
$('#duzelt').onclick=()=>{$('#bildiri').hidden=true;duzelt?.()};

const yeniIs=(f,a)=>pencereAc({f,yuva:'e'+Date.now(),ilkAy:a,ay:a,merkez:null,yeni:true});
function pencereAc(x,onay){
  acik=x;const {f}=x;$('#pbaslik').textContent=(f.kod?f.kod+' ':'')+f.ad;
  const bilgi=[x.merkez?'Merkez plan: '+AY[x.merkez-1]:x.yeni?`${AY[x.ay-1]} ayına ekleniyor`:'Sonradan eklendi',f.siklik&&'Sıklık: '+f.siklik,f.sorumlu&&'Sorumlu: '+f.sorumlu,f.amac,f.aciklama,f.planNotu].filter(Boolean);
  $('#pbilgi').replaceChildren(...bilgi.map((b,i)=>el('p',i?'not':'',b)));
  $('#pplan').value=x.plan||'';$('#pyap').value=x.yapildi&&x.yapildi!=='√'?x.yapildi:onay&&x.plan&&x.plan<=bugun()?x.plan:'';
  $('#pyap').max=bugun();$('#ptarihsiz').checked=x.yapildi==='√';$('#pnot').value=x.not||'';$('#pkd').checked=kdMi(f.id);
  $('#psil').hidden=x.yuva[0]!=='e'||!!x.yeni;
  $('#pencere').showModal();if(onay)$('#pyap').focus();
}
$('#pyap').oninput=()=>{if($('#pyap').value)$('#ptarihsiz').checked=false};
$('#ptarihsiz').onchange=()=>{if($('#ptarihsiz').checked)$('#pyap').value=''};
$('#pvazgec').onclick=()=>$('#pencere').close();
$('#psil').onclick=()=>{const o=structuredClone(D.kayit);kayitYaz(acik.f.id,acik.yuva,null);$('#pencere').close();if(yaz())bildir('Silindi',()=>{D.kayit=o});ciz()};
$('#pencere form').onsubmit=()=>{
  const x=acik,g={plan:$('#pplan').value,yapildi:$('#ptarihsiz').checked?'√':$('#pyap').value,not:$('#pnot').value.trim()};
  const kd=((D.kd??={})[yil]??={});if($('#pkd').checked)kd[x.f.id]=true;else delete kd[x.f.id];
  if(!x.yeni||g.plan||g.yapildi||g.not)kaydet(x,g);
  yaz();ciz();
};

// ---- dosya ----
function birlestir(v){
  // Kayıtlar tek tek birleşir; telefondaki kayıt yedektekine üstün gelir.
  if(v?.tur==='kalite-plani'){
    if(!v.yillar||!Object.values(v.yillar).every(y=>Array.isArray(y.faaliyetler)))throw 0;
    D.plan={belge:v.belge,yillar:{...(D.plan?.yillar||{}),...v.yillar}};D.baslangic??=bugun().slice(0,7);return 'Plan yüklendi';
  }
  if(v?.tur==='kalite-yedek'&&v.veri?.plan){
    const y=v.veri;D.plan=D.plan?{...D.plan,yillar:{...y.plan.yillar,...D.plan.yillar}}:y.plan;
    for(const [a,fs] of Object.entries(y.kayit||{}))for(const [id,ks] of Object.entries(fs)){const h=(((D.kayit??={})[a]??={})[id]??={});for(const [k,z] of Object.entries(ks))h[k]??=z}
    for(const [a,k] of Object.entries(y.kd||{}))(D.kd??={})[a]={...k,...(D.kd[a]||{})};
    D.baslangic=[D.baslangic,y.baslangic].filter(Boolean).sort()[0]||bugun().slice(0,7);return 'Yedek yüklendi';
  }
  throw 0;
}
for(const b of document.querySelectorAll('[data-yukle]'))b.onclick=()=>$('#dosya').click();
$('#dosya').onchange=async e=>{
  const f=e.target.files[0];e.target.value='';if(!f)return;
  const once=structuredClone(D);
  try{const m=birlestir(JSON.parse(await f.text()));if(yaz()){navigator.storage?.persist?.();bildir(m,()=>{D=once})}}
  catch{D=once;alert('Bu dosya okunamadı. kalite-plani.json dosyasını ya da uygulamadan alınmış bir yedeği seçin.')}
  ciz();
};
$('#yedekal').onclick=async()=>{
  const d=new File([JSON.stringify({tur:'kalite-yedek',tarih:bugun(),veri:D})],`kalite-yedek-${bugun()}.json`,{type:'application/json'});
  try{
    if(navigator.canShare?.({files:[d]}))await navigator.share({files:[d]});
    else{const a=el('a');a.href=URL.createObjectURL(d);a.download=d.name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1e4)}
    D.yedek=bugun();yaz();ciz();
  }catch(e){if(e.name!=='AbortError')alert('Yedek alınamadı: '+e.message)}
};

function ayarla(){try{sessionStorage.setItem('plan-gorunum',JSON.stringify({yil,ay,bolum,gorunum}))}catch{}ciz()}
try{({yil,ay=ay,bolum='',gorunum='ay'}=JSON.parse(sessionStorage.getItem('plan-gorunum'))||{})}catch{}
$('#yil').onchange=e=>{yil=e.target.value;ayarla()};
for(const b of document.querySelectorAll('.ikili button'))b.onclick=()=>{gorunum=b.dataset.g;ayarla()};
ciz();
