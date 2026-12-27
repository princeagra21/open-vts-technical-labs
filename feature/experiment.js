// Only enhance controls once JS is available. Default findings are part of the HTML.
(() => {
  'use strict';
  const get = id => document.getElementById(id);
  function buttons(id, change) {
    const box = get(id);
    const choices = Array.from(box.querySelectorAll('button'));
    for (const choice of choices) {
      choice.addEventListener('click', () => {
        for (const item of choices) item.setAttribute('aria-pressed', String(item === choice));
        change(choice.dataset);
      });
    }
    box.hidden = false;
  }

  // Observations from study/track-501.csv. The reference window is [27.5, 35.9) s.
  const schedules = [
    [6, 30, 'No point inside', 'At 6 s the truck was 178.3 ft along the road. At 36 s it was at 1,104.6 ft, just beyond the 1,100 ft boundary.'],
    [5, 30, 'Inside at 35 s', 'The clock starts one second earlier. The second point lands at 1,066.3 ft, about 34 ft before the far edge.'],
    [1, 5, 'Inside at 31 s', 'The truck was at 920.5 ft. Now the 26 s and 36 s observations bracket a recorded position inside the strip.']
  ];
  buttons('timer-options', option => {
    const [start, step, title, message] = schedules[option.case];
    const points = [];
    for (let t = start; t <= 63.7; t += step) {
      const dot = document.createElement('i');
      dot.style.left = (100 * t / 64) + '%';
      if (t >= 27.5 && t < 35.9) dot.className = 'hit';
      dot.title = t + ' seconds';
      points.push(dot);
    }
    get('pings').replaceChildren(...points);
    get('finding').textContent = title;
    get('explain').textContent = message;
    document.querySelector('.timeplot').setAttribute('aria-label', title + '. ' + message);
  });

  // Miss counts from study/results.csv, for the three zones centred on 950 feet.
  const misses = {"100":[2678,9231,16022,22834,36534,77634],"300":[0,2359,8152,14470,27736,68836],"600":[0,0,748,4516,15806,55565]};
  const bars = Array.from(document.querySelectorAll('.barline'));
  buttons('zone-options', ({width}) => {
    const counts = misses[width];
    bars.forEach((bar, index) => {
      const pct = 100 * counts[index] / (137 * Number(bar.dataset.seconds) * 10);
      bar.querySelector('i').style.width = pct + '%';
      bar.querySelector('b').textContent = pct.toFixed(1) + '%';
    });
    get('summary').textContent = width + ' ft zone · At 30 seconds, ' +
      counts[4].toLocaleString('en-US') + ' of 41,100 cases missed.';
  });
})();
