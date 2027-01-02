// Webhooks system for real-time updates
class WebhookManager {
  constructor() {
    this.webhooks = [];
    this.events = [];
    this.listeners = [];
  }

  registerWebhook(url, events = [], secret = null) {
    const webhook = {
      id: `webhook_${Date.now()}_${Math.random().toString(36).substring(7)}`,
      url,
      events,
      secret,
      active: true,
      createdAt: new Date().toISOString(),
      lastTriggered: null,
      failureCount: 0,
      successCount: 0
    };

    this.webhooks.push(webhook);
    return webhook;
  }

  unregisterWebhook(id) {
    const index = this.webhooks.findIndex(w => w.id === id);
    if (index > -1) {
      this.webhooks.splice(index, 1);
      return true;
    }
    return false;
  }

  async triggerEvent(eventType, data, targetId = null) {
    const event = {
      id: `event_${Date.now()}_${Math.random().toString(36).substring(7)}`,
      type: eventType,
      data,
      targetId,
      timestamp: new Date().toISOString()
    };

    this.events.push(event);

    // Keep only last 10000 events
    if (this.events.length > 10000) {
      this.events.shift();
    }

    // Trigger matching webhooks
    const matchingWebhooks = this.webhooks.filter(w =>
      w.active && (w.events.length === 0 || w.events.includes(eventType))
    );

    const promises = matchingWebhooks.map(webhook =>
      this.deliverWebhook(webhook, event)
    );

    await Promise.all(promises);

    // Notify local listeners
    this.listeners.forEach(listener => {
      if (listener.events.length === 0 || listener.events.includes(eventType)) {
        listener.callback(event);
      }
    });

    return event;
  }

  async deliverWebhook(webhook, event) {
    try {
      const payload = JSON.stringify(event);
      const signature = await this.signPayload(payload, webhook.secret);

      const headers = {
        'Content-Type': 'application/json',
        'User-Agent': 'OSINT-Webhook/1.0'
      };

      if (webhook.secret) {
        headers['X-OSINT-Signature'] = `sha256=${signature}`;
      }

      const response = await fetch(webhook.url, {
        method: 'POST',
        headers,
        body: payload,
        timeout: 30000
      });

      if (response.ok) {
        webhook.successCount++;
        webhook.lastTriggered = new Date().toISOString();
        webhook.failureCount = 0;
      } else {
        webhook.failureCount++;
        console.error(`Webhook ${webhook.id} failed: ${response.status}`);
      }

      // Disable webhook after 10 failures
      if (webhook.failureCount >= 10) {
        webhook.active = false;
      }
    } catch (error) {
      webhook.failureCount++;
      console.error(`Webhook delivery error for ${webhook.id}:`, error);
    }
  }

  async signPayload(payload, secret) {
    if (!secret) return null;

    const encoder = new TextEncoder();
    const key = await window.crypto.subtle.importKey(
      'raw', encoder.encode(secret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']
    );
    const signature = await window.crypto.subtle.sign('HMAC', key, encoder.encode(payload));
    return Array.from(new Uint8Array(signature), b => b.toString(16).padStart(2, '0')).join('');
  }

  addEventListener(events, callback) {
    const listener = {
      id: `listener_${Date.now()}_${Math.random().toString(36).substring(7)}`,
      events,
      callback
    };

    this.listeners.push(listener);
    return listener;
  }

  removeEventListener(id) {
    const index = this.listeners.findIndex(l => l.id === id);
    if (index > -1) {
      this.listeners.splice(index, 1);
      return true;
    }
    return false;
  }

  // Event helpers
  async onFollowChange(targetId, followers) {
    return this.triggerEvent('follow_change', { followers }, targetId);
  }

  async onNewPost(targetId, postId, caption) {
    return this.triggerEvent('new_post', { postId, caption }, targetId);
  }

  async onNewComment(targetId, commentId, text) {
    return this.triggerEvent('new_comment', { commentId, text }, targetId);
  }

  async onAccountDeleted(targetId) {
    return this.triggerEvent('account_deleted', {}, targetId);
  }

  async onAnalysisComplete(targetId, analysisType, result) {
    return this.triggerEvent('analysis_complete', { analysisType, result }, targetId);
  }

  async onCreditsLow(userId, balance) {
    return this.triggerEvent('credits_low', { balance }, userId);
  }

  getWebhooks() {
    return this.webhooks.map(w => ({
      ...w,
      secret: w.secret ? '***' : null // Don't expose secrets
    }));
  }

  getEvents(limit = 100) {
    return this.events.slice(-limit);
  }

  getStatistics() {
    const stats = {
      totalWebhooks: this.webhooks.length,
      activeWebhooks: this.webhooks.filter(w => w.active).length,
      totalEvents: this.events.length,
      webhookStats: this.webhooks.map(w => ({
        id: w.id,
        url: w.url,
        active: w.active,
        successCount: w.successCount,
        failureCount: w.failureCount,
        successRate: w.successCount / (w.successCount + w.failureCount) || 0
      }))
    };
    return stats;
  }
}

export default new WebhookManager();
