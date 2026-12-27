// Opens and closes the hangout pop-ups. The browser's <dialog> element
// handles the Esc key, the dimmed background and keyboard focus.

document.querySelectorAll("[data-opens]").forEach((button) => {
  button.addEventListener("click", () => {
    document.getElementById(button.dataset.opens).showModal();
  });
});

document.querySelectorAll("dialog.modal").forEach((modal) => {
  modal.querySelector("[data-closes]").addEventListener("click", () => {
    modal.close();
  });

  // The content fills the modal, so a click on the modal itself is outside the
  // box. The press must start there too, so dragging to select text in a form
  // and letting go outside doesn't close it.
  let pressedOutside = false;
  modal.addEventListener("pointerdown", (event) => {
    pressedOutside = event.target === modal;
  });
  modal.addEventListener("click", (event) => {
    if (pressedOutside && event.target === modal) {
      modal.close();
    }
  });
});

// The server marks a modal to open right away after someone tries to join.
const openNow = document.querySelector("[data-open-now]");
if (openNow) {
  openNow.showModal();
}

// Remove ?joined=3 from the address, so a refresh doesn't show "You're in!" again.
if (new URLSearchParams(location.search).has("joined")) {
  history.replaceState(null, "", location.pathname);
}
