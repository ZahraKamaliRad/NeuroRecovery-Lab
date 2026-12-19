/**
 * NeuroRecovery Lab - Main Application Entry Point (Batch 04)
 * Orchestrates views, controls, Google OAuth authentication flow, and session security.
 */

import { store } from "./state.js";
import { apiClient } from "./apiClient.js";
import { PatientView } from "./patientView.js?v=2";
import { ChatView } from "./chatView.js?v=3";
import { EvidenceView } from "./evidenceView.js?v=2";
import { TimelineView } from "./timelineView.js";

class App {
  constructor() {
    this.handleOAuthRedirectParams();
    this.initViews();
    this.initControls();
    this.initAuth();
    this.initAccessibility();

    // Load initial data
    store.loadPatientsFromApi();
    store.checkAuthStatus();
    this.checkLocalSetup();

    console.info("NeuroRecovery Lab frontend initialized.");
  }

  handleOAuthRedirectParams() {
    const params = new URLSearchParams(window.location.search);
    if (params.has("auth_success")) {
      store.addTimelineEvent({
        type: "OAUTH_CALLBACK",
        label: "Google Sign-In Successful",
        details: "Authenticated via Google OpenID Connect authorization code flow.",
        status: "success"
      });
      // Clean query string from browser address bar
      window.history.replaceState({}, document.title, window.location.pathname);
    } else if (params.has("auth_error")) {
      const err = params.get("auth_error");
      store.addTimelineEvent({
        type: "OAUTH_ERROR",
        label: "Google Sign-In Failed",
        details: `OAuth authorization error: ${err}`,
        status: "error"
      });
      window.history.replaceState({}, document.title, window.location.pathname);
    }
  }

  initViews() {
    this.patientView = new PatientView();
    this.chatView = new ChatView();
    this.evidenceView = new EvidenceView();
    this.timelineView = new TimelineView();
  }

  initAuth() {
    this.authContainer = document.getElementById("auth-container");
    this.chatAuthPrompt = document.getElementById("chat-auth-prompt");
    this.chatSignInBtn = document.getElementById("btn-chat-signin");

    // Chat prompt sign in button
    this.chatSignInBtn?.addEventListener("click", () => store.loginWithGoogle());

    // Subscribe to auth changes
    store.subscribe("authChanged", (user) => {
      this.renderAuthUI(user);
    });

    this.renderAuthUI(store.state.currentUser);
  }

  async checkLocalSetup() {
    const indicator = document.getElementById("local-service-status");
    try {
      const health = await apiClient.checkHealth();
      this.googleOAuthConfigured = health.google_oauth_configured;
      this.renderAuthUI(store.state.currentUser);
      if (indicator) {
        const corpusStatus = health.retrieval_corpus_ready ? "Corpus ready · pgvector" : "Corpus not indexed";
        indicator.textContent = health.deepseek_configured ? corpusStatus : `${corpusStatus} · Model key required`;
        indicator.closest(".semantic-search-status")?.classList.toggle("setup-incomplete", !health.retrieval_corpus_ready || !health.deepseek_configured);
      }
    } catch {
      if (indicator) {
        indicator.textContent = "Local API unavailable";
        indicator.closest(".semantic-search-status")?.classList.add("setup-incomplete");
      }
    }
  }

  renderAuthUI(user) {
    if (!this.authContainer) return;

    if (user) {
      // 1. Authenticated State: User Avatar + Name + Sign Out
      const initial = (user.display_name || user.email || "U")[0].toUpperCase();
      this.authContainer.innerHTML = `
        <div class="user-profile-capsule" title="Signed in as ${user.display_name} (${user.email})">
          <div class="user-avatar-circle">
            ${user.avatar_url ? `<img src="${user.avatar_url}" alt="${user.display_name}" class="user-avatar-img" />` : initial}
          </div>
          <div class="user-meta-info">
            <span class="user-display-name">${user.display_name}</span>
            <span class="user-role-badge">${user.role} researcher</span>
          </div>
          <button type="button" class="btn-signout" id="btn-user-signout" title="Sign out of research session">
            Sign out
          </button>
        </div>
      `;

      const signoutBtn = this.authContainer.querySelector("#btn-user-signout");
      signoutBtn?.addEventListener("click", () => store.logout());

      // Hide unauthenticated banner in chat
      this.chatAuthPrompt?.classList.add("hidden");
    } else {
      // 2. Unauthenticated State: Google Sign-In Button
      this.authContainer.innerHTML = `
        <button type="button" class="google-signin-btn" id="google-signin-btn" aria-label="Sign in with Google">
          <svg class="google-icon" viewBox="0 0 24 24" width="18" height="18">
            <path fill="#4285F4" d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.8-2.4 3.66v3.05h3.88c2.27-2.09 3.66-5.17 3.66-9.15z"/>
            <path fill="#34A853" d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.1-6.72-4.93H1.26v3.15C3.25 21.37 7.34 24 12 24z"/>
            <path fill="#FBBC05" d="M5.28 14.27c-.25-.72-.38-1.49-.38-2.27s.13-1.55.38-2.27V6.58H1.26C.46 8.16 0 9.94 0 12s.46 3.84 1.26 5.42l4.02-3.15z"/>
            <path fill="#EA4335" d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.34 0 3.25 2.63 1.26 6.58l4.02 3.15c.95-2.83 3.6-4.98 6.72-4.98z"/>
          </svg>
          <span class="btn-text">Sign in with Google</span>
        </button>
      `;

      const signinBtn = this.authContainer.querySelector("#google-signin-btn");
      signinBtn?.addEventListener("click", () => store.loginWithGoogle());
      const unavailable = this.googleOAuthConfigured === false;
      const authDescription = document.getElementById("chat-auth-description");
      if (signinBtn) {
        signinBtn.disabled = unavailable;
        if (unavailable) signinBtn.title = "Configure optional Google OAuth in the local environment";
      }
      if (this.chatSignInBtn) this.chatSignInBtn.disabled = unavailable;
      if (authDescription && unavailable) {
        authDescription.textContent = "Guest mode · Google sign-in is optional. Configure Google OAuth in the local environment to enable it.";
      }

      // Show unauthenticated prompt in chat
      this.chatAuthPrompt?.classList.remove("hidden");
    }
  }

  initControls() {
    // Testing / Demonstration Controls
    const toggleErrorBtn = document.getElementById("demo-toggle-error");
    if (toggleErrorBtn) {
      toggleErrorBtn.addEventListener("click", () => {
        const isError = store.toggleSimulatedError();
        toggleErrorBtn.classList.toggle("active-state", isError);
        toggleErrorBtn.textContent = isError ? "Disable Error Sim" : "Simulate Error State";
      });
    }

    const toggleNoEvidenceBtn = document.getElementById("demo-toggle-no-evidence");
    if (toggleNoEvidenceBtn) {
      toggleNoEvidenceBtn.addEventListener("click", () => {
        const isNoEv = store.toggleForceNoEvidence();
        toggleNoEvidenceBtn.classList.toggle("active-state", isNoEv);
        toggleNoEvidenceBtn.textContent = isNoEv ? "Disable No-Ev Sim" : "Simulate No-Evidence";
      });
    }

    // 3. Patient Detail Drawer Toggle
    const openDetailDrawerBtn = document.getElementById("open-patient-detail-btn");
    const closeDetailDrawerBtn = document.getElementById("close-patient-detail-btn");
    const patientDetailDrawer = document.getElementById("patient-detail-drawer");
    const drawerBackdrop = document.getElementById("drawer-backdrop");

    const toggleDrawer = (open) => {
      if (!patientDetailDrawer) return;
      if (open) {
        patientDetailDrawer.classList.remove("hidden");
        drawerBackdrop?.classList.remove("hidden");
        document.body.classList.add("modal-open");
      } else {
        patientDetailDrawer.classList.add("hidden");
        drawerBackdrop?.classList.add("hidden");
        document.body.classList.remove("modal-open");
      }
    };

    openDetailDrawerBtn?.addEventListener("click", () => toggleDrawer(true));
    closeDetailDrawerBtn?.addEventListener("click", () => toggleDrawer(false));
    drawerBackdrop?.addEventListener("click", () => toggleDrawer(false));

    // 4. Mobile Layout Switcher Tabs
    const mobileTabs = document.querySelectorAll(".mobile-nav-btn");
    const columnCases = document.getElementById("col-cases");
    const columnCenter = document.getElementById("col-center");
    const columnEvidence = document.getElementById("col-evidence");

    mobileTabs.forEach(btn => {
      btn.addEventListener("click", () => {
        const target = btn.getAttribute("data-target");
        mobileTabs.forEach(b => b.classList.remove("active"));
        btn.classList.add("active");

        columnCases?.classList.remove("mobile-visible");
        columnCenter?.classList.remove("mobile-visible");
        columnEvidence?.classList.remove("mobile-visible");

        if (target === "cases") columnCases?.classList.add("mobile-visible");
        if (target === "chat") columnCenter?.classList.add("mobile-visible");
        if (target === "evidence") columnEvidence?.classList.add("mobile-visible");
      });
    });

    // 5. Right Inspector Tabs (Evidence vs Activity Timeline)
    const rightPanelTabs = document.querySelectorAll(".right-tab-btn");
    const evidenceTabPane = document.getElementById("pane-evidence");
    const timelineTabPane = document.getElementById("pane-timeline");

    rightPanelTabs.forEach(tab => {
      tab.addEventListener("click", () => {
        const target = tab.getAttribute("data-tab");
        rightPanelTabs.forEach(t => {
          t.classList.remove("active");
          t.setAttribute("aria-selected", "false");
        });
        tab.classList.add("active");
        tab.setAttribute("aria-selected", "true");

        if (target === "evidence") {
          evidenceTabPane?.classList.remove("hidden");
          timelineTabPane?.classList.add("hidden");
        } else {
          evidenceTabPane?.classList.add("hidden");
          timelineTabPane?.classList.remove("hidden");
        }
      });
    });
  }

  initAccessibility() {
    window.addEventListener("keydown", (e) => {
      if (e.key === "/" && document.activeElement.tagName !== "INPUT" && document.activeElement.tagName !== "TEXTAREA") {
        e.preventDefault();
        document.getElementById("chat-input")?.focus();
      }
    });
  }
}

// Bootstrap app on DOMContentLoaded
document.addEventListener("DOMContentLoaded", () => {
  window.__NeuroRecoveryApp = new App();
});
