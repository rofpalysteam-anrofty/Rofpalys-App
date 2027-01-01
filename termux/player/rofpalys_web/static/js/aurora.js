/* Rofpalys Web - Aurora look: the small script part (the look itself is css/aurora.css)
   - html.is-playing   the record in the player capsule spins only while a song plays
   - --prog (0-100)    the progress ring around the cover in the capsule / mini player
   - html.lite         "Lite" for weak phones: no moving aurora, no blur (automatic, or the switch in Settings > General)
   - --mx / --my       the light that follows the pointer over a card
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later */
(function () {
  'use strict';
  const RW = window.RW, de = document.documentElement;

  /** light by default where it matters: every phone / tablet (touch), a browser that asks to save data, a computer with very few cores - and for a while after the
      Android app's WebView process died (the app says so). Lite only drops blur and big animations; everything works as before. The person's own choice (Settings) wins. */
  RW.autoLite = () => {
    const nav = navigator, c = nav.connection || {}, touch = matchMedia('(pointer: coarse)').matches, cores = nav.hardwareConcurrency || 8;
    try { if (window.RofpalysApp && window.RofpalysApp.safeMode && window.RofpalysApp.safeMode()) return true; } catch (e) { /* no bridge */ }
    return c.saveData === true || touch || cores <= 2;
  };
  RW.liteOn = () => { const v = RW.lsGet('lite', null); return v === null || v === undefined || v === '' ? RW.autoLite() : v === true || v === 'true' || v === 1 || v === '1'; };
  RW.setLite = on => { RW.lsSet('lite', !!on); applyLite(); };
  function applyLite() { de.classList.toggle('lite', RW.liteOn()); }
  applyLite();
  /** the phone is short of memory (the Android app tells): drop the effects at once, for this session; the caches may go */
  addEventListener('rofpalys-lowmem', () => { de.classList.add('lite', 'lowmem'); try { RW.emit('lowmem'); } catch (e) { /* not ready */ } });

  /* ---- spinning record + progress ring */
  const setPlaying = on => de.classList.toggle('is-playing', !!on);
  let last = -1;
  function ring(t, dur) {
    const p = dur > 0 ? Math.max(0, Math.min(100, t / dur * 100)) : 0, q = Math.round(p * 2) / 2;            // half-percent steps: no repaint for nothing
    if (q === last) return; last = q;
    document.querySelectorAll('.bar, .mini, .np-cover-box').forEach(el => el.style.setProperty('--prog', q));
  }
  RW.on('player:state', on => setPlaying(on));
  const PL = RW.player, tick = () => ring(PL.now(), PL.duration());
  RW.on('player:time', tick); RW.on('player:track', () => { last = -1; tick(); });
  setInterval(() => { if (PL.playing && !document.hidden) tick(); }, 500);
  setPlaying(PL.playing);

  /* ---- the light of a card follows the pointer (mouse only, never in Lite) */
  const fine = matchMedia('(hover: hover) and (pointer: fine)');
  let raf = 0, ev = null;
  addEventListener('pointermove', e => {
    if (!fine.matches || e.pointerType !== 'mouse' || de.dataset.theme !== 'aurora' || de.classList.contains('lite') || de.classList.contains('nomotion')) return;
    ev = e; if (raf) return;
    raf = requestAnimationFrame(() => {
      raf = 0; const t = ev && ev.target; if (!t || !t.closest) return;
      const c = t.closest('.card, .v-quick'); if (!c) return;
      const r = c.getBoundingClientRect();
      c.style.setProperty('--mx', Math.round(ev.clientX - r.left) + 'px'); c.style.setProperty('--my', Math.round(ev.clientY - r.top) + 'px');
    });
  }, { passive: true });
})();
