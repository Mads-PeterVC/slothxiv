"""Local CSS; no external fonts, style services, or build tooling required."""

STYLES = """
body { background: #f5f7f6; color: #203330; }
.nicegui-content { padding: 0; gap: 0; }
.sx-shell { width: min(1520px, 100%); margin: auto; padding: 30px 36px; }
.sx-top { display: flex; align-items: center; justify-content: space-between;
          border-bottom: 1px solid #dce4e0; padding-bottom: 22px; gap: 12px; }
.sx-brand { font-size: 26px; font-weight: 750; letter-spacing: -1px; color: #1b5144; }
.sx-caption { font-size: 12px; letter-spacing: .10em; text-transform: uppercase; color: #657971; }
.sx-intro { padding: 30px 0 24px; }
.sx-title { font-size: 32px; font-weight: 650; letter-spacing: -.8px; line-height: 1.25; }
.sx-muted { color: #687c73; font-size: 14px; }
.sx-filters { display: flex; flex-wrap: wrap; align-items: center; gap: 14px;
              background: white; padding: 18px 20px; border: 1px solid #dce4e0; border-radius: 12px; }
.sx-profile { min-width: 210px; flex: 2; }
.sx-number { min-width: 130px; flex: 1; }
.sx-summary { padding: 20px 2px 12px; font-size: 14px; color: #52695f; }
.sx-error { margin: 14px 0; padding: 14px; background: #fff1ef; color: #94372d; border-radius: 8px; }
.sx-layout { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
             align-items: start; gap: 22px; width: 100%; }
.sx-list, .sx-detail { background: white; border: 1px solid #dce4e0; border-radius: 12px; overflow: hidden; }
.sx-list { padding: 0; }
.sx-table { width: 100%; box-shadow: none; }
.sx-table th { color: #64796e; font-weight: 600; background: #f9fbfa; }
.sx-table td { padding-top: 15px; padding-bottom: 15px; }
.sx-table .q-table tbody tr.selected { background: #eaf3ee; }
.sx-detail { padding: 26px; display: flex; flex-direction: column; gap: 16px; min-width: 0; }
.sx-paper-title { font-size: 23px; font-weight: 650; line-height: 1.35; overflow-wrap: anywhere; }
.sx-section { font-size: 12px; font-weight: 700; color: #64796e;
              text-transform: uppercase; letter-spacing: .08em; margin-top: 8px; }
.sx-prose { font-size: 15px; line-height: 1.7; white-space: pre-wrap; overflow-wrap: anywhere; }
.sx-meta { font-size: 13px; color: #64796e; overflow-wrap: anywhere; }
.sx-chips { display: flex; flex-wrap: wrap; gap: 7px; }
.sx-empty { padding: 32px 24px; line-height: 1.6; color: #687c73; }
.sx-links { display: flex; flex-wrap: wrap; gap: 16px; }
.sx-footer { margin-top: 22px; font-size: 12px; color: #7e8d85; overflow-wrap: anywhere; }
@media (max-width: 1000px) { .sx-layout { grid-template-columns: minmax(0, 1fr); } }
@media (max-width: 600px) {
  .sx-shell { padding: 18px 14px; }
  .sx-title { font-size: 27px; }
  .sx-filters { padding: 14px; }
  .sx-detail { padding: 20px; }
}
"""
