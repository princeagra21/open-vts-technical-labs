(() => {
  const section = document.getElementById("stream");
  const controls = section.querySelector(".read-buttons");
  const note = document.getElementById("read-note");
  const rows = section.querySelectorAll("tbody tr");
  const bars = section.querySelectorAll(".bytebar div");
  const messages = [
    ["7 bytes buffered", "The hatched area holds the start of A. Its length byte tells the reader to wait for 11 more bytes."],
    ["Login A complete · 4 bytes buffered", "The solid area is A. Keep the hatched prefix 78 78 0F 01 for B. Sixteen more bytes will complete it."],
    ["Both logins complete · buffer empty", "The final 16 bytes finish B. Match each reply to its own serial, 00 2A for A and 00 2B for B."]
  ];
  function choose(index) {
    section.dataset.read = String(index + 1);
    [...controls.children].forEach((button,i) => {
      button.setAttribute("aria-pressed", String(i === index));
      rows[i].setAttribute("aria-current", String(i === index));
    });
    bars.forEach((bar,i) => {
      const finished = index === 2 || (index === 1 && i < 2);
      bar.dataset.state = finished ? "complete" : i === index * 2 ? "tail" : "waiting";
    });
    const title = document.createElement("strong");
    title.textContent = messages[index][0];
    note.replaceChildren(title, messages[index][1]);
  }
  [...controls.children].forEach((button,i) => button.addEventListener("click", () => choose(i)));
  choose(1);
  controls.hidden = note.hidden = false;
})();
