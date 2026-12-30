"use strict";
// Echappement systematique de toute donnee affichee (anti-XSS)
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const $app = document.getElementById("app");
const STATUT = {auto:"Auto", a_verifier:"À vérifier", valide:"Validé", sans_analyse:"Sans analyse"};
const badge = s => `<span class="badge b-${esc(s)}">${esc(STATUT[s] || s)}</span>`;
const demo = l => l.source === "demo" ? `<span class="demo">DÉMO</span>` : "";
const fmtDate = s => esc(String(s).replace("T", " ").slice(0, 16));

async function api(path, opts) {
  const r = await fetch("/api" + path, opts);
  if (!r.ok) {
    let msg = r.statusText;
    try { const j = await r.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail); } catch (e) {}
    throw new Error(msg);
  }
  return r.json();
}

function bar(a) {
  const n = a.n_feves || 1, p = v => (100 * v / n).toFixed(2);
  return `<div class="bar" role="img" aria-label="Répartition des fèves">
    <i class="c-n" style="width:${p(a.n_normales)}%"></i><i class="c-m" style="width:${p(a.n_moisies)}%"></i>
    <i class="c-a" style="width:${p(a.n_ardoisees)}%"></i><i class="c-c" style="width:${p(a.n_cassees)}%"></i>
    <i class="c-i" style="width:${p(a.n_incertaines)}%"></i></div>
    <div class="legend"><span><i class="c-n"></i>Normales ${a.n_normales}</span><span><i class="c-m"></i>Moisies ${a.n_moisies}</span>
    <span><i class="c-a"></i>Ardoisées ${a.n_ardoisees}</span><span><i class="c-c"></i>Cassées ${a.n_cassees}</span>
    <span><i class="c-i"></i>Incertaines ${a.n_incertaines}</span></div>`;
}

function setNav(k) {
  document.querySelectorAll("nav a").forEach(a => {
    const active = a.dataset.nav === k;
    a.classList.toggle("on", active);
    if (active) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
}
function lotsTable(lots) {
  if (!lots.length) return `<p class="muted">Aucun lot.</p>`;
  return `<div class="tw"><table><thead><tr><th>Lot</th><th>Origine</th><th>Coopérative</th><th>Réception</th><th>Statut</th><th>Grade</th></tr></thead><tbody>` +
    lots.map(l => `<tr class="click" tabindex="0" data-code="${esc(l.code)}"><td><b>${esc(l.code)}</b>${demo(l)}</td><td>${esc(l.origine)}</td>
    <td>${esc(l.cooperative)}</td><td>${esc(l.date_reception)}</td><td>${badge(l.statut)}</td><td>${esc(l.grade || "—")}</td></tr>`).join("") + `</tbody></table></div>`;
}
function wireRows() {
  $app.querySelectorAll("tr.click").forEach(tr => {
    const go = () => location.hash = "#/lot/" + tr.dataset.code;
    tr.onclick = go; tr.onkeydown = e => { if (e.key === "Enter") go(); };
  });
}

async function vueDash() {
  setNav("dash");
  const [s, lots] = await Promise.all([api("/stats"), api("/lots?limit=8")]);
  const max = Math.max(1, ...s.defauts_par_origine.map(d => d.moisies_pct));
  const tr = s.tendance_hebdo, tmax = Math.max(1, ...tr.map(t => t.moisies_pct));
  const W = 420, H = 140, pad = 24;
  const pts = tr.map((t, i) => [pad + (tr.length > 1 ? i * (W - 2 * pad) / (tr.length - 1) : (W - 2 * pad) / 2), H - pad - (t.moisies_pct / tmax) * (H - 2 * pad)]);
  const y3 = H - pad - (3 / tmax) * (H - 2 * pad);
  $app.innerHTML = `<div class="page-heading"><div>
    <span class="eyebrow">Vue d’ensemble</span><h1>Tableau de bord</h1>
    <p>Suivez la qualité et la traçabilité des lots de cacao.</p></div>
    <a class="btn" href="#/nouveau">+ Nouveau lot</a></div>
  ${s.lots_demo ? `<div class="banner"><b>Données de démonstration</b> : ${s.lots_demo} lot(s) sont fictifs (badge DÉMO). Ne pas les présenter comme des résultats réels.</div>` : ""}
  <div class="grid kpis">
    <div class="card kpi"><b>${s.total_lots}</b><span>Lots enregistrés</span></div>
    <div class="card kpi"><b>${s.total_analyses}</b><span>Analyses reçues</span></div>
    <div class="card kpi"><b style="color:var(--warn)">${s.a_verifier}</b><span>Lots à vérifier</span></div>
    <div class="card kpi"><b>${s.taux_grade1_pct == null ? "—" : s.taux_grade1_pct + " %"}</b><span>Lots Grade I (proposé/validé)</span></div>
  </div>
  <div class="grid two dashboard-panels">
    <div class="card"><h2>Moisies moyennes par origine</h2>
      ${s.defauts_par_origine.length ? s.defauts_par_origine.map(d => `<div class="hbar"><span>${esc(d.origine)}</span>
      <div class="t"><i style="width:${(100 * d.moisies_pct / max).toFixed(1)}%"></i></div><b>${d.moisies_pct} %</b></div>`).join("") : `<p class="muted">Pas encore de données.</p>`}
      <p class="muted" style="font-size:12px">Corrélation par origine, pas une cause démontrée.</p></div>
    <div class="card"><h2>Tendance hebdomadaire des moisies</h2>
      ${tr.length ? `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Tendance des moisies par semaine">
        <line x1="${pad}" y1="${y3}" x2="${W - pad}" y2="${y3}" stroke="currentColor" stroke-dasharray="4 3" opacity=".4"/>
        <text x="${pad}" y="${y3 - 5}" font-size="10" text-anchor="start" fill="currentColor" opacity=".7">seuil 3 %</text>
        <polyline fill="none" stroke="#b3261e" stroke-width="2.5" points="${pts.map(p => p.join(",")).join(" ")}"/>
        ${pts.map((p, i) => `<circle cx="${p[0]}" cy="${p[1]}" r="4" fill="#b3261e"><title>${esc(tr[i].semaine)} : ${tr[i].moisies_pct} %</title></circle>
        <text x="${p[0]}" y="${H - 6}" font-size="10" text-anchor="middle" fill="currentColor" opacity=".7">${esc(tr[i].semaine.slice(5))}</text>`).join("")}
      </svg>` : `<p class="muted">Pas encore de données.</p>`}</div>
  </div>
  <div class="card latest-lots"><div class="panel-heading"><h2>Derniers lots</h2><a class="text-link" href="#/lots">Voir tous les lots →</a></div>${lotsTable(lots)}</div>`;
  wireRows();
}

async function vueLots() {
  setNav("lots");
  $app.innerHTML = `<div class="page-heading"><div><span class="eyebrow">Traçabilité</span><h1>Lots</h1>
    <p>Recherchez et consultez les lots réceptionnés.</p></div><a class="btn" href="#/nouveau">+ Nouveau lot</a></div>
    <div class="card"><form id="f" class="filters">
    <div><label for="q">Rechercher un lot</label><input id="q" type="search" placeholder="Code, origine ou coopérative" autocomplete="off"></div>
    <div><label for="st">Filtrer par statut</label><select id="st"><option value="">Tous les statuts</option><option value="a_verifier">À vérifier</option>
    <option value="auto">Auto</option><option value="valide">Validé</option><option value="sans_analyse">Sans analyse</option></select></div></form>
    <div id="t" aria-live="polite"></div></div>`;
  let requestId = 0;
  let debounceTimer;
  const load = async () => {
    const results = document.getElementById("t");
    if (!results) return;
    const currentRequest = ++requestId;
    const p = new URLSearchParams(); const q = document.getElementById("q").value.trim(), st = document.getElementById("st").value;
    if (q) p.set("q", q); if (st) p.set("statut", st);
    results.innerHTML = `<p class="muted loading-state">Chargement des lots…</p>`;
    try {
      const lots = await api("/lots?" + p);
      if (currentRequest !== requestId) return;
      results.innerHTML = lotsTable(lots);
      wireRows();
    } catch (err) {
      if (currentRequest !== requestId) return;
      results.innerHTML = `<p class="err" role="alert">Impossible de charger les lots : ${esc(err.message)}</p>`;
    }
  };
  document.getElementById("q").oninput = () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(load, 250);
  };
  document.getElementById("st").onchange = () => {
    clearTimeout(debounceTimer);
    load();
  };
  await load();
}

async function vueLot(code) {
  setNav("lots");
  const l = await api("/lots/" + encodeURIComponent(code));
  const last = l.analyses[0];
  $app.innerHTML = `${l.source === "demo" ? `<div class="banner"><b>Lot de démonstration</b> — données fictives.</div>` : ""}
  <div class="card"><div class="lothead"><div>
    <h1 style="margin:0">${esc(l.code)} ${badge(l.statut)}</h1>
    <p>${esc(l.origine)} · ${esc(l.cooperative || "coopérative n/c")} · reçu le ${esc(l.date_reception)}<br>
    Poids : ${l.poids_kg ?? "—"} kg · Humidité : ${l.humidite_pct ?? "—"} %<br><b>Grade : ${esc(l.grade || "—")}</b></p>
    ${l.notes ? `<p class="muted">${esc(l.notes)}</p>` : ""}
    <a class="btn sec" href="/api/lots/${encodeURIComponent(l.code)}/report.pdf" target="_blank" rel="noopener">Rapport PDF</a></div>
    <div><img class="qr" alt="QR code du lot ${esc(l.code)}" src="/api/lots/${encodeURIComponent(l.code)}/qr.png"></div></div></div>
  <div id="analyses">${l.analyses.length ? l.analyses.map(a => `<div class="card analysis-card">
    <h2>Analyse #${a.id} · ${fmtDate(a.created_at)} · ${esc(a.station_id)} ${badge(a.statut)}</h2>
    ${bar(a)}
    <p><b>${esc(a.grade_propose)}</b> — moisies ${a.pct_moisies} % · ardoisées ${a.pct_ardoisees} % · incertaines ${a.pct_incertaines} %
    <span class="muted"> (modèle : ${esc(a.modele_version || "n/c")})</span></p>
    ${a.raisons.length ? `<p class="muted">⚠ ${a.raisons.map(esc).join(" · ")}</p>` : ""}
    ${a.image_url ? `<img class="img" alt="Photo de l'échantillon" src="${esc(a.image_url)}">` : ""}
    ${a.validations.map(v => `<p>✔ <b>${esc(v.decision)}</b> par ${esc(v.valideur)} (${fmtDate(v.created_at)}) → ${esc(v.grade_final)}${v.commentaire ? " — " + esc(v.commentaire) : ""}</p>`).join("")}
    ${a.id === last.id ? validationForm(a) : ""}</div>`).join("") : `<div class="card analysis-card"><p class="muted">Aucune analyse reçue. La station (M3) peut en envoyer via l'API.</p></div>`}</div>
  <div class="card analysis-card"><h2>Historique de traçabilité</h2><ul class="hist">${l.evenements.map(e =>
    `<li>${fmtDate(e.created_at)} · <b>${esc(e.type)}</b> · ${esc(e.acteur)} — ${esc(e.detail)}</li>`).join("")}</ul></div>`;
  if (last) wireValidation(last, code);
}

function validationForm(a) {
  return `<form class="vf" style="margin-top:12px;border-top:1px solid var(--line);padding-top:12px">
    <h2>Validation humaine</h2>
    <div class="row"><div><label for="valideur">Valideur</label><input id="valideur" name="valideur" autocomplete="name" required maxlength="80"></div>
    <div><label for="decision">Décision</label><select id="decision" name="decision"><option value="confirme">Confirmer le résultat</option><option value="corrige">Corriger les comptes</option></select></div></div>
    <div class="row corr" hidden>
      ${[["n_normales","Normales",a.n_normales],["n_moisies","Moisies",a.n_moisies],["n_ardoisees","Ardoisées",a.n_ardoisees],["n_cassees","Cassées",a.n_cassees],["n_incertaines","Incertaines",a.n_incertaines]]
        .map(([k, t, v]) => `<div><label>${t}</label><input type="number" min="0" name="${k}" value="${v}"></div>`).join("")}
    </div><p class="muted corr" hidden>Le total doit égaler ${a.n_feves}.</p>
    <div><label for="commentaire">Commentaire</label><input id="commentaire" name="commentaire"></div>
    <p><button type="submit">Enregistrer la décision</button></p><div class="err" role="alert"></div></form>`;
}
function wireValidation(a, code) {
  const f = $app.querySelector("form.vf"); if (!f) return;
  const toggle = () => f.querySelectorAll(".corr").forEach(e => e.hidden = f.decision.value !== "corrige");
  f.decision.onchange = toggle; toggle();
  f.onsubmit = async e => {
    e.preventDefault(); f.querySelector(".err").textContent = "";
    const body = {valideur: f.valideur.value, decision: f.decision.value, commentaire: f.commentaire.value};
    if (body.decision === "corrige") ["n_normales","n_moisies","n_ardoisees","n_cassees","n_incertaines"].forEach(k => body[k] = parseInt(f[k].value || "0", 10));
    try { await api(`/analyses/${a.id}/validation`, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}); vueLot(code); }
    catch (err) { f.querySelector(".err").textContent = err.message; }
  };
}

function vueNouveau() {
  setNav("nouveau");
  $app.innerHTML = `<div class="page-heading"><div><span class="eyebrow">Traçabilité</span><h1>Nouveau lot</h1>
    <p>Renseignez les informations de réception pour créer une fiche de suivi.</p></div></div>
    <div class="card form-card"><form id="nf">
    <div class="row"><div><label for="origine">Origine (village, zone ou parcelle) *</label><input id="origine" name="origine" required maxlength="120" autocomplete="address-level2"></div>
    <div><label for="cooperative">Coopérative</label><input id="cooperative" name="cooperative"></div></div>
    <div class="row"><div><label for="poids_kg">Poids (kg)</label><input id="poids_kg" type="number" step="0.1" min="0" name="poids_kg"></div>
    <div><label for="humidite_pct">Humidité (%)</label><input id="humidite_pct" type="number" step="0.1" min="0" max="100" name="humidite_pct"></div>
    <div><label for="date_reception">Date de réception</label><input id="date_reception" type="date" name="date_reception"></div>
    <div><label for="source">Source des données</label><select id="source" name="source"><option value="reel">Réel</option><option value="demo">Démo (fictif)</option></select></div></div>
    <div><label for="notes">Notes</label><input id="notes" name="notes"></div>
    <p><button type="submit">Créer le lot</button></p><div class="err" role="alert"></div></form></div>`;
  const f = document.getElementById("nf");
  f.date_reception.value = new Date().toISOString().slice(0, 10);
  f.onsubmit = async e => {
    e.preventDefault();
    const num = k => f[k].value === "" ? null : Number(f[k].value);
    const body = {origine: f.origine.value, cooperative: f.cooperative.value, poids_kg: num("poids_kg"),
      humidite_pct: num("humidite_pct"), date_reception: f.date_reception.value || null, source: f.source.value, notes: f.notes.value};
    try { const l = await api("/lots", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}); location.hash = "#/lot/" + l.code; }
    catch (err) { f.querySelector(".err").textContent = err.message; }
  };
}

async function route() {
  const h = location.hash.replace(/^#/, "") || "/";
  try {
    if (h === "/") await vueDash();
    else if (h === "/lots") await vueLots();
    else if (h === "/nouveau") vueNouveau();
    else if (h.startsWith("/lot/")) await vueLot(decodeURIComponent(h.slice(5)));
    else $app.innerHTML = `<p>Page introuvable.</p>`;
  } catch (e) { $app.innerHTML = `<div class="card"><p class="err">Erreur : ${esc(e.message)}</p></div>`; }
}
window.addEventListener("hashchange", route); route();
