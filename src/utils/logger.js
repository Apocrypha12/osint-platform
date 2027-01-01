// Logger utility with console + IPC logging
class Logger {
  constructor() {
    this.logs = [];
    this.maxLogs = 1000;
  }

  log(level, message, data = null) {
    const timestamp = new Date().toISOString();
    const logEntry = { timestamp, level, message, data };

    this.logs.push(logEntry);
    if (this.logs.length > this.maxLogs) {
      this.logs.shift();
    }

    const output = data ? `${message} ${JSON.stringify(data)}` : message;

    switch (level) {
      case 'error':
        console.error(`[${timestamp}] ${output}`);
        break;
      case 'warn':
        console.warn(`[${timestamp}] ${output}`);
        break;
      case 'info':
        console.info(`[${timestamp}] ${output}`);
        break;
      case 'debug':
        console.debug(`[${timestamp}] ${output}`);
        break;
      default:
        console.log(`[${timestamp}] ${output}`);
    }

    // Send to backend for persistent logging
    if (window.api?.log) {
      window.api.log(level, message, data).catch(err => console.error('Failed to send log:', err));
    }
  }

  error(message, data) { this.log('error', message, data); }
  warn(message, data) { this.log('warn', message, data); }
  info(message, data) { this.log('info', message, data); }
  debug(message, data) { this.log('debug', message, data); }

  getLogs() { return this.logs; }
  clearLogs() { this.logs = []; }
}

export default new Logger();
