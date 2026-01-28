// ============================================================================
// Redactor Viewer Script
// Fully updated with YOLO suggestion loading + grouping support
// ============================================================================

document.addEventListener("DOMContentLoaded", () => {
  const thumbs = document.querySelectorAll(".thumb");
  const pageImage = document.getElementById("pageImage");
  const canvas = document.getElementById("redactionCanvas");
  const zoomIn = document.getElementById("zoomIn");
  const zoomOut = document.getElementById("zoomOut");
  const togglePreviewBtn = document.getElementById("togglePreviewBtn");
  const runOcrBtn = document.getElementById("runOcrBtn");
  const applyRedactionsBtn = document.getElementById("applyRedactionsBtn");
  const ocrQuery = document.getElementById("ocrQuery");
  const ocrSearchBtn = document.getElementById("ocrSearchBtn");
  const ocrResults = document.getElementById("ocrResults");
  const loadSuggestionsBtn = document.getElementById("loadSuggestionsBtn");
  const suggestionsList = document.getElementById("suggestionsList");
  const alertContainer = document.getElementById("alertContainer");

  let currentScale = 1.0;
  let drawing = false;
  let startX = 0;
  let startY = 0;
  let boxesByPage = {}; 
  let currentPage = null;
  let previewMode = false;

  // --------------------------------------------------------------------------
  // Alerts
  // --------------------------------------------------------------------------
  function showAlert(message, type = "success") {
    if (!alertContainer) return;
    const div = document.createElement("div");
    div.className = "alert " + (type === "error" ? "alert-error" : "alert-success");
    div.textContent = message;
    alertContainer.appendChild(div);
    setTimeout(() => {
      div.classList.add("fade-out");
      setTimeout(() => div.remove(), 300);
    }, 3000);
  }

  // --------------------------------------------------------------------------
  // Canvas + Page Rendering
  // --------------------------------------------------------------------------
  function resizeCanvasToImage() {
    if (!pageImage || !canvas) return;
    const rect = pageImage.getBoundingClientRect();
    canvas.width = rect.width;
    canvas.height = rect.height;
    canvas.style.left = pageImage.offsetLeft + "px";
    canvas.style.top = pageImage.offsetTop + "px";
  }

  function clearCanvas() {
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, canvas.width, canvas.height);
  }

  function redrawBoxes() {
    if (!currentPage || !boxesByPage[currentPage]) {
      clearCanvas();
      return;
    }
    const ctx = canvas.getContext("2d");
    clearCanvas();

    const imgW = pageImage.naturalWidth || 1;
    const imgH = pageImage.naturalHeight || 1;
    const dispW = pageImage.clientWidth || 1;
    const dispH = pageImage.clientHeight || 1;

    const scaleX = dispW / imgW;
    const scaleY = dispH / imgH;

    boxesByPage[currentPage].forEach(box => {
      const x = box.x * scaleX;
      const y = box.y * scaleY;
      const w = box.width * scaleX;
      const h = box.height * scaleY;

      if (previewMode) {
        ctx.fillStyle = "rgba(0,0,0,0.7)";
        ctx.fillRect(x, y, w, h);
      } else {
        ctx.strokeStyle = "red";
        ctx.lineWidth = 2;
        ctx.strokeRect(x, y, w, h);
      }
    });
  }

  function loadPageFromThumb(thumb) {
    const page = parseInt(thumb.dataset.page, 10);
    const img = thumb.querySelector("img");
    if (!img) return;

    currentPage = page;
    pageImage.src = img.src;
    pageImage.onload = () => {
      currentScale = 1.0;
      pageImage.style.transform = `scale(${currentScale})`;
      resizeCanvasToImage();
      redrawBoxes();
    };
  }

  thumbs.forEach(t => {
    t.addEventListener("click", () => loadPageFromThumb(t));
  });

  if (thumbs.length > 0) {
    loadPageFromThumb(thumbs[0]);
  }

  window.addEventListener("resize", () => {
    resizeCanvasToImage();
    redrawBoxes();
  });

  // --------------------------------------------------------------------------
  // Drawing Boxes
  // --------------------------------------------------------------------------
  if (canvas) {
    canvas.addEventListener("mousedown", (e) => {
      if (!currentPage) return;
      drawing = true;
      const rect = canvas.getBoundingClientRect();
      startX = e.clientX - rect.left;
      startY = e.clientY - rect.top;
    });

    canvas.addEventListener("mousemove", (e) => {
      if (!drawing) return;
      const rect = canvas.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;

      clearCanvas();
      redrawBoxes();

      const ctx = canvas.getContext("2d");
      ctx.strokeStyle = "red";
      ctx.lineWidth = 2;
      ctx.strokeRect(startX, startY, x - startX, y - startY);
    });

    canvas.addEventListener("mouseup", (e) => {
      if (!drawing) return;
      drawing = false;

      const rect = canvas.getBoundingClientRect();
      const endX = e.clientX - rect.left;
      const endY = e.clientY - rect.top;

      const dispW = pageImage.clientWidth || 1;
      const dispH = pageImage.clientHeight || 1;
      const imgW = pageImage.naturalWidth || 1;
      const imgH = pageImage.naturalHeight || 1;

      const x1 = Math.min(startX, endX);
      const y1 = Math.min(startY, endY);
      const w = Math.abs(endX - startX);
      const h = Math.abs(endY - startY);

      if (w < 5 || h < 5) return;

      const scaleX = imgW / dispW;
      const scaleY = imgH / dispH;

      const imgX = x1 * scaleX;
      const imgY = y1 * scaleY;
      const imgWBox = w * scaleX;
      const imgHBox = h * scaleY;

      if (!boxesByPage[currentPage]) {
        boxesByPage[currentPage] = [];
      }

      boxesByPage[currentPage].push({
        x: imgX,
        y: imgY,
        width: imgWBox,
        height: imgHBox,
        img_width: imgW,
        img_height: imgH
      });

      redrawBoxes();
      showAlert("Redaction box added.");
    });
  }

  // --------------------------------------------------------------------------
  // Zoom Controls
  // --------------------------------------------------------------------------
  if (zoomIn) {
    zoomIn.addEventListener("click", () => {
      currentScale += 0.1;
      pageImage.style.transform = `scale(${currentScale})`;
      resizeCanvasToImage();
      redrawBoxes();
    });
  }

  if (zoomOut) {
    zoomOut.addEventListener("click", () => {
      currentScale = Math.max(0.2, currentScale - 0.1);
      pageImage.style.transform = `scale(${currentScale})`;
      resizeCanvasToImage();
      redrawBoxes();
    });
  }

  // --------------------------------------------------------------------------
  // Preview Toggle
  // --------------------------------------------------------------------------
  if (togglePreviewBtn) {
    togglePreviewBtn.addEventListener("click", () => {
      previewMode = !previewMode;
      togglePreviewBtn.textContent = "Preview Redactions: " + (previewMode ? "ON" : "OFF");
      redrawBoxes();
    });
  }

  // --------------------------------------------------------------------------
  // OCR
  // --------------------------------------------------------------------------
  if (runOcrBtn) {
    runOcrBtn.addEventListener("click", async () => {
      const docId = runOcrBtn.dataset.docId;
      const res = await fetch(`/api/ocr/${docId}`, { method: "POST" });
      const json = await res.json();
      if (json.success) {
        showAlert("OCR completed.");
      } else {
        showAlert("OCR failed: " + (json.error || "Unknown error"), "error");
      }
    });
  }

  // --------------------------------------------------------------------------
  // Apply Redactions
  // --------------------------------------------------------------------------
  if (applyRedactionsBtn) {
    applyRedactionsBtn.addEventListener("click", async () => {
      const docId = applyRedactionsBtn.dataset.docId;
      const payload = { boxes_by_page: boxesByPage };

      const res = await fetch(`/api/redact_boxes/${docId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });

      const json = await res.json();
      if (json.success) {
        showAlert("Redaction completed: " + json.redacted_file);
      } else {
        showAlert("Redaction failed: " + (json.error || "Unknown error"), "error");
      }
    });
  }

  // --------------------------------------------------------------------------
  // OCR Search
  // --------------------------------------------------------------------------
  if (ocrSearchBtn) {
    ocrSearchBtn.addEventListener("click", async () => {
      const docId = runOcrBtn ? runOcrBtn.dataset.docId : null;
      if (!docId) return;

      const q = ocrQuery.value.trim();
      if (!q) return;

      const res = await fetch(`/api/search/${docId}?q=` + encodeURIComponent(q));
      const json = await res.json();
      ocrResults.innerHTML = "";

      if (!json.success) {
        showAlert("Search failed: " + (json.error || "Unknown error"), "error");
        return;
      }

      json.matches.forEach(line => {
        const li = document.createElement("li");
        li.textContent = line;
        ocrResults.appendChild(li);
      });
    });
  }

  // --------------------------------------------------------------------------
  // LOAD YOLO SUGGESTIONS (FIXED)
  // --------------------------------------------------------------------------
  if (loadSuggestionsBtn && suggestionsList) {
    loadSuggestionsBtn.addEventListener("click", async () => {
      const docId = loadSuggestionsBtn.dataset.docId;
      suggestionsList.innerHTML = "<li>Loading suggestions...</li>";

      const res = await fetch(`/api/suggestions/${docId}`);
      const json = await res.json();

      suggestionsList.innerHTML = "";

      if (!json.success) {
        const li = document.createElement("li");
        li.textContent = "Failed to load suggestions: " + (json.error || "Unknown error");
        suggestionsList.appendChild(li);
        showAlert("Failed to load suggestions.", "error");
        return;
      }

      // FIXED: Correct JSON path
      const suggestions = json.suggestions?.suggestions || [];

      if (suggestions.length === 0) {
        const li = document.createElement("li");
        li.textContent = "No suggestions from model.";
        suggestionsList.appendChild(li);
        return;
      }

      // Render suggestion groups
      suggestions.forEach((sugg) => {
        const li = document.createElement("li");
        li.style.cursor = "pointer";
        li.style.marginBottom = "8px";
        const valueText = sugg.value ? ` – ${sugg.value}` : "";
        li.textContent = `${sugg.label}${valueText}`;

        li.addEventListener("click", () => {
          (sugg.pages || []).forEach(p => {
            const pageNum = p.page;
            if (!boxesByPage[pageNum]) {
              boxesByPage[pageNum] = [];
            }
            (p.boxes || []).forEach(b => {
              boxesByPage[pageNum].push({
                x: b.x,
                y: b.y,
                width: b.width,
                height: b.height,
                img_width: pageImage.naturalWidth,
                img_height: pageImage.naturalHeight
              });
            });
          });

          redrawBoxes();
          showAlert(`Redaction boxes added for: ${sugg.label}${valueText}`);
        });

        suggestionsList.appendChild(li);
      });
    });
  }
});
