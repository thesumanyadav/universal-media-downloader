const $ = id => document.getElementById(id);
const statusEl = $('status');
function setStatus(msg, ok=true){ statusEl.textContent = msg; statusEl.style.color = ok ? '#15803d' : '#dc2626'; }
function fmtDuration(s){ if(!s) return ''; const m=Math.floor(s/60), sec=String(Math.floor(s%60)).padStart(2,'0'); return `${m}:${sec}`; }

$('previewBtn').addEventListener('click', async () => {
  const url = $('url').value.trim();
  if(!url) return setStatus('Paste a link first.', false);
  $('previewBtn').disabled = true; setStatus('Reading link…');
  try{
    const res = await fetch('/api/info', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({url})});
    const data = await res.json();
    if(!res.ok) throw new Error(data.error || 'Could not read this link.');
    $('title').textContent = data.title;
    const resText = data.resolutions && data.resolutions.length ? ` · Resolutions: ${data.resolutions.map(h=>h+'p').join(', ')}` : '';
    $('meta').textContent = [data.uploader, fmtDuration(data.duration), data.extractor].filter(Boolean).join(' · ') + resText;
    if(data.thumbnail){ $('thumb').src = data.thumbnail; $('thumb').style.display=''; } else $('thumb').style.display='none';
    $('preview').classList.remove('hidden');
    setStatus('Link ready. Choose quality and download.');
  }catch(e){ setStatus(e.message, false); }
  $('previewBtn').disabled = false;
});

$('downloadBtn').addEventListener('click', async () => {
  const url = $('url').value.trim();
  if(!url) return setStatus('Paste a link first.', false);
  $('downloadBtn').disabled = true; setStatus('Downloading and converting… large/high-quality files can take a minute.');
  try{
    const res = await fetch('/api/download', {method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({url, mode: $('mode').value, quality: $('quality').value, audio_quality: $('audioQuality').value})});
    if(!res.ok){ const data = await res.json().catch(()=>({})); throw new Error(data.error || 'Download failed.'); }
    const blob = await res.blob();
    const name = (res.headers.get('Content-Disposition')||'').match(/filename="?([^";]+)"?/)?.[1] || 'media-download';
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click();
    URL.revokeObjectURL(a.href);
    setStatus('Done ✅ Your download has started.');
  }catch(e){ setStatus(e.message, false); }
  $('downloadBtn').disabled = false;
});
