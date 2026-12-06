"use strict";
const jump = document.getElementById("verse-jump");
if (jump) {
  jump.hidden = false;
  jump.addEventListener("submit", event => {
    event.preventDefault();
    const anchor = document.getElementById("verse-" + jump.elements.number.value);
    if (anchor) {
      location.hash = anchor.id;
      anchor.focus({ preventScroll: true });
    }
  });
}
