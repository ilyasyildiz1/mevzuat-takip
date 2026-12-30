// Açık / gece modu. Sayfa çizilmeden çalışır, seçim telefonda saklanır.
(()=>{
  const kok=document.documentElement;
  let gece=false;try{gece=localStorage.getItem('tema')==='gece'}catch{}
  const uygula=()=>{
    kok.dataset.tema=gece?'gece':'acik';
    document.querySelector('meta[name=theme-color]')?.setAttribute('content',gece?'#111417':'#ffffff');
    for(const b of document.querySelectorAll('.tema'))b.textContent=gece?'Açık mod':'Gece modu';
  };
  uygula();
  document.addEventListener('DOMContentLoaded',()=>{
    uygula();
    for(const b of document.querySelectorAll('.tema'))b.onclick=()=>{gece=!gece;try{localStorage.setItem('tema',gece?'gece':'acik')}catch{}uygula()};
  });
})();
