// Lets the user switch between light and dark, and remembers their choice.

const root = document.documentElement;
const deviceDark = window.matchMedia("(prefers-color-scheme: dark)");

// Some browser privacy settings block localStorage. The toggle still works
// then, but the choice is not remembered.
function readSavedTheme() {
  try {
    return localStorage.getItem("theme");
  } catch {
    return null;
  }
}

function saveTheme(theme) {
  try {
    localStorage.setItem("theme", theme);
  } catch {
    // Nothing to do: the theme still changes on this page.
  }
}

// The user's choice if they made one, otherwise the device setting.
function currentTheme() {
  return root.dataset.theme || (deviceDark.matches ? "dark" : "light");
}

const savedTheme = readSavedTheme();
if (savedTheme === "light" || savedTheme === "dark") {
  root.dataset.theme = savedTheme;
}

// The button doesn't exist until the page has been read, so wait for that.
document.addEventListener("DOMContentLoaded", () => {
  const button = document.getElementById("theme-toggle");
  const moon = document.getElementById("icon-moon");
  const sun = document.getElementById("icon-sun");

  // The icon and label show the theme a click will switch to.
  function updateButton() {
    const isDark = currentTheme() === "dark";
    const label = `Switch to ${isDark ? "light" : "dark"} mode`;
    moon.hidden = isDark;
    sun.hidden = !isDark;
    button.setAttribute("aria-label", label);
    button.title = label; // Shown when hovering with a mouse.
  }

  button.addEventListener("click", () => {
    const newTheme = currentTheme() === "dark" ? "light" : "dark";
    root.dataset.theme = newTheme;
    saveTheme(newTheme);
    updateButton();
  });

  deviceDark.addEventListener("change", updateButton);
  updateButton();
  button.hidden = false;
});
