(() => {
  'use strict';
  const root = document.getElementById('mount');
  if (!root) return;
  const get = selector => root.querySelector(selector);
  const all = selector => Array.from(root.querySelectorAll(selector));
  const pl = document.documentElement.lang === 'pl';
  const menu = get('#menu');
  const links = get('#links');
  const wide = window.matchMedia('(min-width: 866px)');

  function setMenu(open) {
    menu.setAttribute('aria-expanded', String(open));
    links.classList.toggle('open', open);
  }
  menu.addEventListener('click', () => {
    const open = !links.classList.contains('open');
    setMenu(open);
    if (open) links.querySelector('a').focus({preventScroll: true});
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && links.classList.contains('open')) {
      setMenu(false);
      menu.focus();
    }
  });
  document.addEventListener('click', event => {
    if (!menu.contains(event.target) && links.classList.contains('open')) setMenu(false);
  });
  document.addEventListener('focusin', event => {
    if (!event.target.closest('header') && links.classList.contains('open')) setMenu(false);
  });
  wide.addEventListener('change', () => setMenu(false));

  root.classList.add('has-menu');
  // Leave the entire index accessible on small screens without JavaScript.
  const contents = get('#policy-index');
  if (contents) {
    const toggle = document.createElement('button');
    toggle.className = 'policy-toggle';
    toggle.type = 'button';
    toggle.textContent = get('#topics').textContent;
    toggle.setAttribute('aria-controls', contents.id);
    toggle.setAttribute('aria-expanded', 'false');
    toggle.addEventListener('click', () => {
      toggle.setAttribute('aria-expanded', String(toggle.getAttribute('aria-expanded') !== 'true'));
    });
    contents.before(toggle);
  }
  // Article translations have dedicated URLs. The section tracking is only for the homepage.
  if (get('.hero')) {
    const language = get('#lang');
    const alternate = language.getAttribute('href');
    // Switching languages keeps visitors in the section they are reading.
    const sections = all('main section[id]');
    const items = all('#links a');
    let active;
    function refresh() {
      let id = '';
      if (window.scrollY >= 130) {
        for (const section of sections) {
          if (section.getBoundingClientRect().top <= window.innerHeight * 0.32) id = section.id;
        }
        if (window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 4) {
          // Several links may reach the same scroll position near the footer.
          const target = document.getElementById(location.hash.slice(1));
          const inView = target && (sections.includes(target) || target.id === 'social') &&
            target.getBoundingClientRect().top >= get('header').offsetHeight - 4;
          id = inView ? target.id : 'support';
        }
      }
      if (id === active) return;
      active = id;
      for (const item of items) {
        if (item.hash === '#' + id) item.setAttribute('aria-current', 'location');
        else item.removeAttribute('aria-current');
      }
      // The press review has no matching section on the English page.
      language.href = alternate + (id && id !== 'recenzja' ? '#' + id : '');
    }
    window.addEventListener('scroll', refresh, {passive: true});
    window.addEventListener('resize', refresh);
    window.addEventListener('hashchange', refresh);
    window.addEventListener('load', refresh);
    refresh();
  }

  // All thumbnails, store buttons and support links work without dialog support.
  const gallery = get('#screenshotLightbox');
  const codes = get('#codes');
  if (!codes || typeof codes.showModal !== 'function') return;
  const shots = all('[data-shot]');
  const image = get('#picture');
  const viewer = get('.picture');
  const enlarge = get('#enlarge');
  let current = 0;
  let previousFocus;
  function openDialog(dialog, trigger) {
    previousFocus = trigger;
    dialog.showModal();
    document.body.classList.add('locked');
    dialog.querySelector('.close').focus({preventScroll: true});
  }
  for (const dialog of [gallery, codes].filter(Boolean)) {
    dialog.querySelector('.close').addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', event => {
      if (event.target === dialog) dialog.close();
    });
    dialog.addEventListener('close', () => {
      document.body.classList.remove('locked');
      previousFocus?.focus({preventScroll: true});
    });
  }
  if (gallery && shots.length) {
    function zoom(enabled) {
      viewer.classList.toggle('zoom', enabled);
      enlarge.setAttribute('aria-pressed', String(enabled));
      enlarge.querySelector('span').textContent = enabled
        ? (pl ? 'Pomniejsz' : 'Zoom out') : (pl ? 'Powiększ' : 'Zoom in');
      if (enabled) {
        viewer.tabIndex = 0;
        viewer.scrollLeft = (viewer.scrollWidth - viewer.clientWidth) / 2;
        viewer.scrollTop = (viewer.scrollHeight - viewer.clientHeight) / 2;
      } else {
        viewer.removeAttribute('tabindex');
        viewer.scrollLeft = viewer.scrollTop = 0;
      }
    }
    function display(index) {
      current = (index + shots.length) % shots.length;
      const shot = shots[current];
      image.src = shot.href;
      image.alt = shot.querySelector('img').alt;
      get('#caption').textContent = shots.length === 1 ? image.alt : image.alt + ' · ' + (current + 1) + ' / ' + shots.length;
      zoom(false);
    }
    shots.forEach((shot, index) => {
      shot.addEventListener('click', event => {
        if (event.ctrlKey || event.shiftKey || event.altKey || event.metaKey || event.button !== 0) return;
        event.preventDefault();
        display(index);
        openDialog(gallery, shot);
      });
    });
    get('.prev')?.addEventListener('click', () => display(current - 1));
    get('.next')?.addEventListener('click', () => display(current + 1));
    for (const target of [image, enlarge]) {
      target.addEventListener('click', () => zoom(!viewer.classList.contains('zoom')));
    }
    gallery.addEventListener('keydown', event => {
      if (shots.length < 2 || (event.target === viewer && viewer.classList.contains('zoom'))) return;
      if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
        event.preventDefault();
        display(current + (event.key === 'ArrowRight' ? 1 : -1));
      }
    });
  }

  // Reuse the same store and support destinations as the page links.
  for (const button of all('[data-qr]')) {
    button.addEventListener('click', () => {
      const app = button.dataset.qr === 'app';
      get('#code-title').textContent = app
        ? (pl ? 'Pobierz grę' : 'Get the game') : (pl ? 'Wesprzyj grę' : 'Support the game');
      const sources = app ? all('.download [data-code]') : all('#support [data-code]');
      const cards = sources.map(source => {
        const link = document.createElement('a');
        link.href = source.href;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        const img = document.createElement('img');
        const code = source.dataset.code;
        const imageCode = code === 'app-store' && !pl ? 'app-store-en' : code;
        img.src = '/assets/qr/' + imageCode + '.png' + (code === 'app-store' ? '?v=20261223c' : '');
        img.width = img.height = 380;
        img.alt = '';
        link.append(img, source.dataset.caption);
        return link;
      });
      get('#qr-grid').replaceChildren(...cards);
      openDialog(codes, button);
    });
  }
  root.classList.add('has-dialogs');
})();
