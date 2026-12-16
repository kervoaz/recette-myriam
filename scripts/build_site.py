import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(ROOT, "data", "recipes.json")
OUT_PATH = os.path.join(ROOT, "docs", "index.html")

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Carnet de Recettes de Myriam</title>
  <style>
    :root {
      --bg: #FAF6F0;
      --surface: #FFFFFF;
      --surface-soft: #F3ECE2;
      --ink: #2A211B;
      --ink-muted: #6E6055;
      --border: #E5DACB;
      --accent: #B8533A;
      --accent-soft: #F8E8E3;
      --ok-bg: #E6F2EA;
      --ok-ink: #24633B;
      --warn-bg: #FDF1DF;
      --warn-ink: #9A5B13;
      --err-bg: #FCE7E6;
      --err-ink: #A62F2A;
      --radius: 14px;
      --shadow: 0 2px 10px rgba(42, 33, 27, 0.06);
      --shadow-lg: 0 18px 44px rgba(42, 33, 27, 0.18);
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.55;
      -webkit-font-smoothing: antialiased;
    }

    header {
      background: linear-gradient(180deg, #F4ECE0 0%, var(--bg) 100%);
      border-bottom: 1px solid var(--border);
      padding: 28px 20px 22px;
    }

    .container {
      max-width: 1180px;
      margin: 0 auto;
    }

    .brand-row {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 18px;
    }

    h1 {
      margin: 0;
      font-family: Georgia, "Palatino Linotype", "Book Antiqua", Palatino, serif;
      font-size: clamp(1.7rem, 3vw, 2.3rem);
      font-weight: 700;
      color: var(--ink);
      letter-spacing: -0.01em;
    }

    .subtitle {
      color: var(--ink-muted);
      font-size: 0.95rem;
    }

    .search-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }

    .search-input-wrap {
      position: relative;
      flex: 1 1 300px;
    }

    .search-input-wrap svg {
      position: absolute;
      left: 14px;
      top: 50%;
      transform: translateY(-50%);
      width: 18px;
      height: 18px;
      color: var(--ink-muted);
      pointer-events: none;
    }

    #searchInput {
      width: 100%;
      padding: 12px 38px 12px 42px;
      border: 1.5px solid var(--border);
      border-radius: 999px;
      background: var(--surface);
      font-size: 1rem;
      color: var(--ink);
      outline: none;
      transition: border-color 0.15s, box-shadow 0.15s;
    }

    #searchInput:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px var(--accent-soft);
    }

    #clearSearch {
      position: absolute;
      right: 10px;
      top: 50%;
      transform: translateY(-50%);
      border: none;
      background: transparent;
      color: var(--ink-muted);
      font-size: 1.2rem;
      cursor: pointer;
      padding: 4px 8px;
      display: none;
    }

    select.filter-select {
      padding: 11px 14px;
      border: 1.5px solid var(--border);
      border-radius: 999px;
      background: var(--surface);
      color: var(--ink);
      font-size: 0.92rem;
      cursor: pointer;
      outline: none;
    }

    select.filter-select:focus {
      border-color: var(--accent);
    }

    .pills {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 16px;
    }

    .pill {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      padding: 6px 13px;
      border-radius: 999px;
      font-size: 0.86rem;
      cursor: pointer;
      transition: all 0.15s;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }

    .pill:hover {
      border-color: var(--accent);
    }

    .pill.active {
      background: var(--accent);
      color: #fff;
      border-color: var(--accent);
    }

    .pill .cnt {
      font-size: 0.78rem;
      opacity: 0.78;
    }

    main {
      padding: 24px 20px 60px;
    }

    .results-meta {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
      margin-bottom: 16px;
      font-size: 0.9rem;
      color: var(--ink-muted);
    }

    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
      gap: 18px;
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px;
      box-shadow: var(--shadow);
      cursor: pointer;
      display: flex;
      flex-direction: column;
      gap: 10px;
      transition: transform 0.15s, box-shadow 0.15s, border-color 0.15s;
    }

    .card:hover {
      transform: translateY(-2px);
      box-shadow: 0 8px 22px rgba(42, 33, 27, 0.1);
      border-color: #D2C0AA;
    }

    .card-top {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 8px;
    }

    .cat-label {
      font-size: 0.76rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--accent);
      font-weight: 600;
    }

    .badge {
      font-size: 0.74rem;
      font-weight: 600;
      padding: 3px 9px;
      border-radius: 999px;
      white-space: nowrap;
    }

    .badge.complete { background: var(--ok-bg); color: var(--ok-ink); }
    .badge.a_verifier { background: var(--warn-bg); color: var(--warn-ink); }
    .badge.incomplete { background: var(--err-bg); color: var(--err-ink); }

    .card h2 {
      margin: 0;
      font-family: Georgia, "Palatino Linotype", serif;
      font-size: 1.2rem;
      line-height: 1.3;
      color: var(--ink);
    }

    .card-meta {
      display: flex;
      flex-wrap: wrap;
      gap: 8px 14px;
      font-size: 0.84rem;
      color: var(--ink-muted);
    }

    .card-preview {
      font-size: 0.86rem;
      color: var(--ink-muted);
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
      margin: 0;
    }

    .card-footer {
      margin-top: auto;
      padding-top: 10px;
      border-top: 1px dashed var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 0.8rem;
      color: var(--ink-muted);
    }

    .appliance-tag {
      background: var(--surface-soft);
      color: var(--ink);
      padding: 2px 8px;
      border-radius: 6px;
      font-weight: 500;
    }

    .empty-state {
      text-align: center;
      padding: 60px 20px;
      color: var(--ink-muted);
    }

    /* Modal / Recipe Detail */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(31, 24, 19, 0.62);
      backdrop-filter: blur(3px);
      display: none;
      justify-content: center;
      align-items: flex-start;
      overflow-y: auto;
      padding: 24px 14px;
      z-index: 1000;
    }

    .modal-backdrop.open {
      display: flex;
    }

    .modal {
      background: var(--surface);
      border-radius: 18px;
      max-width: 1080px;
      width: 100%;
      box-shadow: var(--shadow-lg);
      overflow: hidden;
      margin: auto 0;
    }

    .modal-header {
      background: var(--bg);
      border-bottom: 1px solid var(--border);
      padding: 20px 24px;
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 16px;
    }

    .modal-header h2 {
      margin: 4px 0 0;
      font-family: Georgia, "Palatino Linotype", serif;
      font-size: clamp(1.35rem, 2.5vw, 1.85rem);
      line-height: 1.25;
    }

    .modal-actions {
      display: flex;
      gap: 8px;
      align-items: center;
      flex-shrink: 0;
    }

    .btn {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      padding: 8px 13px;
      border-radius: 10px;
      font-size: 0.88rem;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }

    .btn:hover { background: var(--surface-soft); }

    .btn-close {
      font-size: 1.25rem;
      line-height: 1;
      padding: 7px 12px;
    }

    .modal-body {
      display: grid;
      grid-template-columns: 1.25fr 0.95fr;
      gap: 28px;
      padding: 24px;
    }

    @media (max-width: 860px) {
      .modal-body {
        grid-template-columns: 1fr;
      }
    }

    .meta-strip {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-bottom: 20px;
    }

    .meta-chip {
      background: var(--surface-soft);
      padding: 6px 12px;
      border-radius: 10px;
      font-size: 0.86rem;
    }

    .meta-chip strong {
      color: var(--ink);
      margin-right: 4px;
    }

    .issues-box {
      background: var(--warn-bg);
      border: 1px solid #F0CFA0;
      color: #6B3F0B;
      border-radius: 12px;
      padding: 14px 16px;
      margin-bottom: 22px;
      font-size: 0.9rem;
    }

    .issues-box.incomplete {
      background: var(--err-bg);
      border-color: #F1B9B7;
      color: #7A1F1B;
    }

    .issues-box h3 {
      margin: 0 0 8px;
      font-size: 0.94rem;
    }

    .issues-box ul {
      margin: 0;
      padding-left: 18px;
    }

    .section-title {
      font-family: Georgia, "Palatino Linotype", serif;
      font-size: 1.15rem;
      margin: 0 0 12px;
      padding-bottom: 6px;
      border-bottom: 1px solid var(--border);
      color: var(--ink);
    }

    .ingredients-list {
      list-style: none;
      padding: 0;
      margin: 0 0 24px;
    }

    .ingredients-list li {
      padding: 6px 0;
      border-bottom: 1px dotted #EFE6DA;
      display: flex;
      align-items: flex-start;
      gap: 10px;
      font-size: 0.96rem;
    }

    .ingredients-list li.subhead {
      font-weight: 700;
      color: var(--accent);
      border-bottom: none;
      padding-top: 12px;
    }

    .ingredients-list input[type="checkbox"] {
      margin-top: 4px;
      accent-color: var(--accent);
      width: 16px;
      height: 16px;
      cursor: pointer;
      flex-shrink: 0;
    }

    .ingredients-list li.checked span {
      text-decoration: line-through;
      color: var(--ink-muted);
    }

    .steps-list {
      padding-left: 20px;
      margin: 0 0 22px;
    }

    .steps-list li {
      margin-bottom: 10px;
      font-size: 0.96rem;
    }

    .notes-box {
      background: var(--surface-soft);
      border-radius: 12px;
      padding: 12px 16px;
      font-size: 0.9rem;
      margin-bottom: 18px;
    }

    .tags-row {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 10px;
    }

    .tag {
      font-size: 0.78rem;
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--ink-muted);
      padding: 3px 9px;
      border-radius: 999px;
    }

    .photo-panel {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .photo-tabs {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }

    .photo-frame {
      border: 1px solid var(--border);
      border-radius: 12px;
      overflow: hidden;
      background: #1C1816;
      cursor: zoom-in;
    }

    .photo-frame img {
      width: 100%;
      height: auto;
      display: block;
    }

    .photo-caption {
      font-size: 0.8rem;
      color: var(--ink-muted);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    /* Fullscreen Lightbox */
    .lightbox {
      position: fixed;
      inset: 0;
      background: rgba(15, 12, 10, 0.92);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 20px;
      z-index: 2000;
      cursor: zoom-out;
    }

    .lightbox.open { display: flex; }

    .lightbox img {
      max-width: 96vw;
      max-height: 94vh;
      border-radius: 8px;
      box-shadow: 0 10px 40px rgba(0, 0, 0, 0.5);
    }

    @media print {
      header, main, .modal-actions, .photo-panel, .lightbox { display: none !important; }
      .modal-backdrop { position: static; background: none; padding: 0; display: block !important; }
      .modal { box-shadow: none; max-width: none; }
      .modal-body { display: block; padding: 12px 0; }
      body { background: #fff; }
    }
  </style>
</head>
<body>
  <header>
    <div class="container">
      <div class="brand-row">
        <h1>Carnet de Recettes de Myriam</h1>
        <div class="subtitle" id="headerStats"></div>
      </div>

      <div class="search-bar">
        <div class="search-input-wrap">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="8"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
          </svg>
          <input type="text" id="searchInput" placeholder="Rechercher une recette, un ingrédient (ex : chocolat, citron, thermomix)..." autocomplete="off" />
          <button id="clearSearch" title="Effacer">&times;</button>
        </div>

        <select id="statusFilter" class="filter-select" aria-label="Filtrer par statut">
          <option value="all">Tous les statuts</option>
          <option value="complete">Complètes</option>
          <option value="a_verifier">À vérifier</option>
          <option value="incomplete">Incomplètes</option>
        </select>

        <select id="applianceFilter" class="filter-select" aria-label="Filtrer par appareil">
          <option value="all">Tous les appareils</option>
        </select>
      </div>

      <div class="pills" id="categoryPills"></div>
    </div>
  </header>

  <main>
    <div class="container">
      <div class="results-meta">
        <div id="resultsCount"></div>
        <div>Astuce : clique sur une recette pour voir les étapes, cocher les ingrédients et consulter la photo manuscrite.</div>
      </div>
      <div class="grid" id="recipeGrid"></div>
      <div class="empty-state" id="emptyState" style="display:none;">
        Aucune recette ne correspond à cette recherche.
      </div>
    </div>
  </main>

  <div class="modal-backdrop" id="modalBackdrop" role="dialog" aria-modal="true">
    <div class="modal" id="modalContent"></div>
  </div>

  <div class="lightbox" id="lightbox" title="Cliquer pour fermer">
    <img id="lightboxImg" src="" alt="Photo manuscrite agrandie" />
  </div>

  <script>
    const RECIPES = __RECIPES_JSON__;

    const STATUS_LABELS = {
      complete: "Complète",
      a_verifier: "À vérifier",
      incomplete: "Incomplète"
    };

    const state = {
      query: "",
      category: "all",
      status: "all",
      appliance: "all",
      activeRecipe: null,
      activePhotoIdx: 0
    };

    function norm(str) {
      return (str || "")
        .toLowerCase()
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .replace(/œ/g, "oe")
        .replace(/æ/g, "ae");
    }

    function esc(str) {
      return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    // Precompute searchable text
    RECIPES.forEach(r => {
      r._search = norm([
        r.title,
        r.category,
        r.appliance || "",
        (r.tags || []).join(" "),
        (r.ingredients || []).join(" "),
        (r.steps || []).join(" "),
        (r.notes || []).join(" ")
      ].join(" "));
    });

    function initFilters() {
      const counts = {};
      const appliances = new Set();
      let ok = 0, warn = 0, inc = 0;

      RECIPES.forEach(r => {
        counts[r.category] = (counts[r.category] || 0) + 1;
        if (r.appliance) appliances.add(r.appliance);
        if (r.status === "complete") ok++;
        else if (r.status === "a_verifier") warn++;
        else inc++;
      });

      document.getElementById("headerStats").textContent =
        `${RECIPES.length} recettes · ${ok} complètes · ${warn} à vérifier · ${inc} incomplètes`;

      const appSelect = document.getElementById("applianceFilter");
      Array.from(appliances).sort().forEach(a => {
        const opt = document.createElement("option");
        opt.value = a;
        opt.textContent = a;
        appSelect.appendChild(opt);
      });

      const pillsEl = document.getElementById("categoryPills");
      const cats = Object.entries(counts).sort((a, b) => b[1] - a[1]);
      const allCats = [["all", RECIPES.length], ...cats];

      pillsEl.innerHTML = allCats.map(([cat, cnt]) => {
        const label = cat === "all" ? "Toutes les catégories" : cat;
        return `<button class="pill ${cat === state.category ? "active" : ""}" data-cat="${esc(cat)}">
          ${esc(label)} <span class="cnt">(${cnt})</span>
        </button>`;
      }).join("");

      pillsEl.querySelectorAll(".pill").forEach(btn => {
        btn.addEventListener("click", () => {
          state.category = btn.dataset.cat;
          pillsEl.querySelectorAll(".pill").forEach(b => b.classList.toggle("active", b === btn));
          renderGrid();
        });
      });
    }

    function filteredRecipes() {
      const terms = norm(state.query).split(/\s+/).filter(Boolean);
      return RECIPES.filter(r => {
        if (state.category !== "all" && r.category !== state.category) return false;
        if (state.status !== "all" && r.status !== state.status) return false;
        if (state.appliance !== "all" && r.appliance !== state.appliance) return false;
        if (terms.length && !terms.every(t => r._search.includes(t))) return false;
        return true;
      });
    }

    function renderGrid() {
      const list = filteredRecipes();
      const grid = document.getElementById("recipeGrid");
      const empty = document.getElementById("emptyState");
      document.getElementById("resultsCount").textContent =
        `${list.length} recette${list.length > 1 ? "s" : ""} affichée${list.length > 1 ? "s" : ""}`;

      if (!list.length) {
        grid.innerHTML = "";
        empty.style.display = "block";
        return;
      }
      empty.style.display = "none";

      grid.innerHTML = list.map(r => {
        const metaBits = [];
        if (r.cook_time) metaBits.push(`Cuisson : ${esc(r.cook_time)}`);
        if (r.temperature) metaBits.push(esc(r.temperature));
        if (r.rest_time) metaBits.push(`Repos : ${esc(r.rest_time)}`);
        if (r.servings) metaBits.push(esc(r.servings));

        const ingPreview = (r.ingredients || [])
          .filter(i => !i.startsWith("## "))
          .slice(0, 5)
          .join(" · ");

        const pagesLabel = r.source_pages.map(p => `p.${String(p.page).padStart(2, "0")}`).join(", ");

        return `
          <article class="card" data-slug="${esc(r.slug)}" tabindex="0">
            <div class="card-top">
              <span class="cat-label">${esc(r.category)}</span>
              <span class="badge ${esc(r.status)}">${esc(STATUS_LABELS[r.status] || r.status)}</span>
            </div>
            <h2>${esc(r.title)}</h2>
            ${metaBits.length ? `<div class="card-meta">${metaBits.map(m => `<span>${m}</span>`).join("")}</div>` : ""}
            <p class="card-preview">${esc(ingPreview || "Voir la fiche manuscrite")}</p>
            <div class="card-footer">
              <span>${r.ingredients.filter(i => !i.startsWith("## ")).length} ingr. · ${r.steps.length} étape${r.steps.length > 1 ? "s" : ""} · ${pagesLabel}</span>
              ${r.appliance ? `<span class="appliance-tag">${esc(r.appliance)}</span>` : ""}
            </div>
          </article>
        `;
      }).join("");

      grid.querySelectorAll(".card").forEach(card => {
        const open = () => openRecipeBySlug(card.dataset.slug);
        card.addEventListener("click", open);
        card.addEventListener("keydown", e => {
          if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); }
        });
      });
    }

    function openRecipeBySlug(slug, pushHash = true) {
      const r = RECIPES.find(x => x.slug === slug);
      if (!r) return;
      state.activeRecipe = r;
      state.activePhotoIdx = 0;
      if (pushHash && location.hash !== "#" + slug) {
        history.pushState(null, "", "#" + slug);
      }
      renderModal();
      document.getElementById("modalBackdrop").classList.add("open");
      document.body.style.overflow = "hidden";
    }

    function closeModal(pushHash = true) {
      document.getElementById("modalBackdrop").classList.remove("open");
      document.body.style.overflow = "";
      state.activeRecipe = null;
      if (pushHash && location.hash) {
        history.pushState(null, "", location.pathname + location.search);
      }
    }

    function renderModal() {
      const r = state.activeRecipe;
      if (!r) return;

      const meta = [];
      if (r.servings) meta.push(["Portions", r.servings]);
      if (r.prep_time) meta.push(["Préparation", r.prep_time]);
      if (r.cook_time) meta.push(["Cuisson", r.cook_time]);
      if (r.rest_time) meta.push(["Repos", r.rest_time]);
      if (r.temperature) meta.push(["Four", r.temperature]);
      if (r.appliance) meta.push(["Appareil", r.appliance]);

      const activePage = r.source_pages[state.activePhotoIdx] || r.source_pages[0];

      const issuesHtml = (r.issues && r.issues.length) ? `
        <div class="issues-box ${r.status === "incomplete" ? "incomplete" : ""}">
          <h3>${r.status === "incomplete" ? "Points manquants à compléter" : "Points à vérifier avec le carnet"}</h3>
          <ul>${r.issues.map(i => `<li>${esc(i)}</li>`).join("")}</ul>
        </div>
      ` : "";

      const ingHtml = (r.ingredients && r.ingredients.length) ? `
        <h3 class="section-title">Ingrédients</h3>
        <ul class="ingredients-list">
          ${r.ingredients.map((item, idx) => {
            if (item.startsWith("## ")) {
              return `<li class="subhead">${esc(item.slice(3))}</li>`;
            }
            return `<li>
              <input type="checkbox" id="ing-${idx}" />
              <label for="ing-${idx}"><span>${esc(item)}</span></label>
            </li>`;
          }).join("")}
        </ul>
      ` : "";

      const stepsHtml = (r.steps && r.steps.length) ? `
        <h3 class="section-title">Préparation</h3>
        <ol class="steps-list">
          ${r.steps.map(s => `<li>${esc(s)}</li>`).join("")}
        </ol>
      ` : `<p style="color:var(--ink-muted); font-style:italic;">Aucune étape de préparation n'était écrite sur la fiche manuscrite.</p>`;

      const notesHtml = (r.notes && r.notes.length) ? `
        <div class="notes-box">
          <strong>Notes :</strong>
          <ul style="margin:6px 0 0; padding-left:18px;">
            ${r.notes.map(n => `<li>${esc(n)}</li>`).join("")}
          </ul>
        </div>
      ` : "";

      const photoTabs = r.source_pages.length > 1 ? `
        <div class="photo-tabs">
          ${r.source_pages.map((p, idx) => `
            <button class="pill ${idx === state.activePhotoIdx ? "active" : ""}" data-pidx="${idx}">
              Page ${p.page}
            </button>
          `).join("")}
        </div>
      ` : "";

      document.getElementById("modalContent").innerHTML = `
        <div class="modal-header">
          <div>
            <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
              <span class="cat-label">${esc(r.category)}</span>
              <span class="badge ${esc(r.status)}">${esc(STATUS_LABELS[r.status] || r.status)}</span>
            </div>
            <h2>${esc(r.title)}</h2>
          </div>
          <div class="modal-actions">
            <button class="btn" id="btnPrint" title="Imprimer cette recette">Imprimer</button>
            <button class="btn btn-close" id="btnClose" title="Fermer">&times;</button>
          </div>
        </div>
        <div class="modal-body">
          <div>
            ${meta.length ? `<div class="meta-strip">${meta.map(([k, v]) => `<div class="meta-chip"><strong>${esc(k)} :</strong>${esc(v)}</div>`).join("")}</div>` : ""}
            ${issuesHtml}
            ${ingHtml}
            ${stepsHtml}
            ${notesHtml}
            ${r.tags && r.tags.length ? `<div class="tags-row">${r.tags.map(t => `<span class="tag">#${esc(t)}</span>`).join("")}</div>` : ""}
          </div>
          <div class="photo-panel">
            <h3 class="section-title">Fiche manuscrite originale</h3>
            ${photoTabs}
            <div class="photo-frame" id="photoFrame" title="Cliquer pour agrandir">
              <img src="${esc(activePage.image)}" alt="Photo originale page ${activePage.page}" />
            </div>
            <div class="photo-caption">
              <span>Page ${activePage.page} (${esc(activePage.original_file)})</span>
              <span>Cliquer sur l'image pour zoomer</span>
            </div>
          </div>
        </div>
      `;

      document.getElementById("btnClose").addEventListener("click", () => closeModal());
      document.getElementById("btnPrint").addEventListener("click", () => window.print());

      document.querySelectorAll(".ingredients-list input[type='checkbox']").forEach(cb => {
        cb.addEventListener("change", () => {
          cb.closest("li").classList.toggle("checked", cb.checked);
        });
      });

      document.querySelectorAll(".photo-tabs .pill").forEach(btn => {
        btn.addEventListener("click", () => {
          state.activePhotoIdx = Number(btn.dataset.pidx);
          renderModal();
        });
      });

      document.getElementById("photoFrame").addEventListener("click", () => {
        const lb = document.getElementById("lightbox");
        document.getElementById("lightboxImg").src = activePage.image;
        lb.classList.add("open");
      });
    }

    // Event bindings
    const searchInput = document.getElementById("searchInput");
    const clearSearch = document.getElementById("clearSearch");

    searchInput.addEventListener("input", () => {
      state.query = searchInput.value;
      clearSearch.style.display = state.query ? "block" : "none";
      renderGrid();
    });

    clearSearch.addEventListener("click", () => {
      searchInput.value = "";
      state.query = "";
      clearSearch.style.display = "none";
      renderGrid();
      searchInput.focus();
    });

    document.getElementById("statusFilter").addEventListener("change", e => {
      state.status = e.target.value;
      renderGrid();
    });

    document.getElementById("applianceFilter").addEventListener("change", e => {
      state.appliance = e.target.value;
      renderGrid();
    });

    document.getElementById("modalBackdrop").addEventListener("click", e => {
      if (e.target.id === "modalBackdrop") closeModal();
    });

    document.getElementById("lightbox").addEventListener("click", () => {
      document.getElementById("lightbox").classList.remove("open");
    });

    document.addEventListener("keydown", e => {
      if (e.key === "Escape") {
        const lb = document.getElementById("lightbox");
        if (lb.classList.contains("open")) {
          lb.classList.remove("open");
        } else if (state.activeRecipe) {
          closeModal();
        }
      }
    });

    window.addEventListener("popstate", () => {
      const slug = location.hash.replace(/^#/, "");
      if (slug) openRecipeBySlug(slug, false);
      else closeModal(false);
    });

    initFilters();
    renderGrid();

    if (location.hash) {
      openRecipeBySlug(location.hash.replace(/^#/, ""), false);
    }
  </script>
</body>
</html>
"""


def main():
    with open(DATA_PATH, encoding="utf-8") as f:
        recipes = json.load(f)

    recipes_json = json.dumps(recipes, ensure_ascii=False).replace("</", "<\\/")
    html = HTML_TEMPLATE.replace("__RECIPES_JSON__", recipes_json)

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Generated {OUT_PATH} ({len(html):,} bytes, {len(recipes)} recipes)")


if __name__ == "__main__":
    main()
