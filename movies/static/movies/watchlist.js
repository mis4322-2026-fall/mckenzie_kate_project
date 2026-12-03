const watchlistSave = document.querySelector("[data-watchlist-save]");

if (watchlistSave) {
  const button = watchlistSave.querySelector("button");
  const label = button.querySelector("[data-bookmark-text]");
  const feedback = document.querySelector("[data-watchlist-feedback]");

  watchlistSave.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (button.getAttribute("aria-disabled") === "true") return;
    button.setAttribute("aria-disabled", "true");
    feedback.textContent = "";

    try {
      const response = await fetch(watchlistSave.action, {
        method: "POST",
        body: new FormData(watchlistSave),
        headers: { Accept: "application/json" },
      });
      if (response.redirected) {
        window.location.assign(response.url);
        return;
      }
      if (!response.headers.get("Content-Type")?.includes("application/json")) {
        throw new Error();
      }
      const result = await response.json();
      if (!response.ok) {
        feedback.textContent = result.error;
        return;
      }

      const saved = Boolean(result.remove_url);
      watchlistSave.action = result.remove_url || watchlistSave.dataset.addUrl;
      button.setAttribute("aria-pressed", String(saved));
      button.title = saved ? "Remove from My Watchlist" : "Save to My Watchlist";
      label.textContent = saved ? "Saved" : "Save";
      feedback.textContent = saved ? "Saved to My Watchlist." : "Removed from My Watchlist.";
    } catch {
      feedback.textContent = "Could not update My Watchlist. Refresh the page and try again.";
    } finally {
      button.removeAttribute("aria-disabled");
    }
  });
}

for (const form of document.querySelectorAll("[data-watchlist-remove]")) {
  form.addEventListener("submit", (event) => {
    if (!window.confirm("Remove this movie from My Watchlist?")) event.preventDefault();
  });
}

window.addEventListener("pageshow", (event) => {
  if (event.persisted) window.location.reload();
});
