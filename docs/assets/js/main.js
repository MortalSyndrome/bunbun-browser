/* BunbunGo website interactions */
(function () {
  "use strict";

  var root = document.documentElement;
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var faNum = function (n) { return Number(n).toLocaleString("fa-IR", { useGrouping: false }); };

  /* ---------- Theme ---------- */
  var themeBtn = document.querySelector(".theme-toggle");
  var themeMeta = document.querySelector('meta[name="theme-color"]');

  function applyTheme(theme, persist) {
    root.dataset.theme = theme;
    if (themeMeta) themeMeta.setAttribute("content", theme === "light" ? "#f6f4fc" : "#0a0812");
    if (themeBtn) {
      var label = theme === "dark" ? "تغییر به تم روشن" : "تغییر به تم تاریک";
      themeBtn.setAttribute("aria-label", label);
      themeBtn.setAttribute("title", label);
    }
    if (persist) {
      try { localStorage.setItem("bunbungo-theme", theme); } catch (e) {}
    }
  }

  applyTheme(root.dataset.theme === "light" ? "light" : "dark", false);

  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      applyTheme(root.dataset.theme === "dark" ? "light" : "dark", true);
    });
  }

  /* ---------- Header & mobile nav ---------- */
  var header = document.querySelector(".site-header");
  var nav = document.getElementById("main-nav");
  var navToggle = document.querySelector(".nav-toggle");

  function onScroll() {
    if (header) header.classList.toggle("scrolled", window.scrollY > 12);
  }
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  function setNav(open) {
    if (!nav || !navToggle) return;
    nav.classList.toggle("open", open);
    navToggle.setAttribute("aria-expanded", open ? "true" : "false");
    navToggle.setAttribute("aria-label", open ? "بستن منو" : "باز کردن منو");
  }

  if (nav && navToggle) {
    navToggle.addEventListener("click", function (e) {
      e.stopPropagation();
      setNav(!nav.classList.contains("open"));
    });
    nav.querySelectorAll("a").forEach(function (a) {
      a.addEventListener("click", function () { setNav(false); });
    });
    document.addEventListener("click", function (e) {
      if (nav.classList.contains("open") && !nav.contains(e.target) && e.target !== navToggle && !navToggle.contains(e.target)) {
        setNav(false);
      }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") setNav(false);
    });
  }

  /* ---------- Reveal on scroll ---------- */
  var revealEls = document.querySelectorAll("[data-reveal]");
  if (reduceMotion || !("IntersectionObserver" in window)) {
    revealEls.forEach(function (el) { el.classList.add("in"); });
  } else {
    var revealObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("in");
          revealObserver.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    revealEls.forEach(function (el) { revealObserver.observe(el); });
  }

  /* ---------- Screenshot gallery ---------- */
  var slides = [
    {
      src: "screenshots/newtab-light.webp",
      alt: "صفحهٔ تب جدید BunbunGo در تم روشن",
      title: "تب جدید — تم روشن",
      caption: "صفحهٔ خانهٔ بومی با جستجو، میان‌برهای ویرایش‌پذیر و پس‌زمینهٔ پاستلی."
    },
    {
      src: "screenshots/newtab-dark.webp",
      alt: "صفحهٔ تب جدید BunbunGo در تم تاریک",
      title: "تب جدید — تم تاریک",
      caption: "همان صفحهٔ خانه در تم شبانهٔ آرام؛ رنگ‌ها زنده تغییر می‌کنند."
    },
    {
      src: "screenshots/settings-light.webp",
      alt: "صفحهٔ تنظیمات بومی BunbunGo",
      title: "تنظیمات",
      caption: "جستجو، حریم خصوصی، حافظه، داده‌ها و ظاهر — همه بومی و آفلاین."
    },
    {
      src: "screenshots/about-light.webp",
      alt: "صفحهٔ دربارهٔ BunbunGo",
      title: "دربارهٔ BunbunGo",
      caption: "نسخه، جزئیات موتور نمایش و اطلاعات پروژه در یک صفحهٔ بومی."
    }
  ];

  var galleryStage = document.getElementById("gallery-stage");
  var galleryImg = document.getElementById("gallery-image");
  var galleryTitle = document.getElementById("gallery-title");
  var galleryDesc = document.getElementById("gallery-desc");
  var galleryTabs = Array.prototype.slice.call(document.querySelectorAll("[data-gallery-tab]"));
  var galleryThumbs = Array.prototype.slice.call(document.querySelectorAll("[data-gallery-thumb]"));
  var currentSlide = 0;
  var switchTimer = null;

  function markGallery(index) {
    galleryTabs.forEach(function (t) {
      var on = Number(t.dataset.galleryTab) === index;
      t.classList.toggle("active", on);
      t.setAttribute("aria-selected", on ? "true" : "false");
    });
    galleryThumbs.forEach(function (t) {
      var on = Number(t.dataset.galleryThumb) === index;
      t.classList.toggle("active", on);
      t.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function setSlide(index, instant) {
    currentSlide = (index + slides.length) % slides.length;
    var slide = slides[currentSlide];
    markGallery(currentSlide);
    if (galleryTitle) galleryTitle.textContent = slide.title;
    if (galleryDesc) galleryDesc.textContent = slide.caption;
    if (!galleryImg || !galleryStage) return;

    var apply = function () {
      galleryImg.src = slide.src;
      galleryImg.alt = slide.alt;
      if (lightboxOpen) updateLightbox();
    };

    if (instant || reduceMotion) {
      apply();
      return;
    }
    galleryStage.classList.add("switching");
    clearTimeout(switchTimer);
    switchTimer = setTimeout(function () {
      apply();
      galleryStage.classList.remove("switching");
    }, 170);
  }

  galleryTabs.forEach(function (tab) {
    tab.addEventListener("click", function () { setSlide(Number(tab.dataset.galleryTab)); });
  });
  galleryThumbs.forEach(function (thumb) {
    thumb.addEventListener("click", function () { setSlide(Number(thumb.dataset.galleryThumb)); });
  });

  /* Preload every screenshot so switching and the lightbox feel immediate */
  slides.forEach(function (s, i) {
    if (i > 0) { var im = new Image(); im.src = s.src; }
  });

  /* ---------- Lightbox ---------- */
  var lightbox = document.getElementById("lightbox");
  var lightboxImg = document.getElementById("lightbox-img");
  var lightboxCounter = document.getElementById("lightbox-counter");
  var lightboxClose = document.querySelector(".lightbox-close");
  var lightboxPrev = document.querySelector(".lightbox-nav.prev");
  var lightboxNext = document.querySelector(".lightbox-nav.next");
  var lightboxOpen = false;
  var lastFocused = null;

  function updateLightbox() {
    var slide = slides[currentSlide];
    if (lightboxImg) {
      lightboxImg.src = slide.src;
      lightboxImg.alt = slide.alt;
    }
    if (lightboxCounter) lightboxCounter.textContent = faNum(currentSlide + 1) + " از " + faNum(slides.length);
  }

  function openLightbox() {
    if (!lightbox) return;
    lightboxOpen = true;
    lastFocused = (document.activeElement && document.activeElement !== document.body)
      ? document.activeElement
      : galleryStage;
    updateLightbox();
    lightbox.classList.add("open");
    lightbox.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
    if (lightboxClose) lightboxClose.focus();
  }

  function closeLightbox() {
    if (!lightbox || !lightboxOpen) return;
    lightboxOpen = false;
    lightbox.classList.remove("open");
    lightbox.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
    if (lastFocused && typeof lastFocused.focus === "function") lastFocused.focus();
  }

  if (galleryStage) {
    galleryStage.addEventListener("click", openLightbox);
    galleryStage.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        openLightbox();
      }
    });
  }

  if (lightbox) {
    if (lightboxClose) lightboxClose.addEventListener("click", closeLightbox);
    if (lightboxPrev) lightboxPrev.addEventListener("click", function () { setSlide(currentSlide - 1, true); });
    if (lightboxNext) lightboxNext.addEventListener("click", function () { setSlide(currentSlide + 1, true); });
    lightbox.addEventListener("click", function (e) {
      if (e.target === lightbox) closeLightbox();
    });
    document.addEventListener("keydown", function (e) {
      if (!lightboxOpen) return;
      if (e.key === "Escape") { closeLightbox(); return; }
      /* RTL gallery: moving left goes to the next slide (higher index) */
      if (e.key === "ArrowLeft") { setSlide(currentSlide + 1, true); return; }
      if (e.key === "ArrowRight") { setSlide(currentSlide - 1, true); return; }
      if (e.key === "Tab") {
        var focusables = [lightboxClose, lightboxPrev, lightboxNext].filter(Boolean);
        var idx = focusables.indexOf(document.activeElement);
        if (idx === -1) { e.preventDefault(); focusables[0].focus(); return; }
        var dir = e.shiftKey ? -1 : 1;
        e.preventDefault();
        focusables[(idx + dir + focusables.length) % focusables.length].focus();
      }
    });
  }

  /* ---------- Install tabs ---------- */
  var installTabs = Array.prototype.slice.call(document.querySelectorAll("[data-install-tab]"));
  var installPanels = Array.prototype.slice.call(document.querySelectorAll("[data-install-panel]"));

  function activateInstall(name) {
    installTabs.forEach(function (t) {
      var on = t.dataset.installTab === name;
      t.classList.toggle("active", on);
      t.setAttribute("aria-selected", on ? "true" : "false");
    });
    installPanels.forEach(function (p) {
      p.classList.toggle("active", p.dataset.installPanel === name);
    });
  }

  installTabs.forEach(function (tab) {
    tab.addEventListener("click", function () { activateInstall(tab.dataset.installTab); });
  });

  /* ---------- Copy buttons ---------- */
  function legacyCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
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

  document.querySelectorAll(".copy-btn").forEach(function (btn) {
    var original = btn.innerHTML;
    var resetTimer = null;
    btn.addEventListener("click", function () {
      var target = btn.closest(".code-block");
      var code = target ? target.querySelector("code") : null;
      if (!code) return;
      copyText(code.innerText).then(function () {
        btn.classList.add("copied");
        btn.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12.5 4.2 4.2L19 7"/></svg><span>کپی شد</span>';
        clearTimeout(resetTimer);
        resetTimer = setTimeout(function () {
          btn.classList.remove("copied");
          btn.innerHTML = original;
        }, 1900);
      }).catch(function () {
        btn.classList.add("copied");
        btn.innerHTML = '<span>کپی نشد</span>';
        clearTimeout(resetTimer);
        resetTimer = setTimeout(function () {
          btn.classList.remove("copied");
          btn.innerHTML = original;
        }, 1900);
      });
    });
  });

  /* ---------- GitHub star count (optional, cached) ---------- */
  var starChip = document.getElementById("star-count");

  if (starChip) {
    var renderStars = function (count) {
      if (typeof count !== "number" || !isFinite(count)) return;
      if (count < 1) {
        starChip.hidden = true;
        return;
      }
      var compact = count >= 1000
        ? (count / 1000).toFixed(1).replace(/\.0$/, "") + "k"
        : String(count);
      starChip.textContent = "★ " + compact;
      starChip.hidden = false;
    };

    try {
      var cached = sessionStorage.getItem("bunbungo-stars");
      if (cached) renderStars(JSON.parse(cached).count);
    } catch (e) {}

    if ("fetch" in window) {
      fetch("https://api.github.com/repos/MortalSyndrome/bunbungo-browser", { headers: { Accept: "application/vnd.github+json" } })
        .then(function (r) { return r.ok ? r.json() : Promise.reject(new Error("github")); })
        .then(function (repo) {
          renderStars(repo.stargazers_count);
          try { sessionStorage.setItem("bunbungo-stars", JSON.stringify({ count: repo.stargazers_count })); } catch (e) {}
        })
        .catch(function () {});
    }
  }

  /* Set the initial gallery state */
  if (galleryImg && slides.length) {
    setSlide(0, true);
  }
})();
