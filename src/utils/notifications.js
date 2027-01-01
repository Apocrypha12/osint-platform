// Telegram & in-app notifications manager
class NotificationManager {
  constructor() {
    this.notifications = [];
    this.subscribers = [];
    this.telegramEnabled = false;
    this.telegramToken = null;
    this.telegramChatId = null;
  }

  subscribe(callback) {
    this.subscribers.push(callback);
  }

  notify(notification) {
    notification.id = Date.now();
    notification.timestamp = new Date().toISOString();

    this.notifications.push(notification);

    // Keep only last 100 notifications
    if (this.notifications.length > 100) {
      this.notifications.shift();
    }

    // Notify subscribers (for React components)
    this.subscribers.forEach(cb => cb(notification));

    // Send to Telegram if enabled
    if (this.telegramEnabled) {
      this.sendTelegram(notification);
    }

    return notification;
  }

  async sendTelegram(notification) {
    if (!this.telegramToken || !this.telegramChatId) return;

    try {
      const message = `🔔 ${notification.title}\n${notification.message}`;
      const url = `https://api.telegram.org/bot${this.telegramToken}/sendMessage`;

      await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          chat_id: this.telegramChatId,
          text: message
        })
      });
    } catch (error) {
      console.error('Failed to send Telegram notification:', error);
    }
  }

  success(title, message) {
    return this.notify({ type: 'success', title, message, severity: 'low' });
  }

  info(title, message) {
    return this.notify({ type: 'info', title, message, severity: 'low' });
  }

  warning(title, message) {
    return this.notify({ type: 'warning', title, message, severity: 'medium' });
  }

  error(title, message) {
    return this.notify({ type: 'error', title, message, severity: 'high' });
  }

  targetFollowChange(username, followers) {
    return this.success(
      '👥 Follower Change',
      `${username} now has ${followers} followers`
    );
  }

  newPost(username, caption) {
    return this.success(
      '📸 New Post',
      `${username} posted: ${caption?.substring(0, 50)}...`
    );
  }

  analysisComplete(analysisType, targetUsername) {
    return this.success(
      '✅ Analysis Complete',
      `${analysisType} analysis complete for ${targetUsername}`
    );
  }

  creditsLow(balance, threshold = 100) {
    if (balance < threshold) {
      return this.warning(
        '⚠️ Low Credits',
        `You have ${balance} credits remaining`
      );
    }
  }

  enableTelegram(token, chatId) {
    this.telegramToken = token;
    this.telegramChatId = chatId;
    this.telegramEnabled = true;
  }

  disableTelegram() {
    this.telegramEnabled = false;
  }

  getNotifications(limit = 50) {
    return this.notifications.slice(-limit);
  }

  clearNotifications() {
    this.notifications = [];
  }
}

export default new NotificationManager();
