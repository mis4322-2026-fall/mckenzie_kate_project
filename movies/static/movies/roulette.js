const roulette = document.querySelector("[data-roulette]");

if (roulette) {
  const strip = roulette.closest(".roulette").querySelector(".roulette-window");
  const track = strip.querySelector(".roulette-track");
  const button = roulette.querySelector("button");
  const status = roulette.querySelector(".roulette-status");
  const login = roulette.querySelector(".roulette-login");
  const result = roulette.querySelector(".roulette-result");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let previous;

  function poster(movie) {
    const tile = document.createElement("div");
    tile.className = "roulette-poster";
    const frame = document.createElement("div");
    frame.className = "movie-poster";
    frame.textContent = "Poster unavailable";
    tile.append(frame);
    if (movie) tile.dataset.posterId = movie.id;
    if (movie?.poster_url) {
      const image = document.createElement("img");
      image.alt = "";
      image.src = movie.poster_url;
      frame.append(image);
    }
    return tile;
  }

  function centeredAt(index) {
    return `translateX(calc(var(--roulette-width) / -2 - ${index} * (var(--roulette-width) + var(--roulette-gap))))`;
  }

  async function animateReel(movie, posters) {
    const oldCenter = track.querySelector("[data-centered]");
    const before = oldCenter?.previousElementSibling;
    const after = oldCenter?.nextElementSibling;
    const lead = [
      before?.previousElementSibling ?? poster(posters[0]),
      before ?? poster(posters[1]),
      oldCenter ?? poster(posters[2]),
      after ?? poster(posters[3]),
      after?.nextElementSibling ?? poster(posters[4]),
    ];
    const winner = poster(movie);
    const rolling = Array.from({ length: 10 }, (_, index) =>
      poster(posters.length ? posters[index % posters.length] : null),
    );
    const trailing = [poster(posters[0]), poster(posters[1])];
    const finish = lead.length + rolling.length;
    track.replaceChildren(...lead, ...rolling, winner, ...trailing);
    oldCenter?.removeAttribute("data-centered");
    track.style.transform = centeredAt(2);
    strip.hidden = false;

    if (!reducedMotion.matches && track.animate) {
      const spin = track.animate(
        [{ transform: centeredAt(2) }, { transform: centeredAt(finish) }],
        { duration: 2500, easing: "cubic-bezier(0.12, 0.65, 0.25, 1)" },
      );
      await spin.finished;
    }
    track.style.transform = centeredAt(finish);
    winner.setAttribute("data-centered", "");
  }

  function showMovie(movie) {
    result.querySelector("h3").textContent = movie.title;
    result.querySelector(".movie-meta").textContent = [
      movie.year || "Release year unavailable",
      movie.rating ? `TMDb ${movie.rating}/10` : "Rating unavailable",
      movie.genres.join(", ") || "Genres unavailable",
    ].join(" · ");
    result.querySelector(".roulette-description").textContent = movie.description || "Description unavailable.";
    result.querySelector("a").href = movie.details_url;
    result.hidden = false;
  }

  button.disabled = false;
  button.addEventListener("click", async () => {
    if (button.getAttribute("aria-disabled") === "true") return;
    button.setAttribute("aria-disabled", "true");
    login.hidden = true;
    status.classList.remove("visually-hidden");
    status.textContent = "Loading movies…";

    try {
      const url = new URL(roulette.dataset.spinUrl, window.location.origin);
      if (previous) url.searchParams.set("previous", previous);
      const response = await fetch(url);
      if (response.redirected) {
        status.textContent = "Your session ended. Log in to spin again.";
        login.hidden = false;
        return;
      }
      const data = await response.json();
      if (!response.ok) {
        status.textContent = data.error || "Movie Roulette is unavailable. Please try again.";
        return;
      }
      result.hidden = true;
      status.textContent = "Spinning…";
      await animateReel(data.movie, data.posters);
      showMovie(data.movie);
      previous = data.movie.id;
      button.textContent = "Spin Again";
      status.classList.add("visually-hidden");
      status.textContent = `Selected ${data.movie.title}.`;
    } catch {
      status.textContent = "Could not complete the spin. Please try again.";
    } finally {
      button.removeAttribute("aria-disabled");
    }
  });
}
