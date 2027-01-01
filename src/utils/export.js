// Data export functionality (JSON, CSV, PDF)
class DataExporter {
  exportToJSON(data, filename = 'export.json') {
    const json = JSON.stringify(data, null, 2);
    const blob = new Blob([json], { type: 'application/json' });
    this.download(blob, filename);
  }

  exportToCSV(data, filename = 'export.csv') {
    if (!Array.isArray(data) || data.length === 0) {
      throw new Error('Data must be non-empty array');
    }

    const headers = Object.keys(data[0]);
    const rows = data.map(row =>
      headers.map(header => {
        const value = row[header];
        // Escape CSV values
        if (typeof value === 'string' && (value.includes(',') || value.includes('"') || value.includes('\n'))) {
          return `"${value.replace(/"/g, '""')}"`;
        }
        return value;
      }).join(',')
    );

    const csv = [headers.join(','), ...rows].join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    this.download(blob, filename);
  }

  exportToMarkdown(data, filename = 'export.md') {
    if (!Array.isArray(data) || data.length === 0) {
      throw new Error('Data must be non-empty array');
    }

    const headers = Object.keys(data[0]);
    const table = [
      '| ' + headers.join(' | ') + ' |',
      '|' + headers.map(() => ' --- |').join(''),
      ...data.map(row =>
        '| ' + headers.map(h => String(row[h] || '')).join(' | ') + ' |'
      )
    ].join('\n');

    const markdown = `# Data Export\n\nExported: ${new Date().toISOString()}\n\n${table}`;
    const blob = new Blob([markdown], { type: 'text/markdown' });
    this.download(blob, filename);
  }

  exportToHTML(data, title = 'Data Export', filename = 'export.html') {
    if (!Array.isArray(data) || data.length === 0) {
      throw new Error('Data must be non-empty array');
    }

    const headers = Object.keys(data[0]);
    const rows = data.map(row =>
      `<tr>${headers.map(h => `<td>${this.escapeHtml(String(row[h] || ''))}</td>`).join('')}</tr>`
    ).join('');

    const html = `
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>${this.escapeHtml(title)}</title>
  <style>
    body { font-family: Arial, sans-serif; padding: 20px; }
    table { border-collapse: collapse; width: 100%; }
    th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
    th { background: #007AFF; color: white; }
    tr:nth-child(even) { background: #f5f5f5; }
  </style>
</head>
<body>
  <h1>${this.escapeHtml(title)}</h1>
  <p>Exported: ${new Date().toISOString()}</p>
  <table>
    <thead>
      <tr>${headers.map(h => `<th>${this.escapeHtml(h)}</th>`).join('')}</tr>
    </thead>
    <tbody>
      ${rows}
    </tbody>
  </table>
</body>
</html>
    `.trim();

    const blob = new Blob([html], { type: 'text/html' });
    this.download(blob, filename);
  }

  exportToXLSX(data, filename = 'export.xlsx') {
    // Note: Requires external library like xlsx
    console.warn('XLSX export requires xlsx library. Install with: npm install xlsx');
    throw new Error('XLSX export not available. Install xlsx library.');
  }

  exportSelectedFields(data, fields, format = 'json', filename = null) {
    const filtered = data.map(row => {
      const obj = {};
      fields.forEach(field => {
        if (field in row) obj[field] = row[field];
      });
      return obj;
    });

    const defaultFilename = `export-${Date.now()}.${this.getExtension(format)}`;

    switch (format) {
      case 'json':
        this.exportToJSON(filtered, filename || defaultFilename);
        break;
      case 'csv':
        this.exportToCSV(filtered, filename || defaultFilename);
        break;
      case 'markdown':
        this.exportToMarkdown(filtered, filename || defaultFilename);
        break;
      case 'html':
        this.exportToHTML(filtered, 'Filtered Export', filename || defaultFilename);
        break;
      default:
        throw new Error(`Unknown format: ${format}`);
    }
  }

  importJSON(file) {
    return this.readFile(file).then(text => JSON.parse(text));
  }

  importCSV(file) {
    return this.readFile(file).then(text => this.parseCSV(text));
  }

  parseCSV(text) {
    const lines = text.split('\n');
    const headers = this.parseCSVLine(lines[0]);
    const data = lines.slice(1).filter(l => l.trim()).map(line => {
      const values = this.parseCSVLine(line);
      const obj = {};
      headers.forEach((h, i) => {
        obj[h] = values[i] || '';
      });
      return obj;
    });
    return data;
  }

  parseCSVLine(line) {
    const result = [];
    let current = '';
    let inQuotes = false;

    for (let i = 0; i < line.length; i++) {
      const char = line[i];
      if (char === '"') {
        if (inQuotes && line[i + 1] === '"') {
          current += '"';
          i++;
        } else {
          inQuotes = !inQuotes;
        }
      } else if (char === ',' && !inQuotes) {
        result.push(current);
        current = '';
      } else {
        current += char;
      }
    }
    result.push(current);
    return result.map(v => v.trim());
  }

  readFile(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = e => resolve(e.target.result);
      reader.onerror = err => reject(err);
      reader.readAsText(file);
    });
  }

  download(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  escapeHtml(text) {
    const map = {
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
  }

  getExtension(format) {
    const exts = {
      json: 'json',
      csv: 'csv',
      markdown: 'md',
      html: 'html',
      xlsx: 'xlsx'
    };
    return exts[format] || 'txt';
  }
}

export default new DataExporter();
