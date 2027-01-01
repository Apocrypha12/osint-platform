// User behavior and usage analytics
class Analytics {
  constructor() {
    this.events = [];
    this.sessionStart = Date.now();
    this.sessionId = this.generateId();
    this.userId = null;
  }

  generateId() {
    return `${Date.now()}-${Math.random().toString(36).substring(7)}`;
  }

  trackEvent(eventName, data = {}) {
    const event = {
      id: this.generateId(),
      sessionId: this.sessionId,
      userId: this.userId,
      eventName,
      timestamp: new Date().toISOString(),
      data,
      userAgent: navigator.userAgent,
      url: window.location.href
    };

    this.events.push(event);

    // Keep only last 10000 events in memory
    if (this.events.length > 10000) {
      this.events.shift();
    }

    // Send to backend
    if (window.api?.trackEvent) {
      window.api.trackEvent(event).catch(err => console.error('Analytics error:', err));
    }

    return event;
  }

  trackPageView(pageName) {
    return this.trackEvent('page_view', { page: pageName });
  }

  trackButtonClick(buttonName, context = {}) {
    return this.trackEvent('button_click', { button: buttonName, ...context });
  }

  trackFormSubmit(formName, fields = []) {
    return this.trackEvent('form_submit', { form: formName, fieldCount: fields.length });
  }

  trackApiCall(method, duration, status) {
    return this.trackEvent('api_call', { method, duration, status });
  }

  trackFeatureUsage(featureName, metadata = {}) {
    return this.trackEvent('feature_usage', { feature: featureName, ...metadata });
  }

  trackError(errorName, message, stackTrace = null) {
    return this.trackEvent('error', { name: errorName, message, stackTrace });
  }

  trackPerformance(metricName, value, unit = '') {
    return this.trackEvent('performance', { metric: metricName, value, unit });
  }

  setUserId(userId) {
    this.userId = userId;
  }

  getSessionDuration() {
    return Date.now() - this.sessionStart;
  }

  getSummary() {
    const eventCounts = {};
    this.events.forEach(e => {
      eventCounts[e.eventName] = (eventCounts[e.eventName] || 0) + 1;
    });

    return {
      sessionId: this.sessionId,
      userId: this.userId,
      duration: this.getSessionDuration(),
      eventCount: this.events.length,
      eventBreakdown: eventCounts,
      firstEvent: this.events[0]?.timestamp,
      lastEvent: this.events[this.events.length - 1]?.timestamp
    };
  }

  export() {
    return {
      summary: this.getSummary(),
      events: this.events
    };
  }

  reset() {
    this.events = [];
    this.sessionStart = Date.now();
    this.sessionId = this.generateId();
  }

  // Funnels
  trackFunnelStep(funnelName, stepName, index) {
    return this.trackEvent('funnel_step', {
      funnel: funnelName,
      step: stepName,
      stepIndex: index
    });
  }

  trackFunnelComplete(funnelName, stepCount) {
    return this.trackEvent('funnel_complete', {
      funnel: funnelName,
      totalSteps: stepCount
    });
  }

  trackFunnelAbandoned(funnelName, stepName, index) {
    return this.trackEvent('funnel_abandoned', {
      funnel: funnelName,
      lastStep: stepName,
      stepIndex: index
    });
  }
}

export default new Analytics();
