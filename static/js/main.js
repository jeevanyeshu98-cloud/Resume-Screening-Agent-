/**
 * main.js
 * -------
 * Shared front-end behavior:
 *   - Dark mode toggle (persisted in-memory for the session via a body class;
 *     no localStorage is used per browser-storage restrictions).
 *   - Drag-and-drop file upload zones for the homepage.
 *   - Selected-file chip lists with remove buttons.
 *   - Submit-time progress bar + spinner.
 */

document.addEventListener("DOMContentLoaded", () => {
    initDarkMode();
    initDropzones();
    initFormSubmitSpinner();
});

/* ----------------------------------------------------------------------
 * Dark mode
 * -------------------------------------------------------------------- */
function initDarkMode() {
    const toggleBtn = document.getElementById("darkModeToggle");
    if (!toggleBtn) return;

    const html = document.documentElement;

    toggleBtn.addEventListener("click", () => {
        const current = html.getAttribute("data-bs-theme");
        const next = current === "dark" ? "light" : "dark";
        html.setAttribute("data-bs-theme", next);
        toggleBtn.innerHTML = next === "dark"
            ? '<i class="bi bi-sun-fill"></i>'
            : '<i class="bi bi-moon-stars-fill"></i>';
    });
}

/* ----------------------------------------------------------------------
 * Drag & drop upload zones
 * -------------------------------------------------------------------- */
function initDropzones() {
    setupDropzone("jdDropzone", "jd_file", "jdFileList", false);
    setupDropzone("resumeDropzone", "resume_files", "resumeFileList", true);
}

function setupDropzone(zoneId, inputId, listId, multiple) {
    const zone = document.getElementById(zoneId);
    const input = document.getElementById(inputId);
    const list = document.getElementById(listId);
    if (!zone || !input) return;

    // Click anywhere in the dropzone opens the file browser.
    zone.addEventListener("click", () => input.click());

    // Drag styling
    ["dragenter", "dragover"].forEach((evt) => {
        zone.addEventListener(evt, (e) => {
            e.preventDefault();
            e.stopPropagation();
            zone.classList.add("dragover");
        });
    });
    ["dragleave", "drop"].forEach((evt) => {
        zone.addEventListener(evt, (e) => {
            e.preventDefault();
            e.stopPropagation();
            zone.classList.remove("dragover");
        });
    });

    zone.addEventListener("drop", (e) => {
        const dropped = e.dataTransfer.files;
        if (!dropped || dropped.length === 0) return;

        if (multiple) {
            // Merge newly dropped files with any already-selected files.
            const dt = new DataTransfer();
            Array.from(input.files).forEach((f) => dt.items.add(f));
            Array.from(dropped).forEach((f) => dt.items.add(f));
            input.files = dt.files;
        } else {
            input.files = dropped;
        }
        renderFileList(input, list, multiple);
    });

    input.addEventListener("change", () => renderFileList(input, list, multiple));
}

function renderFileList(input, list, multiple) {
    if (!list) return;
    list.innerHTML = "";

    const files = Array.from(input.files || []);
    files.forEach((file, idx) => {
        const chip = document.createElement("span");
        chip.className = "file-chip";
        chip.innerHTML = `<i class="bi bi-file-earmark-check"></i> ${escapeHtml(file.name)} <span class="remove-file" data-idx="${idx}">&times;</span>`;
        list.appendChild(chip);
    });

    list.querySelectorAll(".remove-file").forEach((el) => {
        el.addEventListener("click", (e) => {
            e.stopPropagation();
            const idxToRemove = parseInt(el.getAttribute("data-idx"), 10);
            const dt = new DataTransfer();
            Array.from(input.files).forEach((f, i) => {
                if (i !== idxToRemove) dt.items.add(f);
            });
            input.files = dt.files;
            renderFileList(input, list, multiple);
        });
    });

    const countEl = document.getElementById("resumeCount");
    if (countEl && multiple) {
        countEl.textContent = String(files.length);
    }
}

function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

/* ----------------------------------------------------------------------
 * Submit spinner / progress bar
 * -------------------------------------------------------------------- */
function initFormSubmitSpinner() {
    const form = document.getElementById("analyzeForm");
    const progressWrapper = document.getElementById("progressWrapper");
    const analyzeBtn = document.getElementById("analyzeBtn");
    if (!form) return;

    form.addEventListener("submit", (e) => {
        const jdInput = document.getElementById("jd_file");
        const resumeInput = document.getElementById("resume_files");

        if (!jdInput.files.length || !resumeInput.files.length) {
            // Let the browser's native "required" validation handle messaging.
            return;
        }

        if (progressWrapper) progressWrapper.classList.remove("d-none");
        if (analyzeBtn) {
            analyzeBtn.disabled = true;
            analyzeBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Analyzing...';
        }
    });
}
