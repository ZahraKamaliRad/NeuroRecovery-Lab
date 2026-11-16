/**
 * MindEvidence Lab - Patient View (Batch 03)
 * Renders Patient Explorer (10 synthetic cases from PostgreSQL API)
 * and detailed synthetic case view. Never silently substitutes mock data.
 */

import { store } from "./state.js";

export class PatientView {
  constructor() {
    this.explorerContainer = document.getElementById("patient-list");
    this.detailContainer = document.getElementById("patient-detail-content");
    this.searchInput = document.getElementById("patient-search");
    this.categoryFilter = document.getElementById("patient-filter");
    this.patientCountBadge = document.getElementById("patient-count");

    this.bindEvents();
    this.render();
  }

  bindEvents() {
    if (this.searchInput) {
      this.searchInput.addEventListener("input", (e) => {
        store.setPatientSearchQuery(e.target.value.toLowerCase().trim());
      });
    }

    if (this.categoryFilter) {
      this.categoryFilter.addEventListener("change", (e) => {
        store.setPatientFilter(e.target.value);
      });
    }

    // Subscribe to state changes
    store.subscribe("patientChanged", () => this.render());
    store.subscribe("patientsLoaded", () => this.render());
    store.subscribe("filterChanged", () => this.renderList());
    store.subscribe("apiStatusChanged", () => this.render());
  }

  getFilteredPatients() {
    const { patientSearchQuery, patientCategoryFilter } = store.state;
    const patients = store.getPatients();

    return patients.filter(patient => {
      // Category filter
      let matchesCategory = true;
      if (patientCategoryFilter !== "all") {
        const cat = (patient.addictionCategory || patient.primaryDiagnosis || "").toLowerCase();
        matchesCategory = cat.includes(patientCategoryFilter.toLowerCase());
      }

      // Search filter (id, name, category, briefHistory)
      let matchesSearch = true;
      if (patientSearchQuery) {
        const q = patientSearchQuery;
        matchesSearch = (
          (patient.id || "").toLowerCase().includes(q) ||
          (patient.name || "").toLowerCase().includes(q) ||
          (patient.addictionCategory || "").toLowerCase().includes(q) ||
          (patient.briefHistory || "").toLowerCase().includes(q)
        );
      }

      return matchesCategory && matchesSearch;
    });
  }

  renderList() {
    if (!this.explorerContainer) return;

    const { apiStatus, apiErrorMessage } = store.state;

    // 1. Loading State
    if (apiStatus === "loading") {
      if (this.patientCountBadge) {
        this.patientCountBadge.textContent = "Connecting...";
        this.patientCountBadge.classList.remove("badge-connected");
      }
      this.explorerContainer.innerHTML = `
        <div class="patient-loading-state" role="status">
          <div class="loading-spinner"></div>
          <p class="loading-text">Connecting to PostgreSQL API...</p>
          <span class="loading-sub">Fetching 10 synthetic adult research cases</span>
        </div>
      `;
      return;
    }

    // 2. Error State (Backend Offline / Failed)
    // CRITICAL: Never silently substitute mock data! Must show explicit offline notice.
    if (apiStatus === "error") {
      if (this.patientCountBadge) {
        this.patientCountBadge.textContent = "API Offline";
        this.patientCountBadge.classList.remove("badge-connected");
      }
      this.explorerContainer.innerHTML = `
        <div class="api-error-card" role="alert">
          <div class="error-badge">
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="12" r="10"></circle>
              <line x1="12" y1="8" x2="12" y2="12"></line>
              <line x1="12" y1="16" x2="12.01" y2="16"></line>
            </svg>
            <span>Backend Offline</span>
          </div>
          <h4 class="error-title">PostgreSQL API Unreachable</h4>
          <p class="error-detail">${apiErrorMessage || "Could not connect to FastAPI server at http://127.0.0.1:8000/api."}</p>
          <div class="error-instructions">
            Start backend: <code>python backend/run.py</code>
          </div>
          <div class="error-btn-group">
            <button type="button" class="btn-retry-api" id="btn-retry-api">
              <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M23 4v6h-6"></path>
                <path d="M1 20v-6h6"></path>
                <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
              </svg>
              Retry API Connection
            </button>
            <button type="button" class="btn-demo-fallback" id="btn-load-fallback-demo" title="Explicitly view offline mock data without live database">
              Load Offline Demo Mock Data
            </button>
          </div>
        </div>
      `;

      // Bind button actions
      const retryBtn = this.explorerContainer.querySelector("#btn-retry-api");
      if (retryBtn) {
        retryBtn.addEventListener("click", () => store.retryApiConnection());
      }
      const fallbackBtn = this.explorerContainer.querySelector("#btn-load-fallback-demo");
      if (fallbackBtn) {
        fallbackBtn.addEventListener("click", () => store.enableOfflineFallbackDemo());
      }
      return;
    }

    const patients = this.getFilteredPatients();
    const activePatient = store.getSelectedPatient();

    // Update count badge
    if (this.patientCountBadge) {
      if (apiStatus === "connected") {
        this.patientCountBadge.textContent = `${patients.length} Cases (API)`;
        this.patientCountBadge.classList.add("badge-connected");
      } else {
        this.patientCountBadge.textContent = `${patients.length} Cases (Demo)`;
        this.patientCountBadge.classList.remove("badge-connected");
      }
    }

    let html = "";

    // 3. Fallback Demo Banner if user explicitly activated offline demo
    if (apiStatus === "fallback_demo") {
      html += `
        <div class="demo-fallback-alert" role="status">
          <span class="demo-fallback-badge">OFFLINE DEMO MODE</span>
          <p class="demo-fallback-msg">Displaying bundled synthetic cases. Live PostgreSQL database is not connected.</p>
          <button type="button" class="btn-switch-live" id="btn-switch-live">Switch to Live API</button>
        </div>
      `;
    }

    if (patients.length === 0) {
      html += `
        <div class="empty-state-card" role="status">
          <svg class="empty-icon" viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="8"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
          </svg>
          <p class="empty-title">No matching synthetic cases</p>
          <p class="empty-desc">Try clearing your search query or reset category filter.</p>
        </div>
      `;
      this.explorerContainer.innerHTML = html;
      return;
    }

    html += patients.map(p => {
      const isSelected = activePatient && p.id === activePatient.id;
      const severityClass = (p.severity || "").toLowerCase().includes("severe") ? "severe" : "moderate";
      const severityDisplay = (p.severity || "MODERATE").split(" ")[0];

      return `
        <article 
          class="patient-card ${isSelected ? 'selected' : ''}" 
          data-id="${p.id}"
          tabindex="0"
          role="button"
          aria-pressed="${isSelected}"
          aria-label="Select Synthetic Patient ${p.id}, ${p.name}, ${p.addictionCategory}">
          
          <div class="patient-card-header">
            <div class="patient-id-badge">
              <span class="id-tag">${p.id}</span>
              <span class="synthetic-pill" title="Fictional profile created for educational research">SYNTHETIC</span>
            </div>
            <span class="severity-pill ${severityClass}">
              ${severityDisplay}
            </span>
          </div>

          <h3 class="patient-card-name">${p.name} <span class="patient-age">(${p.age}y, ${p.gender})</span></h3>
          <p class="patient-category-label">${p.addictionCategory || p.primaryDiagnosis || ""}</p>

          <p class="patient-brief-history">${p.briefHistory || ""}</p>

          <div class="patient-card-footer">
            <span class="detail-hint">Click to inspect case history</span>
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2">
              <polyline points="9 18 15 12 9 6"></polyline>
            </svg>
          </div>
        </article>
      `;
    }).join("");

    this.explorerContainer.innerHTML = html;

    // Attach click and keyboard listeners to cards
    this.explorerContainer.querySelectorAll(".patient-card").forEach(card => {
      const id = card.getAttribute("data-id");
      card.addEventListener("click", () => store.setSelectedPatient(id));
      card.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          store.setSelectedPatient(id);
        }
      });
    });

    // Attach switch-live listener if banner present
    const switchLiveBtn = this.explorerContainer.querySelector("#btn-switch-live");
    if (switchLiveBtn) {
      switchLiveBtn.addEventListener("click", () => store.retryApiConnection());
    }
  }

  renderDetail() {
    if (!this.detailContainer) return;

    const { apiStatus } = store.state;
    const patient = store.getSelectedPatient();

    if (!patient) {
      if (apiStatus === "error") {
        this.detailContainer.innerHTML = `
          <div class="empty-state-card" role="status">
            <p class="empty-title">Backend API Offline</p>
            <p class="empty-desc">Connect the backend API or enable offline demo data to inspect patient records.</p>
          </div>
        `;
      } else {
        this.detailContainer.innerHTML = `
          <div class="empty-state-card" role="status">
            <p class="empty-title">No patient selected</p>
            <p class="empty-desc">Choose a case from the Patient Explorer list.</p>
          </div>
        `;
      }
      return;
    }

    this.detailContainer.innerHTML = `
      <div class="synthetic-disclaimer-banner" role="alert">
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="12" cy="12" r="10"></circle>
          <line x1="12" y1="8" x2="12" y2="12"></line>
          <line x1="12" y1="16" x2="12.01" y2="16"></line>
        </svg>
        <span><strong>${patient.syntheticDisclaimer || "EDUCATIONAL SYNTHETIC PROFILE"}:</strong> Patient facts are fictional teaching constructs. Do not use for real clinical decisions.</span>
      </div>

      <header class="patient-profile-header">
        <div class="profile-meta">
          <div class="profile-top-row">
            <span class="profile-id-tag">${patient.id}</span>
            <span class="profile-category-tag">${patient.addictionCategory || patient.primaryDiagnosis}</span>
            <span class="profile-stage-tag">${patient.progress ? patient.progress.split('.')[0] : 'Baseline'}</span>
          </div>
          <h2 class="profile-title">${patient.name}</h2>
          <p class="profile-subtitle">${patient.age} years old · ${patient.gender} · ${patient.occupation}</p>
        </div>
      </header>

      <div class="patient-detail-grid">
        <!-- Synthetic Background -->
        <section class="detail-section fact-card" aria-labelledby="bg-heading">
          <div class="section-title-wrap">
            <span class="fact-marker">PATIENT FACT</span>
            <h3 id="bg-heading">Synthetic Background & Context</h3>
          </div>
          <p class="detail-text">${patient.syntheticBackground || patient.briefHistory || "No background available."}</p>
        </section>

        <!-- Observed Behaviors -->
        <section class="detail-section fact-card" aria-labelledby="behaviors-heading">
          <div class="section-title-wrap">
            <span class="fact-marker">PATIENT FACT</span>
            <h3 id="behaviors-heading">Observed Behaviors & Physical Exam</h3>
          </div>
          <p class="detail-text">${patient.observedBehaviors || "Baseline assessment documented."}</p>
        </section>

        <!-- Chronological History / Substances -->
        <section class="detail-section fact-card" aria-labelledby="history-heading">
          <div class="section-title-wrap">
            <span class="fact-marker">PATIENT FACT</span>
            <h3 id="history-heading">Substance Escalation History</h3>
          </div>
          <p class="detail-text" style="white-space: pre-line;">${patient.history || patient.briefHistory || ""}</p>
        </section>

        <!-- Psychosocial Triggers -->
        <section class="detail-section fact-card" aria-labelledby="triggers-heading">
          <div class="section-title-wrap">
            <span class="fact-marker">PATIENT FACT</span>
            <h3 id="triggers-heading">Documented Triggers & Stressors</h3>
          </div>
          <p class="detail-text" style="white-space: pre-line;">${patient.triggers || "Assessment of triggers documented in case profile."}</p>
        </section>

        <!-- Previous Interventions -->
        <section class="detail-section fact-card" aria-labelledby="interventions-heading">
          <div class="section-title-wrap">
            <span class="fact-marker">PATIENT FACT</span>
            <h3 id="interventions-heading">Previous Interventions & Relapse Patterns</h3>
          </div>
          <p class="detail-text" style="white-space: pre-line;">${patient.previousInterventions || "No prior formal interventions recorded."}</p>
        </section>

        <!-- Current Readiness and Progress -->
        <section class="detail-section fact-card" aria-labelledby="progress-heading">
          <div class="section-title-wrap">
            <span class="fact-marker">PATIENT FACT</span>
            <h3 id="progress-heading">Current Baseline & Change Readiness</h3>
          </div>
          <p class="detail-text">${patient.progress || "Initial clinical evaluation."}</p>
        </section>
      </div>
    `;
  }

  render() {
    this.renderList();
    this.renderDetail();
  }
}
