/**
 * results.js
 * ----------
 * Client-side search + filter for the ranked candidate results table.
 * No page reload required - filters the already-rendered <tr> rows.
 */

document.addEventListener("DOMContentLoaded", () => {
    const searchInput = document.getElementById("candidateSearch");
    const recommendationFilter = document.getElementById("recommendationFilter");
    const minScoreFilter = document.getElementById("minScoreFilter");
    const rows = Array.from(document.querySelectorAll(".candidate-row"));
    const noResultsMsg = document.getElementById("noResultsMsg");
    const table = document.getElementById("resultsTable");

    if (!rows.length) return;

    function applyFilters() {
        const query = (searchInput?.value || "").trim().toLowerCase();
        const recFilter = recommendationFilter?.value || "";
        const minScore = parseFloat(minScoreFilter?.value || "0");

        let visibleCount = 0;

        rows.forEach((row) => {
            const name = row.getAttribute("data-name") || "";
            const rec = row.getAttribute("data-recommendation") || "";
            const score = parseFloat(row.getAttribute("data-score") || "0");

            const matchesQuery = !query || name.includes(query);
            const matchesRec = !recFilter || rec === recFilter;
            const matchesScore = score >= minScore;

            const visible = matchesQuery && matchesRec && matchesScore;
            row.classList.toggle("d-none", !visible);
            if (visible) visibleCount += 1;
        });

        if (noResultsMsg && table) {
            noResultsMsg.classList.toggle("d-none", visibleCount !== 0);
            table.parentElement.classList.toggle("d-none", visibleCount === 0);
        }
    }

    searchInput?.addEventListener("input", applyFilters);
    recommendationFilter?.addEventListener("change", applyFilters);
    minScoreFilter?.addEventListener("change", applyFilters);
});
