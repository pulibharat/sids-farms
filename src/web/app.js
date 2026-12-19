/* LactaOps Web SPA — Executive Offline Dashboard with Interactive SVG Graphs,
   Dark Mode, Global Search (Ctrl+K), Live Threshold Editor & Evidence Previewer */

const state = {
  role: "auditor",
  user: null,
  token: sessionStorage.getItem("bg_token") || "",
  page: "overview",
  overview: null,
  analytics: null,
  selectedBatchId: null,
  batchTab: "findings",
  rulesTab: "quality",
  evalResult: null,
  pendingFiles: [],
  overviewFilterStatus: "",
  batchesView: "supplier",     // "supplier" | "status" | "flat"
  batchesSelectedBid: "",
  batchesSupplier: "",
  exceptionsView: "supplier",  // "supplier" | "status" | "flat"
  exceptionsSupplier: "",
  matrixProduct: "",
  matrixMonth: "",
  matrixFocusBatchId: "",
  pulseFilter: "",
  decisionsFilter: "",
  matrixView: "grid",   // "grid" | "pills"
  hbarMode: "tests",    // "tests" | "suppliers"
  navStack: [],         // Route history stack for Back button + breadcrumbs
};

const ICONS = {
  overview: `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>`,
  pulse: `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>`,
  decisions: `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>`,
  matrix: `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/></svg>`,
  upload: `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>`,
  batch: `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>`,
  exceptions: `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>`,
  suppliers: `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 21h18"/><path d="M5 21V7l8-4v18"/><path d="M19 21V11l-6-4"/></svg>`,
  reports: `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>`,
  rules: `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/></svg>`,
  eval: `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>`,
  auditlog: `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 8v4l3 3"/><circle cx="12" cy="12" r="9"/></svg>`,
  check: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.4"><polyline points="20 6 9 17 4 12"/></svg>`,
  alert: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>`,
  clock: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>`,
  file: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>`,
  shield: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>`,
};

function productIcon(name) {
  const low = String(name || "").toLowerCase();
  if (low.includes("ghee")) return "🧈";
  if (low.includes("butter")) return "🧈";
  if (low.includes("paneer")) return "🧀";
  if (low.includes("curd") || low.includes("dahi") || low.includes("lassi")) return "🥣";
  if (low.includes("buffalo")) return "🐃";
  if (low.includes("buttermilk") || low.includes("chaas")) return "🥤";
  return "🥛";
}

const NAV_GROUPS = {
  quality: {
    main: [
      { id: "overview", label: "Home" },
      { id: "pulse", label: "Quick Pulse" },
      { id: "batches", label: "Supplier Batches" },
      { id: "matrix", label: "All Analysis" },
      { id: "decisions", label: "Decisions" },
      { id: "exceptions", label: "Issues", badge: true },
      { id: "suppliers", label: "Suppliers" },
      { id: "rules", label: "Rules & Limits" },
    ],
    tools: [
      { id: "upload", label: "Upload & Paste" },
      { id: "reports", label: "Reports" },
      { id: "auditlog", label: "Audit Log" },
      { id: "eval", label: "Test Results" },
    ],
  },
  procurement: {
    main: [
      { id: "overview", label: "Home" },
      { id: "pulse", label: "Quick Pulse" },
      { id: "batches", label: "Supplier Batches" },
      { id: "matrix", label: "All Analysis" },
      { id: "decisions", label: "Decisions" },
      { id: "suppliers", label: "Suppliers" },
      { id: "exceptions", label: "Issues", badge: true },
    ],
    tools: [
      { id: "reports", label: "Reports" },
      { id: "rules", label: "Rules & Limits" },
      { id: "auditlog", label: "Audit Log" },
    ],
  },
  auditor: {
    main: [
      { id: "overview", label: "Home" },
      { id: "pulse", label: "Quick Pulse" },
      { id: "batches", label: "Supplier Batches" },
      { id: "matrix", label: "All Analysis" },
      { id: "decisions", label: "Decisions" },
      { id: "suppliers", label: "Suppliers" },
    ],
    tools: [
      { id: "reports", label: "Reports" },
      { id: "rules", label: "Rules & Limits" },
      { id: "auditlog", label: "Audit Log" },
      { id: "eval", label: "Test Results" },
    ],
  },
};

const PAGE_META = {
  overview: ["Home", "Upload mixed documents to break them down by product — or click a product below"],
  pulse: ["Quick Pulse", "Instant green / red batch overview by supplier — click any batch to open its full check grid"],
  decisions: ["Supplier Decisions — Keep / Watch / Stop", "Evidence-backed recommendations with root causes, repeat history & exact proof files"],
  matrix: ["Product Analysis", "Batch health grid, failing tests, supplier breakdown & monthly summary"],
  batches: ["Supplier Batches", "All batches grouped by supplier — click any batch to see its documents, results, and proof"],
  upload: ["Upload & Paste", "Add PDF, scanned photo, Excel, or paste combined multi-batch text"],
  batch: ["Batch Check", "Full results, checklist, and proof documents for one batch"],
  exceptions: ["Issues to Fix", "Everything that failed, went missing, or looked unclear"],
  suppliers: ["Suppliers", "See which suppliers pass reliably and who keeps repeating issues"],
  reports: ["Reports", "Download clean PDF or Excel (CSV) audit reports"],
  rules: ["Rules & Limits", "Change quality limits easily using − / + buttons or quick tags"],
  auditlog: ["Audit Log", "Immutable record of who signed in, uploaded files, changed limits, and approved issues"],
  eval: ["Test Results", "Check how accurately LactaOps reads files and catches planted issues"],
};

// ---------------- Wastage & Financial Loss Impact Helpers ----------------
function fmtQtyPair(liters, kg) {
  const parts = [];
  if (Number(liters || 0) > 0) parts.push(`${Math.round(liters).toLocaleString("en-IN")} L`);
  if (Number(kg || 0) > 0) parts.push(`${Math.round(kg).toLocaleString("en-IN")} kg`);
  return parts.length ? parts.join(" + ") : "0";
}

function fmtBatchQty(wBatch) {
  if (!wBatch) return "";
  return `${Math.round(wBatch.quantity).toLocaleString("en-IN")} ${wBatch.unit}`;
}

function fmtSupWastedQty(ws) {
  if (!ws) return "0";
  return fmtQtyPair(ws.wasted_liters, ws.wasted_kg);
}

function fmtSupHoldQty(ws) {
  if (!ws) return "0";
  return fmtQtyPair(ws.hold_liters, ws.hold_kg);
}

async function fetchWastage(params = {}) {
  const qs = new URLSearchParams();
  if (params.product) qs.set("product", params.product);
  if (params.month) qs.set("month", params.month);
  if (params.supplier_id) qs.set("supplier_id", params.supplier_id);
  const url = `/api/wastage${qs.toString() ? `?${qs.toString()}` : ""}`;
  try {
    const data = await api(url);
    if (!params.product && !params.month && !params.supplier_id) state.wastage = data;
    return data;
  } catch (_) {
    return null;
  }
}

function _fmtDDMMYYYY(iso) {
  const m = String(iso || "").match(/^(\d{4})-(\d{2})-(\d{2})/);
  return m ? `${m[3]}-${m[2]}-${m[1]}` : (iso || "");
}

function _milkCanSvg(isClean) {
  const mark = isClean
    ? `<path d="M27 52 L34 59 L47 45" fill="none" stroke="#15803d" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round" />`
    : `<path d="M28 43 L46 61 M46 43 L28 61" fill="none" stroke="#be123c" stroke-width="4.8" stroke-linecap="round" />`;
  return `<svg viewBox="0 0 74 90" width="74" height="90" aria-hidden="true">
    <!-- Handles -->
    <path d="M16 33 L8 21" stroke="#b6bdc6" stroke-width="3.2" stroke-linecap="round"/>
    <path d="M58 33 L66 21" stroke="#b6bdc6" stroke-width="3.2" stroke-linecap="round"/>
    <!-- Lid -->
    <rect x="21" y="6" width="32" height="7" rx="3" fill="#b6bdc6"/>
    <rect x="24" y="13" width="26" height="6" rx="1.5" fill="#d1d5db"/>
    <!-- Neck & Shoulder -->
    <polygon points="24,19 50,19 60,34 14,34" fill="#d1d5db"/>
    <rect x="14" y="34" width="46" height="4" fill="#b6bdc6"/>
    <!-- Body -->
    <rect x="14" y="38" width="46" height="36" rx="2" fill="#dcdfe4"/>
    <!-- Bottom Rim -->
    <rect x="12" y="74" width="50" height="8" rx="3" fill="#b6bdc6"/>
    ${mark}
  </svg>`;
}

function _solidCrateSvg(isClean) {
  const mark = isClean
    ? `<path d="M27 52 L34 59 L47 45" fill="none" stroke="#15803d" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round" />`
    : `<path d="M28 43 L46 61 M46 43 L28 61" fill="none" stroke="#be123c" stroke-width="4.8" stroke-linecap="round" />`;
  return `<svg viewBox="0 0 74 90" width="74" height="90" aria-hidden="true">
    <!-- Top Handle Bar / Lid -->
    <path d="M22 20 L29 12 L45 12 L52 20" fill="none" stroke="#b6bdc6" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>
    <rect x="10" y="20" width="54" height="9" rx="3" fill="#b6bdc6"/>
    <!-- Perspective Crate / Block Body -->
    <rect x="12" y="29" width="50" height="44" rx="4" fill="#dcdfe4"/>
    <!-- Side Grip Slits -->
    <rect x="17" y="34" width="14" height="4" rx="2" fill="#c5cbd3"/>
    <rect x="43" y="34" width="14" height="4" rx="2" fill="#c5cbd3"/>
    <!-- Bottom Base Rim -->
    <rect x="10" y="73" width="54" height="8" rx="3" fill="#b6bdc6"/>
    <!-- Weight Pill Badge ("kg") -->
    <rect x="24" y="15" width="26" height="12" rx="6" fill="#9ca3af"/>
    <text x="37" y="24" text-anchor="middle" font-size="8.2" font-weight="800" fill="#ffffff" font-family="system-ui,sans-serif">kg</text>
    ${mark}
  </svg>`;
}

function renderWastageHero(w, opts = {}) {
  if (!w || !w.totals) return "";
  const t = w.totals;
  const liquidL = Number(t.total_wasted_liters || 0);
  const solidKg = Number(t.total_wasted_kg || 0);
  const hasLiquid = liquidL > 0;
  const hasSolid = solidKg > 0;
  const hasWaste = t.wasted_batches > 0 && (hasLiquid || hasSolid);
  const clean = !hasWaste;

  // Group rejected product names by unit so labels stay crystal clear
  const liquidProds = (w.by_product || []).filter(p => p.wasted_qty > 0 && p.unit !== "kg").map(p => p.product);
  const solidProds = (w.by_product || []).filter(p => p.wasted_qty > 0 && p.unit === "kg").map(p => p.product);

  // Latest rejected batch date scoped to the exact filtered batches inside `w`
  const scopedBatchIds = new Set(Object.keys(w.by_batch || {}));
  const rejDates = (state.overview?.batches || [])
    .filter(b => b.audit_status === "FAIL" && b.received_at && (!scopedBatchIds.size || scopedBatchIds.has(b.batch_id)))
    .map(b => b.received_at)
    .sort();
  const latestDate = rejDates.length ? _fmtDDMMYYYY(rejDates[rejDates.length - 1]) : "";
  const calSvg = `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" opacity="0.72">
    <rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>
    <circle cx="8" cy="14" r=".8"/><circle cx="12" cy="14" r=".8"/><circle cx="16" cy="14" r=".8"/><circle cx="8" cy="18" r=".8"/><circle cx="12" cy="18" r=".8"/>
  </svg>`;

  const headingTitle = opts.heading || "Total Rejected / Wasted Stock";
  const scopeDesc = opts.sub
    || (hasWaste
      ? `Rejected quantity from ${t.wasted_batches} failed batch${t.wasted_batches === 1 ? "" : "es"}${t.hold_batches ? ` · ${t.hold_batches} missing-doc on hold` : ""} (liquids in L · solids in kg)`
      : `0 rejected stock across ${t.total_batches} batch${t.total_batches === 1 ? "" : "es"}${t.hold_batches ? ` · ${t.hold_batches} on hold` : ""}`);

  const buildUnitPanel = (kind, qtyVal, unitStr, title, subLabel) => {
    const iconSvg = kind === "solid" ? _solidCrateSvg(false) : _milkCanSvg(false);
    const fmtVal = `${Math.round(qtyVal).toLocaleString("en-IN")} ${unitStr}`;
    return `<div class="milk-rej-unit">
      <div class="milk-rej-can">${iconSvg}</div>
      <div class="milk-rej-pillbox">
        <div class="milk-rej-date-row">
          <span>${esc(title)}</span>
          ${latestDate ? `<strong>${esc(latestDate)}</strong> ${calSvg}` : ""}
        </div>
        <div class="milk-rej-num">${esc(fmtVal)}</div>
        ${subLabel ? `<div class="milk-rej-unit-sub">${esc(subLabel)}</div>` : ""}
      </div>
    </div>`;
  };

  let panelsHtml = "";
  if (clean) {
    const onlySolid = (w.by_product || []).length > 0 && (w.by_product || []).every(p => p.unit === "kg");
    const unitTxt = onlySolid ? "0 kg" : "0 L";
    const lblTxt = opts.label ? `${opts.label} Rejected` : (onlySolid ? "Dairy Solids Rejected" : "Stock Rejected");
    panelsHtml = `<div class="milk-rej-unit">
      <div class="milk-rej-can">${onlySolid ? _solidCrateSvg(true) : _milkCanSvg(true)}</div>
      <div class="milk-rej-pillbox">
        <div class="milk-rej-date-row"><span>${esc(lblTxt)}</span></div>
        <div class="milk-rej-num">${unitTxt}</div>
      </div>
    </div>`;
  } else {
    const parts = [];
    if (hasLiquid) {
      const liqTitle = opts.label ? `${opts.label} Rejected` : `Milk Rejected On`;
      const liqSub = liquidProds.length ? liquidProds.join(" · ") : "";
      parts.push(buildUnitPanel("liquid", liquidL, "L", liqTitle, liqSub));
    }
    if (hasSolid) {
      const solTitle = opts.label ? `${opts.label} Rejected` : `Dairy Solids Rejected`;
      const solSub = solidProds.length ? solidProds.join(" · ") : "";
      parts.push(buildUnitPanel("solid", solidKg, "kg", solTitle, solSub));
    }
    panelsHtml = parts.join(`<div class="milk-rej-divider" aria-hidden="true"></div>`);
  }

  const canEdit = state.user && state.user.role === "quality";
  const isSplit = hasLiquid && hasSolid;
  return `<div class="waste-section-wrap">
    <div class="waste-section-head">
      <h3 class="waste-section-title">${clean ? "✅" : "⚠️"} ${esc(headingTitle)}</h3>
      <span class="waste-section-sub">${esc(scopeDesc)}</span>
    </div>
    <div class="milk-rej-card ${clean ? "is-clean" : ""} ${isSplit ? "is-split" : ""}">
      <div class="milk-rej-units-wrap">${panelsHtml}</div>
      ${canEdit ? `<button type="button" class="btn btn-secondary btn-xs milk-rej-edit" data-open-waste-rates="1">Edit Qty</button>` : ""}
    </div>
  </div>`;
}

async function openWastageRatesModal(onSaved) {
  const w = state.wastage || await fetchWastage();
  if (!w) { toast("Could not load batch quantities", "error"); return; }
  const rates = w.rates || {};
  const canEdit = state.user && state.user.role === "quality";
  const modal = document.getElementById("evidenceModal");
  const titleEl = document.getElementById("modalTitle");
  const subEl = document.getElementById("modalSub");
  const bodyEl = document.getElementById("modalBody");
  const rawLink = document.getElementById("modalRawLink");
  rawLink.style.display = "none";
  titleEl.textContent = canEdit ? "Edit Default Batch Quantities" : "Default Batch Quantities (Read-Only)";
  subEl.textContent = "Used when an uploaded PDF/log does not state the batch volume or weight";
  const keys = Object.keys(rates).filter(k => k !== "_default").sort();
  bodyEl.innerHTML = `
    <div class="table-wrap" style="max-height:420px"><table>
      <thead><tr><th>Product</th><th>Default Qty per Batch</th><th>Unit</th></tr></thead>
      <tbody>${keys.map(k => {
        const r = rates[k];
        return `<tr>
          <td><strong>${productIcon(k)} ${esc(k)}</strong></td>
          <td><input class="input mono" style="width:120px;min-width:95px" type="number" min="0" step="10" data-wr-qty="${esc(k)}" value="${esc(r.default_qty)}" ${canEdit ? "" : "disabled"} /></td>
          <td><select class="select" style="min-width:78px" data-wr-unit="${esc(k)}" ${canEdit ? "" : "disabled"}>
            <option value="L" ${r.unit === "L" ? "selected" : ""}>L</option>
            <option value="kg" ${r.unit === "kg" ? "selected" : ""}>kg</option>
          </select></td>
        </tr>`;
      }).join("")}</tbody>
    </table></div>
    ${canEdit ? `<div style="display:flex;justify-content:flex-end;gap:8px;margin-top:14px">
      <button type="button" class="btn btn-primary btn-sm" id="saveWasteRatesBtn">Save Quantities</button>
    </div>` : `<div class="muted" style="margin-top:12px;font-size:12px">Sign in as QA Manager to edit default batch quantities.</div>`}
  `;
  modal.classList.remove("hidden");
  const saveBtn = bodyEl.querySelector("#saveWasteRatesBtn");
  if (saveBtn) {
    saveBtn.onclick = async () => {
      const payload = {};
      keys.forEach(k => {
        payload[k] = {
          default_qty: Number(bodyEl.querySelector(`[data-wr-qty="${CSS.escape(k)}"]`).value || 0),
          unit: bodyEl.querySelector(`[data-wr-unit="${CSS.escape(k)}"]`).value || "L",
          rate_inr: Number(rates[k]?.rate_inr || 0),
        };
      });
      try {
        await api("/api/wastage/rates", { method: "PUT", body: JSON.stringify({ rates: payload }) });
        await fetchWastage();
        modal.classList.add("hidden");
        toast("Batch quantities saved & updated!", "ok");
        if (onSaved) onSaved();
      } catch (err) {
        toast("Failed to save quantities: " + err.message, "error");
      }
    };
  }
}

function wireWastageRateButtons(root, onSaved) {
  root.querySelectorAll("[data-open-waste-rates]").forEach(btn => {
    btn.onclick = () => openWastageRatesModal(onSaved);
  });
}

function friendlyStatus(status) {
  const map = { PASS: "Passed", FAIL: "Failed", MISSING: "Missing", INCOMPLETE: "Missing Docs", REVIEW: "Needs Review" };
  return map[status] || status || "—";
}
function friendlyPill(status) {
  return `<span class="pill pill-${esc(status || "—")}">${esc(friendlyStatus(status))}</span>`;
}

function esc(val) {
  return String(val ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
function pill(status) { return `<span class="pill pill-${esc(status || "—")}">${esc(status || "—")}</span>`; }
function scoreColor(val) { return val >= 85 ? "#16a34a" : val >= 60 ? "#d97706" : "#dc2626"; }
function scoreBar(val) {
  const n = Math.max(0, Math.min(100, Number(val || 0)));
  return `<div class="score-bar-wrap"><div class="score-track"><div class="score-fill" style="width:${n}%;background:${scoreColor(n)}"></div></div><strong class="mono">${n.toFixed(1)}</strong></div>`;
}
// ---------------- Offline Web Audio Sound Engine (Fan Spin + Done Chime) ----------------
let _audioCtx = null;
let _fanNodes = null;
let _soundEnabled = localStorage.getItem("bg_sound") !== "off";

function _getAudioCtx() {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return null;
  if (!_audioCtx) _audioCtx = new AC();
  if (_audioCtx.state === "suspended") _audioCtx.resume().catch(() => {});
  return _audioCtx;
}

function updateSoundBtn() {
  const btn = document.getElementById("soundToggleBtn");
  if (!btn) return;
  btn.textContent = _soundEnabled ? "🔊" : "🔇";
  btn.title = _soundEnabled ? "Sound effects ON (click to mute)" : "Sound effects OFF (click to unmute)";
}

let _scanInt = null;

function playDoneChime() {
  if (!_soundEnabled) return;
  const ctx = _getAudioCtx();
  if (!ctx) return;
  // Plays on its OWN independent node graph directly to ctx.destination so SPA page navigation NEVER cuts it off!
  const fire = () => {
    const now = ctx.currentTime + 0.01;
    const chimeGain = ctx.createGain();
    chimeGain.gain.setValueAtTime(1.0, now);
    chimeGain.connect(ctx.destination);

    // Warm, crystal-clear completion notification (G5 -> C6 + soft E6 harmonic, natural 1.35s ring-out)
    const notes = [
      { f: 783.99, t: 0.00, d: 0.65, g: 0.13 },
      { f: 1046.50, t: 0.09, d: 1.28, g: 0.16 },
      { f: 1318.51, t: 0.10, d: 1.15, g: 0.07 },
      { f: 1567.98, t: 0.11, d: 0.85, g: 0.04 },
    ];
    notes.forEach(n => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(n.f, now + n.t);
      gain.gain.setValueAtTime(0.0001, now + n.t);
      gain.gain.linearRampToValueAtTime(n.g, now + n.t + 0.012);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + n.t + n.d);
      osc.connect(gain);
      gain.connect(chimeGain);
      osc.start(now + n.t);
      osc.stop(now + n.t + n.d + 0.1);
    });
  };
  if (ctx.state === "running") fire();
  else ctx.resume().then(fire).catch(() => {});
}

function _playSoftScanPulse(ctx, bus) {
  if (!_soundEnabled || !ctx || ctx.state !== "running") return;
  const now = ctx.currentTime;
  const osc = ctx.createOscillator();
  const filt = ctx.createBiquadFilter();
  const g = ctx.createGain();
  osc.type = "sine";
  osc.frequency.setValueAtTime(320, now);
  osc.frequency.exponentialRampToValueAtTime(520, now + 0.42);
  osc.frequency.exponentialRampToValueAtTime(300, now + 0.84);
  filt.type = "lowpass";
  filt.frequency.setValueAtTime(750, now);
  g.gain.setValueAtTime(0.0001, now);
  g.gain.linearRampToValueAtTime(0.045, now + 0.18);
  g.gain.exponentialRampToValueAtTime(0.0001, now + 0.88);
  osc.connect(filt);
  filt.connect(g);
  g.connect(bus);
  osc.start(now);
  osc.stop(now + 0.92);
}

function startBreakdownSound() {
  if (!_soundEnabled) return;
  stopBreakdownSound(false);
  const ctx = _getAudioCtx();
  if (!ctx) return;
  const now = ctx.currentTime;

  // Low, calm ambient scanning bed (separate bus so fading it NEVER affects the completion chime)
  const scanBus = ctx.createGain();
  scanBus.gain.setValueAtTime(0.0001, now);
  scanBus.gain.exponentialRampToValueAtTime(1.0, now + 0.25);
  scanBus.connect(ctx.destination);

  const hum = ctx.createOscillator();
  const humGain = ctx.createGain();
  hum.type = "sine";
  hum.frequency.setValueAtTime(110, now);
  humGain.gain.setValueAtTime(0.022, now);
  hum.connect(humGain);
  humGain.connect(scanBus);
  hum.start(now);

  // Repeating soft laser-scan sweep synced with the 1.25s visual beam
  _playSoftScanPulse(ctx, scanBus);
  _scanInt = setInterval(() => _playSoftScanPulse(ctx, scanBus), 1250);

  _fanNodes = { ctx, scanBus, hum };
}

function stopBreakdownSound(withDoneChime = false) {
  clearInterval(_scanInt);
  _scanInt = null;
  if (_fanNodes) {
    const { ctx, scanBus, hum } = _fanNodes;
    _fanNodes = null;
    try {
      const now = ctx.currentTime;
      scanBus.gain.cancelScheduledValues(now);
      scanBus.gain.setValueAtTime(Math.max(0.0001, scanBus.gain.value), now);
      scanBus.gain.exponentialRampToValueAtTime(0.0001, now + 0.22);
      setTimeout(() => { try { hum.stop(); } catch (_) {} }, 260);
    } catch (_) {}
  }
  if (withDoneChime) {
    playDoneChime();
  }
}

updateSoundBtn();
document.getElementById("soundToggleBtn")?.addEventListener("click", () => {
  _soundEnabled = !_soundEnabled;
  localStorage.setItem("bg_sound", _soundEnabled ? "on" : "off");
  updateSoundBtn();
  if (_soundEnabled) {
    playDoneChime();
    toast("Breakdown sound effects enabled", "ok");
  } else {
    stopBreakdownSound(false);
    toast("Breakdown sound effects muted", "info");
  }
});

let _pipeTimer = null;
let _pipeClock = null;
let _pipeTickerInt = null;
let _pipeStart = 0;
let _pipePctVal = 8;
const PIPE_RING_CIRC = 144.5;
const PIPE_STAGES = [
  "Preserving originals & computing SHA-256 hashes",
  "Reading mixed files (PDF, OCR scans, Excel, text)",
  "Splitting combined batches into structured records",
  "Separating & grouping by product (milk, ghee, curd…)",
  "Running quality checks & saving results to database",
];
const PIPE_TICKER_LOGS = [
  "[SHA-256] Archiving original file unchanged…",
  "[PDF] Scanning multi-page Laboratory CoA tables…",
  "[OCR] Reading scanned strips & numeric units…",
  "[SPLIT] Isolating individual Batch IDs & dates…",
  "[MAP] Grouping Milk · Ghee · Butter · Paneer · Curd…",
  "[PANEL] Rolling up antibiotic & adulteration screens…",
  "[RULES] Checking Fat, SNF, Moisture, FFA, RM, pH…",
  "[COLD] Auditing reception & cold-storage excursions…",
  "[CERT] Verifying supplier certificate validity…",
  "[DB] Writing structured findings & audit trail…",
];
const PIPE_DEFAULT_BUCKETS = [
  { icon: "🥛", label: "Milk" },
  { icon: "🧈", label: "Ghee" },
  { icon: "🧀", label: "Paneer" },
  { icon: "🥣", label: "Curd" },
];
function _setPipeProgress(pct) {
  _pipePctVal = Math.max(0, Math.min(100, pct));
  const pctEl = document.getElementById("pipePct");
  const fillEl = document.getElementById("pipeProgressFill");
  const arcEl = document.getElementById("pipeRingArc");
  if (pctEl) pctEl.textContent = `${Math.round(_pipePctVal)}%`;
  if (fillEl) fillEl.style.width = `${_pipePctVal}%`;
  if (arcEl) arcEl.style.strokeDashoffset = (PIPE_RING_CIRC * (1 - _pipePctVal / 100)).toFixed(1);
}
function _spawnCineBurst() {
  const host = document.getElementById("cineBurst");
  if (!host) return;
  const colors = ["#22c55e", "#38bdf8", "#f59e0b", "#a78bfa", "#4ade80", "#f472b6"];
  let html = "";
  for (let i = 0; i < 18; i++) {
    const ang = (Math.PI * 2 * i) / 18;
    const dist = 68 + (i % 3) * 32;
    const bx = Math.round(Math.cos(ang) * dist);
    const by = Math.round(Math.sin(ang) * dist);
    html += `<span class="burst-dot" style="background:${colors[i % colors.length]};--bx:${bx}px;--by:${by}px;animation-delay:${(i % 4) * 35}ms"></span>`;
  }
  host.innerHTML = html;
  setTimeout(() => { host.innerHTML = ""; }, 1100);
}
function showLoading(msg = "Processing Mixed Documents…") {
  clearInterval(_pipeTimer);
  clearInterval(_pipeClock);
  clearInterval(_pipeTickerInt);
  _pipeStart = performance.now();
  _setPipeProgress(8);
  const card = document.getElementById("pipelineCard");
  if (card) card.classList.remove("is-complete");
  const burst = document.getElementById("cineBurst");
  if (burst) burst.innerHTML = "";
  document.getElementById("loadingText").textContent = msg;
  const subEl = document.getElementById("pipeSub");
  if (subEl) subEl.textContent = "Scanning, splitting batches & sorting products automatically…";
  const timerEl = document.getElementById("pipeTimer");
  const bucketsEl = document.getElementById("ptBuckets");
  if (bucketsEl) {
    bucketsEl.innerHTML = PIPE_DEFAULT_BUCKETS.map((b, i) =>
      `<div class="pt-bucket b${i + 1}"><span class="pb-ic">${b.icon}</span><span class="pb-lbl">${esc(b.label)}</span><span class="pb-dot"></span></div>`
    ).join("");
  }
  const coreEl = document.getElementById("ptCore");
  if (coreEl) coreEl.textContent = "⚡";
  const badgeEl = document.getElementById("pipeSpinner");
  if (badgeEl) badgeEl.innerHTML = `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>`;

  const tickEl = document.getElementById("pipeTickerText");
  let tIdx = 0;
  if (tickEl) tickEl.textContent = PIPE_TICKER_LOGS[0];
  _pipeTickerInt = setInterval(() => {
    tIdx = (tIdx + 1) % PIPE_TICKER_LOGS.length;
    if (tickEl) tickEl.textContent = PIPE_TICKER_LOGS[tIdx];
  }, 850);

  const resBox = document.getElementById("pipeResult");
  resBox.classList.add("hidden");
  resBox.innerHTML = "";
  const stepsEl = document.getElementById("pipeSteps");
  let cur = 0;
  const paintSteps = () => {
    if (stepsEl) {
      stepsEl.innerHTML = PIPE_STAGES.map((label, i) => {
        const cls = i < cur ? "is-done" : i === cur ? "is-active" : "";
        const dot = i < cur ? "✓" : "";
        return `<div class="pipe-step ${cls}"><span class="pipe-step-dot">${dot}</span><span>${esc(label)}</span></div>`;
      }).join("");
    }
  };
  paintSteps();
  _pipeTimer = setInterval(() => {
    if (cur < PIPE_STAGES.length - 1) { cur++; paintSteps(); }
  }, 820);
  // Smooth asymptotic progress that NEVER freezes while waiting on heavy PDFs
  _pipeClock = setInterval(() => {
    const elapsed = (performance.now() - _pipeStart) / 1000;
    if (timerEl) timerEl.textContent = `${elapsed.toFixed(1)}s`;
    const targetPct = Math.min(97.5, 98 * (1 - Math.exp(-elapsed / 3.4)));
    if (targetPct > _pipePctVal) _setPipeProgress(targetPct);
  }, 90);
  document.getElementById("loadingOverlay").classList.remove("hidden");
  startBreakdownSound();
}
async function finishPipelineWithSummary(summaryText, productList = [], delayMs = 1850) {
  clearInterval(_pipeTimer);
  clearInterval(_pipeClock);
  clearInterval(_pipeTickerInt);
  // Smoothly fade ONLY the low scanning bed while bar sweeps to 100%
  stopBreakdownSound(false);
  _setPipeProgress(100);
  const timerEl = document.getElementById("pipeTimer");
  if (timerEl && _pipeStart) timerEl.textContent = `${((performance.now() - _pipeStart) / 1000).toFixed(1)}s`;
  const stepsEl = document.getElementById("pipeSteps");
  if (stepsEl) {
    stepsEl.innerHTML = PIPE_STAGES.map(label =>
      `<div class="pipe-step is-done"><span class="pipe-step-dot">✓</span><span>${esc(label)}</span></div>`
    ).join("");
  }
  // Wait for CSS sweep (300ms) so the independent chime rings right on the 100% sparkle frame
  await new Promise(r => setTimeout(r, 300));

  await new Promise(r => requestAnimationFrame(() => {
    const card = document.getElementById("pipelineCard");
    if (card) card.classList.add("is-complete");
    _spawnCineBurst();
    playDoneChime(); // Rings out naturally for 1.35s — NEVER cut off when moving to Quick Pulse!
    const coreEl = document.getElementById("ptCore");
    if (coreEl) coreEl.textContent = "✓";
    const badgeEl = document.getElementById("pipeSpinner");
    if (badgeEl) badgeEl.innerHTML = `<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>`;
    const tickEl = document.getElementById("pipeTickerText");
    if (tickEl) tickEl.textContent = `[DONE] Verified & saved across ${productList.length || 1} product group(s)`;

    const bucketsEl = document.getElementById("ptBuckets");
    if (bucketsEl && productList.length) {
      const shown = productList.slice(0, 4);
      bucketsEl.innerHTML = shown.map((p, i) => {
        const short = p.replace(/Fresh Whole |Set Dahi|\/ /g, "").trim();
        return `<div class="pt-bucket b${i + 1}" style="animation-delay:${i * 70}ms"><span class="pb-ic">${productIcon(p)}</span><span class="pb-lbl">${esc(short.slice(0, 11))}</span><span class="pb-dot"></span></div>`;
      }).join("");
    }
    document.getElementById("loadingText").textContent = "Breakdown Complete!";
    const subEl = document.getElementById("pipeSub");
    if (subEl) subEl.textContent = "Opening Quick Pulse overview…";
    const resBox = document.getElementById("pipeResult");
    resBox.innerHTML = `<div>${esc(summaryText)}</div>` + (productList.length ? `<div class="pipe-chips">${productList.map((p, i) => `<span class="pipe-chip" style="animation-delay:${i * 60}ms">${productIcon(p)} ${esc(p)}</span>`).join("")}</div>` : "");
    resBox.classList.remove("hidden");
    r();
  }));
  await new Promise(r => setTimeout(r, delayMs));
  document.getElementById("loadingOverlay").classList.add("hidden");
}
function hideLoading() {
  clearInterval(_pipeTimer);
  clearInterval(_pipeClock);
  clearInterval(_pipeTickerInt);
  stopBreakdownSound(false);
  document.getElementById("loadingOverlay").classList.add("hidden");
}

let toastTimer = null;
function toast(msg, kind = "ok") {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = `toast toast-${kind}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), 3500);
}

const _GET_CACHE = new Map();
const _CACHE_TTL_MS = 25000;
const _CACHEABLE_PREFIXES = ["/api/overview", "/api/analytics", "/api/wastage", "/api/matrix", "/api/decisions", "/api/suppliers", "/api/documents"];

function invalidateApiCache() {
  _GET_CACHE.clear();
}

async function api(url, opts = {}) {
  const method = String(opts.method || "GET").toUpperCase();
  const isCacheable = method === "GET" && _CACHEABLE_PREFIXES.some(p => url.startsWith(p));
  if (isCacheable) {
    const hit = _GET_CACHE.get(url);
    if (hit && (Date.now() - hit.ts) < _CACHE_TTL_MS) {
      return hit.data;
    }
  }
  const headers = { ...(opts.headers || {}) };
  if (state.token) headers["Authorization"] = `Bearer ${state.token}`;
  const res = await fetch(url, { ...opts, headers });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try { const data = await res.json(); detail = data.detail || detail; } catch (_) {}
    if (res.status === 401 && !url.includes("/api/auth/login")) {
      showAuthModal(detail);
    }
    throw new Error(detail);
  }
  const data = await res.json();
  if (method !== "GET") {
    invalidateApiCache();
  } else if (isCacheable) {
    _GET_CACHE.set(url, { ts: Date.now(), data });
  }
  return data;
}

function updateAuthUI() {
  const nameEl = document.getElementById("authUserName");
  const roleEl = document.getElementById("authUserRole");
  const btnEl = document.getElementById("authActionBtn");
  const uploadBtn = document.getElementById("goUploadBtn");
  const roleLabels = { quality: "QA Manager · Full access", procurement: "Procurement · View & reports", auditor: "External Auditor · Read-only" };
  if (state.user) {
    if (nameEl) nameEl.textContent = `${state.user.display_name || state.user.username} (@${state.user.username})`;
    if (roleEl) roleEl.textContent = roleLabels[state.user.role] || state.user.role;
    if (btnEl) btnEl.textContent = "Sign Out";
    if (uploadBtn) uploadBtn.style.display = state.user.role === "quality" ? "" : "none";
  } else {
    if (nameEl) nameEl.textContent = "Not signed in";
    if (roleEl) roleEl.textContent = "Sign in required for actions";
    if (btnEl) btnEl.textContent = "Sign In";
    if (uploadBtn) uploadBtn.style.display = "none";
  }
}

function showAuthModal(msg = "") {
  const modal = document.getElementById("authModal");
  const errEl = document.getElementById("authError");
  const uEl = document.getElementById("authUsername");
  const pEl = document.getElementById("authPassword");
  if (!modal) return;
  if (uEl && !uEl.value) uEl.value = "qa_admin";
  if (pEl && !pEl.value) pEl.value = "qa123";
  modal.classList.remove("hidden");
  if (msg) { errEl.textContent = msg; errEl.classList.remove("hidden"); }
  else { errEl.classList.add("hidden"); }
}

function hideAuthModal() {
  const modal = document.getElementById("authModal");
  if (modal) modal.classList.add("hidden");
}

// ---------------- Theme Toggle (Command-Center Dark Default) ----------------
function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("bg_theme_v2", theme);
  const btn = document.getElementById("themeToggleBtn");
  if (btn) btn.textContent = theme === "dark" ? "☀️" : "🌙";
}
applyTheme(localStorage.getItem("bg_theme_v2") || "dark");
document.getElementById("themeToggleBtn").onclick = () => {
  const cur = document.documentElement.getAttribute("data-theme") || "dark";
  applyTheme(cur === "dark" ? "light" : "dark");
};

// ---------------- Floating Chart Tooltip ----------------
const tipEl = document.getElementById("chartTooltip");
function hideTooltip() {
  if (tipEl) tipEl.classList.add("hidden");
}
function wireTooltips(root) {
  root.querySelectorAll("[data-tip]").forEach(el => {
    el.addEventListener("mouseenter", (e) => {
      tipEl.innerHTML = el.dataset.tip;
      tipEl.classList.remove("hidden");
      positionTooltip(e);
    });
    el.addEventListener("mousemove", positionTooltip);
    el.addEventListener("mouseleave", hideTooltip);
    el.addEventListener("pointerleave", hideTooltip);
    el.addEventListener("click", hideTooltip);
  });
}
document.addEventListener("click", hideTooltip, true);
document.addEventListener("scroll", hideTooltip, true);
window.addEventListener("blur", hideTooltip);
document.addEventListener("mousemove", (e) => {
  if (!tipEl.classList.contains("hidden") && !e.target.closest?.("[data-tip]")) {
    hideTooltip();
  }
});
function positionTooltip(e) {
  const pad = 14;
  let x = e.clientX + pad;
  let y = e.clientY + pad;
  if (x + 240 > window.innerWidth) x = e.clientX - 240;
  if (y + 100 > window.innerHeight) y = e.clientY - 80;
  tipEl.style.left = x + "px";
  tipEl.style.top = y + "px";
}

// ---------------- High-Craft Offline SVG Chart Library ----------------
// Smooth cubic Bezier path builder for crisp curved SVG trend lines
function _smoothSvgPath(coords) {
  if (coords.length < 2) return coords.length ? `M ${coords[0][0].toFixed(1)} ${coords[0][1].toFixed(1)}` : "";
  let d = `M ${coords[0][0].toFixed(1)} ${coords[0][1].toFixed(1)}`;
  for (let i = 0; i < coords.length - 1; i++) {
    const p0 = coords[i], p1 = coords[i + 1];
    const mx = (p0[0] + p1[0]) / 2;
    d += ` C ${mx.toFixed(1)} ${p0[1].toFixed(1)}, ${mx.toFixed(1)} ${p1[1].toFixed(1)}, ${p1[0].toFixed(1)} ${p1[1].toFixed(1)}`;
  }
  return d;
}

function renderDonutChart(segments, centerLabel, centerSub) {
  const total = segments.reduce((a, s) => a + s.value, 0) || 1;
  const r = 58, cx = 78, cy = 78, circ = 2 * Math.PI * r;
  let offset = 0;
  const arcs = segments.map(s => {
    const frac = s.value / total;
    const len = frac * circ;
    const dash = `${Math.max(0, len - 2.5)} ${circ}`;
    const el = s.value > 0
      ? `<circle class="donut-arc-hover" cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${s.color}" stroke-width="20" stroke-dasharray="${dash}" stroke-dashoffset="${-offset}" stroke-linecap="round" style="cursor:pointer" data-donut-filter="${esc(s.key)}" data-tip="<b>${esc(s.label)}</b><br/>${s.value} batch(es) (${(frac*100).toFixed(1)}%)" />`
      : "";
    offset += len;
    return el;
  }).join("");

  const legend = segments.map(s => `
    <div class="donut-legend-row" data-donut-filter="${esc(s.key)}">
      <span><span class="legend-dot" style="background:${s.color}"></span>${esc(s.label)}</span>
      <strong class="mono">${s.value} <span class="muted" style="font-weight:400">(${((s.value/total)*100).toFixed(0)}%)</span></strong>
    </div>
  `).join("");

  return `
    <div class="donut-layout">
      <svg class="donut-svg-anim" width="156" height="156" viewBox="0 0 156 156">
        <g transform="rotate(-90 ${cx} ${cy})">
          <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--border)" stroke-width="20" />
          ${arcs}
        </g>
        <text x="${cx}" y="${cy - 2}" text-anchor="middle" font-size="24" font-weight="800" fill="var(--text)">${esc(centerLabel)}</text>
        <text x="${cx}" y="${cy + 16}" text-anchor="middle" font-size="10.5" fill="var(--text-muted)">${esc(centerSub)}</text>
      </svg>
      <div class="donut-legend">${legend}</div>
    </div>
  `;
}

function renderTrendLineChart(points, opts = {}) {
  if (!points.length) return `<div class="empty-state">No trend data.</div>`;
  const w = opts.width || 620, h = opts.height || 235;
  const padL = 42, padR = 24, padT = 22, padB = 46;
  const plotW = w - padL - padR, plotH = h - padT - padB;
  const maxVal = 105;
  const target = opts.target ?? 85;
  const xAt = (i) => points.length === 1 ? padL + plotW / 2 : padL + (i / (points.length - 1)) * plotW;
  const yAt = (v) => padT + plotH - (Math.max(0, Math.min(maxVal, v)) / maxVal) * plotH;

  let grid = "";
  [0, 25, 50, 75, 100].forEach(gv => {
    const gy = yAt(gv);
    grid += `<line x1="${padL}" y1="${gy}" x2="${w - padR}" y2="${gy}" stroke="var(--grid-line)" stroke-dasharray="3,4"/>`;
    grid += `<text x="${padL - 8}" y="${gy + 4}" text-anchor="end" font-size="10.5" fill="var(--text-muted)">${gv}</text>`;
  });

  const targetY = yAt(target);
  const targetLine = `<line x1="${padL}" y1="${targetY}" x2="${w - padR}" y2="${targetY}" stroke="#16a34a" stroke-dasharray="5,5" stroke-width="1.4" opacity="0.8"/>
    <rect x="${w - padR - 64}" y="${targetY - 17}" width="64" height="15" rx="7" fill="rgba(22,163,74,0.14)" />
    <text x="${w - padR - 32}" y="${targetY - 6}" text-anchor="middle" font-size="9.5" fill="#16a34a" font-weight="800">Target ${target}</text>`;

  const coords = points.map((p, i) => [xAt(i), yAt(p.score)]);
  const linePath = _smoothSvgPath(coords);
  const areaPath = `${linePath} L ${coords[coords.length - 1][0].toFixed(1)} ${(padT + plotH).toFixed(1)} L ${coords[0][0].toFixed(1)} ${(padT + plotH).toFixed(1)} Z`;
  const stepSkip = Math.max(1, Math.ceil(points.length / 8));

  const dots = points.map((p, i) => {
    const col = p.status === "PASS" ? "#16a34a" : p.status === "FAIL" ? "#dc2626" : "#d97706";
    const lbl = p.batch_id.replace("BG-2026-", "#");
    const showLbl = i === 0 || i === points.length - 1 || i % stepSkip === 0;
    return `<g style="cursor:pointer" data-open-batch="${esc(p.batch_id)}" data-tip="<b>${esc(p.batch_id)}</b> (${esc(p.status)})<br/>Score: <b>${p.score.toFixed(1)}</b> / 100<br/>${esc(p.product)} • ${esc(p.supplier_id)}<br/>Date: ${esc(p.date)}">
      <circle cx="${coords[i][0]}" cy="${coords[i][1]}" r="13" fill="transparent" />
      <circle class="chart-dot-pop" style="animation-delay:${Math.min(500, i * 35)}ms" cx="${coords[i][0]}" cy="${coords[i][1]}" r="5.2" fill="${col}" stroke="var(--surface)" stroke-width="2" />
      ${showLbl ? `<text x="${coords[i][0]}" y="${padT + plotH + 16}" text-anchor="middle" font-size="10" fill="var(--text-secondary)" font-weight="600">${esc(lbl)}</text>
      <text x="${coords[i][0]}" y="${padT + plotH + 30}" text-anchor="middle" font-size="9.2" fill="var(--text-muted)">${esc((p.date || "").slice(5))}</text>` : ""}
    </g>`;
  }).join("");

  return `<svg class="chart-svg" viewBox="0 0 ${w} ${h}">
    <defs><linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#0284c7" stop-opacity="0.32"/><stop offset="100%" stop-color="#0284c7" stop-opacity="0.01"/></linearGradient></defs>
    ${grid}${targetLine}
    <path class="chart-area-fade" d="${areaPath}" fill="url(#areaGrad)" />
    <path class="chart-line-draw" d="${linePath}" fill="none" stroke="#0284c7" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round" />
    ${dots}
  </svg>`;
}

function renderTempLimitChart(rows, limitC) {
  if (!rows.length) return `<div class="empty-state">No cold-storage readings extracted.</div>`;
  const w = 520, h = 230, padL = 42, padR = 20, padT = 24, padB = 42;
  const plotW = w - padL - padR, plotH = h - padT - padB;
  const maxVal = Math.max(limitC * 1.5, ...rows.map(r => r.max_temp_c)) * 1.12;
  const step = plotW / Math.max(1, rows.length);
  const barW = Math.min(44, step * 0.58);

  let grid = "";
  for (let i = 0; i <= 4; i++) {
    const gv = (maxVal / 4) * i;
    const gy = padT + plotH - (gv / maxVal) * plotH;
    grid += `<line x1="${padL}" y1="${gy}" x2="${w - padR}" y2="${gy}" stroke="var(--grid-line)" stroke-dasharray="3,4"/>`;
    grid += `<text x="${padL - 8}" y="${gy + 4}" text-anchor="end" font-size="10.5" fill="var(--text-muted)">${gv.toFixed(1)}°</text>`;
  }

  const limY = padT + plotH - (Math.min(maxVal, limitC) / maxVal) * plotH;
  const dangerZone = `<rect x="${padL}" y="${padT}" width="${plotW}" height="${Math.max(0, limY - padT)}" fill="#dc2626" opacity="0.045" />`;
  const limLine = `<line x1="${padL}" y1="${limY}" x2="${w - padR}" y2="${limY}" stroke="#dc2626" stroke-dasharray="5,4" stroke-width="1.8" />
    <rect x="${w - padR - 86}" y="${limY - 17}" width="86" height="15" rx="7" fill="rgba(220,38,38,0.14)" />
    <text x="${w - padR - 43}" y="${limY - 6}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#dc2626">Limit ≤ ${limitC}°C</text>`;

  const bars = rows.map((r, idx) => {
    const bh = Math.max(3, (r.max_temp_c / maxVal) * plotH);
    const bx = padL + idx * step + (step - barW) / 2;
    const by = padT + plotH - bh;
    const fill = r.breach ? "url(#tempBadGrad)" : "url(#tempOkGrad)";
    const lbl = r.batch_id.replace("BG-2026-", "#");
    return `<g style="cursor:pointer" data-open-batch="${esc(r.batch_id)}" data-tip="<b>${esc(r.batch_id)}</b><br/>Peak Temp: <b>${r.max_temp_c}°C</b> (Limit ≤ ${limitC}°C)<br/>Status: ${r.breach ? '<span style=color:#f87171>EXCURSION</span>' : '<span style=color:#4ade80>OK</span>'}<br/>Source: ${esc(r.source_location)}">
      <rect class="chart-bar-grow" style="animation-delay:${Math.min(400, idx * 45)}ms" x="${bx}" y="${by}" width="${barW}" height="${bh}" rx="6" fill="${fill}" />
      <text x="${bx + barW / 2}" y="${by - 6}" text-anchor="middle" font-size="10.2" font-weight="700" fill="${r.breach ? '#dc2626' : 'var(--text)'}">${r.max_temp_c}°</text>
      <text x="${bx + barW / 2}" y="${padT + plotH + 17}" text-anchor="middle" font-size="10" fill="var(--text-secondary)" font-weight="600">${esc(lbl)}</text>
    </g>`;
  }).join("");

  return `<svg class="chart-svg" viewBox="0 0 ${w} ${h}">
    <defs>
      <linearGradient id="tempOkGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#38bdf8"/><stop offset="100%" stop-color="#0284c7"/></linearGradient>
      <linearGradient id="tempBadGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#f87171"/><stop offset="100%" stop-color="#b91c1c"/></linearGradient>
    </defs>
    ${dangerZone}${grid}${bars}${limLine}
  </svg>`;
}

function renderBarChart(items, opts = {}) {
  const w = opts.width || 560, h = opts.height || 230;
  const padL = 42, padR = 16, padT = 22, padB = 42;
  const plotW = w - padL - padR, plotH = h - padT - padB;
  const maxVal = opts.maxVal || Math.max(10, ...items.map(i => i.value)) * 1.12;
  const step = plotW / Math.max(1, items.length);
  const barW = Math.min(50, step * 0.6);

  let grid = "";
  for (let i = 0; i <= 4; i++) {
    const gv = (maxVal / 4) * i;
    const gy = padT + plotH - (gv / maxVal) * plotH;
    grid += `<line x1="${padL}" y1="${gy}" x2="${w - padR}" y2="${gy}" stroke="var(--grid-line)" stroke-dasharray="3,4"/>`;
    grid += `<text x="${padL - 8}" y="${gy + 4}" text-anchor="end" font-size="10.5" fill="var(--text-muted)">${Math.round(gv)}</text>`;
  }

  const grads = items.map((it, i) => `<linearGradient id="bg_${i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="${it.color || '#0284c7'}" stop-opacity="0.88"/><stop offset="100%" stop-color="${it.color || '#0284c7'}" stop-opacity="1"/></linearGradient>`).join("");
  const bars = items.map((it, idx) => {
    const bh = Math.max(3, (Math.max(0, it.value) / maxVal) * plotH);
    const bx = padL + idx * step + (step - barW) / 2;
    const by = padT + plotH - bh;
    const lbl = it.label.length > 14 ? it.label.slice(0, 13) + "…" : it.label;
    return `<g data-tip="<b>${esc(it.label)}</b><br/>Value: <b>${it.display ?? it.value}${opts.suffix || ""}</b>">
      <rect class="chart-bar-grow" style="animation-delay:${Math.min(400, idx * 55)}ms" x="${bx}" y="${by}" width="${barW}" height="${bh}" rx="7" fill="url(#bg_${idx})" />
      <text x="${bx + barW / 2}" y="${by - 6}" text-anchor="middle" font-size="11" font-weight="800" fill="var(--text)">${it.display ?? it.value}${opts.suffix || ""}</text>
      <text x="${bx + barW / 2}" y="${padT + plotH + 18}" text-anchor="middle" font-size="10.5" font-weight="600" fill="var(--text-secondary)">${esc(lbl)}</text>
    </g>`;
  }).join("");
  return `<svg class="chart-svg" viewBox="0 0 ${w} ${h}"><defs>${grads}</defs>${grid}${bars}</svg>`;
}

function renderStackedBarChart(rows, series, opts = {}) {
  const w = opts.width || 560, h = opts.height || 215;
  const padL = 38, padR = 16, padT = 18, padB = 34;
  const plotW = w - padL - padR, plotH = h - padT - padB;
  const totals = rows.map(r => series.reduce((acc, s) => acc + (r[s.key] || 0), 0));
  const maxVal = Math.max(4, ...totals) * 1.18;
  const step = plotW / Math.max(1, rows.length);
  const barW = Math.min(54, step * 0.56);

  let grid = "";
  for (let i = 0; i <= 4; i++) {
    const gv = (maxVal / 4) * i;
    const gy = padT + plotH - (gv / maxVal) * plotH;
    grid += `<line x1="${padL}" y1="${gy}" x2="${w - padR}" y2="${gy}" stroke="var(--grid-line)" stroke-dasharray="3,4"/>`;
    grid += `<text x="${padL - 8}" y="${gy + 4}" text-anchor="end" font-size="10.5" fill="var(--text-muted)">${Math.round(gv)}</text>`;
  }
  const bars = rows.map((r, idx) => {
    let curY = padT + plotH;
    const bx = padL + idx * step + (step - barW) / 2;
    let segs = "";
    series.forEach(s => {
      const val = r[s.key] || 0;
      if (val <= 0) return;
      const bh = (val / maxVal) * plotH;
      curY -= bh;
      segs += `<rect class="chart-bar-grow" style="animation-delay:${Math.min(400, idx * 45)}ms" x="${bx}" y="${curY}" width="${barW}" height="${bh}" rx="3" fill="${s.color}" data-tip="<b>${esc(r.label)}</b><br/>${esc(s.name)}: <b>${val}</b>" />`;
    });
    return `${segs}<text x="${bx + barW / 2}" y="${padT + plotH + 18}" text-anchor="middle" font-size="11" fill="var(--text-secondary)" font-weight="600">${esc(r.label)}</text>`;
  }).join("");
  const legend = `<div class="legend-row">${series.map(s => `<span><span class="legend-dot" style="background:${s.color}"></span>${esc(s.name)}</span>`).join("")}</div>`;
  return `<svg class="chart-svg" viewBox="0 0 ${w} ${h}">${grid}${bars}</svg>${legend}`;
}

function renderParetoBars(categories) {
  if (!categories.length) return `<div class="empty-state" style="padding:20px">No non-pass categories!</div>`;
  const maxTotal = Math.max(1, ...categories.map(c => c.total));
  return `<div class="pareto-list">${categories.map(c => {
    const fPct = (c.FAIL / maxTotal) * 100;
    const mPct = (c.MISSING / maxTotal) * 100;
    const rPct = (c.REVIEW / maxTotal) * 100;
    return `<div class="pareto-row" data-tip="<b>${esc(c.category)}</b><br/>FAIL: ${c.FAIL} • MISSING: ${c.MISSING} • REVIEW: ${c.REVIEW}">
      <div class="pareto-head"><span><strong>${esc(c.category)}</strong></span><span class="mono muted">${c.total} issue(s)</span></div>
      <div class="pareto-track">
        ${fPct > 0 ? `<div class="pareto-seg" style="width:${fPct}%;background:#dc2626"></div>` : ""}
        ${mPct > 0 ? `<div class="pareto-seg" style="width:${mPct}%;background:#d97706"></div>` : ""}
        ${rPct > 0 ? `<div class="pareto-seg" style="width:${rPct}%;background:#7c3aed"></div>` : ""}
      </div>
    </div>`;
  }).join("")}</div>
  <div class="legend-row" style="justify-content:flex-start;margin-top:12px">
    <span><span class="legend-dot" style="background:#dc2626"></span>FAIL</span>
    <span><span class="legend-dot" style="background:#d97706"></span>MISSING</span>
    <span><span class="legend-dot" style="background:#7c3aed"></span>REVIEW</span>
  </div>`;
}

function renderRadialGauge(score) {
  const n = Math.max(0, Math.min(100, Number(score || 0)));
  const r = 34, circ = 2 * Math.PI * r, len = (n / 100) * circ;
  const col = scoreColor(n);
  return `<svg class="donut-svg-anim" width="88" height="88" viewBox="0 0 88 88">
    <g transform="rotate(-90 44 44)">
      <circle cx="44" cy="44" r="${r}" fill="none" stroke="var(--border)" stroke-width="8.5" />
      <circle class="donut-arc-hover" cx="44" cy="44" r="${r}" fill="none" stroke="${col}" stroke-width="8.5" stroke-linecap="round" stroke-dasharray="${len} ${circ}" />
    </g>
    <text x="44" y="47" text-anchor="middle" font-size="16.5" font-weight="800" fill="var(--text)">${n.toFixed(0)}</text>
    <text x="44" y="59" text-anchor="middle" font-size="8.5" font-weight="600" fill="var(--text-muted)">/ 100</text>
  </svg>`;
}

function renderSparkline(points) {
  if (!points || points.length === 0) return `<span class="muted">—</span>`;
  if (points.length === 1) return `<span class="mono">${points[0].score.toFixed(0)}</span>`;
  const w = 104, h = 30, pad = 4;
  const xAt = (i) => pad + (i / (points.length - 1)) * (w - pad * 2);
  const yAt = (v) => pad + (1 - v / 100) * (h - pad * 2);
  const coords = points.map((p, i) => [xAt(i), yAt(p.score)]);
  const d = _smoothSvgPath(coords);
  const area = `${d} L${coords[coords.length - 1][0].toFixed(1)},${h - 2} L${coords[0][0].toFixed(1)},${h - 2} Z`;
  const last = points[points.length - 1];
  const col = scoreColor(last.score);
  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" data-tip="Score trend: ${points.map(p => `${p.batch_id}: ${p.score}`).join(" → ")}">
    <path class="chart-area-fade" d="${area}" fill="${col}" opacity="0.14"/>
    <path class="chart-line-draw" d="${d}" fill="none" stroke="${col}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
    <circle class="chart-dot-pop" cx="${coords[coords.length - 1][0]}" cy="${coords[coords.length - 1][1]}" r="3.4" fill="${col}" stroke="var(--surface)" stroke-width="1.2"/>
  </svg>`;
}

// ---------------- Global Quick Search (Ctrl+K) ----------------
const gsInput = document.getElementById("globalSearchInput");
const gsDrop = document.getElementById("globalSearchResults");
let gsTimer = null;

document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    gsInput.focus();
  }
  if (e.key === "Escape") {
    gsDrop.classList.add("hidden");
    document.getElementById("evidenceModal").classList.add("hidden");
  }
});

document.addEventListener("click", (e) => {
  if (!e.target.closest(".global-search-wrap")) gsDrop.classList.add("hidden");
});

gsInput.oninput = () => {
  clearTimeout(gsTimer);
  const q = gsInput.value.trim();
  if (!q) { gsDrop.classList.add("hidden"); return; }
  gsTimer = setTimeout(async () => {
    try {
      const res = await api(`/api/search?q=${encodeURIComponent(q)}`);
      let html = "";
      if (res.batches.length) {
        html += `<div class="gs-group-title">Batches</div>` + res.batches.map(b =>
          `<div class="gs-item" data-gs-batch="${esc(b.batch_id)}"><span><strong>${esc(b.batch_id)}</strong> • ${esc(b.product)}</span>${pill(b.status)}</div>`
        ).join("");
      }
      if (res.suppliers.length) {
        html += `<div class="gs-group-title">Suppliers</div>` + res.suppliers.map(s =>
          `<div class="gs-item" data-gs-page="suppliers"><span><strong>${esc(s.supplier_id)}</strong> • ${esc(s.supplier_name)}</span><span class="mono">${Number(s.score).toFixed(0)}</span></div>`
        ).join("");
      }
      if (res.rules.length) {
        html += `<div class="gs-group-title">Rules &amp; Thresholds</div>` + res.rules.map(r =>
          `<div class="gs-item" data-gs-page="rules"><span><strong>${esc(r.rule_id)}</strong> • ${esc(r.rule_name)}</span><code class="mono">${esc(r.expected)}</code></div>`
        ).join("");
      }
      if (res.findings.length) {
        html += `<div class="gs-group-title">Findings</div>` + res.findings.map(f =>
          `<div class="gs-item" data-gs-batch="${esc(f.batch_id === "UNLINKED" ? "" : f.batch_id)}" data-gs-page="${f.batch_id === "UNLINKED" ? "exceptions" : "batch"}"><span><strong>${esc(f.rule_id)}</strong> (${esc(f.batch_id)})</span>${pill(f.status)}</div>`
        ).join("");
      }
      gsDrop.innerHTML = html || `<div class="muted" style="padding:10px;text-align:center">No matches for "${esc(q)}"</div>`;
      gsDrop.classList.remove("hidden");
      gsDrop.querySelectorAll(".gs-item").forEach(item => {
        item.onclick = () => {
          gsDrop.classList.add("hidden");
          gsInput.value = "";
          if (item.dataset.gsBatch) navigate("batch", { batchId: item.dataset.gsBatch, batchTab: "findings" });
          else if (item.dataset.gsPage) navigate(item.dataset.gsPage);
        };
      });
    } catch (_) {}
  }, 180);
};

// ---------------- Shell & Navigation ----------------
function renderSidebar() {
  const grp = NAV_GROUPS[state.role] || NAV_GROUPS.quality;
  const allAllowed = [...grp.main, ...grp.tools].map(i => i.id);
  if (state.page !== "batch" && !allAllowed.includes(state.page)) state.page = grp.main[0].id;
  const openCount = state.overview?.kpis?.open_exceptions || 0;

  const paintGroup = (elId, items) => {
    const el = document.getElementById(elId);
    if (!el) return;
    el.innerHTML = items.map(i => {
      const isAct = state.page === i.id || (i.id === "batches" && state.page === "batch");
      return `<button class="nav-item ${isAct ? "active" : ""}" data-page="${i.id}">
        ${ICONS[i.id === "batches" ? "batch" : i.id] || ""}
        <span>${esc(i.label)}</span>
        ${i.badge && openCount > 0 ? `<span class="nav-badge">${openCount}</span>` : ""}
      </button>`;
    }).join("");
    el.querySelectorAll(".nav-item").forEach(btn => btn.onclick = () => navigate(btn.dataset.page));
  };
  paintGroup("navMain", grp.main);
  paintGroup("navTools", grp.tools);

  // Dynamic Products list discovered from uploaded mixed documents!
  const prodNav = document.getElementById("navProducts");
  if (prodNav) {
    const batches = state.overview?.batches || [];
    const counts = {};
    batches.forEach(b => {
      const p = b.product || "Other";
      counts[p] = (counts[p] || 0) + 1;
    });
    const prodNames = Object.keys(counts).sort();
    if (!prodNames.length) {
      prodNav.innerHTML = `<div style="padding:4px 12px;font-size:11.5px;color:#64748b">Upload files to see products</div>`;
    } else {
      prodNav.innerHTML = prodNames.map(p => {
        const isAct = state.page === "matrix" && state.matrixProduct === p;
        return `<button class="nav-item ${isAct ? "active" : ""}" data-prod="${esc(p)}" style="padding:7px 11px;font-size:12.6px">
          <span>${productIcon(p)}</span>
          <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(p)}</span>
          <span class="nav-badge" style="background:rgba(255,255,255,0.16);box-shadow:none">${counts[p]}</span>
        </button>`;
      }).join("");
      prodNav.querySelectorAll("[data-prod]").forEach(btn => {
        btn.onclick = () => {
          state.matrixProduct = btn.dataset.prod;
          state.matrixMonth = "";
          navigate("matrix");
        };
      });
    }
  }

  if (state.overview) {
    const k = state.overview.kpis;
    const stText = document.getElementById("sfStatusText");
    if (stText) stText.textContent = `Ready • ${k.total_batches} batches • ${k.open_exceptions} open`;

    // Hide Upload button for restricted roles (Procurement / Auditor)
    const uploadBtn = document.getElementById("goUploadBtn");
    if (uploadBtn) uploadBtn.style.display = state.role === "quality" ? "" : "none";

    const banner = document.getElementById("disclaimerBanner");
    const bannerTxt = document.getElementById("disclaimerText");
    if (banner && bannerTxt) {
      if (state.role !== "quality") {
        const rName = state.role === "procurement" ? "Procurement (View & Reports Only)" : "Auditor (Read-Only)";
        banner.className = "banner banner-warn";
        bannerTxt.innerHTML = `<strong>🔒 Restricted Access — ${rName}:</strong> Uploading files, changing quality limits, re-auditing, and editing issue notes are locked to <strong>QA Manager</strong>.`;
      } else {
        banner.style.display = "none";
      }
    }
  }
}

async function refreshOverview(force = false) {
  if (force) invalidateApiCache();
  const [ov, an] = await Promise.all([api("/api/overview"), api("/api/analytics")]);
  state.overview = ov;
  state.analytics = an;
  if (!state.selectedBatchId && ov.batches.length > 0) state.selectedBatchId = ov.batches[0].batch_id;
  renderSidebar();
}

function animateKpis(container) {
  container.querySelectorAll(".kpi-value").forEach(el => {
    const raw = (el.textContent || "").trim();
    const m = raw.match(/^([0-9]+(?:\.[0-9]+)?)(%?)$/);
    if (!m) return;
    const target = parseFloat(m[1]);
    const suffix = m[2] || "";
    const decimals = m[1].includes(".") ? m[1].split(".")[1].length : 0;
    if (!isFinite(target) || target === 0) return;
    const dur = 420;
    const t0 = performance.now();
    const tick = (now) => {
      const p = Math.min(1, (now - t0) / dur);
      const eased = 1 - Math.pow(1 - p, 3);
      el.textContent = (target * eased).toFixed(decimals) + suffix;
      if (p < 1) requestAnimationFrame(tick);
      else el.textContent = raw;
    };
    requestAnimationFrame(tick);
  });
}

// ---------------- Client-Side Hash Routing, History Back & Breadcrumbs ----------------
const ROUTE_SHORT_LABEL = {
  overview: "Home",
  pulse: "Quick Pulse",
  batches: "Supplier Batches",
  matrix: "All Analysis",
  decisions: "Decisions",
  batch: "Batch",
  exceptions: "Issues",
  suppliers: "Suppliers",
  rules: "Rules & Limits",
  upload: "Upload & Paste",
  reports: "Reports",
  auditlog: "Audit Log",
  eval: "Test Results",
};

function captureRouteSnap(page) {
  return {
    page,
    selectedBatchId: state.selectedBatchId || "",
    batchTab: state.batchTab || "findings",
    matrixProduct: state.matrixProduct || "",
    matrixMonth: state.matrixMonth || "",
    matrixFocusBatchId: state.matrixFocusBatchId || "",
    decisionsFilter: state.decisionsFilter || "",
    batchesView: state.batchesView || "supplier",
    batchesSupplier: state.batchesSupplier || "",
    pulseFilter: state.pulseFilter || "",
    exceptionsView: state.exceptionsView || "supplier",
    exceptionsSupplier: state.exceptionsSupplier || "",
  };
}

function applyRouteSnap(snap) {
  if (!snap) return;
  if ("selectedBatchId" in snap && snap.selectedBatchId) state.selectedBatchId = snap.selectedBatchId;
  if ("batchTab" in snap && snap.batchTab) state.batchTab = snap.batchTab;
  if ("matrixProduct" in snap) state.matrixProduct = snap.matrixProduct || "";
  if ("matrixMonth" in snap) state.matrixMonth = snap.matrixMonth || "";
  if ("matrixFocusBatchId" in snap) state.matrixFocusBatchId = snap.matrixFocusBatchId || "";
  if ("decisionsFilter" in snap) state.decisionsFilter = snap.decisionsFilter || "";
  if ("batchesView" in snap && snap.batchesView) state.batchesView = snap.batchesView;
  if ("batchesSupplier" in snap) state.batchesSupplier = snap.batchesSupplier || "";
  if ("pulseFilter" in snap) state.pulseFilter = snap.pulseFilter || "";
  if ("exceptionsView" in snap && snap.exceptionsView) state.exceptionsView = snap.exceptionsView;
  if ("exceptionsSupplier" in snap) state.exceptionsSupplier = snap.exceptionsSupplier || "";
}

function buildRouteHash(page, snap) {
  const params = new URLSearchParams();
  let path = page;
  if (page === "batch" && snap.selectedBatchId) {
    path = `batch/${encodeURIComponent(snap.selectedBatchId)}`;
    if (snap.batchTab && snap.batchTab !== "findings") params.set("tab", snap.batchTab);
  } else if (page === "matrix") {
    if (snap.matrixProduct) params.set("product", snap.matrixProduct);
    if (snap.matrixMonth) params.set("month", snap.matrixMonth);
    if (snap.matrixFocusBatchId) params.set("focus", snap.matrixFocusBatchId);
  } else if (page === "decisions" && snap.decisionsFilter) {
    params.set("filter", snap.decisionsFilter);
  } else if (page === "batches") {
    if (snap.batchesView && snap.batchesView !== "supplier") params.set("view", snap.batchesView);
    if (snap.batchesSupplier) params.set("supplier", snap.batchesSupplier);
  } else if (page === "pulse" && snap.pulseFilter) {
    params.set("filter", snap.pulseFilter);
  } else if (page === "exceptions") {
    if (snap.exceptionsView && snap.exceptionsView !== "supplier") params.set("view", snap.exceptionsView);
    if (snap.exceptionsSupplier) params.set("supplier", snap.exceptionsSupplier);
  }
  const qs = params.toString();
  return `#/${path}${qs ? `?${qs}` : ""}`;
}

function parseRouteHash(rawHash) {
  const clean = String(rawHash || "").replace(/^#\/?/, "").trim();
  if (!clean) return null;
  const [pathPart, qsPart] = clean.split("?");
  const segs = pathPart.split("/").filter(Boolean);
  const page = segs[0] || "overview";
  if (!PAGE_META[page]) return null;
  const params = new URLSearchParams(qsPart || "");
  const extra = {};
  if (page === "batch") {
    if (segs[1]) extra.batchId = decodeURIComponent(segs[1]);
    if (params.get("tab")) extra.batchTab = params.get("tab");
  } else if (page === "matrix") {
    extra.matrixProduct = params.get("product") || "";
    extra.matrixMonth = params.get("month") || "";
    extra.matrixFocusBatchId = params.get("focus") || "";
  } else if (page === "decisions") {
    extra.decisionsFilter = params.get("filter") || "";
  } else if (page === "batches") {
    if (params.get("view")) extra.batchesView = params.get("view");
    extra.batchesSupplier = params.get("supplier") || "";
  } else if (page === "pulse") {
    extra.pulseFilter = params.get("filter") || "";
  } else if (page === "exceptions") {
    if (params.get("view")) extra.exceptionsView = params.get("view");
    extra.exceptionsSupplier = params.get("supplier") || "";
  }
  return { page, extra };
}

function routeDisplayLabel(snap) {
  if (!snap) return "Home";
  if (snap.page === "batch" && snap.selectedBatchId) {
    return snap.selectedBatchId.replace("BG-2026-", "#");
  }
  if (snap.page === "matrix" && snap.matrixProduct) {
    return snap.matrixProduct;
  }
  return ROUTE_SHORT_LABEL[snap.page] || PAGE_META[snap.page]?.[0] || snap.page;
}

function updateRouteUI() {
  const backBtn = document.getElementById("navBackBtn");
  const crumbEl = document.getElementById("routeBreadcrumb");
  const stack = state.navStack || [];
  const hasPrev = stack.length > 1;
  const isNotHome = state.page !== "overview";

  if (backBtn) {
    if (hasPrev || isNotHome) {
      backBtn.classList.remove("hidden");
      const target = hasPrev ? stack[stack.length - 2] : { page: "overview" };
      const lbl = routeDisplayLabel(target);
      backBtn.title = `Back to ${lbl} (Alt+←)`;
      backBtn.setAttribute("aria-label", `Back to ${lbl}`);
    } else {
      backBtn.classList.add("hidden");
    }
  }

  if (crumbEl) {
    if (stack.length <= 1 && state.page === "overview") {
      crumbEl.classList.add("hidden");
      crumbEl.innerHTML = "";
    } else {
      // Build concise trail: always starts with Home, shows up to last 4 steps
      let trail = stack.length ? stack.slice() : [{ page: "overview", hash: "#/overview", snap: captureRouteSnap("overview") }];
      if (trail[0].page !== "overview") {
        trail.unshift({ page: "overview", hash: "#/overview", snap: { page: "overview" } });
      }
      if (trail.length > 5) {
        trail = [trail[0], { ellipsis: true }, ...trail.slice(-3)];
      }
      crumbEl.classList.remove("hidden");
      crumbEl.innerHTML = trail.map((item, idx) => {
        if (item.ellipsis) return `<span class="route-crumb-sep">› …</span>`;
        const isLast = idx === trail.length - 1;
        const lbl = esc(routeDisplayLabel(item.snap || item));
        const sep = idx > 0 ? `<span class="route-crumb-sep">›</span>` : "";
        if (isLast) return `${sep}<span class="route-crumb-current">${lbl}</span>`;
        const stackIdx = item.stackIdx ?? -1;
        return `${sep}<button type="button" class="route-crumb-btn" data-crumb-hash="${esc(item.hash || "#/overview")}" data-crumb-page="${esc(item.page)}" data-crumb-idx="${stackIdx}">${lbl}</button>`;
      }).join("");

      crumbEl.querySelectorAll(".route-crumb-btn").forEach(btn => {
        btn.onclick = () => {
          const targetHash = btn.dataset.crumbHash;
          const targetPage = btn.dataset.crumbPage || "overview";
          // Trim stack cleanly to clicked ancestor
          const matchIdx = state.navStack.findIndex(e => e.hash === targetHash);
          if (matchIdx >= 0) {
            const targetEntry = state.navStack[matchIdx];
            state.navStack = state.navStack.slice(0, matchIdx + 1);
            navigate(targetEntry.page, { ...(targetEntry.snap || {}), fromCrumb: true });
          } else {
            navigate(targetPage);
          }
        };
      });
    }
  }
}

function goBackRoute() {
  if (state.navStack.length > 1) {
    window.history.back();
  } else if (state.page !== "overview") {
    navigate("overview");
  }
}

window.addEventListener("popstate", (ev) => {
  const fromState = ev.state;
  if (fromState && fromState.page && PAGE_META[fromState.page]) {
    applyRouteSnap(fromState);
    const hash = buildRouteHash(fromState.page, fromState);
    const idx = state.navStack.findIndex(e => e.hash === hash);
    if (idx >= 0) state.navStack = state.navStack.slice(0, idx + 1);
    else state.navStack.push({ page: fromState.page, hash, snap: fromState });
    navigate(fromState.page, { fromHistory: true });
    return;
  }
  const parsed = parseRouteHash(window.location.hash);
  if (parsed) {
    applyRouteSnap(parsed.extra);
    navigate(parsed.page, { ...parsed.extra, fromHistory: true });
  } else {
    navigate("overview", { fromHistory: true });
  }
});

async function navigate(page, extra = {}) {
  hideTooltip();
  if (!PAGE_META[page]) page = "overview";
  state.page = page;
  if (extra.batchId) state.selectedBatchId = extra.batchId;
  if (extra.batchTab) state.batchTab = extra.batchTab;
  if ("matrixProduct" in extra) state.matrixProduct = extra.matrixProduct || "";
  if ("matrixMonth" in extra) state.matrixMonth = extra.matrixMonth || "";
  if ("matrixFocusBatchId" in extra) state.matrixFocusBatchId = extra.matrixFocusBatchId || "";
  if ("decisionsFilter" in extra) state.decisionsFilter = extra.decisionsFilter || "";
  if ("batchesView" in extra && extra.batchesView) state.batchesView = extra.batchesView;
  if ("batchesSupplier" in extra) state.batchesSupplier = extra.batchesSupplier || "";
  if ("pulseFilter" in extra) state.pulseFilter = extra.pulseFilter || "";
  if ("exceptionsView" in extra && extra.exceptionsView) state.exceptionsView = extra.exceptionsView;
  if ("exceptionsSupplier" in extra) state.exceptionsSupplier = extra.exceptionsSupplier || "";

  const snap = captureRouteSnap(page);
  const hash = buildRouteHash(page, snap);
  if (extra.fromHistory || extra.fromCrumb) {
    if (extra.fromCrumb) {
      try { history.replaceState(snap, "", hash); } catch (_) {}
    }
    if (!state.navStack.length) {
      state.navStack.push({ page, hash, snap });
    }
  } else if (extra.replace) {
    state.navStack = [{ page, hash, snap }];
    try { history.replaceState(snap, "", hash); } catch (_) {}
  } else {
    const top = state.navStack[state.navStack.length - 1];
    if (!top || top.hash !== hash) {
      state.navStack.push({ page, hash, snap });
      if (state.navStack.length > 30) state.navStack.shift();
      try { history.pushState(snap, "", hash); } catch (_) {}
    } else {
      top.snap = snap;
      try { history.replaceState(snap, "", hash); } catch (_) {}
    }
  }

  const [title, sub] = PAGE_META[page] || ["LactaOps", ""];
  document.getElementById("pageTitle").textContent = title;
  document.getElementById("pageSubtitle").textContent = sub;
  updateRouteUI();
  renderSidebar();
  if (!snap.matrixFocusBatchId && !extra.preserveScroll) {
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  const content = document.getElementById("content");
  content.classList.remove("page-anim");
  content.innerHTML = `<div class="empty-state"><div class="spinner" style="margin:0 auto 12px"></div><p>Loading ${esc(title)}...</p></div>`;
  try {
    if (page === "overview") await renderHomeHubPage(content);
    else if (page === "pulse") await renderQuickPulsePage(content);
    else if (page === "decisions") await renderDecisionsPage(content);
    else if (page === "matrix") await renderMatrixPage(content);
    else if (page === "batches") await renderBatchesPage(content);
    else if (page === "upload") await renderUploadPage(content);
    else if (page === "batch") await renderBatchDetailPage(content);
    else if (page === "exceptions") await renderExceptionsPage(content);
    else if (page === "suppliers") await renderSuppliersPage(content);
    else if (page === "reports") await renderReportsPage(content);
    else if (page === "rules") await renderRulesPage(content);
    else if (page === "auditlog") await renderAuditLogPage(content);
    else if (page === "eval") await renderEvaluationPage(content);
    void content.offsetWidth;
    content.classList.add("page-anim");
    clearTimeout(window._pageAnimTimer);
    window._pageAnimTimer = setTimeout(() => content.classList.remove("page-anim"), 420);
    animateKpis(content);
    wireTooltips(content);
  } catch (err) {
    content.innerHTML = `<div class="alert-box"><strong>Error loading page:</strong> ${esc(err.message)}</div>`;
  }
}

// ---------------- Evidence Preview Modal ----------------
async function openEvidenceModal(documentId, location = "", subtitle = "") {
  const modal = document.getElementById("evidenceModal");
  const titleEl = document.getElementById("modalTitle");
  const subEl = document.getElementById("modalSub");
  const bodyEl = document.getElementById("modalBody");
  const rawLink = document.getElementById("modalRawLink");
  rawLink.style.display = "";
  modal.classList.remove("hidden");
  titleEl.textContent = "Loading source document...";
  subEl.textContent = subtitle || location || "";
  bodyEl.innerHTML = `<div class="empty-state"><div class="spinner" style="margin:0 auto"></div></div>`;
  rawLink.href = `/api/documents/${encodeURIComponent(documentId)}/raw`;

  try {
    const data = await api(`/api/documents/${encodeURIComponent(documentId)}/preview?location=${encodeURIComponent(location)}`);
    titleEl.textContent = data.original_filename;
    subEl.textContent = `Type: ${data.document_type}  |  Method: ${data.extraction_method}  |  Conf: ${Number(data.avg_confidence || 0).toFixed(2)}  |  Ref: ${location || "file-level"}`;
    let html = `<div style="margin-bottom:10px;font-size:12px;color:var(--text-muted)">SHA-256: <code class="mono">${esc(data.file_hash)}</code> ${data.notes ? ` &nbsp;|&nbsp; ${esc(data.notes)}` : ""}</div>`;

    if (data.preview_type === "pdf") {
      let page = data.default_page || 1;
      const total = data.page_count || 1;
      html += `<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px">
        <span class="muted">PDF Page <strong>${page}</strong> / ${total}</span>
        ${total > 1 ? `<div><button class="btn btn-secondary btn-xs" id="pdfPrev">← Prev</button> <button class="btn btn-secondary btn-xs" id="pdfNext">Next →</button></div>` : ""}
      </div><img id="pdfPageImg" class="preview-img" src="/api/documents/${encodeURIComponent(documentId)}/page/${page}" alt="PDF preview" />`;
      bodyEl.innerHTML = html;
      if (total > 1) {
        bodyEl.querySelector("#pdfPrev").onclick = () => { page = Math.max(1, page - 1); bodyEl.querySelector("#pdfPageImg").src = `/api/documents/${encodeURIComponent(documentId)}/page/${page}`; };
        bodyEl.querySelector("#pdfNext").onclick = () => { page = Math.min(total, page + 1); bodyEl.querySelector("#pdfPageImg").src = `/api/documents/${encodeURIComponent(documentId)}/page/${page}`; };
      }
    } else if (data.preview_type === "image") {
      html += `<img class="preview-img" src="${esc(data.image_url)}" alt="${esc(data.original_filename)}" />
        <details style="margin-top:14px"><summary style="cursor:pointer;font-weight:600">View OCR Extracted Text</summary>
        <pre class="text-pre">${esc(data.raw_text_preview || "(No readable text detected)")}</pre></details>`;
      bodyEl.innerHTML = html;
    } else if (data.preview_type === "excel") {
      const sheets = data.sheets || [];
      const hl = data.highlight;
      const activeSheet = (hl && sheets.some(s => s.name === hl.sheet)) ? hl.sheet : (sheets[0]?.name || "");
      html += `<div class="filters-bar">
        <label class="muted"><strong>Worksheet:</strong></label>
        <select id="excelSheetSel" class="select">${sheets.map(s => `<option value="${esc(s.name)}" ${s.name === activeSheet ? "selected" : ""}>${esc(s.name)}</option>`).join("")}</select>
        ${hl ? `<span class="pill pill-FAIL">Highlighted: ${esc(hl.sheet)}!${esc(hl.cell_ref)}</span>` : ""}
      </div><div id="excelTableHost" class="table-wrap"></div>`;
      bodyEl.innerHTML = html;
      const renderSheet = (sname) => {
        const s = sheets.find(x => x.name === sname);
        if (!s || !s.rows.length) { bodyEl.querySelector("#excelTableHost").innerHTML = `<div class="empty-state">Empty worksheet.</div>`; return; }
        const isHlSheet = hl && hl.sheet === sname;
        const thead = `<tr><th>#</th>${s.columns.map(c => `<th>${esc(c)}</th>`).join("")}</tr>`;
        const tbody = s.rows.map((r, rIdx) => {
          const isHlRow = isHlSheet && hl.row === rIdx;
          return `<tr class="${isHlRow ? "excel-hl-row" : ""}"><td class="mono muted">${rIdx + 1}</td>${r.map((cell, cIdx) => `<td class="${isHlRow && hl.col === cIdx ? "excel-hl-cell" : ""}">${esc(cell)}</td>`).join("")}</tr>`;
        }).join("");
        bodyEl.querySelector("#excelTableHost").innerHTML = `<table><thead>${thead}</thead><tbody>${tbody}</tbody></table>`;
      };
      renderSheet(activeSheet);
      bodyEl.querySelector("#excelSheetSel").onchange = (e) => renderSheet(e.target.value);
    } else {
      html += `<pre class="text-pre">${esc(data.raw_text_preview || "No preview available.")}</pre>`;
      bodyEl.innerHTML = html;
    }
  } catch (err) {
    bodyEl.innerHTML = `<div class="alert-box">Could not load preview: ${esc(err.message)}</div>`;
  }
}
document.getElementById("modalCloseBtn").onclick = () => document.getElementById("evidenceModal").classList.add("hidden");
document.getElementById("modalBackdrop").onclick = () => document.getElementById("evidenceModal").classList.add("hidden");

// ---------------- Page 1: HOME — Mixed Upload Hub + Broken-Down Product Cards ----------------
async function renderHomeHubPage(root) {
  await refreshOverview();
  const batches = state.overview.batches || [];
  const totalDocs = state.overview.kpis?.total_docs || 0;
  const allDocs = (!batches.length && totalDocs > 0) ? await api("/api/documents") : [];
  const waste = batches.length ? await fetchWastage() : null;
  const wByProd = {};
  (waste?.by_product || []).forEach(wp => { wByProd[wp.product] = wp; });

  // Aggregate broken-down products discovered from uploaded mixed documents
  const prodMap = {};
  batches.forEach(b => {
    const p = b.product || "Other";
    const entry = (prodMap[p] = prodMap[p] || {
      product: p,
      batches: [],
      passed: 0,
      failed: 0,
      incomplete: 0,
      checksPassed: 0,
      checksTotal: 0,
    });
    entry.batches.push(b);
    if (b.audit_status === "PASS") entry.passed++;
    else if (b.audit_status === "FAIL") entry.failed++;
    else entry.incomplete++;
    entry.checksPassed += Number(b.pass_count || 0);
    entry.checksTotal += Number(b.pass_count || 0) + Number(b.fail_count || 0) + Number(b.missing_count || 0) + Number(b.review_count || 0);
  });
  const prodList = Object.values(prodMap).sort((a, b) => b.batches.length - a.batches.length || a.product.localeCompare(b.product));

  const canUpload = state.role === "quality";
  root.innerHTML = `
    <!-- 1. Prominent Mixed Document Upload Zone RIGHT on Home (QA Manager only) -->
    ${canUpload ? `
    <div class="home-upload-hero">
      <div class="home-upload-grid">
        <div id="homeDropzone" class="home-dropzone">
          <div style="font-size:34px;line-height:1">📂</div>
          <h2>Upload Mixed Quality Documents</h2>
          <p>Drop combined PDFs, Excel sheets, scanned images, or text logs (even multiple products &amp; batches together). We break them down automatically by product and open the analysis view.</p>
          <input type="file" id="homeFileInput" multiple accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff,.xlsx,.xlsm,.xls,.csv,.txt,.md,.log,.json,.zip" hidden />
          <div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:center">
            <button type="button" class="btn btn-primary" id="homeBrowseBtn">Choose Mixed Files</button>
            <button type="button" class="btn btn-secondary" id="homePasteBtn">Paste Text Instead</button>
          </div>
          <div id="homeFileList" class="file-list" style="justify-content:center"></div>
          <div id="homeUploadBar" style="display:none;align-items:center;gap:10px;margin-top:12px;flex-wrap:wrap;justify-content:center">
            <label class="check-row" style="font-size:12px"><input type="checkbox" id="homeResetChk" /> Replace previous data (unchecked = keep &amp; add)</label>
            <button type="button" class="btn btn-success btn-sm" id="homeStartAuditBtn">⚡ Process, Break Down &amp; Analyze</button>
          </div>
        </div>

        <div style="display:flex;flex-direction:column;justify-content:space-between;background:var(--surface-alt);border:1px solid var(--border);border-radius:14px;padding:18px 20px">
          <div>
            <div style="font-size:11px;font-weight:800;text-transform:uppercase;letter-spacing:.7px;color:var(--accent);margin-bottom:6px">How it works</div>
            <div style="display:flex;flex-direction:column;gap:10px;font-size:12.8px;color:var(--text-secondary)">
              <div><strong>1. Upload mixed data</strong> — Milk, Ghee, Curd, Paneer, lab PDFs, cold logs, all together.</div>
              <div><strong>2. Auto-break down</strong> — Splits batches, detects each product, checks every quality rule.</div>
              <div><strong>3. Open product view</strong> — Shows green/red health grid, worst supplier &amp; failed tests!</div>
            </div>
          </div>
          <div style="margin-top:14px;display:flex;flex-direction:column;gap:8px">
            <button type="button" class="btn btn-secondary btn-sm" id="homeDemoBtn">✨ Try Sample Mixed Data (36 Files)</button>
            ${prodList.length ? `<button type="button" class="btn btn-primary btn-sm" id="homeOpenAllBtn">Open All Products Analysis →</button>` : ""}
          </div>
        </div>
      </div>
    </div>
    ` : `
    <div class="info-box" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px">
      <div><strong>🔒 ${state.role === "procurement" ? "Procurement View (Restricted)" : "External Auditor View (Read-Only)"}</strong><div class="muted" style="font-size:12.2px">Only <strong>QA Manager</strong> can upload files, edit quality limits, or change review notes. You have full access to inspect all broken-down products, batch evidence, suppliers, and download reports.</div></div>
      ${prodList.length ? `<button type="button" class="btn btn-primary btn-sm" id="homeOpenAllBtn">Open All Products Analysis →</button>` : ""}
    </div>
    `}

    <!-- 2. Broken-Down Products Section (persists whenever you return Home!) -->
    <div style="display:flex;justify-content:space-between;align-items:center;margin:8px 0 12px;flex-wrap:wrap;gap:8px">
      <div>
        <h2 style="margin:0;font-size:17px;font-weight:800">${prodList.length ? `Broken-Down Products (${prodList.length})` : "No products broken down yet"}</h2>
        <div class="muted" style="font-size:12.2px">${prodList.length ? "Click any product card to open its full Batch Health Grid & Monthly Analysis" : "Upload mixed documents above or click Try Sample Mixed Data"}</div>
      </div>
      ${prodList.length ? `<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
        ${waste && waste.totals.wasted_batches > 0 ? `<span class="waste-pill waste-pill-bad">Wasted: ${esc(fmtQtyPair(waste.totals.total_wasted_liters, waste.totals.total_wasted_kg))}</span>` : waste ? `<span class="waste-pill waste-pill-ok">0 wasted</span>` : ""}
        <span class="muted" style="font-size:12px">Total: <strong>${batches.length} batches</strong></span>
      </div>` : ""}
    </div>

    ${prodList.length ? `
      <div class="prod-cards-grid">
        ${prodList.map(p => {
          const pct = p.checksTotal ? Math.round((p.checksPassed / p.checksTotal) * 1000) / 10 : 0;
          const bad = pct < 75;
          return `<div class="prod-card" data-open-prod="${esc(p.product)}">
            <div class="prod-card-top">
              <div style="display:flex;align-items:center;gap:11px">
                <div class="prod-icon-box">${productIcon(p.product)}</div>
                <div>
                  <div class="prod-card-title">${esc(p.product)}</div>
                  <div class="prod-card-sub">${p.batches.length} batch${p.batches.length === 1 ? "" : "es"} • <span class="val-pass">${p.passed} ok</span>${p.failed ? ` · <span class="val-fail">${p.failed} fail</span>` : ""}${p.incomplete ? ` · <span class="val-warn">${p.incomplete} miss</span>` : ""}</div>
                </div>
              </div>
              <div class="prod-pct" style="color:${bad ? '#dc2626' : '#10a37f'}">${pct.toFixed(0)}%</div>
            </div>
            <div class="prod-dots" title="Batch health overview">
              ${p.batches.map(b => `<span class="prod-dot prod-dot-${esc(b.audit_status)}"></span>`).join("")}
            </div>
            <div class="prod-card-foot">
              <span>${p.checksPassed}/${p.checksTotal} checks passed</span>
              ${wByProd[p.product]?.wasted_qty > 0
                ? `<span class="val-fail mono" style="font-size:11.4px">${Math.round(wByProd[p.product].wasted_qty).toLocaleString("en-IN")} ${esc(wByProd[p.product].unit)} wasted</span>`
                : `<span style="color:var(--accent)">Analyze →</span>`}
            </div>
          </div>`;
        }).join("")}
      </div>
    ` : ""}

    ${(!prodList.length && allDocs.length) ? `
      <div class="card">
        <div class="card-header">
          <div><h2 class="card-title">Uploaded Files Needing Review (${allDocs.length})</h2><span class="card-sub">We read these files, but couldn't automatically match a Batch ID — click View to inspect</span></div>
        </div>
        <div class="card-body">
          ${allDocs.map(d => `
            <div class="issue-row">
              <div>
                <div class="issue-title">${pill(d.extraction_status)} <strong>${esc(d.original_filename)}</strong></div>
                <div class="issue-desc">Detected: ${esc(d.document_type_label || d.document_type)} • Method: ${esc(d.extraction_method)} • Conf: ${Number(d.avg_confidence || 0).toFixed(2)}</div>
              </div>
              <button type="button" class="btn btn-secondary btn-xs" data-prev-home="${esc(d.document_id)}">View File</button>
            </div>
          `).join("")}
        </div>
      </div>
    ` : ""}
  `;

  // Wire Home Upload Dropzone (only when QA Manager)
  if (canUpload) {
    const dz = root.querySelector("#homeDropzone");
    const fi = root.querySelector("#homeFileInput");
    const fl = root.querySelector("#homeFileList");
    const bar = root.querySelector("#homeUploadBar");
    const paintHomeFiles = () => {
      fl.innerHTML = state.pendingFiles.map(f => `<span class="file-chip">${esc(f.name)}</span>`).join("");
      bar.style.display = state.pendingFiles.length ? "flex" : "none";
    };
    paintHomeFiles();

    root.querySelector("#homeBrowseBtn").onclick = (e) => { e.stopPropagation(); fi.click(); };
    root.querySelector("#homePasteBtn").onclick = (e) => { e.stopPropagation(); navigate("upload"); };
    dz.onclick = (e) => { if (e.target.closest("button,label,input")) return; fi.click(); };
    dz.ondragover = (e) => { e.preventDefault(); dz.classList.add("dragover"); };
    dz.ondragleave = () => dz.classList.remove("dragover");
    dz.ondrop = (e) => { e.preventDefault(); dz.classList.remove("dragover"); state.pendingFiles = [...e.dataTransfer.files]; paintHomeFiles(); };
    fi.onchange = () => { state.pendingFiles = [...fi.files]; paintHomeFiles(); };

    root.querySelector("#homeStartAuditBtn").onclick = async (e) => {
      e.stopPropagation();
      if (!state.pendingFiles.length) return;
      const fd = new FormData();
      state.pendingFiles.forEach(f => fd.append("files", f));
      fd.append("reset_existing", root.querySelector("#homeResetChk").checked ? "true" : "false");
      showLoading(`Processing ${state.pendingFiles.length} mixed file(s)…`);
      try {
        const res = await api("/api/audit/upload", { method: "POST", body: fd });
        state.pendingFiles = [];
        await refreshOverview();
        const prods = [...new Set((state.overview.batches || []).map(b => b.product).filter(Boolean))].sort();
        await finishPipelineWithSummary(
          `Broke down into ${res.totals.batches} batch(es) across ${prods.length} product(s) in ${res.elapsed_seconds}s!`,
          prods
        );
        state.matrixProduct = prods.length === 1 ? prods[0] : "";
        state.matrixMonth = "";
        state.matrixFocusBatchId = "";
        state.pulseFilter = "";
        await navigate("pulse");
      } catch (err) {
        hideLoading();
        toast("Upload failed: " + err.message, "error");
      }
    };

    root.querySelector("#homeDemoBtn").onclick = triggerDemoAudit;
  }
  const openAllBtn = root.querySelector("#homeOpenAllBtn");
  if (openAllBtn) openAllBtn.onclick = () => { state.matrixProduct = ""; state.matrixMonth = ""; navigate("matrix"); };

  root.querySelectorAll("[data-open-prod]").forEach(card => {
    card.onclick = () => {
      state.matrixProduct = card.dataset.openProd;
      state.matrixMonth = "";
      navigate("matrix");
    };
  });
  root.querySelectorAll("[data-prev-home]").forEach(btn => {
    btn.onclick = () => openEvidenceModal(btn.dataset.prevHome, "");
  });
}

// ---------------- Page 1A-Quick: Supplier Pass / Fail Quick Pulse ----------------
async function renderQuickPulsePage(root) {
  await refreshOverview();
  const batches = state.overview.batches || [];
  if (!batches.length) {
    root.innerHTML = `<div class="card"><div class="empty-state">
      <h3>No batches broken down yet</h3>
      <p>Upload mixed quality documents on Home to see every supplier's green/red batch status right away.</p>
      <button class="btn btn-primary" style="margin-top:12px" id="qpGoHome">Go to Home Upload →</button>
    </div></div>`;
    root.querySelector("#qpGoHome").onclick = () => navigate("overview");
    return;
  }

  const supMeta = {};
  (state.overview.supplier_metrics || []).forEach(m => { supMeta[m.supplier_id] = m; });
  const waste = await fetchWastage();
  const wByBatch = waste?.by_batch || {};
  const wBySup = {};
  (waste?.by_supplier || []).forEach(ws => { wBySup[ws.supplier_id] = ws; });
  const wProds = (waste?.by_product || []).filter(wp => wp.wasted_qty > 0 || wp.hold_qty > 0);
  const totalPass = batches.filter(b => b.audit_status === "PASS").length;
  const totalFail = batches.filter(b => b.audit_status === "FAIL").length;
  const totalInc = batches.filter(b => b.audit_status === "INCOMPLETE").length;
  const supKeys = [...new Set(batches.map(b => b.supplier_id || "UNASSIGNED"))].sort();

  const prodWasteStripHtml = wProds.length ? `
    <details class="waste-dropdown">
      <summary>
        <span>📦 Product Wastage Breakdown (${wProds.length} product${wProds.length === 1 ? "" : "s"} affected)</span>
        <span class="muted" style="font-size:11.5px">Click to expand ▾</span>
      </summary>
      <div class="waste-dropdown-body">
        <div class="waste-prod-strip" style="margin-bottom:0">
          ${wProds.map(wp => `
            <div class="waste-prod-card ${wp.wasted_qty > 0 ? "has-loss" : wp.hold_qty > 0 ? "has-hold" : "is-clean"}" data-qp-prod="${esc(wp.product)}">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
                <strong style="font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${productIcon(wp.product)} ${esc(wp.product)}</strong>
                <span class="mono muted" style="font-size:10.5px;white-space:nowrap;flex-shrink:0">${wp.wasted_batches}/${wp.batches_total} fail</span>
              </div>
              ${wp.wasted_qty > 0
                ? `<div class="val-fail mono" style="font-size:15px;font-weight:800;margin-top:4px">${Math.round(wp.wasted_qty).toLocaleString("en-IN")} ${esc(wp.unit)} wasted</div><div class="waste-reason-tag">${esc(wp.short_reason || "Failed check")}${wp.worst_supplier_id ? ` · ${esc(wp.worst_supplier_id)}` : ""}</div>`
                : `<div class="val-warn mono" style="font-size:14px;font-weight:800;margin-top:4px">${Math.round(wp.hold_qty).toLocaleString("en-IN")} ${esc(wp.unit)} on hold</div><div class="muted" style="font-size:11px">${esc(wp.short_reason || "Missing docs")}</div>`}
            </div>
          `).join("")}
        </div>
      </div>
    </details>` : "";

  root.innerHTML = `
    ${renderWastageHero(waste, { heading: "Total Rejected / Wasted Stock", sub: `All failed batches across ${supKeys.length} supplier(s) — liquids in L, solids in kg` })}
    ${prodWasteStripHtml}
    <div class="kpi-grid">
      <div class="kpi-card" style="cursor:pointer" data-pf=""><div class="kpi-label">Total Batches</div><div class="kpi-value">${batches.length}</div><div class="kpi-sub">${supKeys.length} supplier(s)</div></div>
      <div class="kpi-card kpi-pass" style="cursor:pointer" data-pf="PASS"><div class="kpi-label">Passed (Green)</div><div class="kpi-value val-pass">${totalPass}</div><div class="kpi-sub">${batches.length ? Math.round(totalPass * 100 / batches.length) : 0}% accepted</div></div>
      <div class="kpi-card kpi-fail" style="cursor:pointer" data-pf="FAIL"><div class="kpi-label">Failed (Red)</div><div class="kpi-value val-fail">${totalFail}</div><div class="kpi-sub">Click red tile to inspect</div></div>
      <div class="kpi-card kpi-warn" style="cursor:pointer" data-pf="INCOMPLETE"><div class="kpi-label">Missing Docs</div><div class="kpi-value val-warn">${totalInc}</div><div class="kpi-sub">Incomplete evidence</div></div>
    </div>

    <div class="card" style="margin-bottom:14px">
      <div class="card-header">
        <div>
          <h2 class="card-title">Supplier Batch Pulse — Pass or Fail</h2>
          <span class="card-sub">Click any green/red batch tile to jump straight to its full check-pill row ("bus") in Product Analysis</span>
        </div>
        <div class="seg-view" id="qpFilterSeg">
          <button type="button" data-pf="" class="${state.pulseFilter === "" ? "active" : ""}">All</button>
          <button type="button" data-pf="PASS" class="${state.pulseFilter === "PASS" ? "active" : ""}">Passed</button>
          <button type="button" data-pf="FAIL" class="${state.pulseFilter === "FAIL" ? "active" : ""}">Failed</button>
          <button type="button" data-pf="INCOMPLETE" class="${state.pulseFilter === "INCOMPLETE" ? "active" : ""}">Missing</button>
        </div>
      </div>
    </div>

    <div id="qpSupStack" class="pulse-grid"></div>

    <div style="display:flex;gap:10px;justify-content:flex-end;margin-top:16px;flex-wrap:wrap">
      <button class="btn btn-primary btn-sm" id="qpDecisions">Keep / Stop Decisions →</button>
      <button class="btn btn-secondary btn-sm" id="qpAllMatrix">Open Full Product Analysis →</button>
      <button class="btn btn-secondary btn-sm" id="qpAllBatches">Supplier Batches →</button>
      <button class="btn btn-secondary btn-sm" id="qpIssues">Open Issues →</button>
    </div>
  `;

  const paintPulse = () => {
    const pf = state.pulseFilter || "";
    const filtered = pf ? batches.filter(b => b.audit_status === pf) : batches;
    const stack = root.querySelector("#qpSupStack");
    if (!filtered.length) {
      stack.innerHTML = `<div class="card"><div class="empty-state"><h3>No ${friendlyStatus(pf).toLowerCase()} batches</h3></div></div>`;
      return;
    }
    const keys = [...new Set(filtered.map(b => b.supplier_id || "UNASSIGNED"))].sort();
    stack.innerHTML = keys.map(sid => {
      const allForSup = batches.filter(b => (b.supplier_id || "UNASSIGNED") === sid);
      const list = filtered
        .filter(b => (b.supplier_id || "UNASSIGNED") === sid)
        .sort((a, b) => (a.received_at || "").localeCompare(b.received_at || "") || a.batch_id.localeCompare(b.batch_id));
      const pC = allForSup.filter(x => x.audit_status === "PASS").length;
      const fC = allForSup.filter(x => x.audit_status === "FAIL").length;
      const mC = allForSup.filter(x => x.audit_status === "INCOMPLETE").length;
      const pct = allForSup.length ? Math.round((pC / allForSup.length) * 100) : 0;
      const cardCls = fC > 0 ? "ps-bad" : mC > 0 ? "ps-warn" : "ps-good";
      const badgeCls = fC > 0 ? "sup-badge-fail" : mC > 0 ? "sup-badge-warn" : "sup-badge-pass";
      const sName = supMeta[sid]?.supplier_name || (sid === "UNASSIGNED" ? "No Supplier ID Linked" : sid);

      const tiles = list.map((b, i) => {
        const badge = b.audit_status === "PASS" ? "PASS ✓" : b.audit_status === "FAIL" ? "FAIL ✕" : "MISS !";
        const dtShort = (b.received_at || "").slice(5) || "—";
        const issueHint = b.fail_count ? `${b.fail_count} failed` : b.missing_count ? `${b.missing_count} missing` : `All ${b.pass_count} ok`;
        const wb = wByBatch[b.batch_id];
        const lossLine = b.audit_status === "FAIL" && wb
          ? `<span class="pulse-tile-loss">Wasted ${fmtBatchQty(wb)}</span>${wb.short_reason ? `<div class="pulse-tile-why" title="${esc(wb.short_reason)}">${esc(wb.short_reason)}</div>` : ""}`
          : b.audit_status === "INCOMPLETE" && wb
            ? `<span class="pulse-tile-loss">Hold ${fmtBatchQty(wb)}</span>${wb.short_reason ? `<div class="pulse-tile-why">${esc(wb.short_reason)}</div>` : ""}`
            : "";
        const tip = `<b>${esc(b.batch_id)}</b> (${friendlyStatus(b.audit_status)})<br/>${esc(b.product)} • ${esc(sid)}${wb ? `<br/>Qty: <b>${fmtBatchQty(wb)}</b>${wb.short_reason ? `<br/>Why: <b>${esc(wb.short_reason)}</b>` : ""}` : ""}<br/>Date: ${esc(b.received_at || "—")} • Score: <b>${Number(b.score || 0).toFixed(1)}</b>`;
        return `<button type="button" class="pulse-tile pt-${esc(b.audit_status)}" style="animation-delay:${Math.min(360, i * 35)}ms" data-pulse-bid="${esc(b.batch_id)}" data-pulse-prod="${esc(b.product || "")}" data-pulse-month="${esc((b.received_at || "").slice(0, 7))}" data-tip="${tip}">
          <div class="pulse-tile-top">
            <span class="pulse-tile-id">${esc(b.batch_id.replace("BG-2026-", "#"))}</span>
            <span class="pulse-tile-badge">${badge}</span>
          </div>
          <div class="pulse-tile-sub">${productIcon(b.product)} ${esc(b.product)}</div>
          <div class="pulse-tile-meta">${esc(dtShort)} · ${esc(issueHint)}</div>
          ${lossLine}
        </button>`;
      }).join("");

      return `<div class="pulse-sup-card ${cardCls}">
        <div class="pulse-sup-head">
          <div class="group-head-left">
            <span class="sup-badge ${badgeCls}">${esc(sid)}</span>
            <span class="group-title">${esc(sName)}</span>
          </div>
          <div class="group-head-right">
            ${wBySup[sid]?.wasted_batches > 0 ? `<span class="waste-pill waste-pill-bad">Wasted ${esc(fmtSupWastedQty(wBySup[sid]))}</span>` : ""}
            ${wBySup[sid]?.hold_batches > 0 ? `<span class="waste-pill waste-pill-hold">Hold ${esc(fmtSupHoldQty(wBySup[sid]))}</span>` : ""}
            <span class="group-chip group-chip-pass">${pC} passed</span>
            ${fC ? `<span class="group-chip group-chip-fail">${fC} failed</span>` : ""}
            ${mC ? `<span class="group-chip group-chip-warn">${mC} missing</span>` : ""}
            <span class="group-chip" style="color:${pct >= 75 ? 'var(--pass)' : 'var(--fail)'}">${pct}% healthy</span>
            <button type="button" class="btn btn-secondary btn-xs" data-sup-jump="${esc(sid)}">Batches →</button>
          </div>
        </div>
        <div class="pulse-tiles">${tiles}</div>
      </div>`;
    }).join("");

    stack.querySelectorAll("[data-pulse-bid]").forEach(btn => {
      btn.onclick = () => {
        state.matrixProduct = btn.dataset.pulseProd || "";
        state.matrixMonth = btn.dataset.pulseMonth || "";
        state.matrixFocusBatchId = btn.dataset.pulseBid;
        state.matrixView = "grid";
        navigate("matrix");
      };
    });
    stack.querySelectorAll("[data-sup-jump]").forEach(btn => {
      btn.onclick = () => {
        state.batchesSupplier = btn.dataset.supJump === "UNASSIGNED" ? "UNASSIGNED" : btn.dataset.supJump;
        state.batchesView = "supplier";
        navigate("batches");
      };
    });
    wireTooltips(stack);
  };

  paintPulse();
  wireWastageRateButtons(root, () => renderQuickPulsePage(root));
  root.querySelectorAll("[data-qp-prod]").forEach(el => {
    el.onclick = () => {
      state.matrixProduct = el.dataset.qpProd || "";
      state.matrixMonth = "";
      state.matrixFocusBatchId = "";
      navigate("matrix");
    };
  });
  root.querySelectorAll("[data-pf]").forEach(el => {
    el.onclick = () => {
      state.pulseFilter = el.dataset.pf;
      root.querySelectorAll("#qpFilterSeg button").forEach(b => b.classList.toggle("active", b.dataset.pf === state.pulseFilter));
      paintPulse();
    };
  });
  root.querySelector("#qpDecisions").onclick = () => navigate("decisions");
  root.querySelector("#qpAllMatrix").onclick = () => { state.matrixProduct = ""; state.matrixMonth = ""; state.matrixFocusBatchId = ""; navigate("matrix"); };
  root.querySelector("#qpAllBatches").onclick = () => { state.batchesSupplier = ""; navigate("batches"); };
  root.querySelector("#qpIssues").onclick = () => navigate("exceptions");
}

// ---------------- Flagship Page: Supplier Keep / Watch / Stop Decisions ----------------
async function renderDecisionsPage(root) {
  const data = await api("/api/decisions");
  const sups = data.suppliers || [];
  if (!sups.length) {
    root.innerHTML = `<div class="card"><div class="empty-state">
      <h3>No supplier decisions yet</h3>
      <p>Upload mixed quality documents on Home so LactaOps can explain failures, check repeat history, and recommend which suppliers to keep or stop.</p>
      <button class="btn btn-primary" style="margin-top:12px" id="decGoHome">Go to Home Upload →</button>
    </div></div>`;
    root.querySelector("#decGoHome").onclick = () => navigate("overview");
    return;
  }
  const s = data.summary;
  const waste = await fetchWastage();
  const wBySup = {};
  (waste?.by_supplier || []).forEach(ws => { wBySup[ws.supplier_id] = ws; });

  root.innerHTML = `
    <div class="dec-hero">
      <div>
        <div class="dec-hero-title">Executive Procurement &amp; QA Recommendation</div>
        <div class="dec-hero-text">${esc(data.recommendation_text)}</div>
        ${waste && (waste.totals.wasted_batches > 0 || waste.totals.hold_batches > 0) ? `<div class="waste-chip-row">
          ${waste.totals.wasted_batches > 0 ? `<span class="waste-pill waste-pill-bad">Total Wasted: ${esc(fmtQtyPair(waste.totals.total_wasted_liters, waste.totals.total_wasted_kg))}</span>` : ""}
          ${waste.totals.hold_batches > 0 ? `<span class="waste-pill waste-pill-hold">On Hold: ${esc(fmtQtyPair(waste.totals.total_hold_liters, waste.totals.total_hold_kg))}</span>` : ""}
          <button type="button" class="btn btn-secondary btn-xs" data-open-waste-rates="1">Batch Sizes</button>
        </div>` : ""}
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <button type="button" class="btn btn-primary btn-sm" id="decAskAiBtn">Ask AI to Explain →</button>
        <a class="btn btn-secondary btn-sm" href="/api/export/all-findings.csv">Export Proof CSV</a>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="kpi-card" style="cursor:pointer" data-df=""><div class="kpi-label">All Suppliers</div><div class="kpi-value">${s.total_suppliers}</div><div class="kpi-sub">Evaluated with proof</div></div>
      <div class="kpi-card kpi-fail" style="cursor:pointer" data-df="STOP"><div class="kpi-label">Stop Taking</div><div class="kpi-value val-fail">${s.stop_count}</div><div class="kpi-sub">Safety / repeat failures</div></div>
      <div class="kpi-card kpi-warn" style="cursor:pointer" data-df="WATCH"><div class="kpi-label">Watch / Hold</div><div class="kpi-value val-warn">${s.watch_count}</div><div class="kpi-sub">Monitor closely</div></div>
      <div class="kpi-card kpi-pass" style="cursor:pointer" data-df="KEEP"><div class="kpi-label">Keep Approved</div><div class="kpi-value val-pass">${s.keep_count}</div><div class="kpi-sub">Safe to scale volume</div></div>
    </div>

    <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px;flex-wrap:wrap">
      <div class="seg-view" id="decFilterSeg">
        <button type="button" data-df="" class="${state.decisionsFilter === "" ? "active" : ""}">All (${s.total_suppliers})</button>
        <button type="button" data-df="STOP" class="${state.decisionsFilter === "STOP" ? "active" : ""}">Stop (${s.stop_count})</button>
        <button type="button" data-df="WATCH" class="${state.decisionsFilter === "WATCH" ? "active" : ""}">Watch (${s.watch_count})</button>
        <button type="button" data-df="KEEP" class="${state.decisionsFilter === "KEEP" ? "active" : ""}">Keep (${s.keep_count})</button>
      </div>
      <span class="muted" style="font-size:12px">Click any timeline chip to open that batch, or expand proofs to inspect exact source files</span>
    </div>

    <div id="decStack" class="dec-stack"></div>
  `;

  const paintDec = () => {
    const df = state.decisionsFilter || "";
    const list = df ? sups.filter(x => x.decision === df) : sups;
    const stack = root.querySelector("#decStack");
    if (!list.length) {
      stack.innerHTML = `<div class="card"><div class="empty-state"><h3>No suppliers in "${esc(df)}" category</h3></div></div>`;
      return;
    }

    stack.innerHTML = list.map(sup => {
      const vpLabel = sup.decision === "STOP" ? "🛑 STOP TAKING" : sup.decision === "WATCH" ? "⚠️ WATCH & AUDIT" : "✅ KEEP APPROVED";
      const openProofs = ""; // Kept collapsed by default for a clean scannable view — click to expand!
      const tlHtml = sup.timeline.map(t => {
        const mark = t.status === "PASS" ? "✓" : t.status === "FAIL" ? "✕" : "!";
        return `<button type="button" class="dec-tl-chip tl-${esc(t.status)}" data-open-batch="${esc(t.batch_id)}" data-tip="<b>${esc(t.batch_id)}</b> (${esc(t.date)})<br/>${esc(t.product)} · ${friendlyStatus(t.status)}<br/>Score: ${t.score}/100 · ${t.issue_count} issue(s)">${esc(t.batch_id.replace("BG-2026-", "#"))} ${mark}</button>`;
      }).join('<span class="muted" style="font-size:11px">→</span>');

      const repeatBadges = (sup.repeat_categories || []).map(r =>
        `<span class="group-chip group-chip-fail" style="margin-top:6px;display:inline-block">Repeated ${r.batch_count}×: ${esc(r.category)}</span>`
      ).join(" ");

      const proofsHtml = sup.proofs.length ? `
        <details class="dec-proofs" ${openProofs}>
          <summary>
            <span>📎 Evidence &amp; Proofs (${sup.proofs.length} failing / missing item(s))</span>
            <span class="muted" style="font-size:11px">Click to expand / collapse ▾</span>
          </summary>
          <div class="table-wrap"><table>
            <thead><tr><th>Batch</th><th>Problem</th><th>Status</th><th>Expected → Found</th><th>Source File &amp; Location</th><th style="text-align:right">Proof</th></tr></thead>
            <tbody>${sup.proofs.map(p => `<tr>
              <td class="mono"><strong style="cursor:pointer;color:var(--accent)" data-open-batch="${esc(p.batch_id)}">${esc(p.batch_id)}</strong></td>
              <td><strong>${esc(p.rule_name)}</strong><div class="muted mono" style="font-size:10.8px">${esc(p.rule_id)}</div></td>
              <td>${friendlyPill(p.status)}</td>
              <td class="mono" style="font-size:11.5px"><span class="muted">${esc(p.expected)}</span><br/><strong class="${p.status === 'FAIL' ? 'val-fail' : 'val-warn'}">${esc(p.found || "Missing")}</strong></td>
              <td class="mono" style="font-size:11.2px">${esc(p.source_filename || "—")}<div class="muted">${esc(p.source_location || "")}</div></td>
              <td style="text-align:right">${p.document_id ? `<button type="button" class="btn btn-secondary btn-xs" data-ev="${esc(p.document_id)}" data-loc="${esc(p.source_location || "")}">View Proof</button>` : `<span class="muted" style="font-size:11px">Missing doc</span>`}</td>
            </tr>`).join("")}</tbody>
          </table></div>
        </details>
      ` : `<div class="dec-panel" style="border-color:rgba(34,197,94,0.35);color:var(--pass);font-weight:700;font-size:12.5px">✓ Zero failing or missing proofs across all ${sup.batches_total} batch(es).</div>`;

      return `<div class="dec-card verdict-${esc(sup.decision)}">
        <div class="dec-head">
          <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">
            <span class="dec-verdict-pill vp-${esc(sup.decision)}">${vpLabel}</span>
            <div>
              <div style="font-weight:800;font-size:15.5px">${esc(sup.supplier_id)} — ${esc(sup.supplier_name)}</div>
              <div class="muted" style="font-size:12px">${sup.batches_passed}/${sup.batches_total} batches passed (${sup.pass_rate}%) · ${sup.batches_failed} failed · ${sup.batches_incomplete} missing docs</div>
              ${wBySup[sup.supplier_id] && (wBySup[sup.supplier_id].wasted_batches > 0 || wBySup[sup.supplier_id].hold_batches > 0) ? `
                <div class="waste-chip-row" style="margin-top:5px">
                  ${wBySup[sup.supplier_id].wasted_batches > 0 ? `<span class="waste-pill waste-pill-bad">Wasted ${esc(fmtSupWastedQty(wBySup[sup.supplier_id]))}</span>` : ""}
                  ${wBySup[sup.supplier_id].hold_batches > 0 ? `<span class="waste-pill waste-pill-hold">Hold ${esc(fmtSupHoldQty(wBySup[sup.supplier_id]))}</span>` : ""}
                  ${wBySup[sup.supplier_id].short_reason ? `<span class="waste-reason-tag">Why: ${esc(wBySup[sup.supplier_id].short_reason)}</span>` : ""}
                </div>` : ""}
            </div>
          </div>
          <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">
            ${renderRadialGauge(sup.score)}
            <div style="display:flex;flex-direction:column;gap:6px">
              <a class="btn btn-primary btn-xs" href="/api/suppliers/${encodeURIComponent(sup.supplier_id)}/report.pdf">Supplier Proof PDF</a>
              <button type="button" class="btn btn-secondary btn-xs" data-dec-ask="${esc(sup.supplier_id)}">Ask AI About ${esc(sup.supplier_id)}</button>
            </div>
          </div>
        </div>
        <div class="dec-body">
          <details class="waste-dropdown" style="margin-bottom:0">
            <summary>
              <span>Why &amp; Action Plan (${sup.happened_previously ? "Repeat offender" : sup.batches_failed ? "Check history" : "Clean"})</span>
              <span class="muted" style="font-size:11px">Click to expand ▾</span>
            </summary>
            <div class="waste-dropdown-body">
              <div class="dec-grid">
                <div class="dec-panel">
                  <h4>Why This Happened &amp; Repeat History</h4>
                  <div style="font-size:12.6px;font-weight:700;margin-bottom:6px;color:${sup.happened_previously ? 'var(--fail)' : sup.batches_failed ? 'var(--warn)' : 'var(--pass)'}">
                    Repeated? ${esc(sup.history_verdict)}
                  </div>
                  <ul class="dec-list">${sup.why_reasons.map(w => `<li>${esc(w)}</li>`).join("")}</ul>
                  ${repeatBadges ? `<div style="margin-top:8px">${repeatBadges}</div>` : ""}
                  <div class="dec-timeline">${tlHtml}</div>
                </div>
                <div class="dec-panel">
                  <h4>Action Plan</h4>
                  <ul class="dec-list">${sup.actions.map(a => `<li>${esc(a)}</li>`).join("")}</ul>
                </div>
              </div>
            </div>
          </details>
          ${proofsHtml}
        </div>
      </div>`;
    }).join("");

    stack.querySelectorAll("[data-open-batch]").forEach(el => {
      el.onclick = () => navigate("batch", { batchId: el.dataset.openBatch, batchTab: "findings" });
    });
    stack.querySelectorAll("[data-ev]").forEach(btn => {
      btn.onclick = () => openEvidenceModal(btn.dataset.ev, btn.dataset.loc);
    });
    stack.querySelectorAll("[data-dec-ask]").forEach(btn => {
      btn.onclick = () => openChatAndAsk(`Should we keep or stop ${btn.dataset.decAsk}? Show why and if it happened previously.`);
    });
    wireTooltips(stack);
  };

  paintDec();
  wireWastageRateButtons(root, () => renderDecisionsPage(root));
  root.querySelector("#decAskAiBtn").onclick = () => openChatAndAsk("Which suppliers should we keep and which should we stop taking? Explain with proofs.");
  root.querySelectorAll("[data-df]").forEach(el => {
    el.onclick = () => {
      state.decisionsFilter = el.dataset.df;
      root.querySelectorAll("#decFilterSeg button").forEach(b => b.classList.toggle("active", b.dataset.df === state.decisionsFilter));
      paintDec();
    };
  });
}

// ---------------- Page 1B: Reference-Inspired Product Analysis Matrix ----------------
function renderPassRateTrendChart(points) {
  if (!points.length) return `<div class="empty-state" style="padding:20px">No batches match this filter.</div>`;
  const w = 620, h = 235, padL = 44, padR = 28, padT = 24, padB = 42;
  const plotW = w - padL - padR, plotH = h - padT - padB;
  const xAt = (i) => points.length === 1 ? padL + plotW / 2 : padL + (i / (points.length - 1)) * plotW;
  const yAt = (v) => padT + plotH - (Math.max(0, Math.min(100, v)) / 100) * plotH;

  let grid = "";
  [0, 20, 40, 60, 80, 100].forEach(gv => {
    const gy = yAt(gv);
    grid += `<line x1="${padL}" y1="${gy}" x2="${w - padR}" y2="${gy}" stroke="var(--grid-line)" stroke-dasharray="3,4"/>`;
    grid += `<text x="${padL - 8}" y="${gy + 4}" text-anchor="end" font-size="10.5" fill="var(--text-muted)">${gv}%</text>`;
  });

  const targetY = yAt(75);
  const dangerZone = `<rect x="${padL}" y="${targetY}" width="${plotW}" height="${Math.max(0, padT + plotH - targetY)}" fill="#dc2626" opacity="0.038" />`;
  const targetLine = `<line x1="${padL}" y1="${targetY}" x2="${w - padR}" y2="${targetY}" stroke="#64748b" stroke-dasharray="5,5" stroke-width="1.3" opacity="0.85"/>
    <rect x="${w - padR - 56}" y="${targetY - 17}" width="56" height="15" rx="7" fill="var(--surface-hover)" stroke="var(--border)" />
    <text x="${w - padR - 28}" y="${targetY - 6}" text-anchor="middle" font-size="9.2" fill="var(--text-muted)" font-weight="700">75% line</text>`;

  const coords = points.map((p, i) => [xAt(i), yAt(p.pct)]);
  const linePath = _smoothSvgPath(coords);
  const areaPath = `${linePath} L ${coords[coords.length - 1][0].toFixed(1)} ${(padT + plotH).toFixed(1)} L ${coords[0][0].toFixed(1)} ${(padT + plotH).toFixed(1)} Z`;
  const stepSkip = Math.max(1, Math.ceil(points.length / 8));

  const dots = points.map((p, i) => {
    const col = p.pct < 75 ? "#dc2626" : "#2563eb";
    const showLbl = i === 0 || i === points.length - 1 || i % stepSkip === 0;
    return `<g style="cursor:pointer" data-open-batch="${esc(p.batch_id)}" data-tip="<b>${esc(p.batch_id)}</b> (${esc(p.date)})<br/>Pass rate: <b>${p.pct}%</b> (${p.passed}/${p.total} checks)<br/>Supplier: ${esc(p.supplier_id)}">
      <circle cx="${coords[i][0]}" cy="${coords[i][1]}" r="13" fill="transparent" />
      <circle class="chart-dot-pop" style="animation-delay:${Math.min(500, i * 35)}ms" cx="${coords[i][0]}" cy="${coords[i][1]}" r="4.8" fill="${col}" stroke="var(--surface)" stroke-width="2" />
      ${showLbl ? `<text x="${coords[i][0]}" y="${padT + plotH + 17}" text-anchor="middle" font-size="9.8" fill="var(--text-muted)" font-weight="600">${esc(p.label)}</text>` : ""}
    </g>`;
  }).join("");

  const last = points[points.length - 1];
  const lx = coords[coords.length - 1][0], ly = Math.max(18, coords[coords.length - 1][1] - 18);
  const lCol = last.pct < 75 ? "#dc2626" : "#2563eb";
  const lastLabel = `<g class="chart-dot-pop" style="animation-delay:480ms">
    <rect x="${lx - 22}" y="${ly - 11}" width="44" height="17" rx="8" fill="${lCol}" />
    <text x="${lx}" y="${ly + 1}" text-anchor="middle" font-size="10" font-weight="800" fill="#fff">${last.pct}%</text>
  </g>`;

  return `<svg class="chart-svg" viewBox="0 0 ${w} ${h}">
    <defs><linearGradient id="refAreaGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#2563eb" stop-opacity="0.28"/><stop offset="100%" stop-color="#2563eb" stop-opacity="0.01"/></linearGradient></defs>
    ${dangerZone}${grid}${targetLine}
    <path class="chart-area-fade" d="${areaPath}" fill="url(#refAreaGrad)" />
    <path class="chart-line-draw" d="${linePath}" fill="none" stroke="#2563eb" stroke-width="2.7" stroke-linejoin="round" stroke-linecap="round" />
    ${dots}${lastLabel}
  </svg>`;
}

function renderHorizontalBars(items, mode) {
  if (!items.length) return `<div class="empty-state" style="padding:18px">No data yet.</div>`;
  return `<div class="hbar-list">${items.map((it, idx) => {
    const label = mode === "suppliers" ? `${it.supplier_id}` : it.name;
    const isBad = it.pct < 75;
    const tip = mode === "suppliers"
      ? `<b>${esc(it.supplier_id)} — ${esc(it.supplier_name)}</b><br/>Pass Rate: <b>${it.pct}%</b> (${it.passed}/${it.total} checks)<br/>Batches: ${it.batches_total} (${it.batches_failed} failed)`
      : `<b>${esc(it.name)}</b><br/>Pass Rate: <b>${it.pct}%</b> (${it.passed}/${it.total} checks)`;
    return `<div class="hbar-row" data-tip="${tip}" ${mode === "suppliers" ? `data-go-page="suppliers"` : `data-go-page="rules"`}>
      <div class="hbar-name" title="${esc(label)}">${esc(label)}</div>
      <div class="hbar-track"><div class="hbar-marker-75"></div><div class="hbar-fill ${isBad ? "is-bad" : "is-good"}" style="width:${Math.max(4, it.pct)}%;animation-delay:${Math.min(350, idx * 40)}ms"></div></div>
      <div class="hbar-meta"><div class="hbar-pct">${it.pct.toFixed(1)}%</div><div class="hbar-frac">${it.passed}/${it.total}</div></div>
    </div>`;
  }).join("")}</div>`;
}

async function renderMatrixPage(root) {
  await refreshOverview();
  if (!state.overview.batches.length) {
    root.innerHTML = `<div class="card"><div class="empty-state">
      <h3>Welcome to LactaOps</h3>
      <p>Upload your milk quality reports (PDF, photo, or Excel) to check them automatically — or try the built-in sample data.</p>
      <div style="display:flex;gap:10px;justify-content:center;margin-top:16px">
        <button class="btn btn-primary" id="emptyDemoBtn">Try Sample Data (36 Files)</button>
        <button class="btn btn-secondary" id="emptyUploadBtn">Upload My Files</button>
      </div>
    </div></div>`;
    root.querySelector("#emptyDemoBtn").onclick = triggerDemoAudit;
    root.querySelector("#emptyUploadBtn").onclick = () => navigate("upload");
    return;
  }

  // Auto-select a Milk product by default (never land on "All Products" unless user picks it explicitly)
  const availProds = [...new Set((state.overview.batches || []).map(b => b.product).filter(Boolean))].sort();
  if ((!state.matrixProduct || !availProds.includes(state.matrixProduct)) && !state.matrixAllExplicit && availProds.length) {
    const milkPick =
      availProds.find(p => p === "Fresh Whole Milk") ||
      availProds.find(p => p.toLowerCase().includes("milk")) ||
      availProds[0];
    state.matrixProduct = milkPick;
  }

  const params = new URLSearchParams();
  if (state.matrixProduct) params.set("product", state.matrixProduct);
  if (state.matrixMonth) params.set("month", state.matrixMonth);
  const [mx, waste] = await Promise.all([
    api(`/api/matrix?${params.toString()}`),
    fetchWastage({ product: state.matrixProduct, month: state.matrixMonth }),
  ]);
  const mxSupWaste = (waste?.by_supplier || []).filter(ws => ws.wasted_batches > 0 || ws.hold_batches > 0);
  const mxMonthLbl = state.matrixMonth ? ((mx.available_months || []).find(m => m.value === state.matrixMonth)?.label || state.matrixMonth) : "";
  const mxFilterLbl = [state.matrixProduct || "All Products", mxMonthLbl].filter(Boolean).join(" · ");
  const mxHeroOpts = state.matrixProduct
    ? {
        heading: `Rejected Stock — ${state.matrixProduct}`,
        label: state.matrixProduct,
        sub: `Showing ${state.matrixProduct} only${mxMonthLbl ? ` (${mxMonthLbl})` : " (all months)"} — ${waste?.totals?.wasted_batches || 0} rejected batch(es)`,
      }
    : {
        heading: mxMonthLbl ? `Total Rejected Stock — ${mxMonthLbl}` : "Total Rejected / Wasted Stock",
        sub: mxMonthLbl
          ? `All failed batches in ${mxMonthLbl} (liquids in L · solids in kg)`
          : `All failed batches across all products (liquids in L · solids in kg)`,
      };
  const k = mx.kpis;
  const cols = mx.columns || [];
  const rows = mx.matrix_rows || [];
  const colTotals = mx.column_totals || {};

  // Build Enterprise Compact QA Matrix (clean rows, quiet status dots, popping failure markers, bold score)
  const gridHtml = rows.length ? `
    <div class="qa-matrix-wrap">
      <table class="qa-matrix">
        <thead>
          <tr>
            <th class="row-hdr">Batch</th>
            ${cols.map(c => `<th>${esc(c.short)}</th>`).join("")}
            <th class="score-hdr">Score</th>
          </tr>
        </thead>
        <tbody>
          ${rows.map(r => {
            const pct = r.row_total ? Math.round((r.row_passed / r.row_total) * 100) : 0;
            const barCol = r.audit_status === "FAIL" ? "#dc2626" : r.audit_status === "INCOMPLETE" ? "#d97706" : "#16a34a";
            const scoreCol = r.audit_status === "FAIL" ? "var(--fail)" : r.audit_status === "INCOMPLETE" ? "var(--warn)" : "var(--pass)";
            const rowCls = [
              r.audit_status === "FAIL" ? "row-has-fail" : "",
              state.matrixFocusBatchId === r.batch_id ? "mx-row-focus" : "",
            ].filter(Boolean).join(" ");
            return `<tr id="mxrow-${esc(r.batch_id)}" class="${rowCls}">
              <td class="qa-batch-cell">
                <button type="button" class="qa-batch-btn" data-open-batch="${esc(r.batch_id)}" data-tip="<b>${esc(r.batch_id)}</b> · ${friendlyStatus(r.audit_status)}<br/>${esc(r.product)} • ${esc(r.supplier_id)}<br/>Score: <b>${r.score}/100</b> (${r.row_passed}/${r.row_total} checks)<br/><span style='opacity:.8'>Click to open full investigation</span>">
                  <span class="qa-batch-top">
                    <span class="qa-batch-id">${esc(r.batch_id.replace("BG-2026-", "#"))}</span>
                    <span class="qa-batch-date">${esc(r.date_short)}</span>
                  </span>
                  <span class="qa-batch-sub"><span class="qa-sup-tag">${esc(r.supplier_id)}</span> · ${esc(r.product.split(" ")[0])}</span>
                </button>
              </td>
              ${cols.map(c => {
                const cell = r.cells[c.key] || { status: "NA", short: c.short, name: c.name, detail: "Not recorded" };
                const canProof = cell.status !== "NA" && cell.document_id;
                const actionAttr = cell.status === "NA"
                  ? "disabled"
                  : (cell.status !== "PASS" && canProof)
                    ? `data-ev="${esc(cell.document_id)}" data-loc="${esc(cell.source_location || "")}" data-sub="${esc(r.batch_id + ' · ' + cell.name + ' (' + friendlyStatus(cell.status) + ')')}"`
                    : `data-open-batch="${esc(r.batch_id)}"`;
                const clickHint = cell.status === "NA" ? "" : (cell.status !== "PASS" && canProof ? "Click to open source proof" : "Click to open batch details");
                const tip = cell.status === "NA"
                  ? `<b>${esc(r.batch_id)} · ${esc(cell.name)}</b><br/>Not applicable / not recorded`
                  : `<b>${esc(r.batch_id)} · ${esc(cell.name)} (${friendlyStatus(cell.status)})</b><br/>Found: <b>${esc(cell.found)}</b>${cell.expected ? `<br/>Expected: ${esc(cell.expected)}` : ""}<br/><span style='opacity:.8'>${clickHint}</span>`;
                let glyph = `<span class="qa-ind-na">—</span>`;
                if (cell.status === "PASS") glyph = `<span class="qa-dot-pass"></span>`;
                else if (cell.status === "FAIL") glyph = `<span class="qa-ind-fail">✕</span>`;
                else if (cell.status === "MISSING") glyph = `<span class="qa-ind-missing">!</span>`;
                else if (cell.status === "REVIEW") glyph = `<span class="qa-ind-review">?</span>`;
                return `<td><button type="button" class="qa-dot-btn" ${actionAttr} data-tip="${tip}" aria-label="${esc(r.batch_id + ' ' + cell.name + ' ' + cell.status)}">${glyph}</button></td>`;
              }).join("")}
              <td class="qa-score-cell">
                <div class="qa-score-wrap">
                  <span class="qa-micro-bar"><span class="qa-micro-fill" style="width:${pct}%;background:${barCol}"></span></span>
                  <span class="qa-score-txt" style="color:${scoreCol}">${r.row_passed}/${r.row_total}</span>
                </div>
              </td>
            </tr>`;
          }).join("")}
        </tbody>
        <tfoot>
          <tr>
            <td class="row-ftr">Pass Rate</td>
            ${cols.map(c => {
              const ct = colTotals[c.key] || { passed: 0, total: 0 };
              const cPct = ct.total ? ct.passed / ct.total : 1;
              const colStyle = cPct < 0.75 ? "color:var(--fail)" : cPct < 1 ? "color:var(--warn)" : "";
              return `<td style="${colStyle}">${ct.passed}/${ct.total}</td>`;
            }).join("")}
            <td class="score-ftr">${k.checks_passed}/${k.checks_total}</td>
          </tr>
        </tfoot>
      </table>
    </div>
    <div class="mx-legend" style="margin-top:10px">
      <span><span class="qa-dot-pass" style="display:inline-block;vertical-align:middle;margin-right:6px"></span>Passed</span>
      <span><span class="qa-ind-fail" style="width:15px;height:15px;font-size:9px;margin-right:5px">✕</span>Failed <span class="muted">(click for proof)</span></span>
      <span><span class="qa-ind-missing" style="width:15px;height:15px;font-size:9.5px;margin-right:5px">!</span>Missing</span>
      <span><span class="qa-ind-review" style="width:15px;height:15px;font-size:9.5px;margin-right:5px">?</span>Review</span>
      <span><span class="qa-ind-na" style="margin-right:5px">—</span>N/A for product</span>
    </div>
  ` : `<div class="empty-state" style="padding:28px">No batches found for this product &amp; month.</div>`;

  // Alternate "Batch Pills" view (big clickable colored batch buttons grouped by month!)
  const byMonth = {};
  rows.forEach(r => {
    const mk = r.month || "Other";
    (byMonth[mk] = byMonth[mk] || []).push(r);
  });
  const pillsHtml = rows.length ? Object.keys(byMonth).sort().map(mk => {
    const mLabel = (mx.available_months.find(m => m.value === mk) || {}).label || mk;
    const list = byMonth[mk];
    const clean = list.filter(x => x.audit_status === "PASS").length;
    return `<div style="margin-bottom:14px">
      <div style="font-size:12px;font-weight:700;color:var(--text-muted);margin-bottom:6px">${esc(mLabel)} — <span class="val-pass">${clean}/${list.length} healthy</span></div>
      <div class="batch-pills-grid">
        ${list.map(r => `
          <button class="batch-big-pill mx-${esc(r.audit_status)}" data-open-batch="${esc(r.batch_id)}" data-tip="<b>${esc(r.batch_id)}</b> (${esc(r.date)})<br/>${esc(r.product)} • ${esc(r.supplier_id)}<br/>Checks passed: <b>${r.row_passed}/${r.row_total}</b><br/>Click to inspect details">
            <strong>${esc(r.batch_id)}</strong>
            <span>${esc(r.supplier_id)} • ${r.row_passed}/${r.row_total} ok</span>
          </button>
        `).join("")}
      </div>
    </div>`;
  }).join("") : `<div class="empty-state" style="padding:28px">No batches match this filter.</div>`;

  // Combine failing tests & bad suppliers below 75% (like "Subjects Below 75%" in Image 2!)
  const alertBars = [
    ...mx.below_75_suppliers.map(s => ({ ...s, label: `Supplier ${s.supplier_id}`, type: "supplier" })),
    ...mx.below_75_tests.map(t => ({ ...t, label: t.name, type: "test" })),
  ].sort((a, b) => a.pct - b.pct);

  root.innerHTML = `
    <!-- Top Compact Stat Strip (matches reference Image 1!) -->
    <div class="top-stat-strip">
      <div class="ts-card">
        <div class="ts-val" style="color:${k.overall_pass_rate < 75 ? '#dc2626' : '#2563eb'}">${k.overall_pass_rate}%</div>
        <div class="ts-bar"><div class="ts-bar-fill" style="width:${k.overall_pass_rate}%;background:${k.overall_pass_rate < 75 ? '#dc2626' : '#2563eb'}"></div></div>
        <div class="ts-lbl">${k.checks_passed} / ${k.checks_total} checks passed</div>
      </div>
      <div class="ts-card">
        <div class="ts-val">${k.batches_clean}<span class="ts-sub-inline">/${k.batches_total} clean</span></div>
        <div class="ts-lbl" style="margin-top:10px">${k.batches_failed} batch(es) failed</div>
      </div>
      <div class="ts-card">
        <div class="ts-val" style="color:${k.below_75_tests > 0 ? '#dc2626' : '#10a37f'}">${k.below_75_tests}</div>
        <div class="ts-lbl" style="margin-top:10px">Tests below 75%</div>
      </div>
      <div class="ts-card">
        <div class="ts-val" style="color:${k.below_75_suppliers > 0 ? '#dc2626' : '#10a37f'}">${k.below_75_suppliers}</div>
        <div class="ts-lbl" style="margin-top:10px">Bad suppliers (&lt;75%)</div>
      </div>
      <div class="ts-card">
        <div class="ts-val">${k.missing_docs}</div>
        <div class="ts-lbl" style="margin-top:10px">Missing checks</div>
      </div>
      <div class="ts-card">
        <div class="ts-val">${k.review_count}</div>
        <div class="ts-lbl" style="margin-top:10px">Needs review</div>
      </div>
    </div>

    <!-- Main Split: Pill-Grid Matrix (Left) + Horizontal Pass-Rate Bars (Right) — EXACT Reference Layout! -->
    ${waste ? renderWastageHero(waste, mxHeroOpts) : ""}
    ${mxSupWaste.length ? `<details class="waste-dropdown" style="margin-top:-6px">
      <summary>
        <span>Supplier Wastage (${esc(mxFilterLbl)} — ${mxSupWaste.length} supplier${mxSupWaste.length === 1 ? "" : "s"})</span>
        <span class="muted" style="font-size:11px">Click to expand ▾</span>
      </summary>
      <div class="waste-dropdown-body">
        <div class="waste-chip-row" style="margin-top:0">
          ${mxSupWaste.map(ws => `<span class="waste-pill ${ws.wasted_batches > 0 ? "waste-pill-bad" : "waste-pill-hold"}">${esc(ws.supplier_id)}: ${ws.wasted_batches > 0 ? `${esc(fmtSupWastedQty(ws))} wasted` : `${esc(fmtSupHoldQty(ws))} hold`}${ws.short_reason ? ` · ${esc(ws.short_reason)}` : ""}</span>`).join("")}
        </div>
      </div>
    </details>` : ""}
    <div class="grid-main-side">
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Batch Health Report</h2>
            <span class="card-sub">Select a product &amp; month • Click any batch button to open full details</span>
          </div>
          <button class="btn btn-secondary btn-xs" id="goAllBatchesBtn">All Batches →</button>
        </div>
        <div class="card-body">
          <div class="matrix-toolbar">
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
              <select id="mxProductSel" class="select" style="font-weight:700;min-width:170px">
                <option value="">All Products</option>
                ${mx.available_products.map(p => `<option value="${esc(p)}" ${state.matrixProduct === p ? "selected" : ""}>${esc(p)}</option>`).join("")}
              </select>
              <select id="mxMonthSel" class="select" style="min-width:130px">
                <option value="">All Months</option>
                ${mx.available_months.map(m => `<option value="${esc(m.value)}" ${state.matrixMonth === m.value ? "selected" : ""}>${esc(m.label)}</option>`).join("")}
              </select>
            </div>
            <div class="seg-group">
              <button class="seg-btn ${state.matrixView === "grid" ? "active-minor" : ""}" id="mxViewGrid">Check Grid</button>
              <button class="seg-btn ${state.matrixView === "pills" ? "active-minor" : ""}" id="mxViewPills">Batch Pills</button>
            </div>
          </div>
          ${state.matrixView === "grid" ? gridHtml : pillsHtml}
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">${state.hbarMode === "suppliers" ? "Supplier Pass Rate" : "Test-wise Pass Rate"}</h2>
            <span class="card-sub">Lowest first • Red bars are below 75%</span>
          </div>
          <div class="seg-group">
            <button class="seg-btn ${state.hbarMode === "tests" ? "active-minor" : ""}" id="hbTestsBtn">By Test</button>
            <button class="seg-btn ${state.hbarMode === "suppliers" ? "active-minor" : ""}" id="hbSupsBtn">By Supplier</button>
          </div>
        </div>
        <div class="card-body">
          ${renderHorizontalBars(state.hbarMode === "suppliers" ? mx.supplier_stats : mx.test_stats, state.hbarMode)}
          <div class="mx-legend" style="margin-top:14px">
            <span><span class="mx-leg-dot" style="background:#2563eb"></span>75% &amp; above</span>
            <span><span class="mx-leg-dot" style="background:#dc2626"></span>Below 75% line</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Second Split: Quality Trend Line (Left) + Below 75% Problem Areas (Right) — EXACT Image 2 Layout! -->
    <div class="grid-main-side">
      <div class="card">
        <div class="card-header">
          <div><h2 class="card-title">Batch Quality Pass-Rate Trend</h2><span class="card-sub">Pass rate per batch over time (dashed 75% target line)</span></div>
          <button class="btn btn-secondary btn-xs" id="goExcTopBtn">View Issues →</button>
        </div>
        <div class="card-body chart-wrap">${renderPassRateTrendChart(mx.trend_points)}</div>
      </div>

      <div class="card">
        <div class="card-header">
          <div><h2 class="card-title">Tests &amp; Suppliers Below 75%</h2><span class="card-sub">Items needing urgent attention</span></div>
        </div>
        <div class="card-body">
          ${alertBars.length ? `
            <div class="hbar-list">
              ${alertBars.map(a => `
                <div class="hbar-row" data-go-page="${a.type === "supplier" ? "suppliers" : "exceptions"}">
                  <div class="hbar-name" title="${esc(a.label)}">${esc(a.label)}</div>
                  <div class="hbar-track"><div class="hbar-fill is-bad" style="width:${Math.max(4, a.pct)}%"></div></div>
                  <div class="hbar-meta"><div class="hbar-pct">${a.pct.toFixed(1)}%</div><div class="hbar-frac">${a.passed}/${a.total}</div></div>
                </div>
              `).join("")}
            </div>
            <div style="margin-top:14px;font-size:12px;color:#dc2626;font-weight:700">
              ${mx.below_75_suppliers.length} bad supplier(s) and ${mx.below_75_tests.length} failing test(s) are below 75%.
            </div>
          ` : `<div class="empty-state" style="padding:24px;color:var(--pass)"><strong>All tests &amp; suppliers are above 75%!</strong></div>`}
        </div>
      </div>
    </div>

    <!-- Monthly Summary (Which supplier gave bad & which test failed per month!) -->
    ${mx.monthly_summary.length ? `
      <div class="card">
        <div class="card-header"><div><h2 class="card-title">Monthly Summary ${state.matrixProduct ? `— ${esc(state.matrixProduct)}` : ""}</h2><span class="card-sub">Per-month health, worst supplier, and most failed test</span></div></div>
        <div class="card-body"><div class="table-wrap"><table>
          <thead><tr><th>Month</th><th>Batches</th><th>Passed</th><th>Failed</th><th>Missing Docs</th><th>Pass Rate</th><th>Worst Supplier</th><th>Most Failed Test</th></tr></thead>
          <tbody>${mx.monthly_summary.map(m => `<tr>
            <td><strong>${esc(m.label)}</strong></td>
            <td class="mono">${m.total_batches}</td>
            <td class="mono val-pass"><strong>${m.passed_batches}</strong></td>
            <td class="mono val-fail"><strong>${m.failed_batches}</strong></td>
            <td class="mono val-warn"><strong>${m.incomplete_batches}</strong></td>
            <td>${scoreBar(m.pass_rate)}</td>
            <td>${m.worst_supplier !== "None" ? `<span class="pill pill-FAIL">${esc(m.worst_supplier)}</span>` : `<span class="muted">None</span>`}</td>
            <td>${m.worst_test !== "None" ? `<strong>${esc(m.worst_test)}</strong>` : `<span class="muted">None</span>`}</td>
          </tr>`).join("")}</tbody>
        </table></div></div>
      </div>
    ` : ""}

    <!-- Quick Access Bottom Row (matches Image 2!) -->
    <div class="quick-access-grid">
      <div class="qa-card" data-go-page="upload"><div class="qa-card-left"><div class="qa-icon">📤</div><div><div class="qa-title">Upload Files</div><div class="qa-sub">PDF, scans, Excel &amp; paste</div></div></div><span>→</span></div>
      <div class="qa-card" data-go-page="exceptions"><div class="qa-card-left"><div class="qa-icon">⚠️</div><div><div class="qa-title">Issues to Fix</div><div class="qa-sub">${state.overview.kpis.open_exceptions} open item(s)</div></div></div><span>→</span></div>
      <div class="qa-card" data-go-page="rules"><div class="qa-card-left"><div class="qa-icon">🎚️</div><div><div class="qa-title">Rules &amp; Limits</div><div class="qa-sub">Adjust quality thresholds</div></div></div><span>→</span></div>
      <div class="qa-card" data-go-page="reports"><div class="qa-card-left"><div class="qa-icon">📄</div><div><div class="qa-title">Audit Reports</div><div class="qa-sub">Download PDF &amp; CSV</div></div></div><span>→</span></div>
    </div>
  `;

  // Wire dropdowns, toggles & click-through to exact batch details!
  root.querySelector("#mxProductSel").onchange = (e) => {
    state.matrixProduct = e.target.value;
    state.matrixAllExplicit = e.target.value === "";
    navigate("matrix");
  };
  root.querySelector("#mxMonthSel").onchange = (e) => { state.matrixMonth = e.target.value; navigate("matrix"); };
  root.querySelector("#mxViewGrid").onclick = () => { state.matrixView = "grid"; navigate("matrix"); };
  root.querySelector("#mxViewPills").onclick = () => { state.matrixView = "pills"; navigate("matrix"); };
  root.querySelector("#hbTestsBtn").onclick = () => { state.hbarMode = "tests"; navigate("matrix"); };
  root.querySelector("#hbSupsBtn").onclick = () => { state.hbarMode = "suppliers"; navigate("matrix"); };
  root.querySelector("#goAllBatchesBtn").onclick = () => navigate("batches");
  root.querySelector("#goExcTopBtn").onclick = () => navigate("exceptions");

  root.querySelectorAll("[data-open-batch]").forEach(el => {
    el.onclick = () => navigate("batch", { batchId: el.dataset.openBatch, batchTab: "findings" });
  });
  root.querySelectorAll("[data-ev]").forEach(el => {
    el.onclick = () => openEvidenceModal(el.dataset.ev, el.dataset.loc || "", el.dataset.sub || "");
  });
  root.querySelectorAll("[data-go-page]").forEach(el => {
    el.onclick = () => navigate(el.dataset.goPage);
  });

  // If navigated from Quick Pulse tile, smoothly scroll & highlight that exact batch "bus" row!
  wireWastageRateButtons(root, () => renderMatrixPage(root));
  if (state.matrixFocusBatchId) {
    const focusId = state.matrixFocusBatchId;
    state.matrixFocusBatchId = "";
    const rowEl = document.getElementById(`mxrow-${focusId}`);
    if (rowEl) {
      setTimeout(() => rowEl.scrollIntoView({ behavior: "smooth", block: "center" }), 120);
      toast(`Focused on ${focusId} — click any check pill for full details`, "ok");
    }
  }
}

// ---------------- Page 1B: Structured Batches (Categorized by Supplier Number) ----------------
function _batchRowHtml(b, showSupplier = false, wByBatch = null) {
  const parts = [];
  if (b.fail_count > 0) parts.push(`<span class="val-fail"><strong>${b.fail_count} failed</strong></span>`);
  if (b.missing_count > 0) parts.push(`<span class="val-warn"><strong>${b.missing_count} missing</strong></span>`);
  if (b.review_count > 0) parts.push(`<span class="val-review"><strong>${b.review_count} review</strong></span>`);
  const summary = parts.length ? parts.join(" · ") : `<span class="val-pass">All ${b.pass_count} passed</span>`;
  const wb = wByBatch ? wByBatch[b.batch_id] : null;
  const lossCell = wb
    ? (b.audit_status === "FAIL"
        ? `<span class="val-fail mono"><strong>${fmtBatchQty(wb)}</strong>${wb.short_reason ? `<div class="waste-reason-tag" style="font-family:var(--font)">${esc(wb.short_reason)}</div>` : ""}</span>`
        : b.audit_status === "INCOMPLETE"
          ? `<span class="val-warn mono"><strong>Hold ${fmtBatchQty(wb)}</strong>${wb.short_reason ? `<div class="muted" style="font-size:10px;font-family:var(--font)">${esc(wb.short_reason)}</div>` : ""}</span>`
          : `<span class="val-pass mono" style="font-size:11.5px">0</span>`)
    : `<span class="muted">—</span>`;
  return `<tr class="clickable" data-bid="${esc(b.batch_id)}">
    <td class="mono"><strong>${esc(b.batch_id)}</strong></td>
    <td>${productIcon(b.product)} ${esc(b.product)}</td>
    ${showSupplier ? `<td><span class="sup-badge">${esc(b.supplier_id || "UNASSIGNED")}</span></td>` : ""}
    <td class="mono muted">${esc(b.received_at || "—")}</td>
    <td>${friendlyPill(b.audit_status)}</td>
    <td>${lossCell}</td>
    <td>${scoreBar(b.score)}</td>
    <td style="font-size:12px">${summary}</td>
    <td style="text-align:right"><button class="btn btn-secondary btn-xs">Open →</button></td>
  </tr>`;
}

async function renderBatchesPage(root) {
  await refreshOverview();
  const batches = state.overview.batches || [];
  let unlinkedDocs = [];
  try {
    const allDocs = await api("/api/documents");
    unlinkedDocs = (allDocs || []).filter(d => !d.batch_id || d.extraction_status === "unparsed");
  } catch (_) {}

  if (!batches.length && !unlinkedDocs.length) {
    root.innerHTML = `<div class="card"><div class="empty-state"><h3>No batches yet</h3><p>Upload files to start checking batches.</p></div></div>`;
    return;
  }

  const supplierMeta = {};
  (state.overview.supplier_metrics || []).forEach(m => { supplierMeta[m.supplier_id] = m; });
  const waste = await fetchWastage();
  const wByBatch = waste?.by_batch || {};
  const wBySup = {};
  (waste?.by_supplier || []).forEach(ws => { wBySup[ws.supplier_id] = ws; });
  const suppliers = [...new Set(batches.map(b => b.supplier_id).filter(Boolean))].sort();
  const hasUnassigned = batches.some(b => !b.supplier_id);

  // Group batches by supplier for optgroups in Batch Dropdown
  const bySupMap = {};
  batches.forEach(b => {
    const key = b.supplier_id || "UNASSIGNED";
    (bySupMap[key] = bySupMap[key] || []).push(b);
  });
  Object.values(bySupMap).forEach(arr => arr.sort((a, b) => a.batch_id.localeCompare(b.batch_id)));

  const kPass = batches.filter(b => b.audit_status === "PASS").length;
  const kFail = batches.filter(b => b.audit_status === "FAIL").length;
  const kInc = batches.filter(b => b.audit_status === "INCOMPLETE").length;

  root.innerHTML = `
    <div id="batchesWasteHero">${waste ? renderWastageHero(waste, { heading: "Total Rejected Stock — All Suppliers", sub: `All failed batches across ${suppliers.length} supplier(s) (liquids in L · solids in kg)` }) : ""}</div>
    <div class="kpi-grid">
      <div class="kpi-card" style="cursor:pointer" data-kstatus=""><div class="kpi-label">Total Batches</div><div class="kpi-value">${batches.length}</div><div class="kpi-sub">${suppliers.length} supplier(s)</div></div>
      <div class="kpi-card kpi-pass" style="cursor:pointer" data-kstatus="PASS"><div class="kpi-label">Passed</div><div class="kpi-value val-pass">${kPass}</div><div class="kpi-sub">All checks accepted</div></div>
      <div class="kpi-card kpi-fail" style="cursor:pointer" data-kstatus="FAIL"><div class="kpi-label">Failed</div><div class="kpi-value val-fail">${kFail}</div><div class="kpi-sub">Need investigation</div></div>
      <div class="kpi-card kpi-warn" style="cursor:pointer" data-kstatus="INCOMPLETE"><div class="kpi-label">Missing Docs</div><div class="kpi-value val-warn">${kInc}</div><div class="kpi-sub">Incomplete evidence</div></div>
      <div class="kpi-card kpi-review"><div class="kpi-label">Remaining / Unlinked</div><div class="kpi-value val-review">${unlinkedDocs.length}</div><div class="kpi-sub">Unassigned files</div></div>
    </div>

    <div class="card" style="margin-bottom:14px">
      <div class="card-header">
        <div><h2 class="card-title">Structured Batch Directory</h2><span class="card-sub" id="batchCountLbl">${batches.length} batches across ${suppliers.length} supplier(s)</span></div>
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
          <div class="seg-view" id="bViewToggle">
            <button type="button" data-mode="supplier" class="${state.batchesView === "supplier" ? "active" : ""}">By Supplier</button>
            <button type="button" data-mode="status" class="${state.batchesView === "status" ? "active" : ""}">By Status</button>
            <button type="button" data-mode="flat" class="${state.batchesView === "flat" ? "active" : ""}">All Flat</button>
          </div>
          <a class="btn btn-secondary btn-xs" href="/api/export/all-findings.csv">Export CSV</a>
        </div>
      </div>
      <div class="card-body" style="padding-bottom:12px">
        <div class="filters-bar" style="margin-bottom:0">
          <input id="bSearch" class="input search-input" placeholder="Search batch ID, product, or supplier…" />
          <select id="bPickBatch" class="select">
            <option value="">All Batches (Jump / Focus…)</option>
            ${Object.keys(bySupMap).sort().map(sid => `
              <optgroup label="${esc(sid)}${supplierMeta[sid]?.supplier_name ? " — " + esc(supplierMeta[sid].supplier_name) : ""}">
                ${bySupMap[sid].map(b => `<option value="${esc(b.batch_id)}" ${state.batchesSelectedBid === b.batch_id ? "selected" : ""}>${esc(b.batch_id)} · ${esc(b.product)} (${friendlyStatus(b.audit_status)})</option>`).join("")}
              </optgroup>
            `).join("")}
          </select>
          <select id="bSupplier" class="select">
            <option value="">All Suppliers (${suppliers.length})</option>
            ${suppliers.map(s => `<option value="${esc(s)}" ${state.batchesSupplier === s ? "selected" : ""}>${esc(s)} (${(bySupMap[s] || []).length})</option>`).join("")}
            ${hasUnassigned ? `<option value="UNASSIGNED" ${state.batchesSupplier === "UNASSIGNED" ? "selected" : ""}>Unassigned (${(bySupMap["UNASSIGNED"] || []).length})</option>` : ""}
          </select>
          <select id="bStatus" class="select">
            <option value="">All Results</option>
            <option value="PASS" ${state.overviewFilterStatus === "PASS" ? "selected" : ""}>Passed</option>
            <option value="FAIL" ${state.overviewFilterStatus === "FAIL" ? "selected" : ""}>Failed</option>
            <option value="INCOMPLETE" ${state.overviewFilterStatus === "INCOMPLETE" ? "selected" : ""}>Missing Docs</option>
          </select>
        </div>
      </div>
    </div>

    <div id="selectedBatchSpot"></div>
    <div id="batchesContainer" class="group-stack"></div>
  `;

  const computeFilteredWaste = (list) => {
    const byB = {};
    const byP = {};
    let lSum = 0, kSum = 0, wCnt = 0, hCnt = 0;
    list.forEach(b => {
      const wb = wByBatch[b.batch_id];
      if (!wb) return;
      byB[b.batch_id] = wb;
      const pn = b.product || "Other";
      const pe = (byP[pn] = byP[pn] || { product: pn, unit: wb.unit, wasted_qty: 0, hold_qty: 0 });
      if (b.audit_status === "FAIL") {
        wCnt++;
        pe.wasted_qty += Number(wb.quantity || 0);
        if (wb.unit === "kg") kSum += Number(wb.quantity || 0);
        else lSum += Number(wb.quantity || 0);
      } else if (b.audit_status === "INCOMPLETE") {
        hCnt++;
        pe.hold_qty += Number(wb.quantity || 0);
      }
    });
    return {
      totals: { total_batches: list.length, wasted_batches: wCnt, hold_batches: hCnt, total_wasted_liters: lSum, total_wasted_kg: kSum },
      by_batch: byB,
      by_product: Object.values(byP),
    };
  };

  const paint = () => {
    const q = root.querySelector("#bSearch").value.trim().toLowerCase();
    const st = root.querySelector("#bStatus").value;
    const sup = root.querySelector("#bSupplier").value;
    const pick = root.querySelector("#bPickBatch").value;
    state.overviewFilterStatus = st;
    state.batchesSupplier = sup;
    state.batchesSelectedBid = pick;

    // Update rejected-stock card dynamically when a supplier or single batch is selected
    const whEl = root.querySelector("#batchesWasteHero");
    if (whEl && waste) {
      if (pick) {
        const sbList = batches.filter(x => x.batch_id === pick);
        const sbProd = sbList[0]?.product || "";
        whEl.innerHTML = renderWastageHero(computeFilteredWaste(sbList), {
          heading: `Rejected Stock — ${pick}`,
          label: sbProd || pick,
          sub: `${pick}${sbProd ? ` · ${sbProd}` : ""} (${sbList[0]?.supplier_id || "Unassigned"})`,
        });
      } else if (sup) {
        const sList = batches.filter(x => (x.supplier_id || "UNASSIGNED") === sup);
        const sName = supplierMeta[sup]?.supplier_name || (sup === "UNASSIGNED" ? "Unassigned" : sup);
        whEl.innerHTML = renderWastageHero(computeFilteredWaste(sList), {
          heading: `Rejected Stock — ${sup}`,
          sub: `${sName} · ${sList.filter(x => x.audit_status === "FAIL").length} failed of ${sList.length} batch(es)`,
        });
      } else {
        whEl.innerHTML = renderWastageHero(waste, {
          heading: "Total Rejected Stock — All Suppliers",
          sub: `All failed batches across ${suppliers.length} supplier(s) (liquids in L · solids in kg)`,
        });
      }
      wireWastageRateButtons(whEl, () => renderBatchesPage(root));
    }

    // Spotlight structured card if a specific batch is selected in the Batch dropdown
    const spotEl = root.querySelector("#selectedBatchSpot");
    if (pick) {
      const sb = batches.find(x => x.batch_id === pick);
      if (sb) {
        const sName = supplierMeta[sb.supplier_id]?.supplier_name || sb.supplier_name || "—";
        const parts = [];
        if (sb.fail_count > 0) parts.push(`<span class="group-chip group-chip-fail">${sb.fail_count} failed</span>`);
        if (sb.missing_count > 0) parts.push(`<span class="group-chip group-chip-warn">${sb.missing_count} missing</span>`);
        if (sb.review_count > 0) parts.push(`<span class="group-chip">${sb.review_count} review</span>`);
        parts.push(`<span class="group-chip group-chip-pass">${sb.pass_count} passed</span>`);
        spotEl.innerHTML = `<div class="selected-batch-spot">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap">
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">
              <span class="sup-badge">${esc(sb.supplier_id || "UNASSIGNED")}</span>
              <strong class="mono" style="font-size:15px">${esc(sb.batch_id)}</strong>
              <span>${productIcon(sb.product)} ${esc(sb.product)}</span>
              <span class="muted">· ${esc(sb.received_at || "—")} · ${esc(sName)}</span>
              ${friendlyPill(sb.audit_status)}
            </div>
            <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
              <button type="button" class="btn btn-primary btn-xs" id="spotOpenBtn">Open Full Details →</button>
              <button type="button" class="btn btn-secondary btn-xs" id="spotAskBtn">Ask AI Why</button>
              <button type="button" class="btn btn-secondary btn-xs" id="spotClearBtn">Show All</button>
            </div>
          </div>
          <div style="display:flex;align-items:center;gap:12px;margin-top:10px;flex-wrap:wrap">
            <div style="min-width:170px">${scoreBar(sb.score)}</div>
            <div style="display:flex;gap:6px;flex-wrap:wrap">${parts.join("")}</div>
            ${wByBatch[sb.batch_id] ? (sb.audit_status === "FAIL"
              ? `<span class="waste-pill waste-pill-bad">Wasted: ${fmtBatchQty(wByBatch[sb.batch_id])}${wByBatch[sb.batch_id].short_reason ? ` · ${esc(wByBatch[sb.batch_id].short_reason)}` : ""}</span>`
              : sb.audit_status === "INCOMPLETE"
                ? `<span class="waste-pill waste-pill-hold">Hold: ${fmtBatchQty(wByBatch[sb.batch_id])}</span>`
                : `<span class="waste-pill waste-pill-ok">0 wasted</span>`) : ""}
          </div>
        </div>`;
        spotEl.querySelector("#spotOpenBtn").onclick = () => navigate("batch", { batchId: sb.batch_id, batchTab: "findings" });
        spotEl.querySelector("#spotAskBtn").onclick = () => openChatAndAsk(`Why did ${sb.batch_id} get ${sb.audit_status}?`);
        spotEl.querySelector("#spotClearBtn").onclick = () => { root.querySelector("#bPickBatch").value = ""; paint(); };
      } else {
        spotEl.innerHTML = "";
      }
    } else {
      spotEl.innerHTML = "";
    }

    const filtered = batches.filter(b =>
      (!q || `${b.batch_id} ${b.product} ${b.supplier_id || ""} ${b.supplier_name || ""}`.toLowerCase().includes(q)) &&
      (!st || b.audit_status === st) &&
      (!sup || (b.supplier_id || "UNASSIGNED") === sup) &&
      (!pick || b.batch_id === pick)
    );

    const activeSups = [...new Set(filtered.map(b => b.supplier_id || "UNASSIGNED"))].sort();
    root.querySelector("#batchCountLbl").textContent = `${filtered.length} of ${batches.length} batches · ${activeSups.length} supplier group(s)`;
    const container = root.querySelector("#batchesContainer");

    const remainingHtml = (!pick && !st && !sup && unlinkedDocs.length)
      ? `<details open class="group-card group-remaining">
          <summary class="group-card-summary">
            <div class="group-head-left">
              <span class="group-chevron">▾</span>
              <span class="sup-badge sup-badge-rem">REMAINING</span>
              <span class="group-title">Unlinked / Unparsed Documents</span>
            </div>
            <div class="group-head-right"><span class="group-chip">${unlinkedDocs.length} file(s)</span></div>
          </summary>
          <div class="group-body"><div class="table-wrap"><table>
            <thead><tr><th>Filename</th><th>Type</th><th>Status</th><th>Confidence</th><th>Notes</th><th style="text-align:right">Proof</th></tr></thead>
            <tbody>${unlinkedDocs.map(d => `<tr>
              <td class="mono"><strong>${esc(d.original_filename)}</strong></td>
              <td>${esc(d.document_type || "unknown")}</td>
              <td>${pill(d.extraction_status)}</td>
              <td class="mono">${Math.round((d.avg_confidence || 0) * 100)}%</td>
              <td class="muted" style="font-size:12px">${esc(d.notes || "No batch ID detected")}</td>
              <td style="text-align:right"><button class="btn btn-secondary btn-xs" data-ev="${esc(d.document_id)}">Preview</button></td>
            </tr>`).join("")}</tbody>
          </table></div></div>
        </details>`
      : "";

    if (!filtered.length && !remainingHtml) {
      container.innerHTML = `<div class="card"><div class="empty-state"><h3>No matching batches</h3><p>Try clearing a filter or search term.</p></div></div>`;
      return;
    }

    if (state.batchesView === "supplier") {
      container.innerHTML = activeSups.map(sid => {
        const list = filtered.filter(b => (b.supplier_id || "UNASSIGNED") === sid).sort((a, b) => a.batch_id.localeCompare(b.batch_id));
        const pC = list.filter(b => b.audit_status === "PASS").length;
        const fC = list.filter(b => b.audit_status === "FAIL").length;
        const mC = list.filter(b => b.audit_status === "INCOMPLETE").length;
        const avgS = list.reduce((acc, b) => acc + Number(b.score || 0), 0) / Math.max(1, list.length);
        const cls = fC > 0 ? "group-fail" : mC > 0 ? "group-warn" : sid === "UNASSIGNED" ? "group-remaining" : "group-pass";
        const badgeCls = fC > 0 ? "sup-badge-fail" : mC > 0 ? "sup-badge-warn" : sid === "UNASSIGNED" ? "sup-badge-rem" : "sup-badge-pass";
        const sName = supplierMeta[sid]?.supplier_name || list[0]?.supplier_name || (sid === "UNASSIGNED" ? "Batches without Supplier ID" : "");
        return `<details open class="group-card ${cls}">
          <summary class="group-card-summary">
            <div class="group-head-left">
              <span class="group-chevron">▾</span>
              <span class="sup-badge ${badgeCls}">${esc(sid)}</span>
              <span class="group-title">${esc(sName || sid)}</span>
            </div>
            <div class="group-head-right">
              ${wBySup[sid]?.wasted_batches > 0 ? `<span class="waste-pill waste-pill-bad">Wasted ${esc(fmtSupWastedQty(wBySup[sid]))}</span>` : ""}
              ${wBySup[sid]?.hold_batches > 0 ? `<span class="waste-pill waste-pill-hold">Hold ${esc(fmtSupHoldQty(wBySup[sid]))}</span>` : ""}
              <span class="group-chip">${list.length} batch${list.length > 1 ? "es" : ""}</span>
              ${pC ? `<span class="group-chip group-chip-pass">${pC} Passed</span>` : ""}
              ${fC ? `<span class="group-chip group-chip-fail">${fC} Failed</span>` : ""}
              ${mC ? `<span class="group-chip group-chip-warn">${mC} Missing</span>` : ""}
              <div style="min-width:110px">${scoreBar(avgS)}</div>
              ${sid !== "UNASSIGNED" ? `<a class="btn btn-secondary btn-xs" href="/api/suppliers/${encodeURIComponent(sid)}/report.pdf" onclick="event.stopPropagation()">PDF</a>` : ""}
            </div>
          </summary>
          <div class="group-body"><div class="table-wrap"><table>
            <thead><tr><th>Batch</th><th>Product</th><th>Date</th><th>Result</th><th>Wasted / Why</th><th>Score</th><th>Summary</th><th></th></tr></thead>
            <tbody>${list.map(b => _batchRowHtml(b, false, wByBatch)).join("")}</tbody>
          </table></div></div>
        </details>`;
      }).join("") + remainingHtml;
    } else if (state.batchesView === "status") {
      const buckets = [
        { key: "FAIL", title: "Failed Batches", badge: "FAILED", cls: "group-fail", badgeCls: "sup-badge-fail" },
        { key: "INCOMPLETE", title: "Missing Docs / Incomplete", badge: "MISSING DOCS", cls: "group-warn", badgeCls: "sup-badge-warn" },
        { key: "PASS", title: "Passed / Accepted Batches", badge: "PASSED", cls: "group-pass", badgeCls: "sup-badge-pass" },
      ];
      container.innerHTML = buckets.map(bk => {
        const list = filtered.filter(b => b.audit_status === bk.key).sort((a, b) => (a.supplier_id || "ZZZ").localeCompare(b.supplier_id || "ZZZ") || a.batch_id.localeCompare(b.batch_id));
        if (!list.length) return "";
        return `<details open class="group-card ${bk.cls}">
          <summary class="group-card-summary">
            <div class="group-head-left">
              <span class="group-chevron">▾</span>
              <span class="sup-badge ${bk.badgeCls}">${bk.badge}</span>
              <span class="group-title">${bk.title}</span>
            </div>
            <div class="group-head-right"><span class="group-chip">${list.length} batch${list.length > 1 ? "es" : ""}</span></div>
          </summary>
          <div class="group-body"><div class="table-wrap"><table>
            <thead><tr><th>Batch</th><th>Product</th><th>Supplier</th><th>Date</th><th>Result</th><th>Wasted / Why</th><th>Score</th><th>Summary</th><th></th></tr></thead>
            <tbody>${list.map(b => _batchRowHtml(b, true, wByBatch)).join("")}</tbody>
          </table></div></div>
        </details>`;
      }).join("") + remainingHtml;
    } else {
      const flat = [...filtered].sort((a, b) => (a.supplier_id || "ZZZ").localeCompare(b.supplier_id || "ZZZ") || a.batch_id.localeCompare(b.batch_id));
      container.innerHTML = `<div class="card"><div class="card-body" style="padding:0"><div class="table-wrap"><table>
        <thead><tr><th>Batch</th><th>Product</th><th>Supplier</th><th>Date</th><th>Result</th><th>Wasted / Why</th><th>Score</th><th>Summary</th><th></th></tr></thead>
        <tbody>${flat.map(b => _batchRowHtml(b, true, wByBatch)).join("")}</tbody>
      </table></div></div></div>` + remainingHtml;
    }

    container.querySelectorAll("[data-bid]").forEach(tr => tr.onclick = () => navigate("batch", { batchId: tr.dataset.bid, batchTab: "findings" }));
    container.querySelectorAll("[data-ev]").forEach(btn => btn.onclick = () => openEvidenceModal(btn.dataset.ev, ""));
  };

  paint();
  wireWastageRateButtons(root, () => renderBatchesPage(root));
  ["bSearch", "bStatus", "bSupplier", "bPickBatch"].forEach(id => {
    const el = root.querySelector("#" + id);
    el.oninput = paint;
    el.onchange = paint;
  });
  root.querySelectorAll("#bViewToggle button").forEach(btn => {
    btn.onclick = () => {
      state.batchesView = btn.dataset.mode;
      root.querySelectorAll("#bViewToggle button").forEach(b => b.classList.toggle("active", b === btn));
      paint();
    };
  });
  root.querySelectorAll("[data-kstatus]").forEach(card => {
    card.onclick = () => { root.querySelector("#bStatus").value = card.dataset.kstatus; paint(); };
  });
}

// ---------------- Page 2: Upload & Audit ----------------
async function renderUploadPage(root) {
  const docs = await api("/api/documents");
  const runs = await api("/api/audit-runs");
  const latest = runs[0];

  root.innerHTML = `
    <div class="grid-main-side">
      <div class="card">
        <div class="card-header"><h2 class="card-title">Upload Quality Documents</h2><span class="card-sub">PDF (text/scan), PNG/JPG, Excel (.xlsx/.xls/.csv), ZIP folder</span></div>
        <div class="card-body">
          <div id="dropzone" class="dropzone">
            <div class="dropzone-icon"><svg viewBox="0 0 24 24" width="42" height="42" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg></div>
            <h3>Drop files here or click to browse</h3>
            <p>Supports single OR combined multi-batch PDF, Excel, CSV, scanned photos, TXT logs &amp; ZIP folders.</p>
            <input type="file" id="fileInput" multiple accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff,.xlsx,.xlsm,.xls,.csv,.txt,.md,.log,.json,.zip" hidden />
            <button type="button" class="btn btn-secondary btn-sm" id="browseBtn">Choose Files</button>
          </div>
          <div id="selectedFilesList" class="file-list"></div>
          <div style="display:flex;justify-content:space-between;align-items:center;margin-top:14px;flex-wrap:wrap;gap:10px">
            <label class="check-row"><input type="checkbox" id="resetDbChk" /> Replace previous batches (unchecked = keep &amp; add)</label>
            <button class="btn btn-primary" id="runUploadBtn" ${state.pendingFiles.length ? "" : "disabled"}>Split, Store &amp; Check Files</button>
          </div>
        </div>
      </div>
      <div class="card">
        <div class="card-header"><h2 class="card-title">One-Click Synthetic Demo</h2></div>
        <div class="card-body">
          <p class="muted" style="margin-top:0">Loads <strong>36 clearly-labeled sample files</strong> across <strong>7 batches</strong> and <strong>3 suppliers</strong> (clean, failed, repeat failures, missing docs, scanned OCR, conflict &amp; unlinked).</p>
          <button class="btn btn-primary" style="width:100%" id="demoRunCardBtn">Load &amp; Check Sample Data</button>
        </div>
      </div>
    </div>

    <!-- Paste Unstructured / Multi-Batch Text Card -->
    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">Paste Unstructured / Combined Multi-Batch Data</h2>
          <span class="card-sub">Drop messy notes, emails, WhatsApp logs, or multiple batches together — LactaOps splits each batch automatically, stores them individually, and checks every rule.</span>
        </div>
        <button type="button" class="btn btn-secondary btn-xs" id="fillSamplePasteBtn">Try Sample Multi-Batch Text</button>
      </div>
      <div class="card-body">
        <textarea id="pasteTextInput" class="input" rows="7" style="width:100%;font-family:var(--mono);font-size:12.2px;resize:vertical" placeholder="Example:
Batch BG-2026-101 from Green Valley (SUP-A), Fresh Whole Milk, date 2026-12-01
antibiotic negative, adulteration negative, fat 3.9%, snf 8.7%, ph 6.65
reception temp 3.8 C, accepted. cleaning completed, operator: Ravi
cold storage temp 3.2 C, alarm normal. cert valid until 2027-06-30.

Batch BG-2026-102 from Deccan Chilling (SUP-B), Toned Milk, date 2026-12-02
antibiotic positive, fat 2.5%, cold storage spiked to 8.4 C, alarm active..."></textarea>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-top:12px;flex-wrap:wrap;gap:10px">
          <label class="check-row"><input type="checkbox" id="pasteResetChk" /> Replace previous batches</label>
          <button type="button" class="btn btn-success" id="runPasteBtn">✂️ Split, Store &amp; Check Pasted Data</button>
        </div>
      </div>
    </div>

    ${latest ? `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">Files Ingested</div><div class="kpi-value">${latest.totals.files_ingested || 0}</div></div>
        <div class="kpi-card kpi-pass"><div class="kpi-label">Processed</div><div class="kpi-value val-pass">${latest.totals.processed || 0}</div></div>
        <div class="kpi-card kpi-warn"><div class="kpi-label">Partially Parsed</div><div class="kpi-value val-warn">${latest.totals.partially_processed || 0}</div></div>
        <div class="kpi-card kpi-fail"><div class="kpi-label">Unparsed</div><div class="kpi-value val-fail">${latest.totals.unparsed || 0}</div></div>
        <div class="kpi-card kpi-review"><div class="kpi-label">Unlinked</div><div class="kpi-value val-review">${latest.totals.unlinked || 0}</div></div>
        <div class="kpi-card"><div class="kpi-label">Runtime</div><div class="kpi-value val-accent">${latest.elapsed_seconds}s</div></div>
      </div>
    ` : ""}

    <div class="card">
      <div class="card-header"><h2 class="card-title">Document Inventory (${docs.length} files — nothing silently ignored)</h2></div>
      <div class="card-body"><div class="table-wrap"><table>
        <thead><tr><th>Filename</th><th>Detected Type</th><th>Batch</th><th>Status</th><th>Method</th><th>Conf.</th><th>SHA-256</th><th>Preview</th></tr></thead>
        <tbody>
          ${docs.map(d => `<tr>
            <td><strong>${esc(d.original_filename)}</strong><div class="muted" style="font-size:11px">${esc(d.notes || "")}</div></td>
            <td>${esc(d.document_type_label || d.document_type)}</td>
            <td class="mono">${d.batch_id ? `<strong>${esc(d.batch_id)}</strong>` : pill("unlinked")}</td>
            <td>${pill(d.extraction_status)}</td>
            <td class="mono muted">${esc(d.extraction_method)}</td>
            <td class="mono">${Number(d.avg_confidence || 0).toFixed(2)}</td>
            <td class="mono muted">${esc(String(d.file_hash || "").slice(0, 12))}</td>
            <td><button class="btn btn-secondary btn-xs" data-prev="${esc(d.document_id)}">View</button></td>
          </tr>`).join("") || `<tr><td colspan="8" class="muted" style="text-align:center;padding:24px">No documents ingested yet.</td></tr>`}
        </tbody>
      </table></div></div>
    </div>
  `;

  const dz = root.querySelector("#dropzone"), fileInput = root.querySelector("#fileInput"), listEl = root.querySelector("#selectedFilesList"), runBtn = root.querySelector("#runUploadBtn");
  const paintSelected = () => {
    listEl.innerHTML = state.pendingFiles.map(f => `<span class="file-chip">${esc(f.name)} (${Math.max(1, Math.round(f.size / 1024))} KB)</span>`).join("");
    runBtn.disabled = state.pendingFiles.length === 0;
  };
  paintSelected();
  root.querySelector("#browseBtn").onclick = (e) => { e.stopPropagation(); fileInput.click(); };
  dz.onclick = () => fileInput.click();
  dz.ondragover = (e) => { e.preventDefault(); dz.classList.add("dragover"); };
  dz.ondragleave = () => dz.classList.remove("dragover");
  dz.ondrop = (e) => { e.preventDefault(); dz.classList.remove("dragover"); state.pendingFiles = [...e.dataTransfer.files]; paintSelected(); };
  fileInput.onchange = () => { state.pendingFiles = [...fileInput.files]; paintSelected(); };
  runBtn.onclick = async () => {
    const fd = new FormData();
    state.pendingFiles.forEach(f => fd.append("files", f));
    fd.append("reset_existing", root.querySelector("#resetDbChk").checked ? "true" : "false");
    showLoading(`Splitting, extracting & auditing ${state.pendingFiles.length} file(s)...`);
    try {
      const res = await api("/api/audit/upload", { method: "POST", body: fd });
      state.pendingFiles = [];
      const sp = res.split_events || [];
      const msg = sp.length
        ? `Auto-split ${sp.length} combined file(s) into ${res.totals.batches} individual batch(es)!`
        : `Audit finished in ${res.elapsed_seconds}s (${res.totals.batches} batch(es))`;
      toast(msg, "ok");
      await refreshOverview();
      const prods = [...new Set((state.overview.batches || []).map(b => b.product).filter(Boolean))].sort();
      await finishPipelineWithSummary(
        sp.length
          ? `Auto-split ${sp.length} combined file(s) into ${res.totals.batches} batch(es) across ${prods.length} product(s)!`
          : `Processed into ${res.totals.batches} batch(es) across ${prods.length} product(s) in ${res.elapsed_seconds}s!`,
        prods
      );
      state.matrixProduct = prods.length === 1 ? prods[0] : "";
      state.matrixMonth = "";
      state.matrixFocusBatchId = "";
      state.pulseFilter = "";
      await navigate("pulse");
    } catch (err) { hideLoading(); toast("Upload failed: " + err.message, "error"); }
  };

  root.querySelector("#fillSamplePasteBtn").onclick = () => {
    root.querySelector("#pasteTextInput").value =
`Batch BG-2026-101 from Green Valley (SUP-A), Fresh Whole Milk, date 2026-12-01
antibiotic negative, adulteration negative, fat 3.9%, snf 8.7%, ph 6.65, spc 90000
reception temp 3.7 C, acceptance status: Accepted
cleaning completed, operator: R. Kumar
cold storage temp 3.1 C, alarm normal, coverage 6 hours
certificate valid, valid until 2027-06-30

Batch BG-2026-102 from Deccan Chilling (SUP-B), Toned Milk, date 2026-12-02
antibiotic positive, adulteration negative, fat 2.4%, snf 8.5%, ph 6.6
reception temp 5.2 C, acceptance status: Accepted
cleaning completed, operator: K. Rao
cold storage spiked to 8.3 C, alarm active, coverage 4 hours
certificate valid, valid until 2027-03-31

Batch BG-2026-103 from Sahyadri (SUP-C), Full Cream Milk, date 2026-12-03
antibiotic negative, adulteration negative, fat 6.2%, snf 9.1%, ph 6.64
reception temp 3.9 C, accepted
certificate valid until 2027-08-31`;
  };

  root.querySelector("#runPasteBtn").onclick = async () => {
    const txt = root.querySelector("#pasteTextInput").value.trim();
    if (!txt) { toast("Paste some text first!", "error"); return; }
    showLoading("Splitting unstructured text into individual batches & checking rules...");
    try {
      const res = await api("/api/audit/paste", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: txt,
          label: "pasted_multi_batch_notes.txt",
          reset_existing: root.querySelector("#pasteResetChk").checked,
        }),
      });
      const bList = (res.batches_found || []).join(", ");
      toast(`Split into ${res.batches_found?.length || 0} individual batch(es): ${bList}`, "ok");
      await refreshOverview();
      const prods = [...new Set((state.overview.batches || []).map(b => b.product).filter(Boolean))].sort();
      await finishPipelineWithSummary(
        `Split into ${res.batches_found?.length || 0} batch(es) across ${prods.length} product(s)!`,
        prods
      );
      state.matrixProduct = "";
      state.matrixMonth = "";
      state.matrixFocusBatchId = "";
      state.pulseFilter = "";
      await navigate("pulse");
    } catch (err) { hideLoading(); toast("Failed: " + err.message, "error"); }
  };

  root.querySelector("#demoRunCardBtn").onclick = triggerDemoAudit;
  root.querySelectorAll("[data-prev]").forEach(btn => btn.onclick = () => openEvidenceModal(btn.dataset.prev, ""));
}

// ---------------- Page 3: Simple Batch Detail (Problems First + 5-Doc Strip) ----------------
async function renderBatchDetailPage(root) {
  await refreshOverview();
  const batches = state.overview.batches;
  if (!batches.length) { root.innerHTML = `<div class="card"><div class="empty-state"><h3>No batches available</h3><p>Run an audit first.</p></div></div>`; return; }
  if (!state.selectedBatchId || !batches.some(b => b.batch_id === state.selectedBatchId)) state.selectedBatchId = batches[0].batch_id;

  const [data, inv, waste] = await Promise.all([
    api(`/api/batches/${encodeURIComponent(state.selectedBatchId)}`),
    api(`/api/batches/${encodeURIComponent(state.selectedBatchId)}/investigation`),
    fetchWastage(),
  ]);
  const b = data.batch;
  const wb = waste?.by_batch?.[b.batch_id] || null;
  const problems = data.findings.filter(f => f.status !== "PASS");
  const passed = data.findings.filter(f => f.status === "PASS");

  // Build Creative 5-Stage Chain-of-Custody Flow (always shown for EVERY batch — PASS, FAIL, or INCOMPLETE!)
  const stages = inv?.chain_stages || [];
  const custodyHtml = stages.length ? `
    <div style="margin:2px 0 6px;font-size:11px;font-weight:800;text-transform:uppercase;letter-spacing:.6px;color:var(--text-muted)">
      Batch Chain of Custody — click any stage to open proof
    </div>
    <div class="custody-flow">
      ${stages.map(st => `
        <button type="button" class="stage-card st-${esc(st.status)}" ${st.document_id ? `data-ev="${esc(st.document_id)}" data-loc="${esc(st.location || "")}" data-sub="${esc(st.title + ' — ' + st.status)}"` : `disabled style="cursor:default"`}>
          <div class="stage-head"><span class="stage-icon">${st.icon}</span><span class="stage-dot"></span></div>
          <div class="stage-title">${esc(st.title)}</div>
          <div class="stage-value">${esc(st.headline)}</div>
          <div class="stage-sub">${esc(st.sub)}</div>
          ${st.document_id ? `<div class="stage-proof-hint">View proof →</div>` : `<div class="stage-proof-hint" style="color:var(--text-muted)">No file</div>`}
        </button>
      `).join("")}
    </div>
  ` : "";

  // Build Creative Supplier Conflict + Cross-Supplier Cold-Storage Logs Board (shown for ALL batches!)
  const conflicts = inv?.supplier_conflicts || [];
  const supCmp = inv?.all_suppliers_compare || [];
  const cs = inv?.cold_storage || {};
  const sup = inv?.supplier || {};
  const prev = inv?.previous_history || {};

  const maxSupTemp = Math.max(cs.limit_c || 4.0, ...supCmp.map(s => s.peak_cold_temp_c || 0)) * 1.15;
  const supCompareHtml = supCmp.length ? supCmp.map(s => {
    const t = s.peak_cold_temp_c;
    const pct = t != null ? Math.min(100, Math.round((t / maxSupTemp) * 100)) : 0;
    const col = s.breach ? "#e11d48" : "#10a37f";
    const rowCls = s.is_conflicting ? "is-conflict" : (s.is_current ? "is-current" : "");
    return `<div class="sup-cmp-row ${rowCls}">
      <div>
        <span class="mono"><strong>${esc(s.supplier_id)}</strong></span>
        ${s.is_current ? `<span class="sup-cmp-badge">THIS</span>` : ""}
        ${s.is_conflicting ? `<span class="sup-cmp-badge is-conf">CONFLICT</span>` : ""}
        <div class="muted" style="font-size:10px">${Number(s.pass_rate).toFixed(0)}% pass · ${s.batches_audited}b</div>
      </div>
      <div>
        <div class="hbar-track" style="height:8px">
          <div class="hbar-fill" style="width:${Math.max(4, pct)}%;background:${t != null ? col : 'var(--border)'}"></div>
        </div>
      </div>
      <div class="mono" style="text-align:right;font-weight:800;color:${t != null ? col : 'var(--text-muted)'}">
        ${t != null ? `${t}°C` : "No log"}
        ${s.alarm_count > 0 ? `<div style="font-size:9.5px">🔔 ${s.alarm_count}</div>` : ""}
      </div>
    </div>`;
  }).join("") : `<div class="muted">No supplier comparison available.</div>`;

  const conflictBannerHtml = conflicts.length >= 2 ? `
    <div class="conflict-vs">
      ${conflicts.map((c, idx) => `
        ${idx > 0 ? `<span class="conflict-zap">⚡ MISMATCH</span>` : ""}
        <div class="conflict-side">
          <strong class="mono">${esc(c.supplier_id)}</strong>
          <div class="muted" style="font-size:11px">${esc(c.filename)}<br/><code>${esc(c.location)}</code></div>
        </div>
      `).join("")}
    </div>
  ` : "";

  const tempChipsHtml = (cs.has_log && cs.readings.length) ? `
    <div class="temp-chips-grid">
      ${cs.readings.map(r => `
        <button type="button" class="temp-chip ${r.breach ? "is-breach" : ""}" ${r.document_id ? `data-ev="${esc(r.document_id)}" data-loc="${esc(r.source_location || "")}" data-sub="Reading @ ${esc(r.source_location)}"` : ""} data-tip="<b>${esc(r.timestamp || r.source_location)}</b><br/>Temp: <b>${r.temp_c}°C</b> (limit ≤ ${cs.limit_c}°C)<br/>Alarm: ${esc(r.alarm_status || 'Normal')}<br/>Click to open Excel cell">
          <span class="tc-time">${esc((r.timestamp || "").slice(-5) || r.source_location.split("!")[1] || "LOG")}</span>
          <span class="tc-val">${r.temp_c != null ? `${r.temp_c}°C` : "—"}</span>
          ${r.breach ? `<span style="font-size:9px">ALARM</span>` : `<span style="font-size:9px;color:#10a37f">OK</span>`}
        </button>
      `).join("")}
    </div>
  ` : "";

  const miniTempChart = (cs.has_log && cs.readings.some(r => r.temp_c != null))
    ? renderTempLimitChart(
        cs.readings.filter(r => r.temp_c != null).map(r => ({
          batch_id: (r.timestamp || r.source_location).slice(-5),
          max_temp_c: r.temp_c,
          breach: r.breach,
          source_location: r.source_location,
        })),
        cs.limit_c
      )
    : "";

  const investigationHtml = inv ? `
    <div class="inv-panel ${b.audit_status === "PASS" ? "" : (b.audit_status === "INCOMPLETE" ? "inv-incomplete" : "")}" style="${b.audit_status === "PASS" ? "border-color:rgba(16,163,127,0.45)" : ""}">
      <div class="inv-header" style="${b.audit_status === "PASS" ? "background:var(--pass-bg);color:var(--pass)" : ""}">
        <div>
          <h2>${b.audit_status === "FAIL" ? "🔍 Why This Batch Was Rejected — Full Investigation" : b.audit_status === "INCOMPLETE" ? "⚠️ Missing Logs & Supplier Evidence Check" : "✅ Batch Passed — Supplier & Cold-Chain Snapshot"}</h2>
          <p>${esc(inv.verdict_summary)}</p>
        </div>
        <button class="btn btn-primary btn-sm" id="askAiBatchBtn">💬 Ask AI Why</button>
      </div>
      <div class="inv-body">
        ${conflictBannerHtml}
        <div class="inv-grid">
          <!-- Left: Cold-Storage Logs for THIS Batch -->
          <div class="inv-box">
            <h3>❄️ Cold-Storage Logs — ${esc(cs.storage_unit || "This Batch")} ${cs.has_log && cs.document_id ? `<button class="btn btn-secondary btn-xs" style="float:right" data-ev="${esc(cs.document_id)}" data-loc="${esc((cs.readings.find(r => r.breach) || cs.readings[0] || {}).source_location || "")}">Open Excel</button>` : ""}</h3>
            ${cs.has_log ? `
              <div class="inv-stat-row"><span>Peak Temperature</span><strong class="${cs.excursion_count > 0 ? "val-fail" : "val-pass"}">${cs.peak_temp_c ?? "—"}°C (limit ≤ ${cs.limit_c}°C)</strong></div>
              <div class="inv-stat-row"><span>Min / Avg / Coverage</span><strong>${cs.min_temp_c ?? "—"}°C / ${cs.avg_temp_c ?? "—"}°C • ${cs.coverage_hours ?? "—"}h</strong></div>
              ${tempChipsHtml}
              ${miniTempChart ? `<div style="margin-top:8px">${miniTempChart}</div>` : ""}
            ` : `<div class="repeat-banner" style="background:var(--warn-bg);color:var(--warn);border-color:rgba(217,119,6,0.4)">No cold-storage log uploaded for this batch — compare with facility suppliers on the right.</div>`}
          </div>

          <!-- Right: Compare Suppliers & Their Cold-Storage Temps! -->
          <div class="inv-box">
            <h3>🏭 Compare Different Suppliers (Peak Cold Temp &amp; Pass Rate)</h3>
            ${supCompareHtml}
            <div class="inv-stat-row" style="margin-top:8px"><span>This Batch Supplier</span><strong>${esc(sup.supplier_id || "—")} — ${esc(sup.supplier_name || "")}</strong></div>
            <div class="inv-stat-row"><span>Repeat Issue?</span><strong>${prev.is_repeat_issue ? `<span class="val-fail">Yes — ${esc(prev.repeat_categories.join(", "))}</span>` : `<span class="val-pass">No earlier repeat</span>`}</strong></div>
          </div>
        </div>

        ${b.audit_status !== "PASS" ? `
          <div class="inv-grid">
            <div class="inv-box">
              <h3>🧠 Exact Evidence &amp; Root Cause</h3>
              <ul class="inv-cause-list">${(inv.forensic_steps || inv.likely_causes || []).map(c => `<li>${renderMiniMarkdown(c)}</li>`).join("")}</ul>
              <h3 style="margin-top:12px">Recommended Next Steps</h3>
              <ul class="inv-cause-list">${(inv.recommended_actions || []).map(a => `<li>${esc(a)}</li>`).join("")}</ul>
            </div>
            <div class="inv-box">
              <h3>📅 Same Supplier Timeline (${esc(sup.supplier_id || "—")})</h3>
              ${prev.is_repeat_issue ? `<div class="repeat-banner">Repeat pattern! ${prev.similar_failures_same_supplier.length} earlier batch(es) from ${esc(sup.supplier_id)} failed similarly.</div>` : ""}
              ${(prev.same_supplier_batches || []).length ? `<div class="trail-row">${prev.same_supplier_batches.map(h => `
                <button type="button" class="trail-pill st-${esc(h.status)}" data-open-hist="${esc(h.batch_id)}">
                  <strong class="mono">${esc(h.batch_id)}</strong> <span class="muted">${esc(h.date)}</span><br/>
                  <span>${friendlyStatus(h.status)}${h.peak_temp_c != null ? ` • ${h.peak_temp_c}°C` : ""}</span>
                </button>
              `).join("")}</div>` : `<div class="muted" style="font-size:12.5px">No earlier batches from ${esc(sup.supplier_id || "this supplier")} yet.</div>`}
            </div>
          </div>
        ` : ""}
      </div>
    </div>
  ` : "";

  root.innerHTML = `
    <div style="margin-bottom:10px"><button class="btn btn-secondary btn-xs" id="backToBatches">← Back to Batches</button></div>

    <div class="verdict-banner verdict-${esc(b.audit_status)}">
      <div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap">
        ${renderRadialGauge(b.score)}
        <div>
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:5px">
            <select id="batchSwitcher" class="select" style="font-weight:700">${batches.map(x => `<option value="${esc(x.batch_id)}" ${x.batch_id === b.batch_id ? "selected" : ""}>${esc(x.batch_id)} — ${friendlyStatus(x.audit_status)}</option>`).join("")}</select>
            ${friendlyPill(b.audit_status)}
          </div>
          <div style="font-size:15.5px;font-weight:800">${esc(b.product)}</div>
          <div class="muted" style="font-size:12.5px">Supplier: <strong>${esc(b.supplier_id || "—")}</strong> • Date: ${esc(b.received_at || "")} • ${problems.length ? `<strong class="val-fail">${problems.length} issue(s) found</strong>` : `<strong class="val-pass">All ${passed.length} checks passed</strong>`}</div>
          ${wb ? `<div class="waste-chip-row" style="margin-top:6px">
            ${b.audit_status === "FAIL"
              ? `<span class="waste-pill waste-pill-bad">Wasted: ${fmtBatchQty(wb)}</span>${wb.short_reason ? `<span class="waste-reason-tag">Why: ${esc(wb.short_reason)}</span>` : ""}`
              : b.audit_status === "INCOMPLETE"
                ? `<span class="waste-pill waste-pill-hold">On Hold: ${fmtBatchQty(wb)}</span>${wb.short_reason ? `<span class="muted" style="font-size:11.5px">${esc(wb.short_reason)}</span>` : ""}`
                : `<span class="waste-pill waste-pill-ok">0 wasted — ${fmtBatchQty(wb)} accepted</span>`}
            ${wb.is_estimated ? `<button type="button" class="btn btn-secondary btn-xs" data-open-waste-rates="1">Edit Qty</button>` : ""}
          </div>` : ""}
        </div>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <a class="btn btn-primary btn-sm" href="/api/batches/${encodeURIComponent(b.batch_id)}/report.pdf">Download PDF</a>
        <a class="btn btn-secondary btn-sm" href="/api/batches/${encodeURIComponent(b.batch_id)}/report.csv">CSV</a>
      </div>
    </div>

    ${custodyHtml}

    ${investigationHtml}

    <!-- Problems First (Super Easy to Read!) -->
    <div class="card">
      <div class="card-header"><h2 class="card-title">${problems.length ? `Problems Found (${problems.length})` : "All Checks Passed!"}</h2></div>
      <div class="card-body">
        ${problems.length ? problems.map(f => `
          <div class="issue-row">
            <div style="min-width:0">
              <div class="issue-title">${friendlyPill(f.status)} <span>${esc(f.rule_name)}</span></div>
              <div class="issue-desc">Found: <strong>${esc(f.found)}</strong> &nbsp;|&nbsp; Expected: ${esc(f.expected)} ${f.source_filename ? `&nbsp;|&nbsp; File: <em>${esc(f.source_filename)}</em> (${esc(f.source_location || "")})` : ""}</div>
            </div>
            ${f.document_id ? `<button class="btn btn-secondary btn-xs" data-ev="${esc(f.document_id)}" data-loc="${esc(f.source_location || "")}" data-sub="${esc(f.rule_name)}">See Proof</button>` : ""}
          </div>
        `).join("") : `<div class="empty-state" style="padding:18px">Every required file and quality check passed for this batch.</div>`}
      </div>
    </div>

    <!-- Passed Checks Collapsible -->
    <details class="soft-details">
      <summary><span>✅ Passed Checks (${passed.length})</span><span class="muted" style="font-size:12px">Click to view</span></summary>
      <div class="soft-details-body"><div class="table-wrap"><table>
        <thead><tr><th>Check</th><th>Expected</th><th>Found</th><th>File &amp; Location</th><th></th></tr></thead>
        <tbody>${passed.map(f => `<tr>
          <td><strong>${esc(f.rule_name)}</strong></td>
          <td class="mono muted">${esc(f.expected)}</td>
          <td class="mono"><strong>${esc(f.found)}</strong></td>
          <td class="mono muted" style="font-size:11.5px">${esc(f.source_filename || "—")} ${esc(f.source_location || "")}</td>
          <td>${f.document_id ? `<button class="btn btn-secondary btn-xs" data-ev="${esc(f.document_id)}" data-loc="${esc(f.source_location || "")}">Proof</button>` : ""}</td>
        </tr>`).join("")}</tbody>
      </table></div></div>
    </details>

    <!-- All Raw Extracted Values Collapsible -->
    <details class="soft-details">
      <summary><span>📄 Extracted Values &amp; Raw Files (${data.extracted_records.length} values)</span><span class="muted" style="font-size:12px">Click to view</span></summary>
      <div class="soft-details-body"><div class="table-wrap"><table>
        <thead><tr><th>File</th><th>Field</th><th>Raw Text</th><th>Cleaned Value</th><th>Location</th></tr></thead>
        <tbody>${data.extracted_records.map(r => `<tr>
          <td class="mono" style="font-size:11.5px">${esc(r.original_filename)}</td>
          <td>${esc(r.field_name)}</td>
          <td class="mono muted">${esc(r.raw_value)}</td>
          <td class="mono"><strong>${esc(r.normalized_value)} ${esc(r.unit || "")}</strong></td>
          <td class="mono muted" style="font-size:11.5px">${esc(r.source_location)}</td>
        </tr>`).join("")}</tbody>
      </table></div></div>
    </details>
  `;

  root.querySelector("#backToBatches").onclick = goBackRoute;
  wireWastageRateButtons(root, () => renderBatchDetailPage(root));
  root.querySelector("#batchSwitcher").onchange = (e) => navigate("batch", { batchId: e.target.value });
  root.querySelectorAll("[data-ev]").forEach(btn => btn.onclick = () => openEvidenceModal(btn.dataset.ev, btn.dataset.loc || "", btn.dataset.sub || ""));
  root.querySelectorAll("[data-open-hist]").forEach(el => el.onclick = () => navigate("batch", { batchId: el.dataset.openHist }));
  const askBtn = root.querySelector("#askAiBatchBtn");
  if (askBtn) askBtn.onclick = () => openChatAndAsk(`Why was ${b.batch_id} rejected?`);
}

// ---------------- Page 4: Issues to Fix (Simple Plain-English Cards) ----------------
function _priorityBadge(sev) {
  const map = {
    critical: ["Urgent", "pill-FAIL"],
    major: ["Important", "pill-MISSING"],
    minor: ["Minor", "pill-minor"],
  };
  const [label, cls] = map[String(sev || "").toLowerCase()] || [sev || "Info", "pill-minor"];
  return `<span class="pill ${cls}">${esc(label)}</span>`;
}

function _plainNextStep(f) {
  const rid = String(f.rule_id || "");
  if (f.status === "MISSING") return "Next step: Upload or request this missing document before approving the batch.";
  if (f.status === "REVIEW") return "Next step: Open the original scan and confirm the reading manually.";
  if (rid.startsWith("LAB-001") || rid.startsWith("LAB-002")) return "Next step: Quarantine immediately — safety screen failed. Confirm with lab & notify supplier.";
  if (rid.startsWith("CLD-")) return "Next step: Check chiller logs, alarm history, and how long temperature stayed above limit.";
  if (rid.startsWith("CLN-")) return "Next step: Verify CIP sanitation completion with the shift supervisor before release.";
  if (rid.startsWith("SUP-")) return "Next step: Request a renewed/valid supplier certificate from procurement before accepting more stock.";
  if (rid.startsWith("COL-")) return "Next step: Check arrival milk temperature & transport insulation with the collection centre.";
  if (rid.startsWith("LAB-006") || rid.startsWith("LAB-008")) return "Next step: High bacterial/coliform count — hold batch & check cold-chain + hygiene.";
  if (rid.startsWith("LAB-003") || rid.startsWith("LAB-004")) return "Next step: Below composition limit — check for dilution or supplier standardization issue.";
  return "Next step: Inspect the proof document and confirm the reading with QA staff.";
}

function _cleanFoundValue(val) {
  return String(val || "—").replace(/\s*\(raw:.*?\)\s*$/i, "").trim() || "—";
}

async function renderExceptionsPage(root) {
  const rows = await api("/api/findings?statuses=FAIL,MISSING,REVIEW");
  if (!rows.length) {
    root.innerHTML = `<div class="card"><div class="empty-state"><h3>All clear!</h3><p>No failed checks, missing docs, or items needing review.</p></div></div>`;
    return;
  }
  const canEdit = state.role === "quality";
  await refreshOverview();
  const batchMap = {};
  (state.overview?.batches || []).forEach(b => { batchMap[b.batch_id] = b; });
  const supNameMap = {};
  (state.overview?.supplier_metrics || []).forEach(m => { supNameMap[m.supplier_id] = m.supplier_name; });

  const suppliers = [...new Set(rows.map(r => r.supplier_id || "UNLINKED"))].sort();
  if (!["supplier", "batch", "type"].includes(state.exceptionsView)) state.exceptionsView = "supplier";

  const cntFail = rows.filter(r => r.status === "FAIL").length;
  const cntMiss = rows.filter(r => r.status === "MISSING").length;
  const cntRev = rows.filter(r => r.status === "REVIEW").length;
  const cntOpen = rows.filter(r => (r.review_status || "open") === "open").length;

  root.innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card" style="cursor:pointer" data-exkpi=""><div class="kpi-label">All Issues</div><div class="kpi-value">${rows.length}</div><div class="kpi-sub">${cntOpen} still open</div></div>
      <div class="kpi-card kpi-fail" style="cursor:pointer" data-exkpi="FAIL"><div class="kpi-label">Failed Checks</div><div class="kpi-value val-fail">${cntFail}</div><div class="kpi-sub">Outside allowed limits</div></div>
      <div class="kpi-card kpi-warn" style="cursor:pointer" data-exkpi="MISSING"><div class="kpi-label">Missing Docs</div><div class="kpi-value val-warn">${cntMiss}</div><div class="kpi-sub">Required files not uploaded</div></div>
      <div class="kpi-card kpi-review" style="cursor:pointer" data-exkpi="REVIEW"><div class="kpi-label">Needs Review</div><div class="kpi-value val-review">${cntRev}</div><div class="kpi-sub">Unclear or low confidence</div></div>
    </div>

    <div class="card" style="margin-bottom:14px">
      <div class="card-header">
        <div>
          <h2 class="card-title">Issues to Fix</h2>
          <span class="card-sub">${canEdit ? "Plain-English summary of every problem, what was expected vs found, and what to do next" : "Read-only summary — switch to QA Manager to mark issues resolved"}</span>
        </div>
        <div class="seg-view" id="exViewToggle">
          <button type="button" data-mode="supplier" class="${state.exceptionsView === "supplier" ? "active" : ""}">By Supplier</button>
          <button type="button" data-mode="batch" class="${state.exceptionsView === "batch" ? "active" : ""}">By Batch</button>
          <button type="button" data-mode="type" class="${state.exceptionsView === "type" ? "active" : ""}">By Problem Type</button>
        </div>
      </div>
      <div class="card-body" style="padding-bottom:12px">
        <div class="filters-bar" style="margin-bottom:0">
          <input id="exSearch" class="input search-input" placeholder="Search problem, batch, product, or supplier…" />
          <select id="exSupplier" class="select"><option value="">All Suppliers (${suppliers.length})</option>${suppliers.map(s => `<option value="${esc(s)}" ${state.exceptionsSupplier === s ? "selected" : ""}>${esc(s)}</option>`).join("")}</select>
          <select id="exStatus" class="select"><option value="">All Issue Types</option><option value="FAIL">Failed Checks</option><option value="MISSING">Missing Docs</option><option value="REVIEW">Needs Review</option></select>
          <select id="exSev" class="select"><option value="">All Priorities</option><option value="critical">Urgent</option><option value="major">Important</option><option value="minor">Minor</option></select>
          <select id="exRev" class="select"><option value="">All Progress</option><option value="open">Open</option><option value="confirmed">Confirmed</option><option value="resolved">Resolved</option><option value="waived">Waived</option></select>
        </div>
      </div>
    </div>
    <div id="exContainer" class="group-stack"></div>
  `;

  const issueCardHtml = (f) => {
    const b = batchMap[f.batch_id] || {};
    const isDone = ["resolved", "waived"].includes(f.review_status);
    const title = f.rule_name || f.category || f.rule_id;
    const foundClean = _cleanFoundValue(f.found);
    const cmpCls = f.status === "FAIL" ? "cmp-box-bad" : f.status === "MISSING" ? "cmp-box-warn" : "";
    const statusWord = f.status === "FAIL" ? "Failed" : f.status === "MISSING" ? "Missing" : "Needs Review";
    const foundLbl = f.status === "MISSING" ? "Status" : "Found";

    return `<div class="issue-card st-${esc(f.status)} ${isDone ? "is-done" : ""}">
      <div class="issue-top">
        <div class="issue-title-row">
          <span class="issue-title">${esc(title)}</span>
          <span class="pill pill-${esc(f.status)}">${statusWord}</span>
          ${_priorityBadge(f.severity)}
          <span class="issue-rule-tag">${esc(f.rule_id)}</span>
          ${isDone ? `<span class="pill pill-resolved">${esc(f.review_status)}</span>` : ""}
        </div>
        ${f.batch_id ? `<button type="button" class="issue-batch-chip" data-open-batch="${esc(f.batch_id)}">${productIcon(b.product)} ${esc(f.batch_id)}${b.product ? ` · ${esc(b.product)}` : ""}</button>` : `<span class="pill pill-unlinked">Unlinked file</span>`}
      </div>

      <div class="issue-compare">
        <div class="cmp-box"><span>Expected</span><strong>${esc(f.expected || "Must meet limit")}</strong></div>
        <span class="muted">→</span>
        <div class="cmp-box ${cmpCls}"><span>${foundLbl}</span><strong>${esc(f.status === "MISSING" ? "Not found in uploaded files" : foundClean)}</strong></div>
      </div>

      <div class="issue-tip">${esc(_plainNextStep(f))}</div>

      <div class="issue-bottom">
        <div class="issue-actions">
          ${f.document_id ? `<button type="button" class="btn btn-secondary btn-xs" data-ev="${esc(f.document_id)}" data-loc="${esc(f.source_location || "")}">View Proof</button>` : ""}
          ${f.batch_id ? `<button type="button" class="btn btn-secondary btn-xs" data-open-batch="${esc(f.batch_id)}">Open Batch →</button>` : ""}
          ${f.batch_id ? `<button type="button" class="btn btn-secondary btn-xs" data-ask-why="${esc(f.batch_id)}" data-ask-rule="${esc(title)}">Ask AI Why</button>` : ""}
          ${f.source_location ? `<span class="muted" style="font-size:11px;margin-left:4px">${esc(f.source_location)}</span>` : ""}
        </div>

        ${canEdit ? `<div class="issue-triage">
          <select class="select" id="rs_${esc(f.finding_id)}" aria-label="Progress status">
            ${[["open","Open"],["confirmed","Confirmed"],["resolved","Resolved"],["waived","Waived"]].map(([v,lbl]) => `<option value="${v}" ${f.review_status === v ? "selected" : ""}>${lbl}</option>`).join("")}
          </select>
          <input class="input" id="rn_${esc(f.finding_id)}" value="${esc(f.review_notes || "")}" placeholder="Optional note…" />
          <button type="button" class="btn btn-primary btn-xs" data-save="${esc(f.finding_id)}">Save</button>
        </div>` : `<div class="muted" style="font-size:11.5px">${f.review_notes ? `Note: ${esc(f.review_notes)}` : ""}</div>`}
      </div>
    </div>`;
  };

  const paint = () => {
    const q = root.querySelector("#exSearch").value.trim().toLowerCase();
    const sp = root.querySelector("#exSupplier").value;
    const st = root.querySelector("#exStatus").value;
    const sv = root.querySelector("#exSev").value;
    const rv = root.querySelector("#exRev").value;
    state.exceptionsSupplier = sp;

    const list = rows.filter(r => {
      const b = batchMap[r.batch_id] || {};
      const hay = `${r.rule_id} ${r.rule_name || ""} ${r.category || ""} ${r.batch_id || ""} ${b.product || ""} ${r.supplier_id || ""} ${r.found || ""} ${r.message || ""}`.toLowerCase();
      return (!q || hay.includes(q)) &&
        (!sp || (r.supplier_id || "UNLINKED") === sp) &&
        (!st || r.status === st) &&
        (!sv || r.severity === sv) &&
        (!rv || r.review_status === rv);
    });

    const container = root.querySelector("#exContainer");
    if (!list.length) {
      container.innerHTML = `<div class="card"><div class="empty-state"><h3>No matching issues</h3><p>Try clearing a filter or search term.</p></div></div>`;
      return;
    }

    if (state.exceptionsView === "supplier") {
      const grpKeys = [...new Set(list.map(r => r.supplier_id || "UNLINKED"))].sort();
      container.innerHTML = grpKeys.map(sid => {
        const sub = list.filter(r => (r.supplier_id || "UNLINKED") === sid);
        const fC = sub.filter(x => x.status === "FAIL").length;
        const mC = sub.filter(x => x.status === "MISSING").length;
        const uC = sub.filter(x => x.severity === "critical").length;
        const cls = fC > 0 ? "group-fail" : mC > 0 ? "group-warn" : "group-remaining";
        const bCls = fC > 0 ? "sup-badge-fail" : mC > 0 ? "sup-badge-warn" : "sup-badge-rem";
        const sName = supNameMap[sid] || (sid === "UNLINKED" ? "Files without a Supplier ID" : "");
        return `<details open class="group-card ${cls}">
          <summary class="group-card-summary">
            <div class="group-head-left">
              <span class="group-chevron">▾</span>
              <span class="sup-badge ${bCls}">${esc(sid)}</span>
              <span class="group-title">${esc(sName || sid)}</span>
            </div>
            <div class="group-head-right">
              ${uC ? `<span class="group-chip group-chip-fail">${uC} urgent</span>` : ""}
              ${fC ? `<span class="group-chip group-chip-fail">${fC} failed</span>` : ""}
              ${mC ? `<span class="group-chip group-chip-warn">${mC} missing</span>` : ""}
              <span class="group-chip">${sub.length} total</span>
            </div>
          </summary>
          <div class="group-body"><div class="issue-list">${sub.map(issueCardHtml).join("")}</div></div>
        </details>`;
      }).join("");
    } else if (state.exceptionsView === "batch") {
      const grpKeys = [...new Set(list.map(r => r.batch_id || "UNLINKED"))].sort();
      container.innerHTML = grpKeys.map(bid => {
        const sub = list.filter(r => (r.batch_id || "UNLINKED") === bid);
        const b = batchMap[bid] || {};
        const fC = sub.filter(x => x.status === "FAIL").length;
        const mC = sub.filter(x => x.status === "MISSING").length;
        const cls = fC > 0 ? "group-fail" : mC > 0 ? "group-warn" : "group-remaining";
        const bCls = fC > 0 ? "sup-badge-fail" : mC > 0 ? "sup-badge-warn" : "sup-badge-rem";
        return `<details open class="group-card ${cls}">
          <summary class="group-card-summary">
            <div class="group-head-left">
              <span class="group-chevron">▾</span>
              <span class="sup-badge ${bCls}">${esc(bid)}</span>
              <span class="group-title">${b.product ? `${productIcon(b.product)} ${esc(b.product)}` : "Unlinked files"}${b.supplier_id ? ` · ${esc(b.supplier_id)}` : ""}</span>
            </div>
            <div class="group-head-right">
              ${fC ? `<span class="group-chip group-chip-fail">${fC} failed</span>` : ""}
              ${mC ? `<span class="group-chip group-chip-warn">${mC} missing</span>` : ""}
              ${bid !== "UNLINKED" ? `<button type="button" class="btn btn-secondary btn-xs" data-open-batch="${esc(bid)}" onclick="event.stopPropagation()">Open Batch →</button>` : ""}
            </div>
          </summary>
          <div class="group-body"><div class="issue-list">${sub.map(issueCardHtml).join("")}</div></div>
        </details>`;
      }).join("");
    } else {
      container.innerHTML = [
        { k: "FAIL", t: "Failed Checks (Outside Limits)", cls: "group-fail", bCls: "sup-badge-fail" },
        { k: "MISSING", t: "Missing Required Documents", cls: "group-warn", bCls: "sup-badge-warn" },
        { k: "REVIEW", t: "Needs Manual Review", cls: "group-remaining", bCls: "sup-badge-rem" },
      ].map(bk => {
        const sub = list.filter(r => r.status === bk.k);
        if (!sub.length) return "";
        return `<details open class="group-card ${bk.cls}">
          <summary class="group-card-summary">
            <div class="group-head-left"><span class="group-chevron">▾</span><span class="sup-badge ${bk.bCls}">${bk.k}</span><span class="group-title">${bk.t}</span></div>
            <div class="group-head-right"><span class="group-chip">${sub.length} issue(s)</span></div>
          </summary>
          <div class="group-body"><div class="issue-list">${sub.map(issueCardHtml).join("")}</div></div>
        </details>`;
      }).join("");
    }

    container.querySelectorAll("[data-open-batch]").forEach(el => {
      if (el.dataset.openBatch) el.onclick = () => navigate("batch", { batchId: el.dataset.openBatch, batchTab: "findings" });
    });
    container.querySelectorAll("[data-ask-why]").forEach(btn => {
      btn.onclick = () => openChatAndAsk(`Why did ${btn.dataset.askBatch} fail ${btn.dataset.askRule}?`);
    });
    container.querySelectorAll("[data-ev]").forEach(btn => btn.onclick = () => openEvidenceModal(btn.dataset.ev, btn.dataset.loc));
    container.querySelectorAll("[data-save]").forEach(btn => btn.onclick = async () => {
      const fid = btn.dataset.save, rStatus = root.querySelector(`#rs_${fid}`).value, rNotes = root.querySelector(`#rn_${fid}`).value;
      try {
        await api(`/api/findings/${encodeURIComponent(fid)}/review`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ review_status: rStatus, review_notes: rNotes }) });
        const item = rows.find(x => x.finding_id === fid); if (item) { item.review_status = rStatus; item.review_notes = rNotes; }
        await refreshOverview();
        paint();
        toast(`Saved as "${rStatus}"`, "ok");
      } catch (err) { toast("Save failed: " + err.message, "error"); }
    });
  };

  paint();
  ["exSearch", "exSupplier", "exStatus", "exSev", "exRev"].forEach(id => {
    const el = root.querySelector("#" + id);
    el.oninput = paint;
    el.onchange = paint;
  });
  root.querySelectorAll("#exViewToggle button").forEach(btn => {
    btn.onclick = () => {
      state.exceptionsView = btn.dataset.mode;
      root.querySelectorAll("#exViewToggle button").forEach(b => b.classList.toggle("active", b === btn));
      paint();
    };
  });
  root.querySelectorAll("[data-exkpi]").forEach(card => {
    card.onclick = () => { root.querySelector("#exStatus").value = card.dataset.exkpi; paint(); };
  });
}

// ---------------- Page 5: Supplier Scorecards (with Sparklines) ----------------
async function renderSuppliersPage(root) {
  await refreshOverview();
  const [data, waste] = await Promise.all([api("/api/suppliers"), fetchWastage()]);
  const sups = data.suppliers || [];
  const wBySup = {};
  (waste?.by_supplier || []).forEach(ws => { wBySup[ws.supplier_id] = ws; });
  const spRows = waste?.by_supplier_product || [];
  const trends = state.analytics?.supplier_trends || {};
  if (!sups.length) { root.innerHTML = `<div class="card"><div class="empty-state"><h3>No supplier metrics yet</h3><p>Run an audit first.</p></div></div>`; return; }

  const repeatRows = [];
  sups.forEach(s => (s.repeat_failure_categories || []).forEach(r => repeatRows.push({
    supplier: `${s.supplier_id} — ${s.supplier_name}`, category: r.category, count: r.batch_count,
    batches: (r.affected_batches || []).map(a => `${a.batch_id} (${a.date})`).join(", "),
  })));

  root.innerHTML = `
    ${waste ? renderWastageHero(waste, { heading: "Total Rejected Stock by Supplier", sub: `Combined failed quantities across all ${sups.length} supplier(s) — see per-supplier wastage below` }) : ""}
    <div class="info-box">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
        <strong>Configurable Supplier Scoring Formula:</strong>
        <button class="btn btn-secondary btn-xs" id="editFormulaBtn">Edit Formula Weights</button>
      </div>
      <div class="formula-box">${esc(data.formula?.formula_text || "")}</div>
      <span style="font-size:12px" class="muted">${esc(data.formula?.note || "")}</span>
    </div>

    ${repeatRows.length ? `<div class="alert-box"><strong>Repeat Failure Alert:</strong> Detected <strong>${repeatRows.length}</strong> recurring failure category pattern(s) across multiple batches.</div>` : ""}

    <div class="grid-2">
      <div class="card"><div class="card-header"><h2 class="card-title">Supplier Quality Score (0–100)</h2></div><div class="card-body">${renderBarChart(sups.map(s => ({ label: s.supplier_id, value: Number(s.score), display: Number(s.score).toFixed(1), color: scoreColor(s.score) })), { maxVal: 100, height: 220 })}</div></div>
      <div class="card"><div class="card-header"><h2 class="card-title">Finding Breakdown by Supplier</h2></div><div class="card-body">${renderStackedBarChart(sups.map(s => ({ label: s.supplier_id, fail: s.fail_count, missing: s.missing_count, review: s.review_count })), [
        { key: "fail", name: "Fail Checks", color: "#dc2626" },
        { key: "missing", name: "Missing Checks", color: "#d97706" },
        { key: "review", name: "Review Checks", color: "#7c3aed" },
      ], { height: 205 })}</div></div>
    </div>

    <div class="card">
      <div class="card-header"><h2 class="card-title">Supplier Scorecard Summary &amp; Trends</h2></div>
      <div class="card-body"><div class="table-wrap"><table>
        <thead><tr><th>Supplier</th><th>Batches</th><th>Trend</th><th>Pass Rate</th><th>Score</th><th>Wasted Qty</th><th>Why Rejected</th><th>Top Product</th><th>Fails</th><th>Missing</th><th>Repeats</th><th>Export</th></tr></thead>
        <tbody>${sups.map(s => {
          const ws = wBySup[s.supplier_id] || {};
          return `<tr>
          <td><strong>${esc(s.supplier_id)}</strong><div class="muted" style="font-size:11.5px">${esc(s.supplier_name)}</div></td>
          <td class="mono">${s.batches_audited}</td>
          <td>${renderSparkline(trends[s.supplier_id] || [])}</td>
          <td class="mono">${Number(s.pass_rate).toFixed(1)}%</td>
          <td>${scoreBar(s.score)}</td>
          <td class="mono">${ws.wasted_batches > 0 ? `<strong class="val-fail">${esc(fmtSupWastedQty(ws))}</strong>` : ws.hold_batches > 0 ? `<strong class="val-warn">Hold ${esc(fmtSupHoldQty(ws))}</strong>` : `<span class="val-pass">0</span>`}</td>
          <td style="font-size:11.5px;max-width:190px">${ws.short_reason ? `<span class="waste-reason-tag">${esc(ws.short_reason)}</span>` : `<span class="muted">—</span>`}</td>
          <td>${ws.top_wasted_product ? `<span class="group-chip group-chip-fail">${productIcon(ws.top_wasted_product)} ${esc(ws.top_wasted_product)}</span>` : `<span class="muted">—</span>`}</td>
          <td class="mono val-fail"><strong>${s.fail_count}</strong></td>
          <td class="mono val-warn"><strong>${s.missing_count}</strong></td>
          <td>${s.repeat_failure_categories.length ? `<span class="pill pill-FAIL">${s.repeat_failure_categories.length} repeat</span>` : `<span class="pill pill-PASS">None</span>`}</td>
          <td><div class="action-pair"><a class="btn btn-primary btn-xs" href="/api/suppliers/${encodeURIComponent(s.supplier_id)}/report.pdf">PDF</a><a class="btn btn-secondary btn-xs" href="/api/suppliers/${encodeURIComponent(s.supplier_id)}/report.csv">CSV</a></div></td>
        </tr>`; }).join("")}</tbody>
      </table></div></div>
    </div>

    ${spRows.length ? `<details class="waste-dropdown">
      <summary>
        <span>📊 Wastage Breakdown: Supplier × Product (${spRows.length} row${spRows.length === 1 ? "" : "s"})</span>
        <span class="muted" style="font-size:11.5px">Click to expand ▾</span>
      </summary>
      <div class="waste-dropdown-body" style="padding:0"><div class="table-wrap"><table>
        <thead><tr><th>Supplier</th><th>Product</th><th>Failed / Total</th><th>Wasted Qty</th><th>On Hold</th><th>Why Rejected</th></tr></thead>
        <tbody>${spRows.map(sp => `<tr>
          <td><span class="sup-badge">${esc(sp.supplier_id)}</span> <span class="muted" style="font-size:11.5px">${esc(sp.supplier_name)}</span></td>
          <td><strong>${productIcon(sp.product)} ${esc(sp.product)}</strong></td>
          <td class="mono">${sp.wasted_batches}/${sp.batches_total}</td>
          <td class="mono">${sp.wasted_qty > 0 ? `<strong class="val-fail">${Math.round(sp.wasted_qty).toLocaleString("en-IN")} ${esc(sp.unit)}</strong>` : `<span class="muted">0</span>`}</td>
          <td class="mono">${sp.hold_qty > 0 ? `<strong class="val-warn">${Math.round(sp.hold_qty).toLocaleString("en-IN")} ${esc(sp.unit)}</strong>` : `<span class="muted">—</span>`}</td>
          <td style="font-size:11.8px">${sp.short_reason ? `<span class="waste-reason-tag">${esc(sp.short_reason)}</span>` : `<span class="muted">—</span>`}</td>
        </tr>`).join("")}</tbody>
      </table></div></div>
    </details>` : ""}

    ${repeatRows.length ? `<div class="card"><div class="card-header"><h2 class="card-title">Repeat Failure Categories &amp; Affected Batches</h2></div><div class="card-body"><div class="table-wrap"><table>
      <thead><tr><th>Supplier</th><th>Failure Category</th><th>Batches Affected</th><th>Batch IDs &amp; Dates</th></tr></thead>
      <tbody>${repeatRows.map(r => `<tr><td>${esc(r.supplier)}</td><td><strong>${esc(r.category)}</strong></td><td class="mono">${r.count}</td><td class="mono">${esc(r.batches)}</td></tr>`).join("")}</tbody>
    </table></div></div></div>` : ""}
  `;
  wireWastageRateButtons(root, () => renderSuppliersPage(root));
  root.querySelector("#editFormulaBtn").onclick = () => { state.rulesTab = "scoring"; navigate("rules"); };
}

// ---------------- Page 6: Audit Reports ----------------
async function renderReportsPage(root) {
  await refreshOverview();
  const runs = await api("/api/audit-runs");
  const batches = state.overview.batches;
  const sups = state.overview.supplier_metrics;

  root.innerHTML = `
    <div class="rules-toolbar">
      <div><strong>Consolidated Audit Ledger</strong><div class="muted" style="font-size:12px">Export every PASS / FAIL / MISSING / REVIEW finding across all batches in one CSV file.</div></div>
      <a class="btn btn-primary btn-sm" href="/api/export/all-findings.csv">Download All Findings CSV</a>
    </div>
    <div class="grid-2">
      <div class="card"><div class="card-header"><h2 class="card-title">Batch Audit Reports</h2><span class="card-sub">Full rule traceability, inventory &amp; SHA-256 hashes</span></div><div class="card-body"><div class="table-wrap"><table>
        <thead><tr><th>Batch ID</th><th>Product</th><th>Status</th><th>Download</th></tr></thead>
        <tbody>${batches.map(b => `<tr><td class="mono"><strong>${esc(b.batch_id)}</strong></td><td>${esc(b.product)}</td><td>${pill(b.audit_status)}</td><td><div class="action-pair"><a class="btn btn-primary btn-xs" href="/api/batches/${encodeURIComponent(b.batch_id)}/report.pdf">PDF</a><a class="btn btn-secondary btn-xs" href="/api/batches/${encodeURIComponent(b.batch_id)}/report.csv">CSV</a></div></td></tr>`).join("")}</tbody>
      </table></div></div></div>
      <div class="card"><div class="card-header"><h2 class="card-title">Supplier Summary Reports</h2><span class="card-sub">Includes formula disclosure &amp; repeat failures</span></div><div class="card-body"><div class="table-wrap"><table>
        <thead><tr><th>Supplier</th><th>Batches</th><th>Score</th><th>Download</th></tr></thead>
        <tbody>${sups.map(s => `<tr><td><strong>${esc(s.supplier_id)}</strong><div class="muted" style="font-size:11px">${esc(s.supplier_name)}</div></td><td class="mono">${s.batches_audited}</td><td class="mono"><strong>${Number(s.score).toFixed(1)}</strong></td><td><div class="action-pair"><a class="btn btn-primary btn-xs" href="/api/suppliers/${encodeURIComponent(s.supplier_id)}/report.pdf">PDF</a><a class="btn btn-secondary btn-xs" href="/api/suppliers/${encodeURIComponent(s.supplier_id)}/report.csv">CSV</a></div></td></tr>`).join("")}</tbody>
      </table></div></div></div>
    </div>
    <div class="card"><div class="card-header"><h2 class="card-title">Audit Run History</h2></div><div class="card-body"><div class="table-wrap"><table>
      <thead><tr><th>Audit ID</th><th>Input Set</th><th>Started (UTC)</th><th>Rules Version</th><th>Status</th><th>Files</th><th>Batches</th><th>Runtime</th></tr></thead>
      <tbody>${runs.map(r => `<tr><td class="mono"><strong>${esc(r.audit_id)}</strong></td><td>${esc(r.input_set)}</td><td class="mono muted">${esc(String(r.started_at || "").slice(0, 19))}</td><td class="mono">${esc(r.rules_version)}</td><td>${pill(r.overall_status)}</td><td class="mono">${r.totals?.files_ingested || 0}</td><td class="mono">${r.totals?.batches || 0}</td><td class="mono">${r.elapsed_seconds}s</td></tr>`).join("")}</tbody>
    </table></div></div></div>
  `;
}

// ---------------- Page 7: Rules & Thresholds (Live Manual Editor) ----------------
async function triggerReaudit(root) {
  showLoading("Re-auditing all batches with updated thresholds...");
  try {
    const res = await api("/api/audit/reaudit", { method: "POST" });
    await refreshOverview();
    toast(`Re-audited ${res.totals.batches} batches in ${res.elapsed_seconds}s — PASS:${res.totals.batches_pass} FAIL:${res.totals.batches_fail} INC:${res.totals.batches_incomplete}`, "ok");
    if (root) await renderRulesPage(root);
  } catch (err) { toast("Re-audit failed: " + err.message, "error"); } finally { hideLoading(); }
}

function renderThresholdInlineInputs(r) {
  const rid = esc(r.rule_id);
  if (r.operator === "min") return `<label class="muted" style="font-size:11px">&ge;</label> <input class="inline-input" type="number" step="any" id="min_${rid}" value="${r.min_value ?? ""}" />`;
  if (r.operator === "max") return `<label class="muted" style="font-size:11px">&le;</label> <input class="inline-input" type="number" step="any" id="max_${rid}" value="${r.max_value ?? ""}" />`;
  if (r.operator === "range") return `<input class="inline-input" type="number" step="any" id="min_${rid}" value="${r.min_value ?? ""}" placeholder="min" /> <span class="muted">to</span> <input class="inline-input" type="number" step="any" id="max_${rid}" value="${r.max_value ?? ""}" placeholder="max" />`;
  if (r.operator === "eq") return `<input class="inline-input inline-input-wide" type="text" id="lim_${rid}" value="${esc(r.limit_value ?? "")}" />`;
  if (r.operator === "in") return `<input class="inline-input inline-input-wide" type="text" id="alv_${rid}" value="${esc((r.allowed_values || []).join(", "))}" />`;
  if (r.operator === "not_empty") return `<span class="muted" style="font-size:11.5px">Must be non-empty</span>`;
  if (r.operator === "date_not_before_batch") return `<span class="muted" style="font-size:11.5px">Date &ge; batch date</span>`;
  return `<span class="muted">${esc(r.expected_display)}</span>`;
}

function openRuleEditorModal(existingRule, rulesVersion, onSaved) {
  const isNew = !existingRule;
  const r = existingRule || {
    rule_id: "", rule_name: "", category: "Custom", document_type: "lab_report", parameter: "",
    operator: "max", min_value: null, max_value: null, limit_value: "", allowed_values: [],
    unit: "", required: true, severity: "major", product_applicability: ["*"], supplier_applicability: ["*"],
    effective_date: new Date().toISOString().slice(0, 10), rule_source: "Manual Web Edit",
    rule_version: rulesVersion, is_verified: false, description: "",
  };
  const modal = document.getElementById("evidenceModal");
  document.getElementById("modalTitle").textContent = isNew ? "Add New Quality Rule" : `Edit Rule: ${r.rule_id}`;
  document.getElementById("modalSub").textContent = "Saves directly to config/quality_rules.yaml";
  document.getElementById("modalRawLink").style.display = "none";
  const body = document.getElementById("modalBody");
  modal.classList.remove("hidden");

  body.innerHTML = `
    <div class="form-grid">
      <div class="form-field"><label>Rule ID</label><input id="m_rule_id" value="${esc(r.rule_id)}" ${isNew ? "" : "readonly"} placeholder="e.g. LAB-009" /></div>
      <div class="form-field"><label>Rule Name</label><input id="m_rule_name" value="${esc(r.rule_name)}" /></div>
      <div class="form-field"><label>Document Type</label><select id="m_doc_type">${["lab_report","collection_reading","cleaning_log","cold_storage_log","supplier_doc"].map(t => `<option value="${t}" ${r.document_type === t ? "selected" : ""}>${t}</option>`).join("")}</select></div>
      <div class="form-field"><label>Parameter Name</label><input id="m_param" value="${esc(r.parameter)}" placeholder="e.g. fat_pct, storage_temp_c" /></div>
      <div class="form-field"><label>Category</label><input id="m_cat" value="${esc(r.category)}" /></div>
      <div class="form-field"><label>Operator</label><select id="m_op">${["min","max","range","eq","in","not_empty","date_not_before_batch"].map(o => `<option value="${o}" ${r.operator === o ? "selected" : ""}>${o}</option>`).join("")}</select></div>
      <div class="form-field span-2" id="m_thresh_box"></div>
      <div class="form-field"><label>Unit</label><input id="m_unit" value="${esc(r.unit)}" /></div>
      <div class="form-field"><label>Severity</label><select id="m_sev">${["critical","major","minor"].map(s => `<option value="${s}" ${r.severity === s ? "selected" : ""}>${s}</option>`).join("")}</select></div>
      <div class="form-field"><label>Products (comma-sep, or *)</label><input id="m_prods" value="${esc((r.product_applicability || ["*"]).join(", "))}" /></div>
      <div class="form-field"><label>Suppliers (comma-sep, or *)</label><input id="m_sups" value="${esc((r.supplier_applicability || ["*"]).join(", "))}" /></div>
      <div class="form-field"><label>Effective Date</label><input type="date" id="m_eff" value="${esc(r.effective_date || "2026-01-01")}" /></div>
      <div class="form-field"><label>Rule Source</label><input id="m_src" value="${esc(r.rule_source || "")}" /></div>
      <div class="form-field span-2"><label>Description</label><textarea id="m_desc" rows="2">${esc(r.description || "")}</textarea></div>
      <div class="form-field"><label class="check-row"><input type="checkbox" id="m_req" ${r.required ? "checked" : ""} /> Required Check</label></div>
      <div class="form-field"><label class="check-row"><input type="checkbox" id="m_ver" ${r.is_verified ? "checked" : ""} /> Verified QA Rule</label></div>
    </div>
    <div style="display:flex;justify-content:flex-end;gap:10px;margin-top:18px;border-top:1px solid var(--border);padding-top:14px">
      <button class="btn btn-secondary" id="m_cancel">Cancel</button>
      <button class="btn btn-primary" id="m_save">${isNew ? "Create Rule" : "Save Changes"}</button>
    </div>
  `;
  const paintThresh = () => {
    const op = body.querySelector("#m_op").value, box = body.querySelector("#m_thresh_box");
    if (op === "min") box.innerHTML = `<label>Minimum Threshold (&ge;)</label><input type="number" step="any" id="m_min" value="${r.min_value ?? ""}" />`;
    else if (op === "max") box.innerHTML = `<label>Maximum Threshold (&le;)</label><input type="number" step="any" id="m_max" value="${r.max_value ?? ""}" />`;
    else if (op === "range") box.innerHTML = `<label>Inclusive Range [Min, Max]</label><div style="display:flex;gap:10px"><input type="number" step="any" id="m_min" value="${r.min_value ?? ""}" style="flex:1" /><input type="number" step="any" id="m_max" value="${r.max_value ?? ""}" style="flex:1" /></div>`;
    else if (op === "eq") box.innerHTML = `<label>Exact Expected Value</label><input type="text" id="m_lim" value="${esc(r.limit_value ?? "")}" />`;
    else if (op === "in") box.innerHTML = `<label>Allowed Values (comma-separated)</label><input type="text" id="m_alv" value="${esc((r.allowed_values || []).join(", "))}" />`;
    else box.innerHTML = `<label>Threshold</label><div class="muted">No numeric limit required for <code>${esc(op)}</code>.</div>`;
  };
  paintThresh(); body.querySelector("#m_op").onchange = paintThresh;
  const closeModal = () => { document.getElementById("modalRawLink").style.display = ""; modal.classList.add("hidden"); };
  body.querySelector("#m_cancel").onclick = closeModal;
  body.querySelector("#m_save").onclick = async () => {
    const op = body.querySelector("#m_op").value;
    const numOrNull = (sel) => { const el = body.querySelector(sel); return el && el.value.trim() !== "" ? Number(el.value) : null; };
    const payload = {
      rule_id: body.querySelector("#m_rule_id").value.trim(), rule_name: body.querySelector("#m_rule_name").value.trim(),
      category: body.querySelector("#m_cat").value.trim(), document_type: body.querySelector("#m_doc_type").value,
      parameter: body.querySelector("#m_param").value.trim(), operator: op,
      min_value: numOrNull("#m_min"), max_value: numOrNull("#m_max"), limit_value: body.querySelector("#m_lim")?.value ?? null,
      allowed_values: (body.querySelector("#m_alv")?.value || "").split(",").map(s => s.trim()).filter(Boolean),
      unit: body.querySelector("#m_unit").value.trim(), required: body.querySelector("#m_req").checked,
      severity: body.querySelector("#m_sev").value,
      product_applicability: body.querySelector("#m_prods").value.split(",").map(s => s.trim()).filter(Boolean),
      supplier_applicability: body.querySelector("#m_sups").value.split(",").map(s => s.trim()).filter(Boolean),
      effective_date: body.querySelector("#m_eff").value, rule_source: body.querySelector("#m_src").value.trim(),
      rule_version: r.rule_version || rulesVersion, is_verified: body.querySelector("#m_ver").checked,
      description: body.querySelector("#m_desc").value.trim(),
    };
    try {
      await api(isNew ? "/api/rules/quality" : `/api/rules/quality/${encodeURIComponent(r.rule_id)}`, { method: isNew ? "POST" : "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      toast(`${isNew ? "Created" : "Updated"} rule ${payload.rule_id}`, "ok"); closeModal(); await onSaved();
    } catch (err) { toast("Save failed: " + err.message, "error"); }
  };
}

function openDocPolicyModal(onSaved) {
  const modal = document.getElementById("evidenceModal");
  document.getElementById("modalTitle").textContent = "Add Required Document Policy";
  document.getElementById("modalSub").textContent = "Saves directly to config/document_requirements.yaml";
  document.getElementById("modalRawLink").style.display = "none";
  const body = document.getElementById("modalBody");
  modal.classList.remove("hidden");
  body.innerHTML = `<div class="form-grid">
    <div class="form-field"><label>Rule ID</label><input id="dp_id" placeholder="DOC-006" /></div>
    <div class="form-field"><label>Document Type</label><input id="dp_type" placeholder="lab_report" /></div>
    <div class="form-field span-2"><label>Rule Name</label><input id="dp_name" /></div>
    <div class="form-field"><label>Severity</label><select id="dp_sev"><option value="critical">critical</option><option value="major">major</option><option value="minor">minor</option></select></div>
    <div class="form-field"><label>Products</label><input id="dp_prods" value="*" /></div>
    <div class="form-field span-2"><label>Description</label><textarea id="dp_desc" rows="2"></textarea></div>
    <div class="form-field"><label class="check-row"><input type="checkbox" id="dp_req" checked /> Required</label></div>
  </div><div style="display:flex;justify-content:flex-end;gap:10px;margin-top:16px"><button class="btn btn-secondary" id="dp_cancel">Cancel</button><button class="btn btn-primary" id="dp_save">Create Policy</button></div>`;
  const closeModal = () => { document.getElementById("modalRawLink").style.display = ""; modal.classList.add("hidden"); };
  body.querySelector("#dp_cancel").onclick = closeModal;
  body.querySelector("#dp_save").onclick = async () => {
    try {
      await api("/api/rules/documents", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({
        rule_id: body.querySelector("#dp_id").value.trim(), document_type: body.querySelector("#dp_type").value.trim(),
        rule_name: body.querySelector("#dp_name").value.trim(), severity: body.querySelector("#dp_sev").value,
        product_applicability: body.querySelector("#dp_prods").value.split(",").map(s => s.trim()).filter(Boolean),
        description: body.querySelector("#dp_desc").value.trim(), required: body.querySelector("#dp_req").checked,
      })});
      toast("Created document policy", "ok"); closeModal(); await onSaved();
    } catch (err) { toast("Save failed: " + err.message, "error"); }
  };
}

async function renderRulesPage(root) {
  const data = await api("/api/rules");
  const canEdit = state.role === "quality";
  root.innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Rules Version</div><div class="kpi-value" style="font-size:20px">${esc(data.rules_version)}</div></div>
      <div class="kpi-card ${data.is_verified ? "kpi-pass" : "kpi-warn"}"><div class="kpi-label">Verification</div><div class="kpi-value ${data.is_verified ? "val-pass" : "val-warn"}" style="font-size:20px">${data.is_verified ? "VERIFIED" : "SYNTHETIC DEMO"}</div></div>
      <div class="kpi-card"><div class="kpi-label">Quality Limit Rules</div><div class="kpi-value">${data.quality_rules.length}</div></div>
      <div class="kpi-card"><div class="kpi-label">Required Doc Policies</div><div class="kpi-value">${data.required_documents.length}</div></div>
    </div>
    ${canEdit ? `<div class="rules-toolbar">
      <div><strong>Live Threshold Editor</strong><div class="muted" style="font-size:12px">Edit any limit, required doc, scoring weight, or confidence threshold — saved directly to YAML.</div></div>
      <div class="action-pair"><button class="btn btn-secondary btn-sm" id="addNewRuleBtn">+ Add Custom Rule</button><button class="btn btn-success btn-sm" id="reauditNowBtn">↻ Re-Audit All Batches</button></div>
    </div>` : `<div class="info-box"><strong>🔒 Read-Only Limits:</strong> Only <strong>QA Manager</strong> has authority to edit quality thresholds, required documents, scoring weights, or re-audit batches. Switch to <em>QA Manager</em> to make changes.</div>`}
    <div class="tabs">
      <button class="tab-btn ${state.rulesTab === "quality" ? "active" : ""}" data-rtab="quality">Parameter Thresholds (${data.quality_rules.length})</button>
      <button class="tab-btn ${state.rulesTab === "docs" ? "active" : ""}" data-rtab="docs">Required Documents (${data.required_documents.length})</button>
      <button class="tab-btn ${state.rulesTab === "scoring" ? "active" : ""}" data-rtab="scoring">Scoring, Status &amp; OCR Thresholds</button>
      <button class="tab-btn ${state.rulesTab === "meta" ? "active" : ""}" data-rtab="meta">Rule Set Metadata</button>
    </div>
    <div id="rulesTabBody"></div>
  `;
  if (canEdit) {
    root.querySelector("#addNewRuleBtn").onclick = () => openRuleEditorModal(null, data.rules_version, () => renderRulesPage(root));
    root.querySelector("#reauditNowBtn").onclick = () => triggerReaudit(root);
  }
  root.querySelectorAll("[data-rtab]").forEach(btn => btn.onclick = () => { state.rulesTab = btn.dataset.rtab; renderRulesPage(root); });
  const body = root.querySelector("#rulesTabBody");

  if (state.rulesTab === "quality") {
    const DOC_META = {
      lab_report: { label: "Laboratory Reports", icon: "🧪" },
      collection_reading: { label: "Collection-Centre Readings", icon: "🥛" },
      cleaning_log: { label: "Cleaning & Sanitation Logs", icon: "🧼" },
      cold_storage_log: { label: "Cold-Storage Logs", icon: "❄️" },
      supplier_doc: { label: "Supplier / Source Documents", icon: "📜" },
    };
    const PRESET_VALUES = {
      antibiotic_residue: ["Negative", "Absent", "Not Detected", "ND", "Nil"],
      adulteration_test: ["Negative", "Absent", "Not Detected", "ND", "Nil"],
      acceptance_status: ["Accepted", "Compliant", "Pass", "OK", "Approved"],
      cleaning_status: ["Completed", "Compliant", "Verified", "Pass", "Done"],
      alarm_status: ["Normal", "OK", "None", "No Alarm", "Clear"],
      certificate_status: ["Valid", "Active", "Compliant", "Approved"],
    };
    const smartStep = (r) => {
      if (r.parameter === "total_bacterial_count") return 10000;
      if (r.parameter === "coliform_count") return 1;
      if (r.parameter === "acidity_pct") return 0.01;
      if (r.parameter === "ph") return 0.05;
      if (r.unit === "C" || r.unit === "hours") return 0.5;
      if (r.unit === "%") return 0.1;
      return 1;
    };

    // Mutable draft copies keyed by rule_id
    const drafts = new Map();
    const dirtyIds = new Set();
    let activeDocFilter = "";
    let searchText = "";
    data.quality_rules.forEach(r => drafts.set(r.rule_id, JSON.parse(JSON.stringify(r))));

    const docTypeList = [...new Set(data.quality_rules.map(r => r.document_type))];
    body.innerHTML = `
      <div class="doc-filter-pills" id="docFilterPills">
        <button class="filter-chip active" data-df="">All Rules <span class="cnt">${data.quality_rules.length}</span></button>
        ${docTypeList.map(dt => {
          const cnt = data.quality_rules.filter(r => r.document_type === dt).length;
          const m = DOC_META[dt] || { label: dt, icon: "📄" };
          return `<button class="filter-chip" data-df="${esc(dt)}">${m.icon} ${esc(m.label)} <span class="cnt">${cnt}</span></button>`;
        }).join("")}
      </div>
      <div class="filters-bar" style="margin-bottom:8px">
        <input id="rSearch" class="input search-input" placeholder="Quick filter by rule ID, parameter, or milk type…" />
        <span class="muted" style="font-size:12px">Use <strong>− / +</strong> buttons or type values directly. Press <strong>Enter</strong> to add a tag.</span>
      </div>
      <div id="rulesCardsHost"></div>
      <div id="stickySaveBar" class="save-bar hidden">
        <div class="save-bar-count"><span class="save-bar-dot"></span><span id="dirtyCountTxt">0 unsaved changes</span></div>
        <div class="action-pair">
          <button class="btn btn-secondary btn-sm" id="sbDiscardBtn">Discard</button>
          <button class="btn btn-primary btn-sm" id="sbSaveAllBtn">Save All</button>
          <button class="btn btn-success btn-sm" id="sbSaveReauditBtn">Save All &amp; Re-Audit</button>
        </div>
      </div>
    `;

    const updateSaveBar = () => {
      const bar = body.querySelector("#stickySaveBar");
      const txt = body.querySelector("#dirtyCountTxt");
      if (dirtyIds.size > 0 && canEdit) {
        bar.classList.remove("hidden");
        txt.textContent = `${dirtyIds.size} unsaved rule change${dirtyIds.size === 1 ? "" : "s"}`;
      } else {
        bar.classList.add("hidden");
      }
    };

    const markDirty = (rid) => {
      dirtyIds.add(rid);
      const card = body.querySelector(`[data-rcard="${rid}"]`);
      if (card) {
        card.classList.add("is-dirty");
        const dot = card.querySelector(".rc-dirty-dot");
        if (dot) dot.style.display = "inline-block";
      }
      updateSaveBar();
    };

    const saveOneRule = async (rid) => {
      const payload = drafts.get(rid);
      if (!payload) return;
      const res = await api(`/api/rules/quality/${encodeURIComponent(rid)}`, {
        method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      const origIdx = data.quality_rules.findIndex(x => x.rule_id === rid);
      if (origIdx >= 0) data.quality_rules[origIdx] = res.rule;
      drafts.set(rid, JSON.parse(JSON.stringify(res.rule)));
      dirtyIds.delete(rid);
      return res.rule;
    };

    const renderThresholdControl = (d) => {
      const rid = esc(d.rule_id);
      const step = smartStep(d);
      const unitBox = `<div class="step-unit"><input type="text" data-unit="${rid}" value="${esc(d.unit)}" ${canEdit ? "" : "readonly"} title="Unit" /></div>`;

      if (d.operator === "min" || d.operator === "max") {
        const key = d.operator === "min" ? "min_value" : "max_value";
        const sym = d.operator === "min" ? "≥" : "≤";
        const val = d[key] ?? "";
        return `<div class="rc-control-label"><span>Threshold (${d.operator === "min" ? "Minimum allowed" : "Maximum allowed"})</span><span class="mono">step ±${step.toLocaleString()}</span></div>
          <div class="stepper-row">
            <div class="stepper-group">
              <span class="stepper-op">${sym}</span>
              ${canEdit ? `<button type="button" class="step-btn" data-step="${rid}" data-key="${key}" data-delta="-${step}" title="Decrease">−</button>` : ""}
              <input class="step-input" type="number" step="any" data-num="${rid}" data-key="${key}" value="${val}" ${canEdit ? "" : "readonly"} style="width:${d.parameter === 'total_bacterial_count' ? '120px' : '88px'}" />
              ${canEdit ? `<button type="button" class="step-btn" data-step="${rid}" data-key="${key}" data-delta="${step}" title="Increase">+</button>` : ""}
              ${unitBox}
            </div>
          </div>`;
      }
      if (d.operator === "range") {
        return `<div class="rc-control-label"><span>Inclusive Allowed Range</span><span class="mono">step ±${step}</span></div>
          <div class="stepper-row">
            <div class="stepper-group">
              <span class="stepper-op">Min</span>
              ${canEdit ? `<button type="button" class="step-btn" data-step="${rid}" data-key="min_value" data-delta="-${step}">−</button>` : ""}
              <input class="step-input" style="width:72px" type="number" step="any" data-num="${rid}" data-key="min_value" value="${d.min_value ?? ""}" ${canEdit ? "" : "readonly"} />
              ${canEdit ? `<button type="button" class="step-btn" data-step="${rid}" data-key="min_value" data-delta="${step}">+</button>` : ""}
            </div>
            <span class="range-dash">to</span>
            <div class="stepper-group">
              <span class="stepper-op">Max</span>
              ${canEdit ? `<button type="button" class="step-btn" data-step="${rid}" data-key="max_value" data-delta="-${step}">−</button>` : ""}
              <input class="step-input" style="width:72px" type="number" step="any" data-num="${rid}" data-key="max_value" value="${d.max_value ?? ""}" ${canEdit ? "" : "readonly"} />
              ${canEdit ? `<button type="button" class="step-btn" data-step="${rid}" data-key="max_value" data-delta="${step}">+</button>` : ""}
              ${unitBox}
            </div>
          </div>`;
      }
      if (d.operator === "eq") {
        return `<div class="rc-control-label"><span>Exact Expected Value</span></div>
          <input class="input" style="width:100%" data-eq="${rid}" value="${esc(d.limit_value ?? "")}" ${canEdit ? "" : "readonly"} placeholder="Type exact required value…" />`;
      }
      if (d.operator === "in") {
        const vals = d.allowed_values || [];
        const presets = (PRESET_VALUES[d.parameter] || []).filter(p => !vals.some(v => v.toLowerCase() === p.toLowerCase()));
        return `<div class="rc-control-label"><span>Accepted Values (${vals.length} selected)</span><span class="muted">press Enter to add</span></div>
          <div class="chip-editor" data-chipbox="${rid}">
            ${vals.map((v, i) => `<span class="val-chip">${esc(v)}${canEdit ? `<button type="button" data-rmchip="${rid}" data-idx="${i}" title="Remove">×</button>` : ""}</span>`).join("")}
            ${canEdit ? `<input class="chip-add-input" data-addchip="${rid}" placeholder="+ Add accepted value…" />` : ""}
          </div>
          ${canEdit && presets.length ? `<div class="preset-chips"><span class="muted" style="font-size:10.5px">Quick add:</span>${presets.map(p => `<button type="button" class="preset-chip" data-preset="${rid}" data-val="${esc(p)}">+ ${esc(p)}</button>`).join("")}</div>` : ""}`;
      }
      if (d.operator === "not_empty") {
        return `<div class="rc-control-label"><span>Presence Check</span></div>
          <div class="info-box" style="margin:0;padding:8px 11px;font-size:12px">Field must contain a non-empty value (e.g. operator name / sign-off).</div>`;
      }
      if (d.operator === "date_not_before_batch") {
        return `<div class="rc-control-label"><span>Date Validity Rule</span></div>
          <div class="info-box" style="margin:0;padding:8px 11px;font-size:12px">Certificate expiry date must be on or after the batch received date.</div>`;
      }
      return `<div class="muted">${esc(d.expected_display)}</div>`;
    };

    const renderCards = () => {
      const q = searchText.trim().toLowerCase();
      const filtered = [...drafts.values()].filter(r =>
        (!activeDocFilter || r.document_type === activeDocFilter) &&
        (!q || `${r.rule_id} ${r.rule_name} ${r.parameter} ${r.category} ${(r.product_applicability || []).join(" ")}`.toLowerCase().includes(q))
      );

      if (!filtered.length) {
        body.querySelector("#rulesCardsHost").innerHTML = `<div class="card"><div class="empty-state"><h3>No rules match your filter</h3><p>Try another keyword or clear the document-type pill.</p></div></div>`;
        return;
      }

      // Group by document type
      const groups = new Map();
      filtered.forEach(r => {
        if (!groups.has(r.document_type)) groups.set(r.document_type, []);
        groups.get(r.document_type).push(r);
      });

      let html = "";
      groups.forEach((items, dt) => {
        const m = DOC_META[dt] || { label: dt, icon: "📄" };
        html += `<div class="rule-group-header"><div class="rule-group-title">${m.icon} ${esc(m.label)} <span class="prod-pill">${items.length} rule${items.length === 1 ? "" : "s"}</span></div></div>`;
        html += `<div class="rule-cards-grid">` + items.map(d => {
          const rid = esc(d.rule_id);
          const isDirty = dirtyIds.has(d.rule_id);
          const prods = d.product_applicability || ["*"];
          const prodBadges = prods.includes("*") ? `<span class="prod-pill">All Products</span>` : prods.map(p => `<span class="prod-pill">${esc(p)}</span>`).join(" ");
          return `<div class="rule-card ${isDirty ? "is-dirty" : ""}" data-rcard="${rid}">
            <div class="rc-top">
              <div>
                <div class="rc-title-row">
                  <span class="rc-id">${rid}</span>
                  <span class="rc-name">${esc(d.rule_name)}</span>
                  <span class="rc-dirty-dot" style="display:${isDirty ? "inline-block" : "none"}">Unsaved</span>
                </div>
                <div class="rc-meta">
                  <span class="rc-param">${esc(d.parameter)}</span> • ${prodBadges}
                </div>
              </div>
              ${canEdit ? `<div class="action-pair">
                <button type="button" class="btn btn-secondary btn-xs" data-qedit="${rid}" title="Full rule settings">More</button>
                <button type="button" class="btn btn-outline-danger btn-xs" data-qdel="${rid}" title="Delete rule">✕</button>
              </div>` : ""}
            </div>

            <div>${renderThresholdControl(d)}</div>

            <div class="rc-footer">
              <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">
                ${canEdit ? `<div class="seg-group">
                  ${["critical","major","minor"].map(s => `<button type="button" class="seg-btn ${d.severity === s ? `active-${s}` : ""}" data-sev="${rid}" data-val="${s}">${s}</button>`).join("")}
                </div>` : pill(d.severity)}
                <label class="toggle-wrap">
                  <input type="checkbox" data-req="${rid}" ${d.required ? "checked" : ""} ${canEdit ? "" : "disabled"} />
                  <span class="toggle-track"></span>
                  <span>Required</span>
                </label>
              </div>
              ${canEdit ? `<button type="button" class="btn btn-primary btn-xs" data-qsave="${rid}">Save Rule</button>` : ""}
            </div>
          </div>`;
        }).join("") + `</div>`;
      });

      const host = body.querySelector("#rulesCardsHost");
      host.innerHTML = html;
      updateSaveBar();
      if (!canEdit) return;

      // Numeric steppers (− / +)
      host.querySelectorAll("[data-step]").forEach(btn => btn.onclick = () => {
        const rid = btn.dataset.step, key = btn.dataset.key, delta = Number(btn.dataset.delta);
        const d = drafts.get(rid);
        const cur = Number(d[key] ?? 0);
        const next = Math.round((cur + delta) * 10000) / 10000;
        d[key] = next;
        const inp = host.querySelector(`[data-num="${rid}"][data-key="${key}"]`);
        if (inp) inp.value = next;
        markDirty(rid);
      });
      // Direct numeric input
      host.querySelectorAll("[data-num]").forEach(inp => inp.oninput = () => {
        const rid = inp.dataset.num, key = inp.dataset.key;
        drafts.get(rid)[key] = inp.value.trim() === "" ? null : Number(inp.value);
        markDirty(rid);
      });
      // Unit input
      host.querySelectorAll("[data-unit]").forEach(inp => inp.oninput = () => {
        const rid = inp.dataset.unit;
        drafts.get(rid).unit = inp.value.trim();
        markDirty(rid);
      });
      // Exact eq input
      host.querySelectorAll("[data-eq]").forEach(inp => inp.oninput = () => {
        const rid = inp.dataset.eq;
        drafts.get(rid).limit_value = inp.value;
        markDirty(rid);
      });
      // Chip remove
      host.querySelectorAll("[data-rmchip]").forEach(btn => btn.onclick = () => {
        const rid = btn.dataset.rmchip, idx = Number(btn.dataset.idx);
        const d = drafts.get(rid);
        d.allowed_values = (d.allowed_values || []).filter((_, i) => i !== idx);
        dirtyIds.add(rid);
        renderCards();
      });
      // Chip add via Enter
      host.querySelectorAll("[data-addchip]").forEach(inp => {
        inp.onkeydown = (e) => {
          if (e.key === "Enter" || e.key === ",") {
            e.preventDefault();
            const val = inp.value.replace(/,/g, "").trim();
            if (!val) return;
            const rid = inp.dataset.addchip, d = drafts.get(rid);
            if (!d.allowed_values) d.allowed_values = [];
            if (!d.allowed_values.some(v => v.toLowerCase() === val.toLowerCase())) d.allowed_values.push(val);
            dirtyIds.add(rid);
            renderCards();
          }
        };
      });
      // Preset chip add
      host.querySelectorAll("[data-preset]").forEach(btn => btn.onclick = () => {
        const rid = btn.dataset.preset, val = btn.dataset.val, d = drafts.get(rid);
        if (!d.allowed_values) d.allowed_values = [];
        if (!d.allowed_values.some(v => v.toLowerCase() === val.toLowerCase())) d.allowed_values.push(val);
        dirtyIds.add(rid);
        renderCards();
      });
      // Segmented severity buttons
      host.querySelectorAll("[data-sev]").forEach(btn => btn.onclick = () => {
        const rid = btn.dataset.sev, val = btn.dataset.val;
        drafts.get(rid).severity = val;
        const card = btn.closest(".rule-card");
        card.querySelectorAll("[data-sev]").forEach(b => {
          b.className = `seg-btn ${b.dataset.val === val ? `active-${val}` : ""}`;
        });
        markDirty(rid);
      });
      // Required toggle switch
      host.querySelectorAll("[data-req]").forEach(chk => chk.onchange = () => {
        const rid = chk.dataset.req;
        drafts.get(rid).required = chk.checked;
        markDirty(rid);
      });
      // Save single rule
      host.querySelectorAll("[data-qsave]").forEach(btn => btn.onclick = async () => {
        const rid = btn.dataset.qsave;
        try {
          const saved = await saveOneRule(rid);
          renderCards();
          toast(`Saved ${rid} → ${saved.expected_display}`, "ok");
        } catch (err) { toast("Save failed: " + err.message, "error"); }
      });
      // Full edit modal
      host.querySelectorAll("[data-qedit]").forEach(btn => btn.onclick = () => {
        const orig = data.quality_rules.find(x => x.rule_id === btn.dataset.qedit);
        if (orig) openRuleEditorModal(orig, data.rules_version, () => renderRulesPage(root));
      });
      // Delete rule
      host.querySelectorAll("[data-qdel]").forEach(btn => btn.onclick = async () => {
        const rid = btn.dataset.qdel;
        if (!confirm(`Delete rule ${rid}?`)) return;
        try {
          await api(`/api/rules/quality/${encodeURIComponent(rid)}`, { method: "DELETE" });
          toast(`Deleted ${rid}`, "ok");
          await renderRulesPage(root);
        } catch (err) { toast("Delete failed: " + err.message, "error"); }
      });
    };

    // Wire filter chips & search
    body.querySelectorAll("[data-df]").forEach(chip => chip.onclick = () => {
      activeDocFilter = chip.dataset.df;
      body.querySelectorAll("[data-df]").forEach(c => c.classList.toggle("active", c === chip));
      renderCards();
    });
    body.querySelector("#rSearch").oninput = (e) => { searchText = e.target.value; renderCards(); };

    // Wire floating Save All bar
    body.querySelector("#sbDiscardBtn").onclick = () => {
      dirtyIds.clear();
      data.quality_rules.forEach(r => drafts.set(r.rule_id, JSON.parse(JSON.stringify(r))));
      renderCards();
      toast("Discarded unsaved changes", "ok");
    };
    const saveAll = async (andReaudit) => {
      const ids = [...dirtyIds];
      if (!ids.length) return;
      showLoading(`Saving ${ids.length} rule change(s)...`);
      try {
        for (const rid of ids) await saveOneRule(rid);
        renderCards();
        toast(`Saved ${ids.length} rule(s) to YAML`, "ok");
        if (andReaudit) await triggerReaudit(root);
      } catch (err) {
        toast("Save failed: " + err.message, "error");
      } finally {
        hideLoading();
      }
    };
    body.querySelector("#sbSaveAllBtn").onclick = () => saveAll(false);
    body.querySelector("#sbSaveReauditBtn").onclick = () => saveAll(true);

    renderCards();
  } else if (state.rulesTab === "docs") {
    body.innerHTML = `<div class="card"><div class="card-header"><h2 class="card-title">Required Document Policies</h2>${canEdit ? `<button class="btn btn-secondary btn-sm" id="addDocPolBtn">+ Add Policy</button>` : ""}</div><div class="card-body"><div class="table-wrap"><table>
      <thead><tr><th>Rule ID</th><th>Doc Type</th><th>Rule Name</th><th>Required</th><th>Severity</th><th>Products</th><th>Description</th><th>Action</th></tr></thead>
      <tbody>${data.required_documents.map(d => {
        const id = esc(d.rule_id);
        return `<tr><td class="mono"><strong>${id}</strong></td><td class="mono">${esc(d.document_type)}</td>
          <td>${canEdit ? `<input class="inline-input inline-input-wide" id="dp_name_${id}" value="${esc(d.rule_name)}" />` : esc(d.rule_name)}</td>
          <td style="text-align:center">${canEdit ? `<input type="checkbox" id="dp_req_${id}" ${d.required ? "checked" : ""} />` : (d.required ? "Yes" : "No")}</td>
          <td>${canEdit ? `<select class="inline-select" id="dp_sev_${id}">${["critical","major","minor"].map(s => `<option value="${s}" ${d.severity === s ? "selected" : ""}>${s}</option>`).join("")}</select>` : pill(d.severity)}</td>
          <td>${canEdit ? `<input class="inline-input" style="width:90px" id="dp_pr_${id}" value="${esc((d.product_applicability || ["*"]).join(", "))}" />` : esc((d.product_applicability || []).join(", "))}</td>
          <td>${canEdit ? `<input class="inline-input inline-input-wide" style="width:210px" id="dp_de_${id}" value="${esc(d.description)}" />` : esc(d.description)}</td>
          <td>${canEdit ? `<div class="action-pair"><button class="btn btn-primary btn-xs" data-dpsave="${id}">Save</button><button class="btn btn-outline-danger btn-xs" data-dpdel="${id}">✕</button></div>` : "—"}</td></tr>`;
      }).join("")}</tbody>
    </table></div></div></div>`;
    if (canEdit) {
      body.querySelector("#addDocPolBtn").onclick = () => openDocPolicyModal(() => renderRulesPage(root));
      body.querySelectorAll("[data-dpsave]").forEach(btn => btn.onclick = async () => {
        const id = btn.dataset.dpsave, orig = data.required_documents.find(x => x.rule_id === id);
        try {
          await api(`/api/rules/documents/${encodeURIComponent(id)}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({
            ...orig, rule_name: body.querySelector(`#dp_name_${id}`).value.trim(), required: body.querySelector(`#dp_req_${id}`).checked,
            severity: body.querySelector(`#dp_sev_${id}`).value, product_applicability: body.querySelector(`#dp_pr_${id}`).value.split(",").map(s => s.trim()).filter(Boolean),
            description: body.querySelector(`#dp_de_${id}`).value.trim(),
          })});
          toast(`Saved policy ${id}`, "ok");
        } catch (err) { toast("Save failed: " + err.message, "error"); }
      });
      body.querySelectorAll("[data-dpdel]").forEach(btn => btn.onclick = async () => {
        const id = btn.dataset.dpdel; if (!confirm(`Delete policy ${id}?`)) return;
        try { await api(`/api/rules/documents/${encodeURIComponent(id)}`, { method: "DELETE" }); toast(`Deleted ${id}`, "ok"); await renderRulesPage(root); } catch (err) { toast("Delete failed: " + err.message, "error"); }
      });
    }
  } else if (state.rulesTab === "scoring") {
    const sc = data.scoring_config || {}, bsp = sc.batch_status_policy || {}, bsf = sc.batch_score_formula || {}, bp = bsf.penalties || {}, ssf = sc.supplier_score_formula || {}, ext = sc.extraction_thresholds || {}, ev = sc.evaluation || {};
    const failSevs = new Set(bsp.fail_on_severities || ["critical"]), dis = canEdit ? "" : "disabled";
    body.innerHTML = `
      <div class="grid-2">
        <div class="card"><div class="card-header"><h2 class="card-title">Batch Overall Status Policy</h2></div><div class="card-body">
          <div class="form-field" style="margin-bottom:12px"><label>Mark Batch FAIL if any rule fails with severity:</label>
            <div style="display:flex;gap:14px;padding-top:4px"><label class="check-row"><input type="checkbox" id="sc_fs_crit" ${failSevs.has("critical") ? "checked" : ""} ${dis}/> critical</label><label class="check-row"><input type="checkbox" id="sc_fs_maj" ${failSevs.has("major") ? "checked" : ""} ${dis}/> major</label><label class="check-row"><input type="checkbox" id="sc_fs_min" ${failSevs.has("minor") ? "checked" : ""} ${dis}/> minor</label></div>
          </div>
          <div class="form-grid"><div class="form-field"><label>FAIL if Major Fails &ge;</label><input type="number" id="sc_maj_gte" value="${bsp.fail_on_major_count_gte ?? 99}" ${dis}/></div>
            <div class="form-field" style="justify-content:center;gap:8px;padding-top:16px"><label class="check-row"><input type="checkbox" id="sc_inc_miss" ${bsp.incomplete_on_missing !== false ? "checked" : ""} ${dis}/> INCOMPLETE on MISSING</label><label class="check-row"><input type="checkbox" id="sc_inc_rev" ${bsp.incomplete_on_review !== false ? "checked" : ""} ${dis}/> INCOMPLETE on REVIEW</label></div>
          </div>
        </div></div>
        <div class="card"><div class="card-header"><h2 class="card-title">Extraction, OCR &amp; Eval Thresholds</h2></div><div class="card-body">
          <div class="form-grid-3">
            <div class="form-field"><label>Min Auto-Pass Conf.</label><input type="number" step="0.01" min="0" max="1" id="sc_conf_pass" value="${ext.min_confidence_for_auto_pass ?? 0.75}" ${dis}/></div>
            <div class="form-field"><label>Min OCR Conf.</label><input type="number" step="0.01" min="0" max="1" id="sc_conf_ocr" value="${ext.min_ocr_confidence ?? 0.70}" ${dis}/></div>
            <div class="form-field"><label>Native PDF Min Chars</label><input type="number" step="1" id="sc_pdf_chars" value="${ext.min_text_chars_for_native_pdf ?? 60}" ${dis}/></div>
          </div><hr style="border:none;border-top:1px solid var(--border);margin:14px 0" />
          <div class="form-grid-3">
            <div class="form-field"><label>Eval Abs Tol.</label><input type="number" step="0.01" id="sc_ev_abs" value="${ev.numeric_tolerance_abs ?? 0.05}" ${dis}/></div>
            <div class="form-field"><label>Eval Rel Tol.</label><input type="number" step="0.005" id="sc_ev_rel" value="${ev.numeric_tolerance_rel ?? 0.01}" ${dis}/></div>
            <div class="form-field"><label>Manual Min / Doc</label><input type="number" step="0.5" id="sc_ev_min" value="${ev.manual_minutes_per_document ?? 4.5}" ${dis}/></div>
          </div>
        </div></div>
      </div>
      <div class="grid-2">
        <div class="card"><div class="card-header"><h2 class="card-title">Batch Score Formula Weights</h2></div><div class="card-body">
          <div class="formula-box" id="bf_preview">${esc(bsf.formula_text || "")}</div>
          <div class="form-grid-3">
            <div class="form-field"><label>Base Score</label><input type="number" id="sc_b_base" value="${bsf.base_score ?? 100}" ${dis}/></div>
            <div class="form-field"><label>Critical Fail</label><input type="number" id="sc_b_crit" value="${bp.critical_fail ?? 25}" ${dis}/></div>
            <div class="form-field"><label>Major Fail</label><input type="number" id="sc_b_maj" value="${bp.major_fail ?? 12}" ${dis}/></div>
            <div class="form-field"><label>Minor Fail</label><input type="number" id="sc_b_min" value="${bp.minor_fail ?? 5}" ${dis}/></div>
            <div class="form-field"><label>Missing</label><input type="number" id="sc_b_miss" value="${bp.missing ?? 15}" ${dis}/></div>
            <div class="form-field"><label>Review</label><input type="number" id="sc_b_rev" value="${bp.review ?? 8}" ${dis}/></div>
          </div>
        </div></div>
        <div class="card"><div class="card-header"><h2 class="card-title">Supplier Scorecard Formula Weights</h2></div><div class="card-body">
          <div class="formula-box" id="sf_preview">${esc(ssf.formula_text || "")}</div>
          <div class="form-grid-3">
            <div class="form-field"><label>Base Score</label><input type="number" id="sc_s_base" value="${ssf.base_score ?? 100}" ${dis}/></div>
            <div class="form-field"><label>Fail Wt / Batch</label><input type="number" id="sc_s_fail" value="${ssf.fail_weight_per_batch ?? 25}" ${dis}/></div>
            <div class="form-field"><label>Missing Wt / Batch</label><input type="number" id="sc_s_miss" value="${ssf.missing_weight_per_batch ?? 15}" ${dis}/></div>
            <div class="form-field"><label>Review Wt / Batch</label><input type="number" id="sc_s_rev" value="${ssf.review_weight_per_batch ?? 8}" ${dis}/></div>
            <div class="form-field"><label>Repeat Penalty</label><input type="number" id="sc_s_rep" value="${ssf.repeat_category_penalty ?? 10}" ${dis}/></div>
            <div class="form-field"><label>Repeat Min Batches</label><input type="number" min="2" id="sc_s_minb" value="${ssf.repeat_failure_min_batches ?? 2}" ${dis}/></div>
          </div>
        </div></div>
      </div>
      ${canEdit ? `<div style="display:flex;justify-content:flex-end;gap:10px"><button class="btn btn-primary" id="saveScoringBtn">Save Scoring &amp; Thresholds</button><button class="btn btn-success" id="saveAndReauditBtn">Save &amp; Re-Audit All Batches</button></div>` : ""}
    `;
    const updatePrev = () => {
      body.querySelector("#bf_preview").textContent = `max(0, ${body.querySelector("#sc_b_base").value} - ${body.querySelector("#sc_b_crit").value}*critical_fail - ${body.querySelector("#sc_b_maj").value}*major_fail - ${body.querySelector("#sc_b_min").value}*minor_fail - ${body.querySelector("#sc_b_miss").value}*missing - ${body.querySelector("#sc_b_rev").value}*review)`;
      body.querySelector("#sf_preview").textContent = `max(0, ${body.querySelector("#sc_s_base").value} - ${body.querySelector("#sc_s_fail").value}*(fail_count/batches) - ${body.querySelector("#sc_s_miss").value}*(missing_count/batches) - ${body.querySelector("#sc_s_rev").value}*(review_count/batches) - ${body.querySelector("#sc_s_rep").value}*repeat_failure_categories_count)`;
    };
    body.querySelectorAll("input[type='number']").forEach(i => i.addEventListener("input", updatePrev));
    const saveSc = async (thenReaudit) => {
      const sevs = []; if (body.querySelector("#sc_fs_crit").checked) sevs.push("critical"); if (body.querySelector("#sc_fs_maj").checked) sevs.push("major"); if (body.querySelector("#sc_fs_min").checked) sevs.push("minor");
      try {
        await api("/api/rules/scoring", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({
          batch_status_policy: { fail_on_severities: sevs, fail_on_major_count_gte: Number(body.querySelector("#sc_maj_gte").value), incomplete_on_missing: body.querySelector("#sc_inc_miss").checked, incomplete_on_review: body.querySelector("#sc_inc_rev").checked },
          batch_score_formula: { base_score: Number(body.querySelector("#sc_b_base").value), penalties: { critical_fail: Number(body.querySelector("#sc_b_crit").value), major_fail: Number(body.querySelector("#sc_b_maj").value), minor_fail: Number(body.querySelector("#sc_b_min").value), missing: Number(body.querySelector("#sc_b_miss").value), review: Number(body.querySelector("#sc_b_rev").value) } },
          supplier_score_formula: { base_score: Number(body.querySelector("#sc_s_base").value), fail_weight_per_batch: Number(body.querySelector("#sc_s_fail").value), missing_weight_per_batch: Number(body.querySelector("#sc_s_miss").value), review_weight_per_batch: Number(body.querySelector("#sc_s_rev").value), repeat_category_penalty: Number(body.querySelector("#sc_s_rep").value), repeat_failure_min_batches: Number(body.querySelector("#sc_s_minb").value) },
          extraction_thresholds: { min_confidence_for_auto_pass: Number(body.querySelector("#sc_conf_pass").value), min_ocr_confidence: Number(body.querySelector("#sc_conf_ocr").value), min_text_chars_for_native_pdf: Number(body.querySelector("#sc_pdf_chars").value) },
          evaluation: { numeric_tolerance_abs: Number(body.querySelector("#sc_ev_abs").value), numeric_tolerance_rel: Number(body.querySelector("#sc_ev_rel").value), manual_minutes_per_document: Number(body.querySelector("#sc_ev_min").value) },
        })});
        toast("Saved scoring & confidence configuration", "ok");
        if (thenReaudit) await triggerReaudit(root);
      } catch (err) { toast("Save failed: " + err.message, "error"); }
    };
    if (canEdit) {
      body.querySelector("#saveScoringBtn").onclick = () => saveSc(false);
      body.querySelector("#saveAndReauditBtn").onclick = () => saveSc(true);
    }
  } else {
    const m = data.rules_metadata || {}, dis = canEdit ? "" : "disabled";
    body.innerHTML = `<div class="card"><div class="card-header"><h2 class="card-title">Rule Set Version &amp; Verification Status</h2></div><div class="card-body">
      <div class="form-grid">
        <div class="form-field"><label>Rule Set Name</label><input id="md_name" value="${esc(m.rule_set_name || "")}" ${dis}/></div>
        <div class="form-field"><label>Rules Version</label><input id="md_ver" value="${esc(m.rules_version || "")}" ${dis}/></div>
        <div class="form-field"><label>Effective Date</label><input type="date" id="md_eff" value="${esc(m.effective_date || "2026-01-01")}" ${dis}/></div>
        <div class="form-field"><label>Rule Source</label><input id="md_src" value="${esc(m.rule_source || "")}" ${dis}/></div>
        <div class="form-field span-2"><label>Disclaimer</label><textarea id="md_disc" rows="3" ${dis}>${esc(m.disclaimer || "")}</textarea></div>
        <div class="form-field span-2"><label class="check-row"><input type="checkbox" id="md_verified" ${m.is_verified ? "checked" : ""} ${dis}/> Mark as <strong>Verified Official QA Rules</strong> (switches banner to green Verified)</label></div>
      </div>
      ${canEdit ? `<div style="display:flex;justify-content:flex-end;margin-top:16px"><button class="btn btn-primary" id="saveMetaBtn">Save Metadata</button></div>` : ""}
    </div></div>`;
    if (canEdit) body.querySelector("#saveMetaBtn").onclick = async () => {
      try {
        await api("/api/rules/metadata", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({
          rule_set_name: body.querySelector("#md_name").value.trim(), rules_version: body.querySelector("#md_ver").value.trim(),
          effective_date: body.querySelector("#md_eff").value, rule_source: body.querySelector("#md_src").value.trim(),
          disclaimer: body.querySelector("#md_disc").value.trim(), is_verified: body.querySelector("#md_verified").checked,
        })});
        await refreshOverview(); toast("Saved metadata!", "ok"); await renderRulesPage(root);
      } catch (err) { toast("Save failed: " + err.message, "error"); }
    };
  }
}

// ---------------- Page 8: Evaluation & Metrics ----------------
async function renderEvaluationPage(root) {
  const ev = state.evalResult;
  root.innerHTML = `<div class="card"><div class="card-body" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px">
    <div><h2 class="card-title" style="margin-bottom:4px">Ground-Truth Evaluation Benchmark</h2><span class="card-sub">Compares LactaOps outputs against <code>data/synthetic/ground_truth.json</code> (36 mixed files, 7 batches, 19 planted defects).</span></div>
    <button class="btn btn-primary" id="runEvalBtn">Run Ground-Truth Evaluation</button>
  </div></div>${ev ? renderEvalBody(ev) : `<div class="card"><div class="empty-state"><h3>Ready to benchmark</h3><p>Click <strong>Run Ground-Truth Evaluation</strong> to measure extraction accuracy, recall, precision, confusion matrix &amp; speedup.</p></div></div>`}`;
  root.querySelector("#runEvalBtn").onclick = async () => {
    showLoading("Running full extraction, OCR & rules evaluation...");
    try {
      state.evalResult = await api("/api/evaluation/run", { method: "POST" });
      await refreshOverview(); toast(`Evaluation complete — ${state.evalResult.batch_status_accuracy_pct}% batch accuracy`, "ok");
      renderEvaluationPage(root); wireTooltips(root);
    } catch (err) { toast("Evaluation failed: " + err.message, "error"); } finally { hideLoading(); }
  };
}

function renderEvalBody(ev) {
  const labels = ["PASS", "FAIL", "INCOMPLETE"];
  const cmHtml = `<div class="cm-grid"><div></div>${labels.map(l => `<div class="cm-head">Act: ${l}</div>`).join("")}${labels.map(exp => `<div class="cm-head">Exp: ${exp}</div>` + labels.map(act => {
    const v = ev.confusion_matrix?.[exp]?.[act] || 0, isDiag = exp === act;
    return `<div class="cm-cell" style="background:${isDiag ? (v > 0 ? "var(--pass-bg)" : "var(--surface-alt)") : (v > 0 ? "var(--fail-bg)" : "var(--surface-alt)")};color:${isDiag ? (v > 0 ? "var(--pass)" : "var(--text-muted)") : (v > 0 ? "var(--fail)" : "var(--text-muted)")}">${v}</div>`;
  }).join("")).join("")}</div>`;
  const timeItems = [
    { label: "Manual (est.)", value: Number((ev.manual_seconds_estimate / 60).toFixed(1)), display: (ev.manual_seconds_estimate / 60).toFixed(1), color: "#94a3b8" },
    { label: "LactaOps", value: Number((ev.automated_seconds / 60).toFixed(2)), display: (ev.automated_seconds / 60).toFixed(2), color: "#146c2e" },
  ];
  return `
    <div class="kpi-grid">
      <div class="kpi-card kpi-pass"><div class="kpi-label">Extraction Accuracy</div><div class="kpi-value val-pass">${ev.extraction_accuracy_pct}%</div><div class="kpi-sub">${ev.fields_matched}/${ev.fields_total} fields matched</div></div>
      <div class="kpi-card kpi-pass"><div class="kpi-label">Defect Recall</div><div class="kpi-value val-pass">${ev.detection_recall_pct}%</div><div class="kpi-sub">${ev.planted_detected}/${ev.planted_total} planted issues</div></div>
      <div class="kpi-card"><div class="kpi-label">Precision</div><div class="kpi-value val-accent">${ev.precision_pct}%</div><div class="kpi-sub">${ev.false_alarm_rate_pct}% false-alarm rate</div></div>
      <div class="kpi-card kpi-pass"><div class="kpi-label">Batch Accuracy</div><div class="kpi-value val-pass">${ev.batch_status_accuracy_pct}%</div><div class="kpi-sub">${ev.batches_correct}/${ev.batches_total} exact match</div></div>
      <div class="kpi-card kpi-review"><div class="kpi-label">Speedup Factor</div><div class="kpi-value val-review">${ev.speedup_factor}×</div><div class="kpi-sub">${ev.automated_seconds}s automated</div></div>
    </div>
    <div class="grid-2">
      <div class="card"><div class="card-header"><h2 class="card-title">Batch Status Confusion Matrix</h2></div><div class="card-body">${cmHtml}</div></div>
      <div class="card"><div class="card-header"><h2 class="card-title">Prep Time Comparison (Minutes)</h2></div><div class="card-body">${renderBarChart(timeItems, { suffix: " min", height: 210 })}<div class="muted" style="font-size:11.5px;margin-top:6px">${esc(ev.manual_baseline_note || "")}</div></div></div>
    </div>
    <div class="card"><div class="card-header"><h2 class="card-title">Planted Defect Detection (${ev.planted_detected}/${ev.planted_total})</h2></div><div class="card-body"><div class="table-wrap"><table>
      <thead><tr><th>Batch</th><th>Rule</th><th>Defect Type</th><th>Expected</th><th>Detected</th><th>Source</th></tr></thead>
      <tbody>${(ev.defect_details || []).map(d => `<tr><td class="mono"><strong>${esc(d.batch_id)}</strong></td><td class="mono">${esc(d.rule_id)}</td><td>${esc(d.defect_type)}</td><td>${pill(d.expected_status)}</td><td>${d.detected ? `<span class="pill pill-PASS">Detected</span>` : `<span class="pill pill-FAIL">Missed</span>`}</td><td class="mono muted" style="font-size:11.5px">${esc(d.source)}</td></tr>`).join("")}</tbody>
    </table></div></div></div>
  `;
}

// ---------------- Shared Actions & Boot ----------------
async function triggerDemoAudit() {
  showLoading("Processing 36 mixed sample files (PDF, OCR, Excel)…");
  try {
    const res = await api("/api/audit/demo", { method: "POST" });
    await refreshOverview();
    const prods = [...new Set((state.overview.batches || []).map(b => b.product).filter(Boolean))].sort();
    await finishPipelineWithSummary(
      `Broke down 36 mixed files into ${res.totals.batches} batch(es) across ${prods.length} product(s) in ${res.elapsed_seconds}s!`,
      prods
    );
    state.matrixProduct = "";
    state.matrixMonth = "";
    state.matrixFocusBatchId = "";
    state.pulseFilter = "";
    await navigate("pulse");
  } catch (err) { hideLoading(); toast("Demo audit failed: " + err.message, "error"); }
}

// ---------------- Immutable Audit-User Log & User Accounts ----------------
async function renderAuditLogPage(root) {
  const data = await api("/api/audit-log?limit=250");
  const entries = data.entries || [];
  const canManageUsers = state.role === "quality";
  let usersList = [];
  if (canManageUsers) {
    try { usersList = (await api("/api/auth/users")).users || []; } catch (_) {}
  }

  root.innerHTML = `
    <div class="card" style="margin-bottom:14px">
      <div class="card-header">
        <div>
          <h2 class="card-title">Immutable Audit-User Log</h2>
          <span class="card-sub">Append-only trail — survives demo resets &amp; tracks every sign-in, upload, rule edit, and approval</span>
        </div>
        <a class="btn btn-secondary btn-xs" href="/api/audit-log.csv">Export Log CSV</a>
      </div>
      <div class="card-body">
        <div class="filters-bar">
          <select id="alUser" class="select"><option value="">All Users</option>${(data.users || []).map(u => `<option value="${esc(u)}">${esc(u)}</option>`).join("")}</select>
          <select id="alAction" class="select"><option value="">All Actions</option>${(data.actions || []).map(a => `<option value="${esc(a)}">${esc(a)}</option>`).join("")}</select>
          <span class="muted" style="font-size:12px" id="alCount">${entries.length} recorded event(s)</span>
        </div>
        <div class="table-wrap"><table>
          <thead><tr><th>#</th><th>Time (UTC)</th><th>User</th><th>Role</th><th>Action</th><th>Target</th><th>Details</th></tr></thead>
          <tbody id="alTbody"></tbody>
        </table></div>
      </div>
    </div>
    ${canManageUsers ? `
    <div class="card">
      <div class="card-header"><div><h2 class="card-title">User Accounts</h2><span class="card-sub">QA Managers can add real named accounts for auditors, procurement, or shift leads</span></div></div>
      <div class="card-body">
        <div class="table-wrap" style="margin-bottom:14px"><table>
          <thead><tr><th>Username</th><th>Display Name</th><th>Role</th><th>Created (UTC)</th></tr></thead>
          <tbody>${usersList.map(u => `<tr><td class="mono"><strong>${esc(u.username)}</strong></td><td>${esc(u.display_name)}</td><td>${pill(u.role === "quality" ? "PASS" : u.role === "procurement" ? "INCOMPLETE" : "REVIEW").replace(/Passed|Missing Docs|Needs Review|PASS|INCOMPLETE|REVIEW/, esc(u.role))}</td><td class="mono muted">${esc((u.created_at || "").slice(0, 19).replace("T", " "))}</td></tr>`).join("")}</tbody>
        </table></div>
        <form id="newUserForm" style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
          <input id="nuName" class="input" placeholder="username (e.g. ravi_qa)" required />
          <input id="nuDisplay" class="input" placeholder="Full Name" required />
          <select id="nuRole" class="select"><option value="quality">QA Manager</option><option value="procurement">Procurement</option><option value="auditor">External Auditor</option></select>
          <input id="nuPass" type="password" class="input" placeholder="Password (min 4 chars)" required />
          <button type="submit" class="btn btn-primary btn-sm">+ Add User</button>
        </form>
      </div>
    </div>` : ""}
  `;

  const paintLog = () => {
    const uf = root.querySelector("#alUser").value;
    const af = root.querySelector("#alAction").value;
    const list = entries.filter(e => (!uf || e.username === uf) && (!af || e.action === af));
    root.querySelector("#alCount").textContent = `${list.length} of ${entries.length} event(s)`;
    root.querySelector("#alTbody").innerHTML = list.map(e => `<tr>
      <td class="mono muted">${e.log_id}</td>
      <td class="mono" style="font-size:11.5px">${esc((e.timestamp || "").slice(0, 19).replace("T", " "))}</td>
      <td class="mono"><strong>${esc(e.username)}</strong></td>
      <td><span class="rule-badge">${esc(e.role)}</span></td>
      <td><strong>${esc(e.action)}</strong></td>
      <td class="mono" style="font-size:11.5px">${esc(e.target_id || e.target_type || "—")}</td>
      <td style="font-size:11.5px" class="muted">${esc(JSON.stringify(e.details || {}))}</td>
    </tr>`).join("") || `<tr><td colspan="7" class="muted" style="text-align:center;padding:20px">No activity logged yet.</td></tr>`;
  };
  paintLog();
  root.querySelector("#alUser").onchange = paintLog;
  root.querySelector("#alAction").onchange = paintLog;

  const nuForm = root.querySelector("#newUserForm");
  if (nuForm) {
    nuForm.onsubmit = async (ev) => {
      ev.preventDefault();
      try {
        await api("/api/auth/users", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            username: root.querySelector("#nuName").value,
            display_name: root.querySelector("#nuDisplay").value,
            role: root.querySelector("#nuRole").value,
            password: root.querySelector("#nuPass").value,
          }),
        });
        toast("User account created & logged", "ok");
        renderAuditLogPage(root);
      } catch (err) { toast(err.message, "error"); }
    };
  }
}

document.getElementById("authActionBtn").onclick = async () => {
  if (state.user) {
    try { await api("/api/auth/logout", { method: "POST" }); } catch (_) {}
    state.token = "";
    state.user = null;
    state.role = "auditor";
    sessionStorage.removeItem("bg_token");
    updateAuthUI();
    renderSidebar();
    showAuthModal();
  } else {
    showAuthModal();
  }
};

async function performLogin(username, password) {
  const errEl = document.getElementById("authError");
  errEl.classList.add("hidden");
  try {
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Sign in failed");
    state.token = data.token;
    state.user = data.user;
    state.role = data.user.role;
    sessionStorage.setItem("bg_token", data.token);
    updateAuthUI();
    hideAuthModal();
    renderSidebar();
    await refreshOverview();
    toast(`Signed in as ${data.user.display_name}`, "ok");
    navigate(state.page || "overview");
  } catch (err) {
    errEl.textContent = err.message;
    errEl.classList.remove("hidden");
  }
}

document.getElementById("authLoginForm").onsubmit = (e) => {
  e.preventDefault();
  performLogin(document.getElementById("authUsername").value, document.getElementById("authPassword").value);
};
document.querySelectorAll(".demo-acct-btn").forEach(btn => {
  btn.onclick = () => {
    document.getElementById("authUsername").value = btn.dataset.u;
    document.getElementById("authPassword").value = btn.dataset.p;
    performLogin(btn.dataset.u, btn.dataset.p);
  };
});
document.getElementById("goUploadBtn").onclick = () => navigate("upload");

// ---------------- Floating LactaOps Assistant Chatbot ----------------
const chatFab = document.getElementById("chatFab");
const chatDrawer = document.getElementById("chatDrawer");
const chatMessages = document.getElementById("chatMessages");
const chatSuggestions = document.getElementById("chatSuggestions");
const chatForm = document.getElementById("chatForm");
const chatInput = document.getElementById("chatInput");

function renderMiniMarkdown(text) {
  let s = esc(text || "");
  s = s.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  s = s.replace(/\*([^*\n]+?)\*/g, "<em>$1</em>");
  s = s.replace(/`([^`]+?)`/g, "<code>$1</code>");
  const lines = s.split("\n");
  let html = "", listType = null;
  for (const line of lines) {
    if (/^\s*-\s+/.test(line)) {
      if (listType !== "ul") { if (listType) html += `</${listType}>`; html += "<ul>"; listType = "ul"; }
      html += `<li>${line.replace(/^\s*-\s+/, "")}</li>`;
    } else if (/^\s*\d+\.\s+/.test(line)) {
      if (listType !== "ol") { if (listType) html += `</${listType}>`; html += "<ol style='margin:4px 0;padding-left:18px'>"; listType = "ol"; }
      html += `<li style="margin-bottom:4px">${line.replace(/^\s*\d+\.\s+/, "")}</li>`;
    } else {
      if (listType) { html += `</${listType}>`; listType = null; }
      html += line.trim() ? `<div>${line}</div>` : `<div style="height:6px"></div>`;
    }
  }
  if (listType) html += `</${listType}>`;
  return html;
}

function appendChatMessage(role, text, actions = []) {
  const div = document.createElement("div");
  div.className = `chat-msg chat-msg-${role}`;
  div.innerHTML = role === "user" ? esc(text) : renderMiniMarkdown(text);
  if (actions && actions.length) {
    const bar = document.createElement("div");
    bar.className = "chat-actions";
    actions.forEach(act => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-secondary btn-xs";
      btn.textContent = act.label;
      btn.onclick = () => {
        if (act.type === "open_batch" && act.batch_id) navigate("batch", { batchId: act.batch_id });
        else if (act.type === "preview_doc" && act.document_id) openEvidenceModal(act.document_id, act.location || "");
        else if (act.type === "navigate" && act.page) navigate(act.page);
      };
      bar.appendChild(btn);
    });
    div.appendChild(bar);
  }
  chatMessages.appendChild(div);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function setChatSuggestions(items) {
  chatSuggestions.innerHTML = (items || []).slice(0, 4).map(s => `<button type="button" class="chat-sug-chip">${esc(s)}</button>`).join("");
  chatSuggestions.querySelectorAll(".chat-sug-chip").forEach(btn => {
    btn.onclick = () => sendChatMessage(btn.textContent);
  });
}

function resetChatWelcome() {
  state.chatLastBatchId = null;
  state.chatLastSupplierId = null;
  chatMessages.innerHTML = "";
  appendChatMessage("bot", "Hi! I'm the **LactaOps Forensic Assistant**.\nI trace exact files, cells, temperatures, days expired, supplier mismatches, and follow-up questions.\nAsk **\"Why exactly did BG-2026-004 fail?\"** or click a chip below!");
  setChatSuggestions([
    "Which suppliers should we keep or stop?",
    "Should we stop SUP-B?",
    "Why is cold storage failing?",
    "Compare SUP-A and SUP-B",
  ]);
}

async function sendChatMessage(text) {
  const q = (text || "").trim();
  if (!q) return;
  appendChatMessage("user", q);
  chatInput.value = "";
  try {
    const res = await api("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: q,
        active_batch_id: state.page === "batch" ? state.selectedBatchId : null,
        last_batch_id: state.chatLastBatchId || null,
        last_supplier_id: state.chatLastSupplierId || null,
      }),
    });
    if (res.context_batch_id) state.chatLastBatchId = res.context_batch_id;
    if (res.context_supplier_id) state.chatLastSupplierId = res.context_supplier_id;
    appendChatMessage("bot", res.answer, res.actions || []);
    if (res.suggestions && res.suggestions.length) setChatSuggestions(res.suggestions);
  } catch (err) {
    appendChatMessage("bot", `Sorry, I couldn't check that right now: ${err.message}`);
  }
}

function openChatAndAsk(prompt) {
  chatDrawer.classList.remove("hidden");
  chatFab.style.display = "none";
  if (!chatMessages.children.length) resetChatWelcome();
  if (prompt) sendChatMessage(prompt);
}

chatFab.onclick = () => {
  chatDrawer.classList.remove("hidden");
  chatFab.style.display = "none";
  if (!chatMessages.children.length) resetChatWelcome();
  chatInput.focus();
};
document.getElementById("chatCloseBtn").onclick = () => {
  chatDrawer.classList.add("hidden");
  chatFab.style.display = "inline-flex";
};
document.getElementById("chatClearBtn").onclick = resetChatWelcome;
chatForm.onsubmit = (e) => {
  e.preventDefault();
  sendChatMessage(chatInput.value);
};

(async function init() {
  try {
    if (state.token) {
      const me = await api("/api/auth/me");
      if (me.authenticated && me.user) {
        state.user = me.user;
        state.role = me.user.role;
      } else {
        state.token = "";
        sessionStorage.removeItem("bg_token");
      }
    }
    updateAuthUI();
    // Auto-reset operational records on refresh ONLY for signed-in QA Manager (keeps rules, users & immutable audit log!)
    if (state.user && state.user.role === "quality") {
      await api("/api/audit/reset", { method: "POST" });
    }
    await refreshOverview();
  } catch (err) {
    toast("Failed to connect to LactaOps API: " + err.message, "error");
  }
  const navBackBtn = document.getElementById("navBackBtn");
  if (navBackBtn) navBackBtn.onclick = goBackRoute;
  const initialRoute = (!state.user || state.user.role !== "quality") ? parseRouteHash(window.location.hash) : null;
  if (initialRoute) {
    navigate(initialRoute.page, { ...initialRoute.extra, replace: true });
  } else {
    navigate("overview", { replace: true });
  }
  if (!state.user) showAuthModal();
})();
