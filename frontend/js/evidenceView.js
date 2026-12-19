/** Renders exact pgvector results and their PDF source metadata. */

import { store } from "./state.js";
import { API_BASE_URL } from "./apiClient.js";

export class EvidenceView {
  constructor() {
    this.container = document.getElementById("evidence-list");
    this.countBadge = document.getElementById("evidence-count");
    this.modal = document.getElementById("citation-modal");
    this.modalContent = document.getElementById("citation-modal-body");
    this.modalCloseBtn = document.getElementById("citation-modal-close");
    this.modalBackdrop = document.getElementById("citation-modal-backdrop");

    this.bindEvents();
    this.render();
  }

  escapeHtml(value) {
    const element = document.createElement("div");
    element.textContent = value == null ? "" : String(value);
    return element.innerHTML;
  }

  bindEvents() {
    store.subscribe("evidenceUpdated", () => this.render());
    store.subscribe("retrievalSettingsChanged", () => this.render());
    store.subscribe("citationModalOpened", (chunk) => this.showModal(chunk));
    store.subscribe("citationModalClosed", () => this.hideModal());
    this.modalCloseBtn?.addEventListener("click", () => store.closeCitationModal());
    this.modalBackdrop?.addEventListener("click", () => store.closeCitationModal());
    window.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && store.state.activeCitationChunk) {
        store.closeCitationModal();
      }
    });
  }

  render() {
    if (!this.container) return;
    const results = store.getActiveEvidence();
    const settings = store.state.activeRetrievalSettings;
    if (this.countBadge) this.countBadge.textContent = `${results.length} passages`;

    if (!results.length) {
      this.container.innerHTML = `
        <div class="evidence-state-box no-evidence-state" role="status">
          <h4>${store.state.sourceMode === "general_knowledge" ? "Corpus retrieval is off in this mode" : settings ? "No passages matched this search" : "No search results yet"}</h4>
          <p>${store.state.sourceMode === "general_knowledge"
            ? "General Knowledge answers do not query the research corpus. Select RAG or Both to inspect retrieved passages."
            : settings
            ? "Try a different question, increase top results, or clear the topic filter."
            : "Submit a research question to retrieve exact passages from the indexed source PDFs."}</p>
        </div>
      `;
      return;
    }

    const summary = `
      <div class="retrieval-result-summary">
        <span>${results.length} of ${this.escapeHtml(settings?.corpus_chunk_count ?? "?")} indexed chunks</span>
        <span>${this.escapeHtml(settings?.model_name || "Embedding model")} @ ${this.escapeHtml(settings?.model_version || "unknown version")}</span>
        <span>sentence-transformers ${this.escapeHtml(settings?.library_version || "unknown version")}</span>
        <span>Exact cosine scan · top_k=${this.escapeHtml(settings?.top_k ?? results.length)}</span>
      </div>
    `;
    const cards = results.map((chunk, rank) => {
      const page = chunk.page_start === chunk.page_end
        ? `PDF page ${chunk.page_start}`
        : `PDF pages ${chunk.page_start}-${chunk.page_end}`;
      const topics = (chunk.topics || []).map((topic) =>
        `<span class="retrieval-topic-tag">${this.escapeHtml(topic)}</span>`
      ).join("");
      return `
        <article class="evidence-card retrieved-chunk-card" data-chunk-id="${this.escapeHtml(chunk.chunk_id)}" tabindex="0" role="button" aria-label="Inspect retrieved passage ${rank + 1}">
          <header class="evidence-card-header">
            <div class="citation-badge-group">
              <span class="citation-code-pill">Source ${rank + 1}</span>
              <span class="relevance-score-badge">Cosine similarity ${Number(chunk.similarity).toFixed(4)}</span>
              <span class="distance-score-badge">Distance ${Number(chunk.cosine_distance).toFixed(4)}</span>
            </div>
            <span class="view-chunk-action">Full source details</span>
          </header>
          <h4 class="evidence-doc-title">${this.escapeHtml(chunk.document_title)}</h4>
          <div class="evidence-locator">
            <span class="section-tag">${this.escapeHtml(chunk.section)}</span>
            <span class="page-tag">${this.escapeHtml(page)}</span>
          </div>
          <div class="retrieved-chunk-text">${this.escapeHtml(chunk.chunk_text)}</div>
          <div class="retrieved-chunk-source">
            <span>File: ${this.escapeHtml(chunk.source_file)}</span>
            <span>Chunk ID: <code>${this.escapeHtml(chunk.chunk_id)}</code></span>
            <span>Citation ID: <code>${this.escapeHtml(chunk.citation_id || `#${rank + 1}`)}</code></span>
          </div>
          <div class="retrieval-topic-list">${topics}</div>
        </article>
      `;
    }).join("");

    this.container.innerHTML = summary + cards;
    this.container.querySelectorAll(".retrieved-chunk-card").forEach((card, index) => {
      const open = () => store.openCitationModal(results[index]);
      card.addEventListener("click", open);
      card.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          open();
        }
      });
    });
  }

  showModal(chunk) {
    if (!this.modal || !this.modalContent || !chunk) return;
    if (chunk.source_type === "patient_record") {
      this.modalContent.innerHTML = `
        <div class="modal-chunk-header"><div class="modal-citation-badge">Synthetic patient record</div></div>
        <h3 class="modal-doc-title">${this.escapeHtml(chunk.document_title)}</h3>
        <div class="modal-metadata-strip">
          <div class="meta-item"><span class="meta-label">Case ID:</span><span class="meta-val">${this.escapeHtml(chunk.patient_id)}</span></div>
          <div class="meta-item"><span class="meta-label">Section:</span><span class="meta-val">${this.escapeHtml(chunk.section)}</span></div>
          <div class="meta-item"><span class="meta-label">Citation ID:</span><span class="meta-val">${this.escapeHtml(chunk.citation_id)}</span></div>
        </div>
        <div class="modal-excerpt-box"><div class="box-label">SYNTHETIC CASE FACT</div><p class="modal-verbatim-text">${this.escapeHtml(chunk.chunk_text)}</p></div>
        <p class="retrieval-score-note">This is a hypothetical teaching case record, not a real patient record or a published research finding.</p>
      `;
      this.modal.classList.remove("hidden");
      document.body.classList.add("modal-open");
      this.modalCloseBtn?.focus();
      return;
    }
    const page = chunk.page_start === chunk.page_end
      ? `PDF page ${chunk.page_start}`
      : `PDF pages ${chunk.page_start}-${chunk.page_end}`;
    this.modalContent.innerHTML = `
      <div class="modal-chunk-header">
        <div class="modal-citation-badge">Retrieved source passage</div>
        <div class="modal-relevance">Cosine similarity ${Number(chunk.similarity).toFixed(4)} · distance ${Number(chunk.cosine_distance).toFixed(4)}</div>
      </div>
      <h3 class="modal-doc-title">${this.escapeHtml(chunk.document_title)}</h3>
      <div class="modal-metadata-strip">
        <div class="meta-item"><span class="meta-label">Section:</span><span class="meta-val">${this.escapeHtml(chunk.section)}</span></div>
        <div class="meta-item"><span class="meta-label">Location:</span><span class="meta-val">${this.escapeHtml(page)}</span></div>
        <div class="meta-item"><span class="meta-label">PDF:</span><span class="meta-val">${this.escapeHtml(chunk.source_file)}</span></div>
        <div class="meta-item"><span class="meta-label">Chunk ID:</span><span class="meta-val">${this.escapeHtml(chunk.chunk_id)}</span></div>
      </div>
      ${chunk.source_url ? `<p><a class="original-source-link" href="${this.escapeHtml(new URL(chunk.source_url, API_BASE_URL).href)}" target="_blank" rel="noopener noreferrer">Open original PDF</a></p>` : ""}
      <div class="modal-excerpt-box">
        <div class="box-label">EXACT EXTRACTED PASSAGE</div>
        <p class="modal-verbatim-text">${this.escapeHtml(chunk.chunk_text)}</p>
      </div>
      <p class="retrieval-score-note">Cosine similarity and distance indicate semantic closeness for ranking. They are not probabilities of correctness or clinical applicability.</p>
    `;
    this.modal.classList.remove("hidden");
    document.body.classList.add("modal-open");
    this.modalCloseBtn?.focus();
  }

  hideModal() {
    if (!this.modal) return;
    this.modal.classList.add("hidden");
    document.body.classList.remove("modal-open");
  }
}
