/* =========================================================
   Vape Clinic VIP – site script
   - Amazon-style product gallery swap
   - Realistic smoke animation on page transitions
   - Subtle scroll reveal
   ========================================================= */
(function () {
  "use strict";

  var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- Product gallery ---------- */
  function initGallery() {
    document.querySelectorAll("[data-gallery]").forEach(function (g) {
      var main = g.querySelector(".main-img");
      if (!main) return;
      var fallback = main.getAttribute("data-fallback") || "/static/assets/placeholder.png";
      main.onerror = function () { main.onerror = null; main.src = fallback; };
      g.querySelectorAll(".thumb").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var src = btn.getAttribute("data-src");
          var alt = btn.getAttribute("data-alt") || main.getAttribute("alt") || "";
          if (!src) return;
          g.querySelectorAll(".thumb").forEach(function (x) { x.classList.remove("active"); });
          btn.classList.add("active");
          if (src === main.getAttribute("src")) return;
          main.classList.add("swapping");
          main.src = src;
          main.alt = alt;
          window.requestAnimationFrame(function () {
            window.requestAnimationFrame(function () { main.classList.remove("swapping"); });
          });
        });
      });
    });
  }

  /* ---------- Smoke page transitions ---------- */
  function spawnSmoke(overlay) {
    overlay.innerHTML = "";
    var lefts = [4, 20, 38, 56, 74];
    var offsets = [0, 8, 14, 6, 12];
    for (var i = 0; i < lefts.length; i++) {
      var p = document.createElement("div");
      p.className = "puff";
      p.style.left = lefts[i] + "%";
      p.style.animationDelay = (i * 55) + "ms";
      p.style.bottom = offsets[i] + "%";
      overlay.appendChild(p);
    }
  }

  function triggerSmoke(cb) {
    var overlay = document.getElementById("smoke-overlay");
    if (reduced || !overlay) { if (cb) cb(); return; }
    spawnSmoke(overlay);
    overlay.classList.add("active");
    document.body.classList.add("smoking");
    window.setTimeout(function () { if (cb) cb(); }, 460);
  }

  function clearSmoke() {
    var overlay = document.getElementById("smoke-overlay");
    if (overlay) { overlay.classList.remove("active"); overlay.innerHTML = ""; }
    document.body.classList.remove("smoking");
  }

  function isSameOrigin(href) {
    try { var u = new URL(href, window.location.href); return u.origin === window.location.origin; }
    catch (_) { return false; }
  }

  document.addEventListener("click", function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target && e.target.closest ? e.target.closest("a") : null;
    if (!a) return;
    if (a.target === "_blank") return;
    if (a.hasAttribute("download")) return;
    var href = a.getAttribute("href") || "";
    if (!href) return;
    if (href[0] === "#" || href.indexOf("mailto:") === 0 || href.indexOf("tel:") === 0 || href.indexOf("javascript:") === 0) return;
    if (/^(https?:)?\/\//i.test(href) && !isSameOrigin(href)) return; // external (incl. wa.me, maps)
    if (href.indexOf("/admin") === 0) return; // admin area
    var u = new URL(href, window.location.href);
    var target = u.pathname + u.search + u.hash;
    if (target === window.location.pathname + window.location.search + window.location.hash) return; // same page
    if (reduced) return; // let browser handle normally
    e.preventDefault();
    triggerSmoke(function () { window.location.href = target; });
  }, false);

  /* ---------- Mobile hamburger nav ---------- */
  function initNav() {
    var btn = document.getElementById("hamburger");
    var panel = document.getElementById("mobile-nav");
    var overlay = document.getElementById("nav-overlay");
    var closeBtn = document.querySelector(".mobile-close");
    if (!btn || !panel) return;

    function open() {
      panel.classList.add("open");
      panel.setAttribute("aria-hidden", "false");
      btn.setAttribute("aria-expanded", "true");
      btn.classList.add("is-active");
      document.body.classList.add("nav-open");
      if (overlay) { overlay.hidden = false; overlay.classList.add("visible"); }
    }
    function closeNav() {
      panel.classList.remove("open");
      panel.setAttribute("aria-hidden", "true");
      btn.setAttribute("aria-expanded", "false");
      btn.classList.remove("is-active");
      document.body.classList.remove("nav-open");
      if (overlay) { overlay.classList.remove("visible"); window.setTimeout(function () { overlay.hidden = true; }, reduced ? 0 : 300); }
    }

    btn.addEventListener("click", function () {
      if (panel.classList.contains("open")) closeNav(); else open();
    });
    if (overlay) overlay.addEventListener("click", closeNav);
    if (closeBtn) closeBtn.addEventListener("click", closeNav);
    panel.querySelectorAll("a").forEach(function (a) { a.addEventListener("click", closeNav); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") closeNav(); });
  }

  window.addEventListener("pageshow", clearSmoke);

  /* ---------- Scroll reveal ---------- */
  function initReveal() {
    if (reduced) return;
    var els = document.querySelectorAll(".section, .product-card, .service-card, .branch-card, .brand-chip");
    els.forEach(function (el) { el.classList.add("reveal"); });
    if (!("IntersectionObserver" in window)) { els.forEach(function (el) { el.classList.add("visible"); }); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("visible"); io.unobserve(en.target); } });
    }, { threshold: 0.06 });
    els.forEach(function (el) { io.observe(el); });
  }

  function boot() { initGallery(); initReveal(); initNav(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
