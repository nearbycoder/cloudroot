// Cloudroot website: a small amount of game feel. Everything here is progressive: without it the page
// still shows every section, every biome and every download link.
(() => {
  'use strict';
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const root = document.documentElement;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const REPO = 'nearbycoder/cloudroot';

  // ------------------------------------------------------------------ sound (only ever after a click)
  const sfxCache = {};
  function sfx(name, vol = 0.4) {
    try {
      const a = (sfxCache[name] ||= new Audio(`media/sfx/${name}.mp3`));
      const c = a.cloneNode(); c.volume = vol; c.play().catch(() => {});
    } catch (e) { /* no audio, no problem */ }
  }

  // ------------------------------------------------------------------ day and night
  function setTime(t, save) {
    root.dataset.time = t;
    $('meta[name="theme-color"]').content = t === 'night' ? '#2A336E' : '#8CCFE6';
    $$('.clock').forEach(b => b.setAttribute('aria-pressed', String(t === 'night')));
    if (save) try { localStorage.setItem('cloudroot-time', t); } catch (e) {}
  }
  setTime(root.dataset.time || 'day', false);
  $$('.clock').forEach(b => b.addEventListener('click', () => setTime(root.dataset.time === 'night' ? 'day' : 'night', true)));

  // ------------------------------------------------------------------ feat toasts
  let toastEl, toastT;
  function feat(name, desc) {
    if (!toastEl) {
      toastEl = document.createElement('div');
      toastEl.className = 'toast'; toastEl.setAttribute('role', 'status');
      toastEl.innerHTML = '<img src="img/s/ui_star.webp" width="256" height="256" alt=""><div><small>Feat unlocked</small><b></b><span></span></div>';
      document.body.append(toastEl);
    }
    $('b', toastEl).textContent = name; $('span', toastEl).textContent = desc;
    const img = $('img', toastEl); img.style.animation = 'none'; void img.offsetWidth; img.style.animation = '';
    toastEl.classList.add('on'); sfx('feat', 0.35);
    clearTimeout(toastT); toastT = setTimeout(() => toastEl.classList.remove('on'), 3600);
  }

  // ------------------------------------------------------------------ the HUD: level follows the scroll, goal follows the section
  const hud = $('#hud'), lvEl = $('#lv'), xpEl = $('#xp'), glimsEl = $('#glims'), goalEl = $('#goal'), hero = $('#top');
  let lastLv = 1, ticking = false;
  function onScroll() {
    ticking = false;
    const max = Math.max(1, document.documentElement.scrollHeight - innerHeight);
    const p = Math.min(1, Math.max(0, scrollY / max));
    const lvF = 1 + p * 41; // the bot finished on level 42
    const lv = Math.floor(lvF);
    hud.classList.toggle('on', scrollY > hero.offsetHeight * 0.55);
    if (lv !== lastLv) {
      lvEl.textContent = lv;
      const badge = lvEl.parentElement; badge.classList.remove('bump'); void badge.offsetWidth; badge.classList.add('bump');
      lastLv = lv;
    }
    xpEl.style.width = (lv >= 42 ? 100 : (lvF - lv) * 100).toFixed(1) + '%';
    glimsEl.textContent = Math.round(Math.pow(p, 1.7) * 25000).toLocaleString('en-US');
  }
  addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  addEventListener('resize', onScroll);
  onScroll();

  const defaultGoal = goalEl.innerHTML;
  let curGoal = null;
  function setGoal(sec) {
    if (sec === curGoal) return;
    curGoal = sec;
    if (!sec) { goalEl.innerHTML = defaultGoal; return; }
    const [title, sub] = sec.dataset.goal.split('|');
    goalEl.replaceChildren(Object.assign(document.createElement('b'), { textContent: title }), Object.assign(document.createElement('span'), { textContent: sub || '' }));
    goalEl.classList.remove('flip'); void goalEl.offsetWidth; goalEl.classList.add('flip');
  }
  const goalSecs = $$('[data-goal]');
  if ('IntersectionObserver' in window) {
    const seen = new Map();
    const io = new IntersectionObserver(es => {
      es.forEach(e => seen.set(e.target, e.isIntersecting));
      const active = goalSecs.filter(s => seen.get(s)).pop();
      setGoal(active || null);
    }, { rootMargin: '-45% 0px -50% 0px' });
    goalSecs.forEach(s => io.observe(s));
  }

  // ------------------------------------------------------------------ reveal on scroll
  const rvs = $$('.rv');
  rvs.forEach(el => { const sib = [...el.parentElement.children].filter(c => c.classList.contains('rv')); el.style.setProperty('--i', Math.min(sib.indexOf(el), 6)); });
  if ('IntersectionObserver' in window && !calm) {
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { rootMargin: '0px 0px -8% 0px' });
    rvs.forEach(el => io.observe(el));
  } else rvs.forEach(el => el.classList.add('in'));

  // ------------------------------------------------------------------ the hero island: click things to harvest them
  const stage = $('#stage'), hint = $('#hint');
  let harvested = 0;
  const kind = n => n.classList.contains('n-tree') || n.classList.contains('n-tree2') ? 'wood' : n.classList.contains('n-gold') ? 'stone' : 'plant';
  const chipColor = { wood: ['#6E9E3A', '#8B5A2B'], stone: ['#B9B0A6', '#E8B33A'], plant: ['#4FAE45', '#E5455B'] };
  $$('.node', stage).forEach(node => {
    let hp = 3;
    node.addEventListener('click', () => {
      if (node.classList.contains('gone')) return;
      const k = kind(node);
      node.classList.remove('hit'); void node.offsetWidth; node.classList.add('hit');
      const sr = stage.getBoundingClientRect(), nr = node.getBoundingClientRect();
      const x = nr.left - sr.left + nr.width / 2, y = nr.top - sr.top + nr.height * 0.55;
      for (let i = 0; i < 5; i++) {
        const c = document.createElement('i');
        c.className = 'pop chip';
        c.style.cssText = `left:${x}px;top:${y}px;background:${chipColor[k][i % 2]};--dx:${(Math.random() * 2 - 1) * 60}px;--dy:${-20 - Math.random() * 50}px`;
        stage.append(c); setTimeout(() => c.remove(), 800);
      }
      hp--;
      if (hp > 0) { sfx('hit_' + k + '_1', 0.35); return; }
      // broken: loot pops out, the node fades, and it regrows a little later
      sfx('break_' + k + '_1', 0.4); setTimeout(() => sfx('pickup_1', 0.3), 260);
      const [icon, name, range] = node.dataset.loot.split(':');
      const [lo, hi] = range.split('-').map(Number);
      const n = lo + Math.floor(Math.random() * (hi - lo + 1));
      const pop = document.createElement('span');
      pop.className = 'pop';
      pop.style.cssText = `left:${x}px;top:${y - 20}px;--dx:${(Math.random() * 2 - 1) * 20}px`;
      pop.innerHTML = `<img src="img/s/${icon}.webp" alt="">+${n} ${name}`;
      stage.append(pop); setTimeout(() => pop.remove(), 1200);
      node.classList.add('gone');
      setTimeout(() => { node.classList.remove('gone', 'hit'); node.classList.add('back'); hp = 3; setTimeout(() => node.classList.remove('back'), 700); }, 2600);
      harvested++;
      if (harvested === 1) { hint.classList.add('done'); feat('First Steps', 'Harvest your first resource'); }
      if (harvested === 10) feat('Busy Paws (well, nearly)', 'The real one takes 250. Download the game!');
    });
  });

  // ------------------------------------------------------------------ the Sky Map
  const BIOMES = {
    meadow: 'Meadow', frost: 'Frostpeak', dunes: 'Sunscorch Dunes', mire: 'Glowshroom Mire', ember: 'Emberfall',
  };
  const layout = [
    ['frost', 'frost', 'frost', 'frost', 'frost'],
    ['ember', 'meadow', 'meadow', 'meadow', 'dunes'],
    ['ember', 'meadow', 'home', 'meadow', 'dunes'],
    ['ember', 'meadow', 'meadow', 'meadow', 'dunes'],
    ['mire', 'mire', 'mire', 'mire', 'mire'],
  ];
  const map = $('#map');
  if (map) {
    const tiles = [];
    layout.forEach((row, z) => row.forEach((b, x) => {
      const biome = b === 'home' ? 'meadow' : b;
      const t = document.createElement('button');
      t.type = 'button'; t.className = 'tile' + (b === 'home' ? ' home' : ''); t.dataset.biome = biome;
      t.style.setProperty('--i', Math.abs(z - 2) + Math.abs(x - 2)); // rise outward from home, like the game
      t.setAttribute('aria-label', b === 'home' ? 'Home island (Meadow)' : `${BIOMES[biome]} island`);
      t.innerHTML = `<img src="img/s/icon_island_${biome}.webp" width="256" height="256" alt="">`;
      if (!(z === 2 || x === 2 || b === 'home')) t.tabIndex = -1; // one tab stop per row/column cross is plenty
      map.append(t); tiles.push(t);
    }));
    const arts = $$('#biomes .biome');
    function pick(biome, fromClick) {
      tiles.forEach(t => { const on = t.dataset.biome === biome; t.classList.toggle('sel', on); t.setAttribute('aria-pressed', String(on)); });
      arts.forEach(a => { const on = a.dataset.biome === biome; a.classList.toggle('on', on); if (on) a.classList.add('in'); });
      if (fromClick) sfx('pickup_1', 0.25);
    }
    map.addEventListener('click', e => { const t = e.target.closest('.tile'); if (t) pick(t.dataset.biome, true); });
    pick('meadow', false);
    if ('IntersectionObserver' in window && !calm) {
      const io = new IntersectionObserver(es => { if (es[0].isIntersecting) { map.classList.add('up'); io.disconnect(); } }, { threshold: 0.35 });
      io.observe(map);
    } else map.classList.add('up');
  }

  // ------------------------------------------------------------------ the skill tree
  const tree = $('#tree'), ptsEl = $('#pts');
  if (tree) {
    let pts = 24, learned = 0;
    const branches = $$('.branch', tree).map(br => $$('.skill', br));
    function refresh() {
      ptsEl.textContent = pts;
      branches.forEach(list => {
        const nxt = list.find(s => !s.classList.contains('on'));
        list.forEach(s => s.classList.toggle('next', s === nxt && pts > 0));
      });
    }
    branches.forEach(list => list.forEach((s, i) => {
      const name = s.nextElementSibling.querySelector('b').textContent;
      s.setAttribute('aria-label', `Learn ${name} (tier ${i + 1})`);
      s.setAttribute('aria-pressed', 'false');
      s.addEventListener('click', () => {
        if (s.classList.contains('on')) return;
        if (!s.classList.contains('next')) { s.classList.remove('no'); void s.offsetWidth; s.classList.add('no'); sfx('error', 0.25); return; }
        s.classList.add('on', 'just'); s.setAttribute('aria-pressed', 'true'); setTimeout(() => s.classList.remove('just'), 600);
        pts--; learned++; sfx('skill', 0.3); refresh();
        if (learned === 12) feat('Scholar', 'Learn 12 skills');
        if (learned === 24) {
          feat('Sage', 'Learn every skill');
          const done = document.createElement('p');
          done.className = 'tree-done';
          done.innerHTML = 'The Skyheart Beacon blueprint is yours. <button type="button" class="btn small blue">Start over</button>';
          $('button', done).addEventListener('click', () => {
            branches.flat().forEach(x => { x.classList.remove('on'); x.setAttribute('aria-pressed', 'false'); });
            pts = 24; learned = 0; done.remove(); refresh();
          });
          tree.after(done);
        }
      });
    }));
    refresh();
  }

  // ------------------------------------------------------------------ music
  const music = $('#music'), listen = $('#listen');
  let playing = null;
  function play(src, btn) {
    const same = playing === src && !music.paused;
    $$('[data-track]').forEach(b => b.classList.remove('playing'));
    listen.setAttribute('aria-pressed', 'false');
    if (same) { music.pause(); playing = null; return; }
    music.src = src; music.volume = 0.6; music.play().catch(() => {});
    playing = src;
    if (btn === listen) listen.setAttribute('aria-pressed', 'true');
    else btn.classList.add('playing');
    if (src.endsWith('title.mp3')) listen.setAttribute('aria-pressed', 'true');
  }
  listen?.addEventListener('click', () => play('media/music-title.mp3', listen));
  $$('[data-track]').forEach(b => b.addEventListener('click', () => play(b.dataset.track, b)));
  music?.addEventListener('pause', () => { if (music.ended || music.paused) { $$('[data-track]').forEach(b => b.classList.remove('playing')); listen.setAttribute('aria-pressed', 'false'); } });

  // ------------------------------------------------------------------ screenshots lightbox
  const lb = $('#lightbox'), lbImg = $('#lb-img'), shots = $$('#gallery img');
  let cur = 0;
  function show(i) {
    cur = (i + shots.length) % shots.length;
    lbImg.src = shots[cur].dataset.full; lbImg.alt = shots[cur].alt;
  }
  if (lb && typeof lb.showModal === 'function') {
    shots.forEach((img, i) => img.parentElement.addEventListener('click', () => { show(i); lb.showModal(); }));
    $('.lb-prev', lb).addEventListener('click', () => show(cur - 1));
    $('.lb-next', lb).addEventListener('click', () => show(cur + 1));
    lb.addEventListener('click', e => { if (e.target === lb) lb.close(); });
    lb.addEventListener('keydown', e => { if (e.key === 'ArrowLeft') show(cur - 1); if (e.key === 'ArrowRight') show(cur + 1); });
  } else shots.forEach(img => img.parentElement.addEventListener('click', () => { location.href = img.dataset.full; }));

  // ------------------------------------------------------------------ downloads: your platform first, plus live version and sizes
  const ua = navigator.userAgent;
  const os = /Android/i.test(ua) ? 'android'
    : /iPhone|iPad|iPod/i.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1) ? 'ios'
    : /Windows/i.test(ua) ? 'windows' : /Macintosh|Mac OS X/i.test(ua) ? 'mac' : /Linux|X11|CrOS/i.test(ua) ? 'linux' : null;
  const label = { mac: 'Mac', windows: 'Windows', linux: 'Linux', android: 'Android' };
  if (os) {
    const card = $(`.get [data-os="${os}"]`);
    if (card) card.classList.add('mine');
    const get = $('#get');
    if (get && label[os]) get.textContent = `Download for ${label[os]}`;
    if (get && os === 'ios') get.textContent = 'iPhone app coming soon';
  }
  const mb = b => (b / 1048576).toFixed(b < 10485760 ? 1 : 0) + ' MB';
  fetch(`https://api.github.com/repos/${REPO}/releases/latest`, { headers: { Accept: 'application/vnd.github+json' } })
    .then(r => r.ok ? r.json() : Promise.reject(r.status))
    .then(rel => {
      const v = (rel.tag_name || '').replace(/^v/, '');
      const when = rel.published_at ? new Date(rel.published_at).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' }) : '';
      if (v) $('#ver').textContent = `Version ${v}${when ? ' · ' + when : ''}`;
      const sizes = Object.fromEntries((rel.assets || []).map(a => [a.name, a.size]));
      $$('.get [data-asset]').forEach(m => {
        const s = sizes[m.dataset.asset];
        if (!s) return;
        const em = document.createElement('em'); em.textContent = `v${v} · ${mb(s)}`; m.append(em);
      });
    })
    .catch(() => {});
})();
