// Reporting helpers.

export function buildSalesReport(rows) {
  return rows.map(r => r.total).reduce((a, b) => a + b, 0);
}

export class ReportExporter {
  exportCsv(report) {
    return String(report);
  }
}
