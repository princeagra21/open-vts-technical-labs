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

(() => {
  const box = document.querySelector('#experiment');
  const label = (selector, text) => box.querySelector(selector).textContent = text;
  const choices = box.querySelector('.choices');
  const buttons = [...choices.querySelectorAll('button')];
  // Compare the same synthetic increments under three explicit UTC rules.
  const rows = [["E1","V-07","2026-01-10T21:59:00Z",400],["E2","V-07","2026-01-10T22:00:00Z",200],["E3","V-07","2026-01-10T23:50:00Z",1800],["E4","V-07","2026-01-11T00:10:00Z",1200],["E5","V-08","2026-01-11T01:00:00Z",500],["E6","V-07","2026-01-11T05:59:00Z",800],["E7","V-07","2026-01-11T06:00:00Z",600]];
  const start = '2026-01-10T22:00:00Z';
  const end = '2026-01-11T06:00:00Z';
  function change(index) {
    const kept = rows.filter(([,van,time]) => van === 'V-07' &&
      (index === 2 || (time >= start && (index === 1 ? time <= end : time < end))));
    const metres = kept.reduce((sum,row) => sum + row[3],0);
    label('#end-rule', ['11 Jan · exclude','11 Jan · include','11 Jan · full day'][index]);
    label('#boundary', ['E7 goes to mornings','E7 joins the total','E1 and E7 both count'][index]);
    label('.sequence div:first-child small', index === 2 ? '10 Jan · full day' : '10 Jan · include');
    label('.sequence div:first-child span', index === 2 ? 'E1 also counts' : 'E2 opens the shift');
    box.querySelector('.sequence div:last-child').classList.toggle('filled', index !== 0);
    label('.readout strong', metres.toLocaleString('en-US') + ' m');
    label('.readout span', kept.map(row => row[0]).join(' + '));
  }
  buttons.forEach((button, index) => button.addEventListener('click', () => {
    buttons.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    change(index);
  }));
  change(0);
  choices.hidden = false;
})();
