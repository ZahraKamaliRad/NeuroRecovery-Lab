/**
 * NeuroRecovery Lab - Backend API Client (Batch 03)
 * Handles communication with the FastAPI backend at http://127.0.0.1:8000/api.
 * Provides normalized data adapters for the UI components.
 */

export const API_BASE_URL = window.API_BASE_URL || "http://127.0.0.1:8000/api";

class ApiClient {
  constructor(baseUrl = API_BASE_URL) {
    this.baseUrl = baseUrl.replace(/\/$/, "");
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    const headers = {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    };

    try {
      // Include credentials by default to send and receive secure HttpOnly cookies across origins
      const response = await fetch(url, {
        credentials: "include",
        ...options,
        headers,
      });
      
      if (!response.ok) {
        let errorData = null;
        try {
          errorData = await response.json();
        } catch (_) {
          errorData = { detail: response.statusText };
        }
        const err = new Error(
          errorData?.error?.message ||
          errorData?.detail?.message ||
          errorData?.detail ||
          `HTTP Error ${response.status}`
        );
        err.status = response.status;
        err.data = errorData;
        throw err;
      }

      return await response.json();
    } catch (err) {
      // Re-throw with clear network context
      if (!err.status) {
        err.isNetworkError = true;
        err.message = `Cannot reach backend API at ${url}. Ensure FastAPI server is running with 'python backend/run.py'.`;
      }
      throw err;
    }
  }

  async checkHealth() {
    return this.request("/health");
  }

  // Google OAuth 2.0 & Session Management (Batch 04)
  getGoogleLoginUrl() {
    return `${this.baseUrl}/auth/login`;
  }

  async getCurrentUser() {
    return this.request("/auth/me");
  }

  async logout() {
    return this.request("/auth/logout", {
      method: "POST",
    });
  }

  async devLogin({ email, name, role = "student" }) {
    return this.request("/auth/dev-login", {
      method: "POST",
      body: JSON.stringify({ email, name, role }),
    });
  }

  async getPatients({ limit = 50, offset = 0, search = null, category = null } = {}) {
    const params = new URLSearchParams();
    if (limit) params.set("limit", limit.toString());
    if (offset) params.set("offset", offset.toString());
    if (search) params.set("search", search.toString());
    if (category && category !== "all") params.set("category", category.toString());

    const qs = params.toString() ? `?${params.toString()}` : "";
    return this.request(`/patients${qs}`);
  }

  async getPatientDossier(patientId) {
    if (!patientId) throw new Error("patientId is required");
    return this.request(`/patients/${encodeURIComponent(patientId)}`);
  }

  async getPatientHistory(patientId) {
    if (!patientId) throw new Error("patientId is required");
    return this.request(`/patients/${encodeURIComponent(patientId)}/history`);
  }

  async getPapers() {
    return this.request("/papers");
  }

  async searchRetrieval({ query, topK = 6, topics = [] }) {
    return this.request("/retrieval/search", {
      method: "POST",
      body: JSON.stringify({ query, top_k: topK, topics }),
    });
  }

  async answerQuestion({ query, mode = "rag", topK = 6, topics = [], expectedChunkIds = null, syntheticPatientContext = null }) {
    return this.request("/assistant/answer", {
      method: "POST",
      body: JSON.stringify({
        query,
        mode,
        top_k: topK,
        topics,
        expected_chunk_ids: expectedChunkIds,
        synthetic_patient_context: syntheticPatientContext,
      }),
    });
  }

  async streamWorkflow({ payload, onProgress = () => {} }) {
    const url = `${this.baseUrl}/orchestration/stream`;
    const response = await fetch(url, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json", "Accept": "text/event-stream" },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      let data = {};
      try { data = await response.json(); } catch (_) { /* keep sanitized status fallback */ }
      const error = new Error(data?.error?.message || data?.detail?.message || data?.detail || `HTTP Error ${response.status}`);
      error.status = response.status;
      error.data = data;
      throw error;
    }
    if (!response.body) throw new Error("The backend did not provide a workflow event stream.");

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let result = null;
    const consume = async (block) => {
      const dataLines = block.split(/\r?\n/).filter((line) => line.startsWith("data:")).map((line) => line.slice(5).trim());
      if (!dataLines.length) return;
      const event = JSON.parse(dataLines.join("\n"));
      if (event.type === "progress") await onProgress(event);
      else if (event.type === "complete") result = event.result;
      else if (event.type === "error") throw new Error(event.message || "The workflow stream failed.");
    };

    while (true) {
      const { value, done } = await reader.read();
      buffer += decoder.decode(value || new Uint8Array(), { stream: !done });
      let separator;
      while ((separator = buffer.indexOf("\n\n")) >= 0) {
        const block = buffer.slice(0, separator);
        buffer = buffer.slice(separator + 2);
        await consume(block);
      }
      if (done) break;
    }
    if (buffer.trim()) await consume(buffer);
    if (!result) throw new Error("The workflow stream ended before its final response.");
    return result;
  }

  async getSessions({ limit = 20, offset = 0 } = {}) {
    return this.request(`/sessions?limit=${limit}&offset=${offset}`);
  }

  async createSession({ patientId, title, mode = "rag" }) {
    return this.request("/sessions", {
      method: "POST",
      body: JSON.stringify({
        patient_id: patientId,
        title: title || `Session for ${patientId}`,
        mode,
      }),
    });
  }

  async addMessage(sessionId, { role = "user", content, mode = "rag", citationIds = [] }) {
    return this.request(`/sessions/${encodeURIComponent(sessionId)}/messages`, {
      method: "POST",
      body: JSON.stringify({
        role,
        content,
        mode,
        citation_ids: citationIds,
      }),
    });
  }

  async getAuditEvents(sessionId, { limit = 100, offset = 0 } = {}) {
    if (!sessionId) throw new Error("sessionId is required");
    return this.request(`/audit/sessions/${encodeURIComponent(sessionId)}/events?limit=${limit}&offset=${offset}`);
  }

  async submitAuditFeedback(sessionId, { correlationId, rating, helpful, category = null }) {
    if (!sessionId) throw new Error("sessionId is required");
    return this.request(`/audit/sessions/${encodeURIComponent(sessionId)}/feedback`, {
      method: "POST",
      body: JSON.stringify({ correlation_id: correlationId, rating, helpful, category }),
    });
  }

  async getGmailReportStatus() {
    return this.request("/audit/email/status");
  }

  getGmailAuthorizationUrl() {
    return `${this.baseUrl}/audit/email/authorize`;
  }

  async disableGmailReports() {
    return this.request("/audit/email/disable", { method: "POST" });
  }

  async sendActivityReport(sessionId) {
    if (!sessionId) throw new Error("sessionId is required");
    return this.request(`/audit/sessions/${encodeURIComponent(sessionId)}/email-report`, { method: "POST" });
  }

  /**
   * Adapts API patient summary & dossier objects into the structure expected by the UI views.
   */
  adaptPatientForUI(summary, dossier = null) {
    if (!summary) return null;

    // Extract diagnosis category
    const diag = summary.primary_diagnosis || "";
    let addictionCategory = "Addiction";
    if (diag.toLowerCase().includes("alcohol")) addictionCategory = "Alcohol Use Disorder";
    else if (diag.toLowerCase().includes("opioid")) addictionCategory = "Opioid Use Disorder";
    else if (diag.toLowerCase().includes("meth") || diag.toLowerCase().includes("stimulant") || diag.toLowerCase().includes("cocaine")) addictionCategory = "Stimulant Use Disorder";
    else if (diag.toLowerCase().includes("cannabis")) addictionCategory = "Cannabis Use Disorder";
    else if (diag.toLowerCase().includes("gambling")) addictionCategory = "Gambling Disorder";
    else if (diag.toLowerCase().includes("gaming")) addictionCategory = "Internet Gaming Disorder";
    else if (diag.toLowerCase().includes("sedative")) addictionCategory = "Sedative / Polysubstance";

    const base = {
      id: summary.id,
      name: summary.name || summary.synthetic_name,
      age: summary.age,
      gender: summary.gender,
      occupation: summary.occupation,
      severity: `${summary.overall_severity} (Clinical Tier)`,
      addictionCategory,
      primaryDiagnosis: summary.primary_diagnosis,
      briefHistory: summary.brief_history || summary.brief_history_summary || "",
      isSynthetic: summary.is_synthetic ?? true,
      syntheticDisclaimer: summary.synthetic_disclaimer || "EDUCATIONAL SYNTHETIC PROFILE",
    };

    if (dossier) {
      base.syntheticBackground = dossier.synthetic_background || "";
      base.socialContext = dossier.social_context || "";
      base.livingSituation = dossier.living_situation || "";
      base.familyHistory = dossier.family_history ?? dossier.family_history_summary ?? "";
      base.suggestedQuestions = dossier.suggested_questions ?? dossier.suggested_research_questions ?? [];

      // Format observation / physical exam
      const obs = dossier.latest_observation;
      if (obs) {
        base.observedBehaviors = `${obs.observed_behavioral_signs} | Physical Exam: ${obs.physical_exam_findings}`;
        base.progress = `Stage: ${obs.readiness_stage}. ${obs.current_progress_notes} Immediate Goals: ${obs.immediate_goals}`;
      } else {
        base.observedBehaviors = "Baseline observation recorded.";
        base.progress = `Stage: ${summary.readiness_stage}. Initial pedagogical evaluation.`;
      }

      // Format triggers
      if (dossier.triggers && dossier.triggers.length > 0) {
        base.triggers = dossier.triggers
          .map(t => `[${t.category} - Impact: ${t.impact_level}] ${t.trigger_description}${t.coping_strategy_attempted ? ` (Coping: ${t.coping_strategy_attempted})` : ""}`)
          .join("\n\n");
      } else {
        base.triggers = "Documented clinical triggers in assessment.";
      }

      // Format history / substances
      if (dossier.substances && dossier.substances.length > 0) {
        base.history = dossier.substances
          .map(s => `${s.substance_or_behavior_type} (${s.is_primary ? "Primary" : "Secondary"}): Pattern: ${s.pattern_of_use}, Freq: ${s.frequency}, Route: ${s.route_of_administration}, Duration: ${s.years_of_regular_use} yrs. Tolerance: ${s.physical_tolerance_reported ? "Yes" : "No"}. Withdrawal: ${s.withdrawal_symptoms_description || "None reported"}.`)
          .join("\n\n");
      } else {
        base.history = base.briefHistory;
      }

      // Format interventions
      const interventions = dossier.previous_interventions ?? dossier.interventions ?? [];
      if (interventions.length > 0) {
        base.previousInterventions = interventions
          .map(i => `[${i.intervention_type} - ${i.modality_or_medication}] Status: ${i.completion_status}. Outcome: ${i.reported_outcome}.${i.perceived_barriers_or_reasons_for_relapse ? ` Barriers: ${i.perceived_barriers_or_reasons_for_relapse}` : ""}`)
          .join("\n\n");
      } else {
        base.previousInterventions = "No prior formal interventions recorded.";
      }

      // Keep raw structured records accessible
      base.rawSubstances = dossier.substances;
      base.rawTriggers = dossier.triggers;
      base.rawInterventions = interventions;
      base.rawObservation = dossier.latest_observation;
    } else {
      // Default placeholder text until dossier is loaded
      base.syntheticBackground = base.briefHistory;
      base.observedBehaviors = "Loading detailed clinical observations from API...";
      base.history = base.briefHistory;
      base.triggers = "Loading triggers from API...";
      base.previousInterventions = "Loading previous interventions from API...";
      base.progress = `Stage: ${summary.readiness_stage}. Baseline assessment.`;
      base.suggestedQuestions = [];
    }

    return base;
  }
}

export const apiClient = new ApiClient();
