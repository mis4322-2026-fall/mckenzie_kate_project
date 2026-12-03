(() => {
  const hero = document.querySelector(".home-hero");
  let credit = hero.querySelector(".hero-credit");
  const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let backdrop = hero.querySelector(".hero-backdrop");
  let current = 0;
  let timer;
  let fades = [];
  const holdDuration = 7000;
  const fadeOptions = { duration: 2500, easing: "ease-in-out", fill: "both" };

  const movies = JSON.parse(document.getElementById("hero-movies").textContent);
  const readyImages = [];
  const rotationSize = Math.min(5, movies.length);
  let nextCandidate = rotationSize;

  async function preload(index) {
    const image = index === 0 ? backdrop : new Image();
    if (index !== 0) {
      image.className = "hero-backdrop";
      image.alt = "";
      image.src = movies[index].image;
    }
    try {
      await image.decode();
      readyImages[index] = image;
    } catch {
      if (index === 0) {
        backdrop.style.visibility = "hidden";
        credit.hidden = true;
      }
      if (nextCandidate < movies.length) await preload(nextCandidate++);
    }
  }

  const preloads = movies.slice(0, rotationSize).map((_, index) => preload(index));

  function setCredit(link, index) {
    link.firstChild.nodeValue = movies[index].title + " ";
    link.href = movies[index].url;
    link.hidden = false;
  }

  function paused() {
    return motion.matches || hero.matches(":hover, :focus-within");
  }

  async function rotate() {
    for (let offset = 1; offset < movies.length; offset += 1) {
      const index = (current + offset) % movies.length;
      const image = readyImages[index];
      if (!image) continue;

      const incomingCredit = credit.cloneNode(true);
      setCredit(incomingCredit, index);
      incomingCredit.inert = true;
      backdrop.after(image);
      credit.after(incomingCredit);
      const fadeIn = [{ opacity: 0 }, { opacity: 1 }];
      const fadeOut = [{ opacity: 1 }, { opacity: 0 }];
      fades = [
        backdrop.animate(fadeOut, fadeOptions),
        image.animate(fadeIn, fadeOptions),
        credit.animate(fadeOut, fadeOptions),
        incomingCredit.animate(fadeIn, fadeOptions),
      ];
      try {
        await Promise.all(fades.map((fade) => fade.finished));
        backdrop.remove();
        credit.remove();
        incomingCredit.inert = false;
        backdrop = image;
        credit = incomingCredit;
        current = index;
      } catch {
        image.remove();
        incomingCredit.remove();
      } finally {
        fades.forEach((fade) => fade.cancel());
        fades = [];
      }
      return;
    }
  }

  function schedule() {
    clearTimeout(timer);
    if (paused()) {
      fades.forEach((fade) => fade.cancel());
    } else if (!fades.length && movies.length > 1) {
      timer = setTimeout(async () => {
        await rotate();
        schedule();
      }, holdDuration);
    }
  }

  async function start() {
    await preloads[0];
    if (!readyImages[0]) {
      await Promise.all(preloads);
      const firstAvailable = readyImages.findIndex(Boolean);
      if (firstAvailable === -1) return;
      const image = readyImages[firstAvailable];
      backdrop.replaceWith(image);
      backdrop = image;
      current = firstAvailable;
      setCredit(credit, current);
    }

    hero.addEventListener("mouseenter", schedule);
    hero.addEventListener("mouseleave", schedule);
    hero.addEventListener("focusin", schedule);
    hero.addEventListener("focusout", () => setTimeout(schedule, 0));
    motion.addEventListener("change", schedule);
    schedule();
  }

  start();
})();
