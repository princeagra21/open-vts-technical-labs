// Snapshot of packet-lab/trace.py output, with editorial notes. No network requests.
const deliveries = [
  {
    "label": "A",
    "sent": "09:00:00",
    "received": "09:00:02",
    "live": "09:00:00",
    "pin": 0,
    "lng": "78.0000",
    "age": 2,
    "history": [
      "A"
    ],
    "title": "First fix",
    "why": "The map gets its first pin. A is now the only point in the route."
  },
  {
    "label": "C",
    "sent": "09:00:20",
    "received": "09:00:22",
    "live": "09:00:20",
    "pin": 2,
    "lng": "78.0020",
    "age": 2,
    "history": [
      "A",
      "C"
    ],
    "title": "New fix",
    "why": "C is newer than A. Move the marker east. There’s a gap of 20 seconds between measurements."
  },
  {
    "label": "C",
    "sent": "09:00:20",
    "received": "09:00:23",
    "live": "09:00:20",
    "pin": 2,
    "lng": "78.0020",
    "age": 3,
    "history": [
      "A",
      "C"
    ],
    "title": "Retry",
    "why": "C arrives again with the same time and serial. Keep one copy. The duplicate doesn’t make the location any fresher."
  },
  {
    "label": "B",
    "sent": "09:00:10",
    "received": "09:00:26",
    "live": "09:00:20",
    "pin": 2,
    "lng": "78.0020",
    "age": 6,
    "history": [
      "A",
      "B",
      "C"
    ],
    "title": "Late fix",
    "why": "B fills the gap between A and C. The route gains a point and the marker stays at C."
  },
  {
    "label": "X",
    "sent": "09:00:30",
    "received": "09:00:32",
    "live": "09:00:20",
    "pin": 2,
    "lng": "78.0020",
    "age": 12,
    "history": [
      "A",
      "B",
      "C"
    ],
    "title": "No fix",
    "why": "The device has made contact. Its validity flag is clear, so the marker still shows C, now 12 seconds old."
  },
  {
    "label": "D",
    "sent": "09:00:40",
    "received": "09:00:42",
    "live": "09:00:40",
    "pin": 4,
    "lng": "78.0040",
    "age": 2,
    "history": [
      "A",
      "B",
      "C",
      "D"
    ],
    "title": "Recovery",
    "why": "D supplies a new valid fix. The marker moves forward. The route still has a gap where the receiver lost its fix."
  }
];
const diagram = document.querySelector('#replay');
const buttons = diagram.querySelectorAll('button[data-step]');
const set = (name, value) => { diagram.querySelector('[data-out="' + name + '"]').textContent = value; };

function selectDelivery(index) {
  const d = deliveries[index];
  buttons.forEach((button, i) => button.setAttribute('aria-pressed', String(index === i)));
  set('label', d.label + ' · ' + d.title);
  set('why', d.why);
  set('history', d.history.join(' → '));
  set('live', d.live);
  set('age', d.age + ' s');
  set('lng', d.lng + '° E');
  set('fix', d.sent);
  set('received', d.received);
  diagram.querySelector('#pin').setAttribute('transform', 'translate(' + (66 + 135*d.pin) + ',112)');
  diagram.querySelectorAll('[data-point]').forEach(dot => {
    dot.classList.toggle('known', d.history.includes(dot.dataset.point));
    dot.classList.toggle('attempt', d.label === dot.dataset.point);
  });
}
buttons.forEach((button, i) => button.addEventListener('click', () => selectDelivery(i)));
selectDelivery(3);
diagram.querySelector('.steps').hidden = false;
