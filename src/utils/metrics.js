// Performance metrics tracker
class MetricsCollector {
  constructor() {
    this.metrics = {
      apiCalls: [],
      renders: [],
      memory: [],
      fps: []
    };
    this.startTime = Date.now();
    this.renderCount = 0;
    this.lastFpsTime = Date.now();
  }

  recordApiCall(method, duration, status) {
    this.metrics.apiCalls.push({
      timestamp: new Date().toISOString(),
      method,
      duration,
      status
    });
  }

  recordRender(componentName, duration) {
    this.renderCount++;
    this.metrics.renders.push({
      timestamp: new Date().toISOString(),
      component: componentName,
      duration
    });
  }

  recordMemory() {
    if (performance.memory) {
      this.metrics.memory.push({
        timestamp: new Date().toISOString(),
        usedJSHeapSize: performance.memory.usedJSHeapSize,
        totalJSHeapSize: performance.memory.totalJSHeapSize,
        jsHeapSizeLimit: performance.memory.jsHeapSizeLimit
      });
    }
  }

  calculateFps() {
    const now = Date.now();
    const elapsed = now - this.lastFpsTime;
    const fps = Math.round((this.renderCount / elapsed) * 1000);
    this.metrics.fps.push({
      timestamp: new Date().toISOString(),
      fps,
      renders: this.renderCount
    });
    this.renderCount = 0;
    this.lastFpsTime = now;
    return fps;
  }

  getAverageApiTime() {
    if (this.metrics.apiCalls.length === 0) return 0;
    const sum = this.metrics.apiCalls.reduce((acc, call) => acc + call.duration, 0);
    return Math.round(sum / this.metrics.apiCalls.length);
  }

  getAverageRenderTime() {
    if (this.metrics.renders.length === 0) return 0;
    const sum = this.metrics.renders.reduce((acc, render) => acc + render.duration, 0);
    return Math.round(sum / this.metrics.renders.length);
  }

  getSummary() {
    return {
      uptime: Date.now() - this.startTime,
      totalApiCalls: this.metrics.apiCalls.length,
      avgApiTime: this.getAverageApiTime(),
      totalRenders: this.metrics.renders.length,
      avgRenderTime: this.getAverageRenderTime(),
      currentMemory: this.metrics.memory[this.metrics.memory.length - 1] || null,
      lastFps: this.metrics.fps[this.metrics.fps.length - 1] || null
    };
  }

  export() {
    return {
      summary: this.getSummary(),
      details: this.metrics
    };
  }

  reset() {
    this.metrics = { apiCalls: [], renders: [], memory: [], fps: [] };
    this.startTime = Date.now();
  }
}

export default new MetricsCollector();
