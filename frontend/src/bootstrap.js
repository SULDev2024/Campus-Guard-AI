const app=document.querySelector('#app')
const failure=()=>{if(window.campusTwinDiagnostics)return;app.innerHTML='<main style="font:16px Segoe UI,sans-serif;padding:48px;color:#0f172a;max-width:640px"><h1>CampusGuard AI</h1><p>The campus model could not finish loading. Check this local server and your browser WebGL support.</p><button style="padding:12px 18px" onclick="location.reload()">Retry application</button></main>'}
const timeout=setTimeout(failure,20000)
import('./main.js').then(()=>clearTimeout(timeout)).catch(error=>{clearTimeout(timeout);console.error(error);failure()})
