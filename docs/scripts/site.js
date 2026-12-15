const smallNav = document.querySelector(".mobile-nav");
if (smallNav) {
  const menuTrigger = smallNav.querySelector("summary");
  smallNav.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && smallNav.open) {
      event.preventDefault();
      smallNav.open = false;
      menuTrigger.focus();
    }
  });
  smallNav.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", (event) => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      smallNav.open = false;
      const destination = new URL(link.href);
      if (destination.pathname === location.pathname && destination.hash) {
        const section = document.getElementById(destination.hash.slice(1));
        section?.setAttribute("tabindex", "-1");
        section?.focus({ preventScroll: true });
      }
    });
  });
  document.addEventListener("pointerdown", (event) => {
    if (!smallNav.open || smallNav.contains(event.target)) return;
    if (smallNav.contains(document.activeElement)) menuTrigger.focus({ preventScroll: true });
    smallNav.open = false;
  });
  smallNav.addEventListener("focusout", (event) => {
    if (event.relatedTarget && !smallNav.contains(event.relatedTarget)) smallNav.open = false;
  });
  matchMedia("(max-width: 900px)").addEventListener?.("change", () => { smallNav.open = false; });
}

const motion = matchMedia("(prefers-reduced-motion: reduce)");
const portrait = document.querySelector("[data-portrait]");
if (portrait) {
  const toggle = portrait.querySelector("button");
  const finePointer = matchMedia("(any-hover: hover) and (any-pointer: fine)");
  const figure = portrait.querySelector(".hero-figure");
  let inView = true;
  let started = false;
  let latestPointer;

  const pausePortrait = () => {
    portrait.classList.remove("is-pointer");
    portrait.dispatchEvent(new Event("portraitpause"));
  };
  const canReveal = () => inView && !document.hidden && !motion.matches
    && finePointer.matches && !portrait.classList.contains("is-colour");

  toggle.hidden = false;
  toggle.addEventListener("click", () => {
    const showColour = portrait.classList.toggle("is-colour");
    toggle.setAttribute("aria-pressed", String(showColour));
    pausePortrait();
  });
  portrait.addEventListener("pointermove", async (event) => {
    if (event.pointerType !== "mouse" || !canReveal()) return;
    latestPointer = event;
    const bounds = figure.getBoundingClientRect();
    figure.style.setProperty("--pointer-x", `${event.clientX - bounds.left}px`);
    figure.style.setProperty("--pointer-y", `${event.clientY - bounds.top}px`);
    portrait.classList.add("is-pointer");
    if (started) return;
    started = true;
    try {
      const { setupPortrait } = await import("./portrait.js");
      if (!canReveal()) {
        started = false;
        return;
      }
      portrait.dataset.engine = await setupPortrait(portrait, canReveal, () => latestPointer) ? "webgl" : "css";
    } catch {
      portrait.dataset.engine = "css";
    }
  }, { passive: true });
  portrait.addEventListener("pointerleave", () => portrait.classList.remove("is-pointer"));

  if ("IntersectionObserver" in window) {
    new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting;
      if (!inView) pausePortrait();
    }).observe(portrait);
  }
  document.addEventListener("visibilitychange", pausePortrait);
  motion.addEventListener?.("change", pausePortrait);
  finePointer.addEventListener?.("change", pausePortrait);
}

const atlas = document.querySelector("[data-atlas]");
if (atlas) {
  const fields = [...atlas.querySelectorAll("details")];
  for (const field of fields) {
    field.addEventListener("toggle", () => {
      if (field.open) {
        for (const other of fields) {
          if (other !== field) other.open = false;
        }
        atlas.dataset.active = field.dataset.domain;
      } else if (atlas.dataset.active === field.dataset.domain) {
        delete atlas.dataset.active;
      }
    });
  }
}

if (document.querySelector("[data-chapter]")) {
  import("./chapters.js").then(({ setupChapters }) => setupChapters(motion))
    .catch(() => { /* The document stays readable if motion cannot load. */ });
}

async function copy(text, output, success, fallback) {
  try {
    if (!navigator.clipboard?.writeText) throw new Error("Clipboard unavailable");
    await navigator.clipboard.writeText(text);
    output.textContent = success;
  } catch {
    fallback();
  }
}

const draft = document.querySelector(".intro-draft");
if (draft) {
  draft.hidden = false;
  const form = draft.querySelector("form");
  const status = draft.querySelector("output");
  const message = form.elements.namedItem("message");
  const interest = form.elements.namedItem("interest");
  const introduction = () => `Hi Kyle,\n\nI’d like to connect about ${interest.value.toLowerCase()}.\n\n${message.value.trim()}\n`;

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    await copy(introduction(), status, "Draft copied. Nothing was sent.", () => {
      message.focus();
      message.select();
      status.textContent = "Clipboard unavailable. You can download the complete draft.";
    });
  });

  form.querySelector("[data-download]").addEventListener("click", () => {
    const url = URL.createObjectURL(new Blob([introduction()], { type: "text/plain;charset=utf-8" }));
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "introduction-for-kyle-bryce-khedun.txt";
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
    status.textContent = "Draft prepared for download. Nothing was sent.";
  });
}

const share = document.querySelector("[data-share]");
if (share) {
  share.hidden = false;
  const status = document.querySelector(".share-status");
  share.addEventListener("click", async () => {
    const url = location.href;
    if (navigator.share) {
      try {
        await navigator.share({ title: document.title, url });
        return;
      } catch (error) {
        if (error.name === "AbortError") return;
      }
    }
    await copy(url, status, "Project link copied.", () => {
      status.textContent = "Copy the project link from your address bar.";
    });
  });
}
