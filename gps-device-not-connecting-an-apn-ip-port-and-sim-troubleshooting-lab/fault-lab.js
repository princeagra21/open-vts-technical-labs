(() => {
  const viewer = document.getElementById('viewer');
  if (typeof viewer?.showModal !== 'function') return;
  const viewport = document.getElementById('viewport');
  const scale = document.getElementById('scale');
  const original = document.getElementById('original');
  const title = document.getElementById('viewer-title');
  let opener, image, focus;

  function zoom(native, point = focus) {
    viewport.classList.toggle('native', native);
    scale.textContent = native ? 'Fit to screen' : 'Actual size';
    scale.setAttribute('aria-pressed', String(native));
    viewport.scrollTo(native ? point.x * image.clientWidth - viewport.clientWidth / 2 : 0,
                      native ? point.y * image.clientHeight - viewport.clientHeight / 2 : 0);
  }

  for (const link of document.querySelectorAll('a[data-inspect]')) {
    link.addEventListener('click', event => {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
      const figure = link.closest('.capture');
      const source = figure.querySelector('.frame img');
      if (!source.naturalWidth) return;
      event.preventDefault();
      opener = link;
      title.textContent = 'Open VTS / ' + figure.dataset.screen;
      original.href = link.href;
      image = new Image();
      image.src = source.src;
      image.alt = source.alt;
      viewport.replaceChildren(image);
      const lens = figure.querySelector('.lens img');
      focus = lens ? {
        x: (50 - parseFloat(lens.style.left)) / parseFloat(lens.style.width),
        y: (50 - parseFloat(lens.style.top)) / 100 * lens.parentElement.clientHeight / lens.clientHeight
      } : {x: 0.5, y: 0.19};
      viewer.showModal();
      zoom(false);
    });
  }
  scale.addEventListener('click', () => {
    zoom(!viewport.classList.contains('native'));
    viewport.focus({preventScroll:true});
  });
  viewport.addEventListener('click', event => {
    if (viewport.classList.contains('native')) return zoom(false);
    const box = image.getBoundingClientRect();
    const fit = Math.min(box.width / image.naturalWidth, box.height / image.naturalHeight);
    zoom(true, {
      x: 0.5 + (event.clientX - box.left - box.width / 2) / (image.naturalWidth * fit),
      y: 0.5 + (event.clientY - box.top - box.height / 2) / (image.naturalHeight * fit)
    });
  });
  document.getElementById('dismiss').addEventListener('click', () => viewer.close());
  viewer.addEventListener('click', event => {
    if (event.target === viewer) viewer.close();
  });
  viewer.addEventListener('close', () => {
    if (viewer.open) return;
    viewport.replaceChildren();
    opener.focus({preventScroll:true});
  });
})();

// Observation times are on the same UTC day. Only these fictional reports are evaluated.
(() => {
  const box = document.querySelector('#experiment');
  const bar = box.querySelector('.choices');
  const buttons = [...bar.querySelectorAll('button')];
  const rows = [...box.querySelectorAll('.position-rows > div')];
  const reports = [{"name":"P1","vehicle":"Van R","arrival":"09:01:14","fix":"08:54:00","status":"Valid"},{"name":"P2","vehicle":"Van R","arrival":"09:03:12","fix":"09:03:10","status":"Invalid"},{"name":"P3","vehicle":"Van R","arrival":"09:04:20","fix":"09:04:18","status":"Valid"}];
  const inWindow = time => time >= '09:00:00' && time < '09:05:00';
  function select(mode) {
    let count = 0;
    rows.forEach((row, i) => {
      row.hidden = i === 2 && mode !== 2;
      if (row.hidden) return;
      const record = reports[i];
      const received = i === 0 && mode === 1 ? '09:04:20' : record.arrival;
      const good = record.vehicle === 'Van R' && record.status === 'Valid' &&
        inWindow(record.fix) && inWindow(received) && received >= record.fix;
      if (good) count++;
      row.querySelector('.received').textContent = received;
      row.dataset.result = good ? 'pass' : 'skip';
      row.querySelector('.verdict').textContent = good ? 'Include' :
        record.status !== 'Valid' ? 'Invalid position' : 'Earlier fix';
    });
    box.querySelector('.readout strong').textContent = count + (count === 1 ? ' qualifying fix' : ' qualifying fixes');
    box.querySelector('.readout span').textContent = [
      'P1 is old. P2 is invalid.',
      'P1 arrived later. Its position time is still 08:54:00.',
      'Only P3 qualifies. Compare it with the user’s view.'
    ][mode];
    buttons.forEach((b, i) => b.setAttribute('aria-pressed', String(i === mode)));
  }
  buttons.forEach((b,i) => b.addEventListener('click', () => select(i)));
  select(0);
  bar.hidden = false;
})();
