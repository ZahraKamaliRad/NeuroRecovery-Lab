/**
 * MindEvidence Lab - Application State Management (Batch 03)
 * Clean Pub/Sub pattern without external dependencies.
 * Integrates with FastAPI PostgreSQL backend, with explicit non-silent offline fallback.
 */

import { SYNTHETIC_PATIENTS } from "./mockData.js";
import { apiClient } from "./apiClient.js";

class AppState {
  constructor() {
    this.listeners = new Map();
    
    // Initial state
    this.state = {
      selectedPatientId: "P-001",
      sourceMode: "rag", // 'rag' | 'general' | 'both'
      patientSearchQuery: "",
      patientCategoryFilter: "all",
      
      // Dynamic Patient Data loaded from PostgreSQL API
      patients: [],
      dossierCache: {},
      apiStatus: "idle", // 'idle' | 'loading' | 'connected' | 'error' | 'fallback_demo'
      apiErrorMessage: null,

      // Google OAuth 2.0 User Session (Batch 04)
      currentUser: null,
      authStatus: "checking", // 'checking' | 'authenticated' | 'unauthenticated'

      // Conversations keyed by patientId so switching patients retains conversation
      conversations: {},
      
      // Active evidence currently in the inspector
      activeEvidence: [],
      activeRetrievalSettings: null,
      
      // Citation modal view
      activeCitationChunk: null,
      
      // Audit Activity Timeline
      timelineEvents: [],
      auditSessionIds: {},
      activeAuditSessionId: null,
      auditEvents: null,
      
      // UI Flags
      isLoading: false,
      hasSimulatedError: false,
      forceNoEvidence: false,
      mobileActiveTab: "chat" // 'patients' | 'chat' | 'evidence'
    };

    this.initializeDefaults();
  }

  initializeDefaults() {
    // Start empty; evidence and status events must come from the retrieval API.
    this.state.conversations = {};
    this.state.activeEvidence = [];
    this.state.activeRetrievalSettings = null;
    this.state.timelineEvents = [];
  }

  // Subscribe to changes
  subscribe(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, new Set());
    }
    this.listeners.get(event).add(callback);
    return () => this.listeners.get(event).delete(callback);
  }

  notify(event, data) {
    if (this.listeners.has(event)) {
      this.listeners.get(event).forEach(cb => cb(data, this.state));
    }
    if (this.listeners.has("*")) {
      this.listeners.get("*").forEach(cb => cb({ event, data }, this.state));
    }
  }

  // Getters
  getPatients() {
    return this.state.patients;
  }

  getSelectedPatient() {
    const selId = this.state.selectedPatientId;
    if (this.state.dossierCache[selId]) {
      return this.state.dossierCache[selId];
    }
    return this.state.patients.find(p => p.id === selId) || this.state.patients[0] || null;
  }

  getCurrentMessages() {
    return this.state.conversations[this.state.selectedPatientId] || [];
  }

  getActiveEvidence() {
    return this.state.activeEvidence || [];
  }

  setAuditSession(sessionId) {
    this.state.activeAuditSessionId = sessionId || null;
    this.state.auditEvents = null;
    this.notify("auditSessionChanged", this.state.activeAuditSessionId);
  }

  clearAuditSessions() {
    this.state.auditSessionIds = {};
    this.setAuditSession(null);
  }

  // API Integration Actions
  async loadPatientsFromApi() {
    this.state.apiStatus = "loading";
    this.state.apiErrorMessage = null;
    this.notify("apiStatusChanged", { status: "loading" });

    try {
      const response = await apiClient.getPatients({ limit: 50 });
      const rawPatients = response.items || [];

      if (!rawPatients || rawPatients.length === 0) {
        throw new Error("PostgreSQL database returned 0 synthetic patients.");
      }

      // Adapt each patient summary for the UI
      this.state.patients = rawPatients.map(p => apiClient.adaptPatientForUI(p));
      this.state.apiStatus = "connected";

      this.addTimelineEvent({
        type: "API_CONNECTED",
        label: "PostgreSQL API Connected",
        details: `Loaded ${this.state.patients.length} synthetic patients (P-001 to P-010) from FastAPI backend.`,
        status: "success"
      });

      // Load full clinical dossier for currently selected patient
      await this.loadPatientDossier(this.state.selectedPatientId);

      this.notify("patientsLoaded", this.state.patients);
      this.notify("apiStatusChanged", { status: "connected" });
      this.notify("patientChanged", this.getSelectedPatient());
    } catch (err) {
      console.warn("Failed to connect to backend API:", err);
      this.state.apiStatus = "error";
      this.state.apiErrorMessage = err.message || "Cannot connect to backend API at http://127.0.0.1:8000/api.";
      
      // CRITICAL RULE: Never silently substitute mock data after backend failure!
      this.state.patients = [];

      this.addTimelineEvent({
        type: "API_ERROR",
        label: "Backend Unreachable",
        details: `Failed to connect to API: ${this.state.apiErrorMessage}. Offline demo fallback is available upon explicit user request.`,
        status: "error"
      });

      this.notify("apiError", { message: this.state.apiErrorMessage, error: err });
      this.notify("apiStatusChanged", { status: "error", message: this.state.apiErrorMessage });
      this.notify("patientsLoaded", []);
      this.notify("patientChanged", null);
    }
  }

  async loadPatientDossier(patientId) {
    if (!patientId) return null;
    if (this.state.dossierCache[patientId]) {
      return this.state.dossierCache[patientId];
    }

    try {
      const dossier = await apiClient.getPatientDossier(patientId);
      const summary = this.state.patients.find(p => p.id === patientId) || dossier;
      const adapted = apiClient.adaptPatientForUI(summary, dossier);
      
      this.state.dossierCache[patientId] = adapted;

      // Update in summary list if found
      const idx = this.state.patients.findIndex(p => p.id === patientId);
      if (idx !== -1) {
        this.state.patients[idx] = adapted;
      }

      return adapted;
    } catch (err) {
      console.error(`Error loading dossier for ${patientId}:`, err);
      throw err;
    }
  }

  enableOfflineFallbackDemo() {
    this.state.apiStatus = "fallback_demo";
    this.state.apiErrorMessage = null;
    this.state.patients = SYNTHETIC_PATIENTS.map(p => ({
      ...p,
      isSynthetic: true,
      syntheticDisclaimer: "EDUCATIONAL SYNTHETIC PROFILE (OFFLINE DEMO FALLBACK)",
    }));

    this.addTimelineEvent({
      type: "DEMO_FALLBACK_ACTIVE",
      label: "Offline Demo Fallback Activated",
      details: "User activated offline fallback mode. Displaying 10 bundled synthetic demo cases.",
      status: "warning"
    });

    this.notify("fallbackDemoActive", true);
    this.notify("apiStatusChanged", { status: "fallback_demo" });
    this.notify("patientsLoaded", this.state.patients);
    this.notify("patientChanged", this.getSelectedPatient());
  }

  async retryApiConnection() {
    return this.loadPatientsFromApi();
  }

  // Google OAuth 2.0 & Session Management (Batch 04)
  async checkAuthStatus() {
    this.state.authStatus = "checking";
    this.notify("authStatusChanged", { status: "checking" });

    try {
      const user = await apiClient.getCurrentUser();
      this.state.currentUser = user;
      this.state.authStatus = "authenticated";

      this.addTimelineEvent({
        type: "AUTH_SUCCESS",
        label: "Google Authentication Active",
        details: `Signed in as ${user.display_name} (${user.email}) · Role: ${user.role}.`,
        status: "success"
      });

      this.notify("authChanged", this.state.currentUser);
      this.notify("authStatusChanged", { status: "authenticated", user });
      return user;
    } catch (_) {
      this.state.currentUser = null;
      this.state.authStatus = "unauthenticated";
      this.notify("authChanged", null);
      this.notify("authStatusChanged", { status: "unauthenticated" });
      return null;
    }
  }

  loginWithGoogle() {
    window.location.href = apiClient.getGoogleLoginUrl();
  }

  async logout() {
    try {
      await apiClient.logout();
    } catch (err) {
      console.warn("Logout request failed:", err);
    }
    this.state.currentUser = null;
    this.state.authStatus = "unauthenticated";

    this.addTimelineEvent({
      type: "AUTH_LOGOUT",
      label: "User Signed Out",
      details: "Session terminated and HttpOnly cookie cleared.",
      status: "neutral"
    });

    this.notify("authChanged", null);
    this.notify("authStatusChanged", { status: "unauthenticated" });
  }

  async devLogin(email = "student@mindevidence.edu", name = "Student Researcher") {
    try {
      const user = await apiClient.devLogin({ email, name, role: "student" });
      this.state.currentUser = user;
      this.state.authStatus = "authenticated";
      this.addTimelineEvent({
        type: "AUTH_SUCCESS",
        label: "Dev Session Initialized",
        details: `Signed in as ${user.display_name} (${user.email}).`,
        status: "success"
      });
      this.notify("authChanged", this.state.currentUser);
      this.notify("authStatusChanged", { status: "authenticated", user });
      return user;
    } catch (err) {
      console.error("Dev login failed:", err);
      throw err;
    }
  }

  // User Actions
  async setSelectedPatient(patientId) {
    if (this.state.selectedPatientId === patientId && this.state.dossierCache[patientId]) return;
    this.state.selectedPatientId = patientId;

    if (this.state.apiStatus === "connected" && !this.state.dossierCache[patientId]) {
      try {
        await this.loadPatientDossier(patientId);
      } catch (err) {
        console.warn(`Could not load full dossier for ${patientId}:`, err);
      }
    }

    // If no conversation exists for this patient, create empty conversation
    if (!this.state.conversations[patientId]) {
      this.state.conversations[patientId] = [];
    }
    // The corpus search is query-based, not patient-specific; clear stale results on case changes.
    this.state.activeEvidence = [];
    this.state.activeRetrievalSettings = null;

    this.addTimelineEvent({
      type: "PATIENT_SELECTED",
      label: "Patient Context Switched",
      details: `Active research context switched to Synthetic Patient ${patientId}.`,
      status: "neutral"
    });

    this.notify("patientChanged", this.getSelectedPatient());
    this.notify("chatUpdated", this.getCurrentMessages());
    this.notify("evidenceUpdated", this.getActiveEvidence());
  }

  setSourceMode(mode) {
    if (this.state.sourceMode === mode) return;
    this.state.sourceMode = mode;
    
    this.addTimelineEvent({
      type: "MODE_CHANGED",
      label: "Source Mode Changed",
      details: `Inference mode shifted to: ${mode.toUpperCase()}. Evidence display updated.`,
      status: "neutral"
    });

    this.notify("modeChanged", mode);
    this.notify("evidenceUpdated", this.getActiveEvidence());
    this.notify("chatUpdated", this.getCurrentMessages());
  }

  setPatientFilter(category) {
    this.state.patientCategoryFilter = category;
    this.notify("filterChanged", { category, query: this.state.patientSearchQuery });
  }

  setPatientSearchQuery(query) {
    this.state.patientSearchQuery = query;
    this.notify("filterChanged", { category: this.state.patientCategoryFilter, query });
  }

  openCitationModal(chunkOrCitationId) {
    let chunk = null;
    if (typeof chunkOrCitationId === "string") {
      chunk = this.state.activeEvidence.find(c => c.chunk_id === chunkOrCitationId || c.id === chunkOrCitationId);
    } else {
      chunk = chunkOrCitationId;
    }

    this.state.activeCitationChunk = chunk;
    this.notify("citationModalOpened", chunk);
  }

  closeCitationModal() {
    this.state.activeCitationChunk = null;
    this.notify("citationModalClosed", null);
  }

  addMessage(patientId, message) {
    if (!this.state.conversations[patientId]) {
      this.state.conversations[patientId] = [];
    }
    this.state.conversations[patientId].push(message);
    this.notify("chatUpdated", this.getCurrentMessages());
  }

  setLoading(isLoading) {
    this.state.isLoading = isLoading;
    this.notify("loadingChanged", isLoading);
  }

  toggleSimulatedError() {
    this.state.hasSimulatedError = !this.state.hasSimulatedError;
    this.notify("errorToggled", this.state.hasSimulatedError);
    return this.state.hasSimulatedError;
  }

  toggleForceNoEvidence() {
    this.state.forceNoEvidence = !this.state.forceNoEvidence;
    this.notify("noEvidenceToggled", this.state.forceNoEvidence);
    return this.state.forceNoEvidence;
  }

  clearCurrentConversation() {
    this.state.conversations[this.state.selectedPatientId] = [];
    this.state.activeEvidence = [];
    this.state.activeRetrievalSettings = null;
    this.notify("chatUpdated", []);
    this.notify("evidenceUpdated", []);
    this.notify("retrievalSettingsChanged", null);
  }

  addTimelineEvent(event) {
    const formatted = {
      id: `ev-${Date.now()}-${Math.floor(Math.random() * 1000)}`,
      correlationId: event.correlationId || `req-${Math.random().toString(36).substring(2, 8)}`,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
      type: event.type || "INFO",
      label: event.label || "System Event",
      details: event.details || "",
      status: event.status || "info"
    };

    this.state.timelineEvents.unshift(formatted);
    // Keep max 25 events
    if (this.state.timelineEvents.length > 25) {
      this.state.timelineEvents.pop();
    }
    this.notify("timelineUpdated", this.state.timelineEvents);
  }
}

export const store = new AppState();
