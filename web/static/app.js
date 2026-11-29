const state = { items: [], index: -1, loop: false, loading: false };
const $ = (id) => document.getElementById(id);
const audio = $('audio');

function formatTime(seconds) {
  seconds = Number(seconds) || 0;
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  return h ? `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}` : `${m}:${String(s).padStart(2, '0')}`;
}

function setStatus(text) { $('welcome-status').textContent = text; }

function escapeText(value) {
  const el = document.createElement('span');
  el.textContent = value || '';
  return el.innerHTML;
}

function renderRows() {
  const list = $('track-list');
  if (!state.items.length) {
    list.innerHTML = '<div class="loading">No tracks found</div>';
    return;
  }
  list.innerHTML = state.items.map((item, i) => `
    <div class="track-row ${i === state.index ? 'playing' : ''}" data-index="${i}" role="button">
      <span class="track-number">${i === state.index && !audio.paused ? '▶' : String(i + 1).padStart(2, '0')}</span>
      <img class="track-art" src="${escapeText(item.thumbnail)}" alt="">
      <div class="track-main">
        <div class="track-title">${escapeText(item.title)}</div>
        <div class="track-sub">${escapeText(item.artist)}</div>
      </div>
      <div class="track-album">${escapeText(item.album)}</div>
      <div class="track-duration">${item.durationText || formatTime(item.duration)}</div>
    </div>`).join('');
}

function updateNow(item) {
  if (!item) return;
  $('now-title').textContent = item.title;
  $('now-artist').textContent = item.artist;
  $('now-kind').textContent = 'NOW PLAYING // INDEX 09';
  $('mini-title').textContent = item.title;
  $('mini-artist').textContent = item.artist;
  $('now-art').src = item.thumbnail || '';
  $('mini-art').src = item.thumbnail || '';
  document.title = `${item.title} — INDEX // 09`;
}

async function loadTrack(index, autoplay = true) {
  if (index < 0 || index >= state.items.length) return;
  state.index = index;
  const item = state.items[index];
  updateNow(item);
  renderRows();
  setStatus('Resolving YouTube audio…');
  $('play-button').textContent = '…';

  try {
    audio.pause();
    audio.src = `/api/stream/${encodeURIComponent(item.id)}`;
    audio.load();
    if (autoplay) {
      await audio.play();
      setStatus('Playing');
    }
  } catch (error) {
    setStatus('Playback blocked or unavailable');
  }
}

async function search(query) {
  query = query.trim();
  if (!query) return;
  state.loading = true;
  setStatus('Searching YouTube Music…');
  $('section-title').textContent = `Results for “${query}”`;
  $('track-list').innerHTML = '<div class="loading">Searching catalog…</div>';
  try {
    const response = await fetch(`/api/search?q=${encodeURIComponent(query)}&limit=40`);
    const data = await response.json();
    state.items = data.items || [];
    state.index = -1;
    renderRows();
    setStatus(data.error ? `Error: ${data.error}` : `${state.items.length} tracks indexed`);
  } catch (error) {
    setStatus('Search unavailable');
  } finally {
    state.loading = false;
  }
}

async function loadRadio() {
  if (state.index < 0) return;
  const current = state.items[state.index];
  setStatus('Building next tracks…');
  try {
    const response = await fetch(`/api/watch?v=${encodeURIComponent(current.id)}`);
    const data = await response.json();
    if (data.items?.length) {
      const existing = new Set(state.items.map(i => i.id));
      const additions = data.items.filter(i => !existing.has(i.id));
      state.items.push(...additions);
      renderRows();
    }
  } catch (_) {}
}

function nextTrack() {
  if (!state.items.length) return;
  if (state.index < state.items.length - 1) loadTrack(state.index + 1);
  else loadTrack(0);
}

function previousTrack() {
  if (!state.items.length) return;
  if (state.index > 0) loadTrack(state.index - 1);
  else loadTrack(state.items.length - 1);
}

$('track-list').addEventListener('click', (event) => {
  const row = event.target.closest('.track-row');
  if (row) loadTrack(Number(row.dataset.index));
});

$('search-button').addEventListener('click', () => search($('search-input').value));
$('search-input').addEventListener('keydown', (event) => {
  if (event.key === 'Enter') search(event.target.value);
});
$('search-back').addEventListener('click', () => {
  $('search-input').value = '';
  $('search-input').focus();
});

$('play-button').addEventListener('click', async () => {
  if (!state.items.length) return search('top songs');
  if (state.index < 0) return loadTrack(0);
  if (audio.paused) {
    try { await audio.play(); } catch (_) {}
  } else audio.pause();
});
$('prev-button').addEventListener('click', previousTrack);
$('next-button').addEventListener('click', nextTrack);

$('shuffle-button').addEventListener('click', () => {
  for (let i = state.items.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [state.items[i], state.items[j]] = [state.items[j], state.items[i]];
  }
  state.index = -1;
  renderRows();
  setStatus('Queue shuffled');
});

$('loop-button').addEventListener('click', (event) => {
  state.loop = !state.loop;
  event.currentTarget.style.opacity = state.loop ? '1' : '.45';
});

$('volume').addEventListener('input', (event) => { audio.volume = Number(event.target.value); });
$('scrubber').addEventListener('input', (event) => {
  if (Number.isFinite(audio.duration)) audio.currentTime = (Number(event.target.value) / 1000) * audio.duration;
});

$('theme-button').addEventListener('click', () => document.documentElement.classList.toggle('light'));
$('hide-button').addEventListener('click', () => document.body.classList.toggle('stealth'));
$('brand-button').addEventListener('click', () => search('top songs'));

document.querySelectorAll('.nav-item').forEach((button) => {
  button.addEventListener('click', () => {
    document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
    button.classList.add('active');
    const view = button.dataset.view;
    if (view === 'home') search('top songs');
    if (view === 'explore') search('new music');
    if (view === 'library') search('your favorite songs');
  });
});

document.addEventListener('keydown', (event) => {
  if (event.code === 'Space' && event.target.tagName !== 'INPUT') {
    event.preventDefault();
    $('play-button').click();
  }
  if (event.key === 'Escape') document.body.classList.toggle('stealth');
});

audio.addEventListener('play', () => {
  $('play-button').textContent = 'Ⅱ';
  setStatus('Playing');
  renderRows();
});
audio.addEventListener('pause', () => {
  $('play-button').textContent = '▶';
  renderRows();
});
audio.addEventListener('loadedmetadata', () => { $('duration').textContent = formatTime(audio.duration); });
audio.addEventListener('timeupdate', () => {
  $('elapsed').textContent = formatTime(audio.currentTime);
  if (Number.isFinite(audio.duration) && audio.duration > 0) $('scrubber').value = String(Math.round((audio.currentTime / audio.duration) * 1000));
});
audio.addEventListener('ended', () => {
  if (state.loop) { audio.currentTime = 0; audio.play(); return; }
  nextTrack();
});

audio.volume = 0.85;
search('top songs');
