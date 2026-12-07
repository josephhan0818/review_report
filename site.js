(() => {
  const isEnglish = document.documentElement.lang === "en";

  // 1. Reading progress bar (interview pages)
  const progressBar = document.querySelector("[data-reading-progress]");
  if (progressBar) {
    let ticking = false;
    const updateProgress = () => {
      const scrollable = document.documentElement.scrollHeight - window.innerHeight;
      const ratio = scrollable > 0 ? Math.min(1, Math.max(0, window.scrollY / scrollable)) : 0;
      progressBar.style.width = (ratio * 100).toFixed(2) + "%";
      ticking = false;
    };
    window.addEventListener("scroll", () => {
      if (!ticking) {
        ticking = true;
        requestAnimationFrame(updateProgress);
      }
    }, { passive: true });
    updateProgress();
  }

  // 2. Hero banner video sound toggle + reduced-motion respect
  document.querySelectorAll("[data-banner-wrap]").forEach(wrap => {
    const video = wrap.querySelector("[data-banner]");
    const soundBtn = wrap.querySelector("[data-sound]");
    const soundLabel = wrap.querySelector("[data-sound-label]");
    if (!video || !soundBtn) return;

    const syncSound = () => {
      const audible = !video.muted && video.volume > 0;
      soundBtn.setAttribute("aria-pressed", String(audible));
      soundBtn.classList.toggle("is-audible", audible);
      const text = isEnglish
        ? (audible ? "Mute" : "Turn sound on")
        : (audible ? "靜音" : "開啟聲音");
      if (soundLabel) soundLabel.textContent = text;
    };

    soundBtn.addEventListener("click", () => {
      const audible = !video.muted && video.volume > 0;
      video.muted = audible;
      if (!audible && video.volume === 0) video.volume = 1;
      if (video.paused) video.play().catch(() => {});
      syncSound();
    });

    video.addEventListener("volumechange", syncSound);

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    if (reducedMotion.matches) {
      video.autoplay = false;
      video.pause();
    }
    reducedMotion.addEventListener("change", event => {
      if (event.matches) video.pause();
    });

    syncSound();
  });

  // 3. Sustainable Design Directory: category filter + live search + view switcher
  const directory = document.querySelector("[data-directory]");
  if (directory) {
    const filterButtons = [...directory.querySelectorAll("[data-filter]")];
    const viewButtons = [...directory.querySelectorAll("[data-view]")];
    const viewPanels = [...directory.querySelectorAll("[data-view-panel]")];
    const searchInput = directory.querySelector("[data-search-input]");
    const countEl = directory.querySelector("[data-directory-count]");
    const emptyEl = directory.querySelector("[data-directory-empty]");
    const resetBtn = directory.querySelector("[data-reset-filter]");
    const total = Number(countEl?.dataset.total || 0);
    const template = countEl?.dataset.template || "{n} / {total}";

    let activeCategory = "all";
    let activeView = "editorial";

    const applyFilter = () => {
      const query = (searchInput?.value || "").trim().toLocaleLowerCase();
      let visibleEditorial = 0;

      directory.querySelectorAll("[data-entry]").forEach(el => {
        const cat = el.dataset.category || "";
        const haystack = (el.dataset.search || "").toLocaleLowerCase();
        const matchesCat = activeCategory === "all" || cat === activeCategory;
        const matchesQuery = !query || haystack.includes(query);
        const show = matchesCat && matchesQuery;
        el.hidden = !show;
        if (show && el.classList.contains("talent-card")) {
          visibleEditorial += 1;
        }
      });

      if (countEl) {
        countEl.textContent = template
          .replace("{n}", String(visibleEditorial))
          .replace("{total}", String(total));
      }

      const isEmpty = visibleEditorial === 0;
      if (emptyEl) emptyEl.hidden = !isEmpty;

      viewPanels.forEach(panel => {
        const isCurrent = panel.dataset.viewPanel === activeView;
        panel.hidden = isEmpty || !isCurrent;
      });
    };

    filterButtons.forEach(btn => {
      btn.addEventListener("click", () => {
        activeCategory = btn.dataset.filter || "all";
        filterButtons.forEach(b => {
          const on = b === btn;
          b.classList.toggle("is-active", on);
          b.setAttribute("aria-pressed", String(on));
        });
        applyFilter();
      });
    });

    viewButtons.forEach(btn => {
      btn.addEventListener("click", () => {
        activeView = btn.dataset.view || "editorial";
        viewButtons.forEach(b => {
          const on = b === btn;
          b.classList.toggle("is-active", on);
          b.setAttribute("aria-pressed", String(on));
        });
        applyFilter();
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", applyFilter);
    }

    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        activeCategory = "all";
        if (searchInput) searchInput.value = "";
        filterButtons.forEach(b => {
          const on = b.dataset.filter === "all";
          b.classList.toggle("is-active", on);
          b.setAttribute("aria-pressed", String(on));
        });
        applyFilter();
      });
    }

    applyFilter();
  }

  // 4. Lite click-to-load YouTube embed + maxresdefault fallback
  const initYoutubeLite = container => {
    const videoId = container.dataset.youtube;
    if (!videoId) return;

    // Fallback from maxresdefault.jpg (120x90 gray placeholder when missing) to hqdefault.jpg
    const thumb = container.querySelector("img[data-yt-fallback]");
    if (thumb) {
      const checkFallback = () => {
        if (thumb.dataset.ytFallback && (thumb.naturalWidth <= 120 || thumb.naturalHeight <= 90)) {
          thumb.src = thumb.dataset.ytFallback;
          delete thumb.dataset.ytFallback;
        }
      };
      if (thumb.complete) {
        checkFallback();
      } else {
        thumb.addEventListener("load", checkFallback, { once: true });
        thumb.addEventListener("error", () => {
          if (thumb.dataset.ytFallback) {
            thumb.src = thumb.dataset.ytFallback;
            delete thumb.dataset.ytFallback;
          }
        }, { once: true });
      }
    }

    // Store initial poster markup so tab switcher can cleanly stop/reset inactive YouTube embeds
    if (!container.dataset.posterHtml) {
      container.dataset.posterHtml = container.innerHTML;
    }

    const activate = () => {
      if (container.querySelector("iframe")) return;
      const frame = document.createElement("iframe");
      const url = new URL("https://www.youtube.com/embed/" + videoId);
      url.searchParams.set("autoplay", "1");
      url.searchParams.set("playsinline", "1");
      url.searchParams.set("rel", "0");
      url.searchParams.set("modestbranding", "1");
      if (location.protocol === "http:" || location.protocol === "https:") {
        url.searchParams.set("origin", location.origin);
      }
      frame.src = url.href;
      frame.title = container.dataset.title || (isEnglish ? "YouTube video" : "YouTube 影片");
      frame.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
      frame.allowFullscreen = true;
      frame.referrerPolicy = "strict-origin-when-cross-origin";
      container.replaceChildren(frame);
      container.style.cursor = "default";
    };

    container.addEventListener("click", activate);
  };

  document.querySelectorAll("[data-youtube]").forEach(initYoutubeLite);

  // 4b. Interview video format switcher (Full YouTube Interview <-> 60s Highlight)
  document.querySelectorAll("[data-video-switcher]").forEach(switcher => {
    const tabs = [...switcher.querySelectorAll("[data-video-tab]")];
    const panels = [...switcher.querySelectorAll("[data-video-panel]")];
    if (!tabs.length || !panels.length) return;

    tabs.forEach(tab => {
      tab.addEventListener("click", () => {
        const target = tab.dataset.videoTab;
        tabs.forEach(t => {
          const active = t === tab;
          t.classList.toggle("is-active", active);
          t.setAttribute("aria-selected", String(active));
        });
        panels.forEach(panel => {
          const active = panel.dataset.videoPanel === target;
          if (!active) {
            // Pause any active HTML5 video and reset active YouTube iframe to stop audio cleanly
            panel.querySelectorAll("video").forEach(v => v.pause());
            panel.querySelectorAll("[data-youtube]").forEach(yt => {
              if (yt.querySelector("iframe") && yt.dataset.posterHtml) {
                yt.innerHTML = yt.dataset.posterHtml;
                yt.style.cursor = "pointer";
              }
            });
          }
          panel.hidden = !active;
        });
      });
    });
  });

  // 5. Copy email button
  document.querySelectorAll("[data-copy-email]").forEach(btn => {
    btn.addEventListener("click", async () => {
      const email = btn.dataset.copyEmail || "";
      const defaultText = btn.dataset.labelDefault || "Copy";
      const copiedText = btn.dataset.labelCopied || "Copied!";
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(email);
        } else {
          const area = document.createElement("textarea");
          area.value = email;
          area.style.position = "fixed";
          area.style.opacity = "0";
          document.body.appendChild(area);
          area.select();
          document.execCommand("copy");
          area.remove();
        }
        btn.textContent = copiedText;
        btn.classList.add("is-copied");
        window.setTimeout(() => {
          btn.textContent = defaultText;
          btn.classList.remove("is-copied");
        }, 2000);
      } catch {
        window.location.href = "mailto:" + email;
      }
    });
  });

  // 6. Full-stage interactive Before/After comparison slider
  document.querySelectorAll("[data-comparison]").forEach(comparison => {
    const stage = comparison.querySelector(".compare-stage");
    const range = comparison.querySelector('input[type="range"]');
    const beforeBadge = comparison.querySelector(".before-label");
    const afterBadge = comparison.querySelector(".after-label");
    if (!stage || !range) return;

    const update = value => {
      const position = Math.max(0, Math.min(100, Number(value)));
      range.value = String(position);
      stage.style.setProperty("--position", position + "%");
      if (beforeBadge) {
        range.setAttribute(
          "aria-valuetext",
          isEnglish
            ? Math.round(position) + "% " + beforeBadge.textContent
            : beforeBadge.textContent + "，顯示 " + Math.round(position) + "%"
        );
        beforeBadge.hidden = position < 16;
      }
      if (afterBadge) {
        afterBadge.hidden = position > 84;
      }
      comparison.querySelectorAll("[data-state]").forEach(button => {
        const selected = button.dataset.state === "before" ? position === 100 : position === 0;
        button.setAttribute("aria-pressed", String(selected));
      });
    };

    const moveFromClientX = clientX => {
      const bounds = stage.getBoundingClientRect();
      if (!bounds.width) return;
      update(((clientX - bounds.left) / bounds.width) * 100);
    };

    range.addEventListener("input", () => update(range.value));

    comparison.querySelectorAll("[data-state]").forEach(button => {
      button.addEventListener("click", () => {
        update(button.dataset.state === "before" ? 100 : 0);
      });
    });

    stage.addEventListener("pointerdown", event => {
      event.preventDefault();
      stage.setPointerCapture(event.pointerId);
      moveFromClientX(event.clientX);
    });

    stage.addEventListener("pointermove", event => {
      if (stage.hasPointerCapture(event.pointerId)) {
        moveFromClientX(event.clientX);
      }
    });

    stage.addEventListener("pointerup", event => {
      if (stage.hasPointerCapture(event.pointerId)) {
        stage.releasePointerCapture(event.pointerId);
      }
    });

    update(range.value);
  });
})();
