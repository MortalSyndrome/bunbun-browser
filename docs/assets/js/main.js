/* BunbunGo · Material 3 website interactions */
(function () {
  "use strict";

  var root = document.documentElement;
  var lang = root.lang || "fa";
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var THEME_KEY = "bunbungo-m3-theme";

  function $(selector, ctx) { return (ctx || document).querySelector(selector); }
  function $all(selector, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(selector)); }
  function fmtNum(n) {
    try {
      if (lang.indexOf("fa") === 0) return Number(n).toLocaleString("fa-IR", { useGrouping: false });
    } catch (e) {}
    return String(n);
  }

  /* ============================================================
     Theme: system / light / dark
     ============================================================ */
  var themeMeta = $('meta[name="theme-color"]');
  var themeBtn = document.getElementById("theme-btn");
  var themeIconUse = document.getElementById("theme-icon-use");
  var themeMenu = document.getElementById("theme-menu");
  var themeItems = $all('[role="menuitemradio"]', themeMenu || document);
  var systemQuery = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  var themePref = "system";

  try {
    var savedTheme = localStorage.getItem(THEME_KEY);
    if (savedTheme === "light" || savedTheme === "dark" || savedTheme === "system") themePref = savedTheme;
  } catch (e) {}

  function resolvedTheme() {
    if (themePref === "light" || themePref === "dark") return themePref;
    return systemQuery && systemQuery.matches ? "dark" : "light";
  }

  function applyTheme() {
    var resolved = resolvedTheme();
    root.dataset.theme = resolved;
    if (themeMeta) themeMeta.setAttribute("content", resolved === "dark" ? "#141218" : "#fffbff");
    if (themeIconUse) {
      var icon = themePref === "light" ? "light_mode" : themePref === "dark" ? "dark_mode" : "brightness_auto";
      themeIconUse.setAttribute("href", "#i-" + icon);
    }
    themeItems.forEach(function (item) {
      var on = item.dataset.themeValue === themePref;
      item.setAttribute("aria-checked", on ? "true" : "false");
      item.tabIndex = on ? 0 : -1;
    });
  }

  function setThemePref(pref) {
    themePref = pref;
    try { localStorage.setItem(THEME_KEY, pref); } catch (e) {}
    applyTheme();
  }

  applyTheme();

  if (systemQuery) {
    var onSystemChange = function () { if (themePref === "system") applyTheme(); };
    if (typeof systemQuery.addEventListener === "function") systemQuery.addEventListener("change", onSystemChange);
    else if (typeof systemQuery.addListener === "function") systemQuery.addListener(onSystemChange);
  }

  /* Theme menu */
  function menuItems() { return themeItems; }

  function openThemeMenu(focusTarget) {
    if (!themeMenu || !themeBtn) return;
    themeMenu.hidden = false;
    themeBtn.setAttribute("aria-expanded", "true");
    var target = focusTarget || themeItems.filter(function (i) { return i.getAttribute("aria-checked") === "true"; })[0] || themeItems[0];
    if (target) target.focus();
  }

  function closeThemeMenu(returnFocus) {
    if (!themeMenu || !themeBtn || themeMenu.hidden) return;
    themeMenu.hidden = true;
    themeBtn.setAttribute("aria-expanded", "false");
    if (returnFocus) themeBtn.focus();
  }

  if (themeBtn && themeMenu) {
    themeBtn.addEventListener("click", function (e) {
      e.stopPropagation();
      if (themeMenu.hidden) openThemeMenu();
      else closeThemeMenu(false);
    });

    themeItems.forEach(function (item, index) {
      item.addEventListener("click", function () {
        setThemePref(item.dataset.themeValue);
        closeThemeMenu(true);
      });
      item.addEventListener("keydown", function (e) {
        var items = menuItems();
        var i = items.indexOf(item);
        var next = null;
        if (e.key === "ArrowDown") next = items[(i + 1) % items.length];
        else if (e.key === "ArrowUp") next = items[(i - 1 + items.length) % items.length];
        else if (e.key === "Home") next = items[0];
        else if (e.key === "End") next = items[items.length - 1];
        else if (e.key === "Escape") { e.preventDefault(); closeThemeMenu(true); return; }
        else if (e.key === "Tab") { closeThemeMenu(false); return; }
        if (next) { e.preventDefault(); next.focus(); }
      });
    });

    document.addEventListener("click", function (e) {
      if (!themeMenu.hidden && !themeMenu.contains(e.target) && e.target !== themeBtn && !themeBtn.contains(e.target)) {
        closeThemeMenu(false);
      }
    });
  }

  /* ============================================================
     Top app bar elevation, FAB, scroll spy
     ============================================================ */
  var topbar = $(".topbar");
  var fab = document.getElementById("fab-top");
  var ticking = false;

  function onScroll() {
    ticking = false;
    var y = window.scrollY || window.pageYOffset || 0;
    if (topbar) topbar.classList.toggle("scrolled", y > 8);
    if (fab) fab.classList.toggle("show", y > 640);
  }

  window.addEventListener("scroll", function () {
    if (!ticking) {
      ticking = true;
      window.requestAnimationFrame(onScroll);
    }
  }, { passive: true });
  onScroll();

  if (fab) {
    fab.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" });
      var brand = $(".topbar .brand");
      if (brand) brand.focus({ preventScroll: true });
    });
  }

  /* Scroll spy */
  var spyLinks = $all("[data-spy]");
  var spySections = [];
  spyLinks.forEach(function (link) {
    var id = link.dataset.spy;
    var section = document.getElementById(id);
    if (section && spySections.indexOf(section) === -1) spySections.push(section);
  });

  function setActiveSpy(id) {
    spyLinks.forEach(function (link) {
      if (link.dataset.spy === id) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    });
  }

  if ("IntersectionObserver" in window && spySections.length) {
    var spyObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) setActiveSpy(entry.target.id);
      });
    }, { rootMargin: "-42% 0px -52% 0px", threshold: 0 });
    spySections.forEach(function (s) { spyObserver.observe(s); });
  }

  /* ============================================================
     Navigation drawer (modal dialog)
     ============================================================ */
  var drawer = document.getElementById("nav-drawer");
  var drawerOpener = null;

  $all("[data-drawer-open]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (!drawer) return;
      drawerOpener = btn;
      if (typeof drawer.showModal === "function") drawer.showModal();
      else drawer.setAttribute("open", "");
      var closeBtn = $("[data-drawer-close]", drawer);
      if (closeBtn) closeBtn.focus();
    });
  });

  if (drawer) {
    $all("[data-drawer-close]", drawer).forEach(function (btn) {
      btn.addEventListener("click", function () { drawer.close(); });
    });
    $all("a", drawer).forEach(function (a) {
      a.addEventListener("click", function () { drawer.close(); });
    });
    drawer.addEventListener("click", function (e) {
      if (e.target === drawer) drawer.close();
    });
    drawer.addEventListener("close", function () {
      if (drawerOpener && typeof drawerOpener.focus === "function") drawerOpener.focus();
      drawerOpener = null;
    });
  }

  /* ============================================================
     Tabs (gallery + install)
     ============================================================ */
  function activateTab(list, tab) {
    var tabs = $all('[role="tab"]', list);
    var isGallery = list.dataset.tabs === "gallery";
    tabs.forEach(function (t) {
      var on = t === tab;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
      var panelId = t.getAttribute("aria-controls");
      if (panelId) {
        var panel = document.getElementById(panelId);
        if (panel) {
          if (isGallery) {
            panel.hidden = false;
            if (on) panel.setAttribute("aria-labelledby", t.id);
          } else {
            panel.hidden = !on;
          }
        }
      }
    });
  }

  /* Jump links that open a specific install tab before scrolling */
  $all("[data-jump-tab]").forEach(function (link) {
    link.addEventListener("click", function () {
      var panel = document.getElementById(link.dataset.jumpTab);
      if (!panel) return;
      var scope = panel.closest("[data-tabs]") || panel.parentElement;
      var tab = scope ? scope.querySelector('[aria-controls="' + link.dataset.jumpTab + '"]') : null;
      if (tab) tab.click();
    });
  });

  $all("[data-tabs]").forEach(function (list) {
    var tabs = $all('[role="tab"]', list);
    var isRtl = (list.closest("[dir]") ? list.closest("[dir]").getAttribute("dir") : root.dir) === "rtl";
    tabs.forEach(function (tab, index) {
      tab.tabIndex = tab.getAttribute("aria-selected") === "true" ? 0 : -1;
      tab.addEventListener("click", function () {
        activateTab(list, tab);
        if (typeof list._onTab === "function") list._onTab(tab, index);
      });
      tab.addEventListener("keydown", function (e) {
        var nextIndex = null;
        if (e.key === "ArrowRight") nextIndex = isRtl ? index - 1 : index + 1;
        else if (e.key === "ArrowLeft") nextIndex = isRtl ? index + 1 : index - 1;
        else if (e.key === "Home") nextIndex = 0;
        else if (e.key === "End") nextIndex = tabs.length - 1;
        if (nextIndex === null) return;
        e.preventDefault();
        var next = tabs[(nextIndex + tabs.length) % tabs.length];
        activateTab(list, next);
        next.focus();
        if (typeof list._onTab === "function") list._onTab(next, tabs.indexOf(next));
      });
    });
  });

  /* ============================================================
     Screenshot gallery + lightbox dialog
     ============================================================ */
  var galleryList = document.querySelector('[data-tabs="gallery"]');
  var galleryTabs = $all("[data-gallery-tab]");
  var galleryImg = document.getElementById("gallery-img");
  var galleryTitle = document.getElementById("gallery-title");
  var galleryDesc = document.getElementById("gallery-desc");
  var galleryStage = document.getElementById("gallery-stage");
  var lightbox = document.getElementById("lightbox");
  var lightboxImg = document.getElementById("lightbox-img");
  var lightboxTitle = document.getElementById("lightbox-title");
  var lightboxCount = document.getElementById("lightbox-count");
  var lightboxClose = $("[data-lightbox-close]", lightbox || document);
  var lightboxPrev = $("[data-lightbox-prev]", lightbox || document);
  var lightboxNext = $("[data-lightbox-next]", lightbox || document);
  var slides = [];
  var currentSlide = 0;

  function slideFromTab(tab) {
    return {
      tab: tab,
      src: tab.dataset.src,
      title: tab.dataset.title || "",
      caption: tab.dataset.caption || "",
      alt: tab.dataset.alt || tab.dataset.title || ""
    };
  }

  if (galleryTabs.length) {
    slides = galleryTabs.map(slideFromTab);
  }

  function renderLightbox() {
    if (!lightbox || !slides.length) return;
    var slide = slides[currentSlide];
    if (lightboxImg) {
      lightboxImg.src = slide.src;
      lightboxImg.alt = slide.alt;
    }
    if (lightboxTitle) lightboxTitle.textContent = slide.title;
    if (lightboxCount) {
      var tpl = lightbox.dataset.counterTemplate || "{n} / {total}";
      lightboxCount.textContent = tpl.replace("{n}", fmtNum(currentSlide + 1)).replace("{total}", fmtNum(slides.length));
    }
  }

  function showSlide(index, updateFocus) {
    if (!slides.length) return;
    currentSlide = (index + slides.length) % slides.length;
    var slide = slides[currentSlide];
    if (galleryImg) {
      galleryImg.src = slide.src;
      galleryImg.alt = slide.alt;
    }
    if (galleryTitle) galleryTitle.textContent = slide.title;
    if (galleryDesc) galleryDesc.textContent = slide.caption;
    slides.forEach(function (s, i) {
      var on = i === currentSlide;
      s.tab.setAttribute("aria-selected", on ? "true" : "false");
      s.tab.tabIndex = on ? 0 : -1;
    });
    var galleryPanel = document.getElementById("gallery-panel");
    if (galleryPanel) galleryPanel.setAttribute("aria-labelledby", slide.tab.id);
    if (lightbox && lightbox.open) renderLightbox();
    if (updateFocus && galleryList) {
      var activeTab = slides[currentSlide].tab;
      // Keep keyboard focus on the tab only when the user is navigating tabs.
      if (document.activeElement && document.activeElement.getAttribute("role") === "tab") activeTab.focus();
    }
  }

  if (galleryList) {
    galleryList._onTab = function (tab, index) { showSlide(index, false); };
    showSlide(0, false);
    // Preload gallery images for instant switching
    slides.forEach(function (s, i) {
      if (i === 0) return;
      var im = new Image();
      im.src = s.src;
    });
  }

  function openLightbox() {
    if (!lightbox || !slides.length) return;
    renderLightbox();
    if (typeof lightbox.showModal === "function") lightbox.showModal();
    else lightbox.setAttribute("open", "");
    if (lightboxClose) lightboxClose.focus();
  }

  if (galleryStage) {
    galleryStage.addEventListener("click", openLightbox);
  }

  if (lightbox) {
    if (lightboxClose) lightboxClose.addEventListener("click", function () {
      if (typeof lightbox.close === "function") lightbox.close(); else lightbox.removeAttribute("open");
    });
    if (lightboxPrev) lightboxPrev.addEventListener("click", function () { showSlide(currentSlide - 1, false); });
    if (lightboxNext) lightboxNext.addEventListener("click", function () { showSlide(currentSlide + 1, false); });
    lightbox.addEventListener("click", function (e) {
      if (e.target === lightbox) lightbox.close();
    });
    lightbox.addEventListener("keydown", function (e) {
      var isRtl = (lightbox.closest("[dir]") ? lightbox.closest("[dir]").getAttribute("dir") : root.dir) === "rtl";
      if (e.key === "ArrowRight") { e.preventDefault(); showSlide(currentSlide + (isRtl ? -1 : 1), false); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); showSlide(currentSlide + (isRtl ? 1 : -1), false); }
    });
    lightbox.addEventListener("close", function () {
      if (galleryStage && typeof galleryStage.focus === "function") galleryStage.focus();
    });
  }

  /* ============================================================
     Copy buttons + snackbar
     ============================================================ */
  var snackbar = document.getElementById("snackbar");
  var snackTimer = null;
  var copiedLabel = root.dataset.copiedLabel || "Copied";
  var copyFailedLabel = root.dataset.copyFailedLabel || "Copy failed";

  function showSnackbar(message) {
    if (!snackbar) return;
    snackbar.textContent = message;
    snackbar.classList.add("show");
    window.clearTimeout(snackTimer);
    snackTimer = window.setTimeout(function () { snackbar.classList.remove("show"); }, 2400);
  }

  function legacyCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.top = "0";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok ? Promise.resolve() : Promise.reject(new Error("copy failed"));
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).catch(function () { return legacyCopy(text); });
    }
    return legacyCopy(text);
  }

  $all(".copy-btn").forEach(function (btn) {
    var resetTimer = null;
    btn.addEventListener("click", function () {
      var container = btn.closest(".code-block") || btn.closest(".checksum-row") || document;
      var target = btn.dataset.copyTarget ? document.querySelector(btn.dataset.copyTarget) : null;
      var code = target || container.querySelector("code");
      if (!code) return;
      copyText(code.textContent.trim()).then(function () {
        btn.classList.add("copied");
        var label = btn.dataset.label || "Copy";
        btn.setAttribute("aria-label", copiedLabel);
        btn.setAttribute("title", copiedLabel);
        showSnackbar(btn.dataset.snackbar || copiedLabel);
        window.clearTimeout(resetTimer);
        resetTimer = window.setTimeout(function () {
          btn.classList.remove("copied");
          btn.setAttribute("aria-label", label);
          btn.setAttribute("title", label);
        }, 1800);
      }).catch(function () {
        showSnackbar(copyFailedLabel);
      });
    });
  });
})();
