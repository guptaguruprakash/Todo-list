const themeToggleButton = document.getElementById("theme-toggle");
const menuToggleButton = document.getElementById("menu-toggle");
const mobileMenu = document.getElementById("mobile-menu");

if (themeToggleButton) {
  themeToggleButton.addEventListener("click", () => {
    const root = document.documentElement;
    const isDark = root.classList.toggle("dark");
    localStorage.setItem("theme", isDark ? "dark" : "light");
  });
}

if (menuToggleButton && mobileMenu) {
  menuToggleButton.addEventListener("click", () => {
    const isHidden = mobileMenu.classList.toggle("hidden");
    menuToggleButton.setAttribute("aria-expanded", String(!isHidden));
  });
}
