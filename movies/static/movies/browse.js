function hideBrokenImage(image) {
  image.hidden = true;
}

const movieImages = ".movie-poster img, .hero-backdrop";
document.addEventListener("error", (event) => {
  if (event.target.matches?.(movieImages)) hideBrokenImage(event.target);
}, true);

for (const image of document.querySelectorAll(movieImages)) {
  if (image.complete && !image.naturalWidth) hideBrokenImage(image);
}

const results = document.querySelector("[data-browse-results]");

if (results) {
  const heading = results.querySelector("h2");
  const status = results.querySelector("[data-results-status]");
  const content = results.querySelector("[data-result-content]");
  const form = document.querySelector("[data-genre-form]");
  let activeRequest;

  async function updateResults(url, { append = false } = {}) {
    activeRequest?.abort();
    const request = new AbortController();
    activeRequest = request;
    if (!append) {
      history.replaceState(null, "", url);
      content.replaceChildren();
    }
    results.setAttribute("aria-busy", "true");
    content.querySelector("[data-load-more]")?.setAttribute("aria-disabled", "true");
    status.textContent = "Loading movies…";

    try {
      const response = await fetch(url, { signal: request.signal, cache: "no-store" });
      if (activeRequest !== request) return;
      if (response.redirected) {
        window.location.assign(response.url);
        return;
      }
      const page = new DOMParser().parseFromString(await response.text(), "text/html");
      if (activeRequest !== request) return;
      const incoming = page.querySelector("[data-result-content]");
      if (!incoming || (!response.ok && (append || !incoming.querySelector("[data-result-error]")))) {
        throw new Error("Movie results unavailable");
      }

      if (!append) {
        heading.textContent = page.querySelector("#results-heading").textContent;
        content.replaceChildren(...incoming.children);
        const count = content.querySelector("[data-movie-grid]").children.length;
        status.textContent = count ? `Showing ${count} movies.` : "";
        return;
      }

      const grid = content.querySelector("[data-movie-grid]");
      const seen = new Set(Array.from(grid.children, (card) => card.dataset.movieId));
      const cards = Array.from(incoming.querySelector("[data-movie-grid]").children)
        .filter((card) => !seen.has(card.dataset.movieId));
      grid.append(...cards);
      const link = content.querySelector("[data-load-more]");
      const next = incoming.querySelector("[data-load-more]");
      if (next) {
        link.setAttribute("href", next.getAttribute("href"));
      } else {
        link.remove();
      }
      status.textContent = cards.length
        ? `Showing ${grid.children.length} movies.`
        : "No new movies were found on this page.";
      if (cards.length) {
        content.querySelector("[data-empty-results]")?.remove();
        cards[0].querySelector("a").focus();
      } else if (!next) {
        heading.focus();
      }
    } catch {
      if (activeRequest === request) {
        status.textContent = append ? "Could not load more movies. Try again." : "Could not update movies. Change your selection or reload to try again.";
      }
    } finally {
      if (activeRequest === request) {
        activeRequest = null;
        results.removeAttribute("aria-busy");
        content.querySelector("[data-load-more]")?.removeAttribute("aria-disabled");
      }
    }
  }

  if (form) {
    const selectionURL = () => {
      const url = new URL(form.action);
      url.search = new URLSearchParams(new FormData(form)).toString();
      heading.textContent = url.search ? "Matching Movies" : "Popular Movies";
      return url;
    };

    form.addEventListener("change", () => updateResults(selectionURL()));
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      updateResults(selectionURL());
    });
    form.querySelector("[data-clear-genres]").addEventListener("click", (event) => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      for (const input of form.querySelectorAll("input:checked")) input.checked = false;
      updateResults(selectionURL());
    });
  }

  results.addEventListener("click", (event) => {
    const link = event.target.closest("[data-load-more]");
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (!activeRequest) updateResults(link.href, { append: true });
  });
}
