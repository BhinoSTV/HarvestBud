/* Static snapshot router: shows one page of pages.json per location.hash. */
{
  const main = document.getElementById("main");
  let pages = null;
  let pendingFilter = null;

  function setNav(cur) {
    document.querySelectorAll(".site-nav > a").forEach((a) => {
      if (a.getAttribute("href") === "#" + cur) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    const menu = document.querySelector(".nav-menu");
    if (menu) {
      menu.toggleAttribute("data-current", cur === "dept");
      menu.removeAttribute("open");
    }
    const nav = document.getElementById("site-nav");
    if (nav) nav.classList.remove("open");
  }

  function applyFilter(f) {
    const form = document.getElementById("pub-filters");
    if (!form || !f) return;
    for (const [k, v] of Object.entries(f)) {
      const field = form.elements[k];
      if (field) field.value = v;
    }
    form.dispatchEvent(new Event("change"));
  }

  function render() {
    if (!pages) return;
    const name = location.hash.slice(1);
    const page = pages[name] || pages.overview;
    main.innerHTML = page.html;
    document.title = page.title + " · CAFSD Research Portal";
    setNav(page.nav);
    window.scrollTo(0, 0);
    if (window.cafsdInit) window.cafsdInit();
    applyFilter(pendingFilter);
    pendingFilter = null;
  }

  document.addEventListener("click", (e) => {
    const a = e.target.closest("a");
    if (!a) return;
    if (a.dataset.jump) {
      const target = document.getElementById(a.dataset.jump);
      if (target) { e.preventDefault(); target.scrollIntoView({ behavior: "smooth", block: "start" }); }
      return;
    }
    const href = a.getAttribute("href") || "";
    if (!href.startsWith("#")) return;
    pendingFilter = a.dataset.filter ? JSON.parse(a.dataset.filter) : null;
    if (href === location.hash || (href === "#overview" && !location.hash)) {
      e.preventDefault();
      render();
    }
  });
  window.addEventListener("hashchange", render);

  (async () => {
    const loading = document.getElementById("loading");
    try {
      const res = await fetch("pages.json");
      const reader = res.body.getReader();
      const chunks = [];
      let got = 0;
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        chunks.push(value);
        got += value.length;
        if (loading) loading.textContent = `Loading the portal… ${(got / 1024).toFixed(0)} KB`;
      }
      const text = new TextDecoder().decode(await new Blob(chunks).arrayBuffer());
      pages = JSON.parse(text);
      render();
    } catch (err) {
      if (loading) loading.textContent = "The portal data could not be loaded. Reload the page to try again.";
    }
  })();
}
