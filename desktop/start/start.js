// The first launch needs the internet. Later ones go straight in, because the app's own offline copy takes over.
const APP='https://gabecarv.github.io/liftplan/', $=id=>document.getElementById(id);
async function open_(){
  if(!localStorage.getItem('opened')){
    try{ await fetch(APP,{mode:'no-cors',cache:'no-store'}); }
    catch(e){ $('off').hidden=$('again').hidden=false; return; }
    localStorage.setItem('opened','1');
  }
  location.replace(APP);
}
$('again').onclick=open_;
open_();
