/**
 * NeuroRecovery Lab - Activity & Audit Timeline View
 * Tracks retrieval events, vector queries, prompt dispatches, and LLM synthesis.
 */

import { store } from "./state.js";

export class TimelineView {
  constructor() {
    this.container = document.getElementById("timeline-stream");
    this.badge = document.getElementById("timeline-count");
    this.clearBtn = document.getElementById("clear-timeline-btn");

    this.bindEvents();
    this.render();
  }

  bindEvents() {
    store.subscribe("timelineUpdated", () => this.render());

    if (this.clearBtn) {
      this.clearBtn.addEventListener("click", () => {
        store.state.timelineEvents = [];
        this.render();
      });
    }
  }

  escapeHtml(value) {
    const element = document.createElement("div");
    element.textContent = value == null ? "" : String(value);
    return element.innerHTML;
  }

  render() {
    if (!this.container) return;
    const events = store.state.timelineEvents;

    if (this.badge) {
      this.badge.textContent = `${events.length} Events`;
    }

    if (events.length === 0) {
      this.container.innerHTML = `
        <div class="timeline-empty-notice">
          <p>No audit events logged yet.</p>
        </div>
      `;
      return;
    }

    this.container.innerHTML = events.map(ev => {
      let icon = "";
      if (ev.status === "success") {
        icon = `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"></polyline></svg>`;
      } else if (ev.status === "error") {
        icon = `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"></circle><line x1="15" y1="9" x2="9" y2="15"></line><line x1="9" y1="9" x2="15" y2="15"></line></svg>`;
      } else if (ev.status === "warning") {
        icon = `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5"><polygon points="7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2"></polygon><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>`;
      } else {
        icon = `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="16" x2="12" y2="12"></line><line x1="12" y1="8" x2="12.01" y2="8"></line></svg>`;
      }

      return `
        <li class="timeline-item status-${ev.status}">
          <div class="timeline-dot ${ev.status}">${icon}</div>
          <div class="timeline-body">
            <div class="timeline-header">
            <span class="timeline-label">${this.escapeHtml(ev.label)}</span>
            <time class="timeline-time">${this.escapeHtml(ev.timestamp)}</time>
            </div>
          <p class="timeline-desc">${this.escapeHtml(ev.details)}</p>
            <div class="timeline-meta">
            <span class="timeline-corr-id" title="Request correlation ID">ID: ${this.escapeHtml(ev.correlationId)}</span>
            <span class="timeline-type-tag">${this.escapeHtml(ev.type)}</span>
            </div>
          </div>
        </li>
      `;
    }).join("");
  }
}
