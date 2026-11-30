const state={items:[],index:-1,source:'all',shuffle:false,loop:false,autoNext:false,query:'',generation:0,page:1,perPage:20,totalPages:1,currentDuration:0};
const $=id=>document.getElementById(id);
const esc=s=>String(s||'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=n=>{n=Math.max(0,Math.floor(Number(n)||0));return n>=3600?`${Math.floor(n/3600)}:${String(Math.floor(n%3600/60)).padStart(2,'0')}:${String(n%60).padStart(2,'0')}`:`${String(Math.floor(n/60)).padStart(2,'0')}:${String(n%60).padStart(2,'0')}`};
function diag(t){return}

let ytPlayer=null;
let ytReady=false;
let ytPlaying=false;
let ytVolume=85;
let pendingVideoId=null;
let progressTimer=null;

function stopProgressTimer(){if(progressTimer){clearInterval(progressTimer);progressTimer=null}}
function syncProgress(){
  const dur=(ytReady&&ytPlayer&&typeof ytPlayer.getDuration==='function'&&ytPlayer.getDuration()>0)?ytPlayer.getDuration():(state.currentDuration||0);
  const t=Math.max(0,(ytReady&&ytPlayer&&typeof ytPlayer.getCurrentTime==='function')?ytPlayer.getCurrentTime():0);
  $('elapsed').textContent=fmt(t);
  $('duration').textContent=dur>0?fmt(dur):'LIVE';
  $('header-time').textContent=`${fmt(t)} / ${dur>0?fmt(dur):'LIVE'}`;
  if(dur>0){
    const ratio=Math.min(1,Math.max(0,t/dur));
    $('scrubber').value=String(Math.round(ratio*1000));
  }
}
function startProgressTimer(){stopProgressTimer();syncProgress();progressTimer=setInterval(syncProgress,250)}

(function initYouTubeIframe(){
  let host=$('yt-iframe-host');
  if(!host){
    host=document.createElement('div');
    host.id='yt-iframe-host';
    host.style.cssText='position:fixed;left:-9999px;top:-9999px;width:1px;height:1px;opacity:0;pointer-events:none;';
    document.body.appendChild(host);
  }
  const createPlayer=()=>{
    ytPlayer=new YT.Player('yt-iframe-host',{
      height:'1',
      width:'1',
      playerVars:{autoplay:1,controls:0,playsinline:1,rel:0},
      events:{
        onReady:()=>{
          ytReady=true;
          ytPlayer.setVolume(ytVolume);
          if(pendingVideoId){
            const vid=pendingVideoId;
            pendingVideoId=null;
            ytPlayer.loadVideoById(vid);
          }
        },
        onStateChange:e=>{
          if(e.data===YT.PlayerState.PLAYING){
            ytPlaying=true;
            updateButton();
            render();
            startProgressTimer();
          }else if(e.data===YT.PlayerState.PAUSED){
            ytPlaying=false;
            stopProgressTimer();
            updateButton();
            render();
          }else if(e.data===YT.PlayerState.ENDED){
            ytPlaying=false;
            stopProgressTimer();
            if(state.loop){
              ytPlayer.seekTo(0,true);
              ytPlayer.playVideo();
            }else if(state.autoNext){
              next();
            }else{
              $('scrubber').value='1000';
              updateButton();
            }
          }
        },
        onError:()=>{
          ytPlaying=false;
          stopProgressTimer();
          updateButton();
          if(state.index>=0&&state.items[state.index])state.items[state.index].unavailable=true;
          render();
        }
      }
    });
  };
  if(window.YT&&typeof window.YT.Player==='function'){
    createPlayer();
  }else{
    window.onYouTubeIframeAPIReady=createPlayer;
    const tag=document.createElement('script');
    tag.src='https://www.youtube.com/iframe_api';
    document.head.appendChild(tag);
  }
})();

function updateButton(){const p=ytPlaying&&state.index>=0;$('play').textContent=p?'[PAUSE]':'[PLAY]';$('stealth-play').textContent=p?'[PAUSE]':'[PLAY]';$('status-badge').textContent=p?'[LIVE]':'[IDLE]';$('engine').textContent=p?'[ENGINE: YOUTUBE AUDIO]':'[ENGINE: STANDBY]'}
function render(){const c=$('catalog');if(!state.items.length){c.innerHTML='<div class="loading">NO AUDIO RECORDS MATCH ACTIVE FILTER.</div>';return}const page=Math.max(1,state.page);const perPage=Math.max(1,state.perPage);const baseIndex=(page-1)*perPage;const pageOffset=page===1?1:0;c.innerHTML=state.items.map((x,i)=>`<div class="row mono ${i===state.index?'active':''} ${x.unavailable?'unavailable':''}" data-index="${i}"><div class="sec">YTM-${String(baseIndex+pageOffset+i).padStart(3,'0')}</div><div>${i===state.index?'► ':''}${esc(x.title)}</div><div class="sec">${esc(x.artist)} // YOUTUBE MUSIC</div><div><span class="badge">[FULL AUDIO // YTM]</span></div><div class="sec" style="text-align:right">${x.durationText||fmt(x.duration)}</div></div>`).join('')}

async function loadTrack(i){
  if(i<0||i>=state.items.length)return;
  const x=state.items[i];
  const selectedId=x.id;
  state.currentDuration=x.duration||0;
  state.index=i;
  ytPlaying=false;
  stopProgressTimer();
  $('track-readout').textContent=`${x.title.toUpperCase()} — ${x.artist.toUpperCase()}`;
  $('elapsed').textContent='00:00';
  $('duration').textContent=state.currentDuration>0?fmt(state.currentDuration):'LIVE';
  $('header-time').textContent=`00:00 / ${state.currentDuration>0?fmt(state.currentDuration):'LIVE'}`;
  $('scrubber').value='0';
  updateButton();
  render();
  if(ytReady&&ytPlayer&&typeof ytPlayer.loadVideoById==='function'){
    ytPlayer.loadVideoById(selectedId);
  }else{
    pendingVideoId=selectedId;
  }
}

async function search(q,page=1){q=q.trim();if(!q)return;const generation=++state.generation;state.query=q;state.page=page;state.items=[];state.index=-1;$('catalog').innerHTML='<div class="loading">INDEXING PAGE...</div>';try{const r=await fetch(`/api/search?q=${encodeURIComponent(q)}&limit=300&per_page=${state.perPage}&page=${page}&source=${encodeURIComponent(state.source)}`);const d=await r.json();if(generation!==state.generation)return;state.items=d.items||[];state.page=d.page||page;state.perPage=d.perPage||state.perPage;state.totalPages=d.totalPages||1;state.index=-1;render();updatePagination()}catch(e){if(generation===state.generation){state.items=[];render();updatePagination()}}}
function next(){if(!state.items.length)return;let i=state.shuffle?Math.floor(Math.random()*state.items.length):((state.index+1)%state.items.length);loadTrack(i)}function prev(){if(!state.items.length)return;loadTrack(state.index>0?state.index-1:state.items.length-1)}
function updatePagination(){const el=$('pagination');if(!el)return;el.innerHTML=`<button id="page-prev" class="btn">[PREV PAGE]</button><span>PAGE ${state.page} / ${state.totalPages}</span><button id="page-next" class="btn">[NEXT PAGE]</button>`;$('page-prev').disabled=state.page<=1;$('page-next').disabled=state.page>=state.totalPages;$('page-prev').addEventListener('click',()=>search(state.query,state.page-1));$('page-next').addEventListener('click',()=>search(state.query,state.page+1));}
$('catalog').addEventListener('click',e=>{const r=e.target.closest('.row');if(r)loadTrack(Number(r.dataset.index))});$('search-button').addEventListener('click',()=>search($('search-input').value));$('search-input').addEventListener('keydown',e=>{if(e.key==='Enter')search(e.target.value)});
document.querySelectorAll('.source-tab').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('.source-tab').forEach(x=>x.classList.remove('active'));b.classList.add('active');state.source=b.dataset.source;if(state.query)search(state.query)}));
$('play').addEventListener('click',()=>{
  if(state.index<0){if(!state.items.length)return search('top songs');return loadTrack(0)}
  if(!ytReady||!ytPlayer)return;
  if(ytPlaying){ytPlayer.pauseVideo()}else{ytPlayer.playVideo()}
});
$('stealth-play').addEventListener('click',()=>$('play').click());$('next').addEventListener('click',next);$('stealth-next').addEventListener('click',next);$('prev').addEventListener('click',prev);
$('shuffle').addEventListener('click',e=>{state.shuffle=!state.shuffle;e.target.textContent=`[SHUFFLE: ${state.shuffle?'ON':'OFF'}]`;e.target.classList.toggle('active',state.shuffle)});$('loop').addEventListener('click',e=>{state.loop=!state.loop;e.target.textContent=`[LOOP: ${state.loop?'ON':'OFF'}]`;e.target.classList.toggle('active',state.loop)});
$('volume').addEventListener('input',e=>{ytVolume=Math.round(Number(e.target.value)*100);if(ytReady&&ytPlayer)ytPlayer.setVolume(ytVolume)});
$('scrubber').addEventListener('input',e=>{
  const dur=(ytReady&&ytPlayer&&typeof ytPlayer.getDuration==='function'&&ytPlayer.getDuration()>0)?ytPlayer.getDuration():(state.currentDuration||0);
  if(ytReady&&ytPlayer&&dur>0)ytPlayer.seekTo(Number(e.target.value)/1000*dur,true);
});
$('hide').addEventListener('click',()=>{document.body.classList.toggle('stealth');$('hide').textContent=document.body.classList.contains('stealth')?'[ESC // EXPAND]':'[ESC // HIDE]'});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){const s=document.body.classList.toggle('stealth');$('hide').textContent=s?'[ESC // EXPAND]':'[ESC // HIDE]'}else if(e.code==='Space'&&e.target.tagName!=='INPUT'){e.preventDefault();$('play').click()}});
search('top songs');
$('auto-next').addEventListener('click',e=>{state.autoNext=!state.autoNext;e.target.textContent=`[AUTO-NEXT: ${state.autoNext?'ON':'OFF'}]`;e.target.classList.toggle('active',state.autoNext)});
function updateMediaSession(track, playing) {
  if (!('mediaSession' in navigator) || !track) return;
  try {
    navigator.mediaSession.metadata = new MediaMetadata({
      title: track.title || 'Unknown Track',
      artist: track.artist || 'YouTube Music',
      album: 'INDEX // 09',
      artwork: track.thumbnail ? [{ src: track.thumbnail, sizes: '512x512', type: 'image/jpeg' }] : []
    });
    navigator.mediaSession.playbackState = playing ? 'playing' : 'paused';
  } catch (e) {}
}

if ('mediaSession' in navigator) {
  try {
    navigator.mediaSession.setActionHandler('play', () => {
      if (ytReady && ytPlayer) ytPlayer.playVideo();
    });
    navigator.mediaSession.setActionHandler('pause', () => {
      if (ytReady && ytPlayer) ytPlayer.pauseVideo();
    });
    navigator.mediaSession.setActionHandler('previoustrack', () => prev());
    navigator.mediaSession.setActionHandler('nexttrack', () => next());
    navigator.mediaSession.setActionHandler('seekto', (details) => {
      if (ytReady && ytPlayer && details && typeof details.seekTime === 'number') {
        ytPlayer.seekTo(details.seekTime, true);
      }
    });
  } catch (e) {}
}

const _origUpdateButton = updateButton;
updateButton = function () {
  _origUpdateButton();
  if (state.index >= 0 && state.items[state.index]) {
    updateMediaSession(state.items[state.index], ytPlaying);
  }
};
(function initInAppBrowserNotice() {
  const ua = navigator.userAgent || '';
  const isInApp = /FBAN|FBAV|FB_IAB|Messenger|Instagram|Line|MicroMessenger|TikTok/i.test(ua);
  if (!isInApp) return;

  const bar = document.createElement('div');
  bar.className = 'mono';
  bar.style.cssText = 'display:flex;align-items:center;justify-content:space-between;gap:8px;padding:6px 8px;background:#111;border-bottom:1px solid #444;color:#fff;font-size:10px;flex-shrink:0;';

  const isAndroid = /Android/i.test(ua);
  const url = window.location.href;
  const intentUrl = `intent://${url.replace(/^https?:\/\//, '')}#Intent;scheme=https;end`;

  bar.innerHTML = `
    <span style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">
      [IN-APP BROWSER] AUDIO MAY BE BLOCKED — OPEN IN YOUR REAL BROWSER
    </span>
    <span style="display:flex;gap:4px;flex-shrink:0;">
      ${isAndroid ? `<a href="${intentUrl}" class="btn" style="text-decoration:none;display:inline-flex;align-items:center;">[OPEN BROWSER]</a>` : ''}
      <button id="copy-app-url" class="btn">[COPY LINK]</button>
      <button id="dismiss-iab" class="btn">[X]</button>
    </span>
  `;

  document.body.insertBefore(bar, document.body.firstChild);
  const copyBtn = document.getElementById('copy-app-url');
  if (copyBtn) {
    copyBtn.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(url);
        copyBtn.textContent = '[COPIED]';
      } catch (e) {
        copyBtn.textContent = '[USE ⋮ MENU]';
      }
    });
  }
  const dismissBtn = document.getElementById('dismiss-iab');
  if (dismissBtn) dismissBtn.addEventListener('click', () => bar.remove());
})();