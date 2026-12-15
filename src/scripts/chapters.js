const clamp = (value, min = 0, max = 1) => Math.max(min, Math.min(max, value));

export function setupChapters(motion) {
  const chapters = [...document.querySelectorAll("[data-chapter]")];
  const hero = chapters[0];
  const heading = document.querySelector(".site-header");
  const desktop = heading.querySelector(".desktop-nav");
  const nav = [...heading.querySelectorAll('a[href*="#"]')];
  const illustrations = document.querySelectorAll(".project-visual, .about-photo");
  const onScreen = new Set();
  let activeSection;
  let activePill;
  let fitPill = true;
  let frame = 0;

  const asyncUpdate = () => {
    if (!frame) frame = requestAnimationFrame(update);
  };

  function update() {
    frame = 0;
    const screen = window.innerHeight;
    const headerBottom = heading.getBoundingClientRect().bottom;
    const anchor = headerBottom + (screen - headerBottom) * .26;
    const scroll = window.scrollY;
    const maxScroll = document.documentElement.scrollHeight - screen;
    let current = hero;
    const bounds = chapters.map((chapter) => chapter.getBoundingClientRect());

    chapters.forEach((chapter, index) => {
      const box = bounds[index];
      if (box.top <= anchor) current = chapter;
      if (!motion.matches && box.bottom > headerBottom && box.top < screen) {
        const travel = clamp((screen - box.top) / (screen * .65));
        chapter.style.setProperty("--chapter-progress", travel.toFixed(3));
      }
    });

    const section = current.dataset.navSection || current.id;
    if (section !== activeSection) {
      activeSection = section;
      activePill = null;
      for (const link of nav) {
        if (section && link.hash === `#${section}`) {
          link.setAttribute("aria-current", "location");
          if (desktop.contains(link)) activePill = link;
        } else {
          link.removeAttribute("aria-current");
        }
      }
      fitPill = true;
    }

    if (fitPill) {
      fitPill = false;
      if (activePill?.offsetWidth) {
        desktop.style.setProperty("--pill-left", `${activePill.offsetLeft}px`);
        desktop.style.setProperty("--pill-width", `${activePill.offsetWidth}px`);
        desktop.classList.add("has-highlight");
      } else {
        desktop.classList.remove("has-highlight");
      }
    }

    heading.classList.toggle("is-scrolled", scroll > 8);
    if (motion.matches) return;

    heading.style.setProperty("--read", maxScroll > 0 ? clamp(scroll / maxScroll).toFixed(3) : 0);
    const heroBox = bounds[0];
    const heroTravel = clamp((headerBottom - heroBox.top) / heroBox.height);
    hero.style.setProperty("--hero-travel", heroTravel.toFixed(3));

    for (const visual of onScreen) {
      const box = visual.getBoundingClientRect();
      const travel = clamp((screen / 2 - box.top - box.height / 2) / (screen / 2 + box.height / 2), -1, 1);
      visual.style.setProperty("--image-travel", travel.toFixed(3));
    }
  }

  if ("IntersectionObserver" in window) {
    const inView = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) {
          onScreen.delete(entry.target);
          continue;
        }
        onScreen.add(entry.target);
        if (!motion.matches) entry.target.classList.add("art-entered");
      }
      asyncUpdate();
    }, { threshold: 0.13 });
    illustrations.forEach((visual) => inView.observe(visual));

    const reveal = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        const item = entry.target;
        if (!motion.matches) {
          if (item.matches(".section-title")) item.closest("[data-chapter]").classList.add("chapter-entered");
          else item.classList.add("content-entered");
        }
        reveal.unobserve(item);
      }
    }, { threshold: 0, rootMargin: "0px 0px -8% 0px" });
    const animatedContent = document.querySelectorAll([
      "[data-chapter]:not(.hero) .section-title", ".manifesto", ".atlas-map", ".field-item",
      ".project-copy", ".open-source", ".method-grid li", ".lab-topics li", ".note-list article", ".collab-grid"
    ].join(", "));
    animatedContent.forEach((item) => reveal.observe(item));
  }

  window.addEventListener("scroll", asyncUpdate, { passive: true });
  window.addEventListener("resize", () => {
    fitPill = true;
    asyncUpdate();
  });
  motion.addEventListener?.("change", asyncUpdate);
  asyncUpdate();
}
