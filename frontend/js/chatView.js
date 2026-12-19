/** Evidence-first educational question and answer view. */

import { store } from "./state.js";
import { apiClient } from "./apiClient.js";

export class ChatView {
  constructor() {
    this.messagesContainer = document.getElementById("chat-messages");
    this.conversationScroll = document.getElementById("conversation-scroll") || this.messagesContainer;
    this.form = document.getElementById("chat-form");
    this.input = document.getElementById("chat-input");
    this.sendBtn = document.getElementById("chat-send-btn");
    this.patientContextPill = document.getElementById("active-patient-pill");
    this.suggestedChipsContainer = document.getElementById("suggested-chips");
    this.clearChatBtn = document.getElementById("clear-chat-btn");
    this.topKSelect = document.getElementById("retrieval-top-k");
    this.topicSelect = document.getElementById("retrieval-topic");
    this.modeSelect = document.getElementById("answer-mode");
    this.modeButtons = Array.from(document.querySelectorAll(".answer-mode-options .mode-selector-btn"));
    this.syntheticContextToggle = document.getElementById("include-synthetic-context");
    this.bindEvents();
    this.render();
  }

  bindEvents() {
    this.form?.addEventListener("submit", (event) => {
      event.preventDefault();
      this.handleSubmit();
    });
    this.input?.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        this.handleSubmit();
      }
    });
    this.modeSelect?.addEventListener("change", () => store.setSourceMode(this.modeSelect.value));
    this.modeButtons.forEach((button) => {
      button.addEventListener("click", () => store.setSourceMode(button.dataset.mode));
    });
    store.subscribe("modeChanged", (mode) => this.renderMode(mode));
    store.subscribe("chatUpdated", () => this.renderMessages());
    store.subscribe("patientChanged", () => {
      this.renderHeader();
      this.renderSuggestedChips();
      this.renderMessages();
      if (store.state.currentUser) this.ensureAuditSession(store.getSelectedPatient()).catch(() => {});
    });
    store.subscribe("authChanged", (user) => {
      if (!user) store.clearAuditSessions();
      else this.ensureAuditSession(store.getSelectedPatient()).catch(() => {});
    });
    store.subscribe("loadingChanged", (isLoading) => this.renderLoading(isLoading));
    this.clearChatBtn?.addEventListener("click", () => store.clearCurrentConversation());
  }

  escapeHtml(value) {
    const element = document.createElement("div");
    element.textContent = value == null ? "" : String(value);
    return element.innerHTML;
  }

  renderMode(mode) {
    if (this.modeSelect) this.modeSelect.value = mode;
    this.modeButtons.forEach((button) => {
      const active = button.dataset.mode === mode;
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    });
  }

  citationButton(id, sources = []) {
    const index = sources.findIndex((source) => source.citation_id === id);
    const label = index === -1 ? id : `${sources[index].fact_type === "synthetic_patient_fact" ? "Case fact" : "Source"} ${index + 1}`;
    const safeId = this.escapeHtml(id).replaceAll('"', '&quot;');
    return `<button type="button" class="answer-citation" data-citation-id="${safeId}" title="${safeId}" aria-label="Inspect citation ${safeId}">${this.escapeHtml(label)}</button>`;
  }

  renderCitedText(text, sources) {
    return String(text).split(/\[((?:CIT|PAT)-[A-Za-z0-9-]+)\]/g).map((part, index) => {
      if (index % 2 === 0) return this.escapeHtml(part);
      return sources.some((source) => source.citation_id === part)
        ? this.citationButton(part, sources)
        : this.escapeHtml(`[${part}]`);
    }).join("");
  }

  renderHeader() {
    const patient = store.getSelectedPatient();
    if (!this.patientContextPill) return;
    if (!patient) {
      this.patientContextPill.innerHTML = '<span class="context-label">Educational research assistant</span>';
      return;
    }
    this.patientContextPill.innerHTML = `
      <span class="context-label">Selected teaching case:</span>
      <strong class="context-patient">${this.escapeHtml(patient.id)} - ${this.escapeHtml(patient.name)}</strong>
      <span class="context-synthetic-tag">SYNTHETIC</span>`;
  }

  renderSuggestedChips() {
    if (!this.suggestedChipsContainer) return;
    const patient = store.getSelectedPatient();
    if (!patient?.suggestedQuestions?.length) {
      this.suggestedChipsContainer.innerHTML = "";
      return;
    }
    this.suggestedChipsContainer.innerHTML = `
      <div class="suggested-header"><span>Suggested educational questions:</span></div>
      <div class="chips-scroll">${patient.suggestedQuestions.map((question) => `
        <button type="button" class="prompt-chip" data-question="${encodeURIComponent(question)}">${this.escapeHtml(question)}</button>
      `).join("")}</div>`;
    this.suggestedChipsContainer.querySelectorAll(".prompt-chip").forEach((button) => {
      button.addEventListener("click", () => {
        this.input.value = decodeURIComponent(button.getAttribute("data-question"));
        this.input.focus();
      });
    });
  }

  renderAnswer(message) {
    if (message.workflow) return this.renderWorkflowAnswer(message.workflow);
    const answer = message.answer;
    if (!answer) return `<div class="retrieval-status-message retrieval-status-error">${this.escapeHtml(message.text)}</div>`;
    const sources = answer.sources || [];
    const section = (title, text, className) => text ? `
      <section class="answer-section ${className}"><h4>${title}</h4><p dir="auto">${this.renderCitedText(text, sources)}</p></section>` : "";
    const claims = (answer.claims || []).map((claim) => `
      <li class="answer-claim ${this.escapeHtml(claim.evidence_status)}">
        <span class="claim-text" dir="auto">${this.escapeHtml(claim.text)}</span>
        <span class="claim-basis">${this.escapeHtml(claim.basis.replaceAll("_", " "))} · ${this.escapeHtml(claim.evidence_status.replaceAll("_", " "))}</span>
        ${(claim.citation_ids || []).map((id) => this.citationButton(id, sources)).join("")}
      </li>`).join("");
    const conflicts = (answer.conflicting_evidence || []).map((item) => `
      <li>${this.escapeHtml(item.description)} ${(item.citation_ids || []).map((id) => this.citationButton(id, sources)).join("")}</li>`).join("");
    const unsupported = (answer.unsupported_claims || []).map((item) => `<li>${this.escapeHtml(item)}</li>`).join("");
    return `
      <div class="educational-answer">
        ${section("General Knowledge · not verified against this corpus", answer.general_knowledge_answer, "general-answer")}
        ${section("Research Evidence · retrieved sources", answer.research_evidence_answer, "research-answer")}
        ${answer.limitation ? `<p class="answer-limitation">${this.escapeHtml(answer.limitation)}</p>` : ""}
        ${claims ? `<details class="answer-claims"><summary>Claims and source links (${answer.claims.length})</summary><ul>${claims}</ul></details>` : ""}
        ${unsupported ? `<section class="unsupported-claims"><h4>Not supported by the retrieved passages</h4><ul>${unsupported}</ul></section>` : ""}
        ${conflicts ? `<section class="conflicting-evidence"><h4>Conflicting evidence</h4><ul>${conflicts}</ul></section>` : ""}
        ${answer.urgent_escalation_message ? `<p class="urgent-escalation" role="alert">${this.escapeHtml(answer.urgent_escalation_message)}</p>` : ""}
        <p class="educational-notice">${this.escapeHtml(answer.educational_notice)}</p>
        <p class="answer-model">${this.escapeHtml(answer.model)} · semantic scores and citations do not guarantee correctness.</p>
      </div>`;
  }

  renderWorkflowAnswer(workflow) {
    const sources = workflow.citations || [];
    const section = (title, text, className) => text ? `
      <section class="answer-section ${className}"><h4>${title}</h4><p dir="auto">${this.renderCitedText(text, sources)}</p></section>` : "";
    const claims = (workflow.claims || []).map((claim) => `
      <li class="answer-claim ${this.escapeHtml(claim.support_status)}">
        <span class="claim-text" dir="auto">${this.escapeHtml(claim.text)}</span>
        <span class="claim-basis">${this.escapeHtml(claim.basis.replaceAll("_", " "))} · ${this.escapeHtml(claim.support_status.replaceAll("_", " "))}</span>
        ${(claim.citation_ids || []).map((id) => this.citationButton(id, sources)).join("")}
      </li>`).join("");
    const conflicts = (workflow.conflicting_evidence || []).map((item) => `
      <li>${this.escapeHtml(item.description)} ${(item.citation_ids || []).map((id) => this.citationButton(id, sources)).join("")}</li>`).join("");
    const unsupported = (workflow.unsupported_claims || []).map((item) => `<li>${this.escapeHtml(item)}</li>`).join("");
    const trace = (workflow.trace || []).map((event) => `
      <li><strong>${this.escapeHtml(event.node.replaceAll("_", " "))}</strong>
        <span class="workflow-trace-status">${this.escapeHtml(event.status)}</span>
        <span>${this.escapeHtml(event.reason)}</span></li>`).join("");
    const evidenceCount = (workflow.research_evidence || []).length;
    const retrievalLabel = workflow.retrieval_used
      ? `Retrieval used · ${evidenceCount} relevant passage${evidenceCount === 1 ? "" : "s"} · coverage ${workflow.evidence_coverage}`
      : "Research retrieval not used";
    const status = workflow.status === "complete" ? "Workflow complete" : `Workflow ${workflow.status.replaceAll("_", " ")}`;
    return `
      <div class="educational-answer workflow-answer">
        <div class="workflow-summary" data-status="${this.escapeHtml(workflow.status)}"><strong>${this.escapeHtml(status)}</strong>
          <span>${this.escapeHtml(workflow.question_type || "unclassified").replaceAll("_", " ")}</span>
          <span>${this.escapeHtml(workflow.source_mode.replaceAll("_", " "))}</span>
          <span>${this.escapeHtml(retrievalLabel)}</span></div>
        ${workflow.retrieval_reason ? `<p class="workflow-retrieval-reason">${this.escapeHtml(workflow.retrieval_reason)}</p>` : ""}
        ${section("Synthetic Case History · hypothetical case facts", workflow.patient_history_answer, "patient-answer")}
        ${section("Research Evidence · retrieved passages", workflow.research_answer, "research-answer")}
        ${section("General Knowledge · not verified against this corpus", workflow.general_knowledge_answer, "general-answer")}
        ${workflow.evidence_assessment ? `<p class="workflow-evidence-assessment">${this.escapeHtml(workflow.evidence_assessment)}</p>` : ""}
        ${workflow.limitation ? `<p class="answer-limitation">${this.escapeHtml(workflow.limitation)}</p>` : ""}
        ${workflow.error_message ? `<p class="retrieval-status-message retrieval-status-error">${this.escapeHtml(workflow.error_message)}</p>` : ""}
        ${claims ? `<details class="answer-claims"><summary>Claims and source links (${workflow.claims.length})</summary><ul>${claims}</ul></details>` : ""}
        ${unsupported ? `<section class="unsupported-claims"><h4>Claims without verified support</h4><ul>${unsupported}</ul></section>` : ""}
        ${conflicts ? `<section class="conflicting-evidence"><h4>Conflicting evidence</h4><ul>${conflicts}</ul></section>` : ""}
        ${workflow.urgent_escalation_message ? `<p class="urgent-escalation" role="alert">${this.escapeHtml(workflow.urgent_escalation_message)}</p>` : ""}
        <details class="workflow-trace"><summary>Execution trace (${(workflow.trace || []).length} steps)</summary><ol>${trace}</ol></details>
        <p class="educational-notice">${this.escapeHtml(workflow.educational_notice)}</p>
        <p class="answer-model">${this.escapeHtml(workflow.score_interpretation)}</p>
      </div>`;
  }

  renderMessages() {
    if (!this.messagesContainer) return;
    const messages = store.getCurrentMessages();
    if (!messages.length) {
      const patient = store.getSelectedPatient();
      this.messagesContainer.innerHTML = `
        <div class="chat-empty-state" role="status">
          <div class="empty-state-icon-wrap" aria-hidden="true"><svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="10" cy="10" r="6.5"/><path d="m15 15 5 5M7 10h6M10 7v6"/></svg></div>
          <h3>${patient ? `Educational question · ${this.escapeHtml(patient.id)}` : "Ask an educational research question"}</h3>
          <p class="empty-description">Compare model knowledge with published research using a question or a fictional teaching case.</p>
          <ol class="getting-started-steps">
            <li><strong>Choose a mode.</strong> RAG searches the research corpus, General Knowledge uses the model, and Both compares the two.</li>
            <li><strong>Ask a question.</strong> Enable the synthetic case checkbox if you want to include the selected case.</li>
            <li><strong>Inspect the evidence.</strong> Open a numbered source in the answer and expand the execution trace to see how it was produced.</li>
          </ol>
          <button type="button" class="prompt-chip example-question" id="example-question-btn">Try a question about treatment retention <span aria-hidden="true">↗</span></button>
        </div>`;
      document.getElementById("example-question-btn")?.addEventListener("click", () => {
        this.input.value = "What does research say about treatment retention in addiction treatment?";
        this.input.focus();
      });
      this.conversationScroll.scrollTop = 0;
      return;
    }
    this.messagesContainer.innerHTML = messages.map((message) => {
      const isUser = message.sender === "user";
      const modeLabel = (message.mode || "").replaceAll("_", " ").toUpperCase();
      return `
        <article class="chat-message ${isUser ? "user-message" : "assistant-message"}" data-msg-id="${this.escapeHtml(message.id)}">
          <header class="message-meta"><span class="sender-name">${isUser ? "Question" : "NeuroRecovery Lab"}</span>
            <span class="message-time">${this.escapeHtml(message.timestamp)}</span><span class="message-mode-badge">${this.escapeHtml(modeLabel)}</span></header>
          <div class="message-content">${isUser ? `<p class="user-text" dir="auto">${this.escapeHtml(message.text)}</p>` : this.renderAnswer(message)}</div>
        </article>`;
    }).join("");
    this.messagesContainer.querySelectorAll(".answer-citation").forEach((button) => {
      button.addEventListener("click", () => {
        const citationId = button.getAttribute("data-citation-id");
        const article = button.closest("[data-msg-id]");
        const message = store.getCurrentMessages().find((item) => String(item.id) === article?.getAttribute("data-msg-id"));
        let source = message?.workflow?.citations?.find((item) => item.citation_id === citationId)
          || message?.answer?.sources?.find((item) => item.citation_id === citationId)
          || store.getActiveEvidence().find((item) => item.citation_id === citationId);
        if (source?.fact_type === "synthetic_patient_fact") {
          source = {
            ...source,
            source_type: "patient_record",
            document_title: `Synthetic teaching case ${source.patient_id}`,
            chunk_text: source.text,
            source_file: "Synthetic patient database",
          };
        }
        if (source) store.openCitationModal(source);
      });
    });
    if (messages.at(-1)?.sender === "assistant") {
      requestAnimationFrame(() => {
        const latest = this.messagesContainer.lastElementChild;
        if (latest && this.conversationScroll) {
          const offset = latest.getBoundingClientRect().top - this.conversationScroll.getBoundingClientRect().top;
          this.conversationScroll.scrollTop += offset - 12;
        }
      });
    } else {
      this.scrollToBottom();
    }
  }

  renderLoading(isLoading) {
    let loadingElement = document.getElementById("chat-loading-indicator");
    if (isLoading) {
      if (!loadingElement && this.messagesContainer) {
        loadingElement = document.createElement("div");
        loadingElement.id = "chat-loading-indicator";
        loadingElement.className = "chat-loading-indicator";
        loadingElement.innerHTML = '<div class="loading-spinner"></div><div class="loading-copy"><div class="loading-title">Preparing educational answer…</div><div class="loading-sub">Retrieved passages remain visible in the Evidence Inspector.</div></div>';
        this.messagesContainer.appendChild(loadingElement);
        this.scrollToBottom();
      }
      if (this.sendBtn) this.sendBtn.disabled = true;
      if (this.input) this.input.disabled = true;
      return;
    }
    loadingElement?.remove();
    if (this.sendBtn) this.sendBtn.disabled = false;
    if (this.input) {
      this.input.disabled = false;
      this.input.focus();
    }
  }

  activateEvidenceInspector() {
    document.getElementById("tab-evidence-btn")?.click();
    document.getElementById("col-evidence")?.classList.add("mobile-visible");
    document.getElementById("col-center")?.classList.remove("mobile-visible");
    document.querySelectorAll(".mobile-nav-btn").forEach((button) => {
      const active = button.getAttribute("data-target") === "evidence";
      button.classList.toggle("active", active);
    });
  }

  setEvidence(results, settings) {
    store.state.activeEvidence = results || [];
    store.state.activeRetrievalSettings = settings || null;
    store.notify("evidenceUpdated", store.state.activeEvidence);
    store.notify("retrievalSettingsChanged", store.state.activeRetrievalSettings);
  }

  async ensureAuditSession(patient = store.getSelectedPatient(), mode = this.modeSelect?.value || store.state.sourceMode || "rag") {
    const user = store.state.currentUser;
    if (!user) return null;
    const key = patient?.id || "corpus";
    const knownId = store.state.auditSessionIds[key];
    if (knownId) {
      if (store.state.activeAuditSessionId !== knownId) store.setAuditSession(knownId);
      return knownId;
    }
    const session = await apiClient.createSession({
      patientId: patient?.isSynthetic ? patient.id : null,
      title: patient?.isSynthetic ? `Teaching case ${patient.id}` : "General research session",
      mode,
    });
    store.state.auditSessionIds[key] = session.id;
    store.setAuditSession(session.id);
    return session.id;
  }

  handleWorkflowProgress(event, correlationId) {
    if (!event || event.type !== "progress") return;
    if (event.session_id && store.state.currentUser) {
      const patient = store.getSelectedPatient();
      store.state.auditSessionIds[patient?.id || "corpus"] = event.session_id;
      if (store.state.activeAuditSessionId !== event.session_id) store.setAuditSession(event.session_id);
    }
    if (event.node === "retrieve_research_chunks") {
      this.setEvidence(event.research_evidence || [], event.retrieval_settings || null);
      if (event.retrieval_needed) this.activateEvidenceInspector();
      store.addTimelineEvent({
        correlationId,
        type: "LANGGRAPH_RETRIEVAL",
        label: event.retrieval_needed ? `Retrieval step: ${(event.research_evidence || []).length} passage(s)` : "Retrieval skipped",
        details: event.retrieval_reason || "Retrieval decision recorded.",
        status: event.retrieval_needed ? "success" : "info",
      });
    } else if (event.node === "assess_evidence") {
      this.setEvidence(event.research_evidence || [], event.retrieval_settings || null);
    }
  }

  async handleSubmit() {
    if (!this.input) return;
    const query = this.input.value.trim();
    if (query.length < 3 || store.state.isLoading) return;
    this.input.value = "";
    const mode = this.modeSelect?.value || store.state.sourceMode || "rag";
    store.setSourceMode(mode);
    const patient = store.getSelectedPatient();
    const conversationKey = patient?.id || store.state.selectedPatientId || "corpus";
    const timestamp = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    const correlationId = globalThis.crypto?.randomUUID?.() || `req-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    store.addMessage(conversationKey, {
      id: `msg-user-${Date.now()}`, sender: "user", text: query, timestamp, mode, patientId: patient?.id || null,
    });
    this.setEvidence([], null);
    const selectedTopic = this.topicSelect?.value || "";
    const topK = Number(this.topKSelect?.value || 6);
    const topics = selectedTopic ? [selectedTopic] : [];
    const includeCase = Boolean(this.syntheticContextToggle?.checked && patient?.isSynthetic);
    store.setLoading(true);
    try {
      const auditSessionId = await this.ensureAuditSession(patient, mode).catch(() => null);
      store.addTimelineEvent({ correlationId, type: "LANGGRAPH_STARTED", label: "Traceable workflow started", details: `mode=${mode} · top_k=${topK} · topic=${selectedTopic || "all"}`, status: "info" });
      const workflow = await apiClient.streamWorkflow({
        payload: {
          query,
          patient_id: includeCase ? patient.id : null,
          selected_patient_id: patient?.isSynthetic ? patient.id : null,
          session_id: auditSessionId,
          correlation_id: correlationId,
          mode,
          top_k: topK,
          topics,
        },
        onProgress: async (event) => {
          this.handleWorkflowProgress(event, correlationId);
          if (event.node === "retrieve_research_chunks") {
            await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
          }
        },
      });
      if (workflow.research_evidence?.length || workflow.retrieval_settings) {
        this.setEvidence(workflow.research_evidence || [], workflow.retrieval_settings || null);
      }
      if (workflow.session_id && store.state.currentUser) {
        store.state.auditSessionIds[patient?.id || "corpus"] = workflow.session_id;
        store.setAuditSession(workflow.session_id);
      }
      store.addTimelineEvent({
        correlationId, type: "LANGGRAPH_COMPLETE", label: "Workflow answer ready",
        details: `question=${workflow.question_type || "unknown"} · retrieval=${workflow.retrieval_used ? "used" : "skipped"} · ${workflow.trace?.length || 0} trace step(s)`,
        status: workflow.status === "complete" ? "success" : "warning",
      });
      store.addMessage(conversationKey, {
        id: `msg-answer-${Date.now()}`, sender: "assistant", workflow, timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }), mode,
      });
      if (window.matchMedia("(max-width: 992px)").matches) {
        document.querySelector('.mobile-nav-btn[data-target="chat"]')?.click();
      }
    } catch (error) {
      store.addTimelineEvent({ correlationId, type: "ANSWER_ERROR", label: "Could not generate an answer", details: error.message || "The assistant API returned an error.", status: "error" });
      store.addMessage(conversationKey, {
        id: `msg-error-${Date.now()}`, sender: "assistant", text: error.message || "Could not generate an answer.", timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }), mode,
      });
      if (window.matchMedia("(max-width: 992px)").matches) {
        document.querySelector('.mobile-nav-btn[data-target="chat"]')?.click();
      }
    } finally {
      store.setLoading(false);
    }
  }

  scrollToBottom() {
    if (this.conversationScroll) setTimeout(() => { this.conversationScroll.scrollTop = this.conversationScroll.scrollHeight; }, 50);
  }

  render() {
    this.renderMode(store.state.sourceMode || "rag");
    this.renderHeader();
    this.renderSuggestedChips();
    this.renderMessages();
  }
}
