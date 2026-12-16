/* evanlopez.com — tiny, dependency-free */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];

  // mobile menu
  const btn = $('.menu-btn'), nav = $('.nav');
  if (btn && nav) {
    btn.addEventListener('click', () => {
      const open = btn.getAttribute('aria-expanded') !== 'true';
      btn.setAttribute('aria-expanded', open); nav.classList.toggle('open', open);
    });
    $$('.nav a').forEach(a => a.addEventListener('click', () => { btn.setAttribute('aria-expanded', 'false'); nav.classList.remove('open'); }));
  }

  // keep "Next: Fri, Oct 2" fresh between builds (Austin time)
  $$('time[data-weekly]').forEach(t => {
    const wd = (+t.dataset.weekly + 1) % 7;                     // data uses Mon=0; JS uses Sun=0
    const [h, m] = t.dataset.time.split(':').map(Number);
    const now = new Date(new Date().toLocaleString('en-US', { timeZone: 'America/Chicago' }));
    const d = new Date(now); d.setHours(h, m, 0, 0);
    d.setDate(d.getDate() + ((wd - d.getDay() + 7) % 7));
    if (d < now) d.setDate(d.getDate() + 7);
    t.textContent = d.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
  });

  // click-to-load YouTube (no third-party JS until someone presses play)
  $$('.yt-facade').forEach(el => el.addEventListener('click', () => {
    const f = document.createElement('iframe');
    f.src = `https://www.youtube-nocookie.com/embed/${el.dataset.yt}?autoplay=1&playsinline=1`;
    f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen'; f.title = el.getAttribute('aria-label') || 'Video';
    el.replaceChildren(f);
  }, { once: true }));

  // click-to-load Spotify
  $$('.spot-facade').forEach(el => el.addEventListener('click', () => {
    const f = document.createElement('iframe');
    f.className = 'spot-embed'; f.loading = 'lazy'; f.title = 'Seven Minutes in Evan on Spotify';
    f.allow = 'autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture';
    f.src = `https://open.spotify.com/embed/show/${el.dataset.spotify}?theme=0`;
    el.replaceWith(f);
  }, { once: true }));

  // bot check for the fan form (Brevo form CAPTCHA). Loads only once someone starts typing.
  const capSrc = { turnstile: 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit',
                   recaptcha: 'https://www.google.com/recaptcha/api.js?render=explicit' };
  let capLoad;
  const loadCaptcha = kind => capLoad || (capLoad = new Promise((ok, bad) => {
    const sc = document.createElement('script'); sc.src = capSrc[kind]; sc.async = true;
    sc.onload = () => { const wait = () => (window[kind === 'turnstile' ? 'turnstile' : 'grecaptcha']?.render ? ok() : setTimeout(wait, 50)); wait(); };
    sc.onerror = bad; document.head.appendChild(sc);
  }));
  const startCaptcha = form => {
    const kind = form.dataset.captcha;
    if (!kind || form._cap) return form._cap;
    return (form._cap = loadCaptcha(kind).then(() => {
      const slot = $('.captcha-slot', form);
      if (kind === 'turnstile') {
        form._wid = turnstile.render(slot, { sitekey: form.dataset.sitekey, appearance: 'interaction-only', theme: 'dark', size: 'flexible' });
        form._token = () => turnstile.getResponse(form._wid);
        form._resetCap = () => turnstile.reset(form._wid);
      } else {
        form._wid = grecaptcha.render(slot, { sitekey: form.dataset.sitekey, theme: 'dark' });
        form._token = () => grecaptcha.getResponse(form._wid);
        form._resetCap = () => grecaptcha.reset(form._wid);
      }
    }));
  };
  const until = (fn, ms) => new Promise(ok => { const t0 = Date.now(); const tick = () => (fn() || Date.now() - t0 > ms ? ok(fn()) : setTimeout(tick, 150)); tick(); });

  // forms → Brevo sign-up form or FormSubmit (ajax)
  $$('form[data-endpoint]').forEach(form => {
    form._t0 = Date.now();
    if (form.dataset.captcha) ['focusin', 'pointerdown'].forEach(evt => form.addEventListener(evt, () => startCaptcha(form), { once: true }));
    form.addEventListener('submit', async ev => {
      ev.preventDefault();
      const note = $('.form-note', form), b = $('button[type=submit]', form), label = b.textContent;
      const city = ($('[name=CITY]', form)?.value || '').trim();
      const done = () => {
        form.reset();
        note.className = 'form-note ok';
        note.textContent = (form.dataset.ok || (form.classList.contains('signup') ? "You're on the list. Talk soon." : "Got it. I'll get back to you soon."))
          .replace('{city}', city || 'your city');
      };
      // bots: hidden field filled, or sent faster than a person can type → act normal, send nothing
      const hp = $('.hp', form);
      if ((hp && hp.value) || Date.now() - form._t0 < 2500) { done(); return; }
      b.disabled = true; b.textContent = 'Sending…';
      try {
        const body = new FormData(form);
        if (form.dataset.captcha) {
          await startCaptcha(form);
          const token = await until(form._token, 8000);
          if (!token) throw new Error('captcha');
          form.dataset.captchaField.split(',').forEach(n => body.set(n.trim(), token));
        }
        const res = await fetch(form.dataset.endpoint, { method: 'POST', headers: { Accept: 'application/json' }, body });
        const data = await res.json().catch(() => ({}));
        if (!res.ok || data.success === false) throw new Error(res.status);
        done();
        if (window.gtag) gtag('event', form.classList.contains('signup') ? 'sign_up' : 'generate_lead');
      } catch {
        note.className = 'form-note err';
        note.innerHTML = 'That didn’t go through. Try once more, or email <a href="mailto:contact@evanlopez.com">contact@evanlopez.com</a>.';
      } finally { b.disabled = false; b.textContent = label; form._resetCap?.(); }
    });
  });

  // copy buttons (press kit)
  $$('[data-copy]').forEach(b => b.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText($('#' + b.dataset.copy).innerText.trim()); b.textContent = 'Copied'; }
    catch { b.textContent = 'Select & copy'; }
    setTimeout(() => (b.textContent = 'Copy'), 1800);
  }));

  // track outbound clicks that matter (tickets, listen, follow)
  document.addEventListener('click', e => {
    const a = e.target.closest('a[href^="http"]');
    if (a && window.gtag && !a.href.includes(location.hostname)) gtag('event', 'click_out', { link_url: a.href, link_text: a.textContent.trim().slice(0, 40) });
  });

  // gentle reveal (skipped for reduced motion)
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches && 'IntersectionObserver' in window) {
    const io = new IntersectionObserver(es => es.forEach(x => { if (x.isIntersecting) { x.target.classList.add('in'); io.unobserve(x.target); } }), { rootMargin: '0px 0px -8% 0px' });
    $$('.sec-head, .tile, .date-row, .weekly, .empty-tour, .frame, .latest, .merch-drop, .tf-card, .ep-card, .club').forEach(el => { el.classList.add('reveal'); io.observe(el); });
  }
})();
