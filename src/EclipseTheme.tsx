const paths = {
  mark: "M3 7.5 12 3l9 4.5-9 4.4-9-4.4ZM3 12l9 4.4 9-4.4M3 16.5 12 21l9-4.5",
  pad: "M7 6h10q3 0 4 4l1 6q0 5-4 2l-3-3H9l-3 3q-4 3-4-2l1-6q1-4 4-4ZM6 11h4m-2-2v4m7-2h.2M18 9h.2",
  box: "M3 7 12 2l9 5v10l-9 5-9-5ZM3 7l9 5 9-5m-9 5v10M7 5l9 5",
  right: "m9 5 7 7-7 7",
  refresh: "M20 10a8.2 8.2 0 1 0-.6 6M20 4v6h-6",
  restore: "M4 4v6h6M4 10a8 8 0 1 1 1 7",
  get: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  check: "M8 12l3 3 5-6M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0",
};
export function Icon({ name, size = 17 }: { name: keyof typeof paths; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.85"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={paths[name]} />
    </svg>
  );
}
export const css = `
.eclipse-qam{color:#f1f6fc;font:normal 14px/1.4 "Motiva Sans","Malgun Gothic",sans-serif;letter-spacing:-.12px;text-align:left;padding:0 10px 22px;--mint:#61e4d5;--dim:#a4b9c9;--border:#ffffff15;--base:#101d29;--blue:#7fd9f7}
.eclipse-qam *{box-sizing:border-box}
.eclipse-qam .h,.eclipse-qam .b{display:flex;align-items:center;gap:7px}
.eclipse-qam .h>*{min-width:0}
.eclipse-qam .stack{display:flex;flex-direction:column;gap:9px;min-width:0}
.eclipse-qam .b{justify-content:center;background:#273b4b!important;color:inherit!important;margin:0!important;padding:0 10px!important;min-height:38px;min-width:0!important;width:100%;line-height:1.3!important;border:1px solid transparent!important;box-shadow:none!important;font-size:13px!important;font-weight:600!important;font-family:inherit!important;white-space:normal!important;cursor:pointer;border-radius:7px!important;transition:background-color .14s,color .14s}
.eclipse-qam .b::before,.eclipse-qam .b::after{display:none!important}
.eclipse-qam .b:disabled,.eclipse-qam .b.disabled{opacity:.44;cursor:default}
.eclipse-qam .b>svg,.eclipse-qam .h>svg{flex-shrink:0}
.eclipse-qam .b.primary{background:linear-gradient(105deg,#0b776e,#0e647e)!important;border-color:#70f7e03d!important;color:white!important}
.eclipse-qam .b.tab,.eclipse-qam .b.flat{background:transparent!important;color:var(--dim)!important}
.eclipse-qam .b.tab{height:39px;padding:0 3px!important;flex:1}
.eclipse-qam .tabs{background:#0c1620;border-radius:9px;padding:3px;gap:3px;margin-bottom:0}
.eclipse-qam .b.active{background:#1a4050!important;color:#92f4eb!important;border-color:#67dfec33!important}
.eclipse-qam .b:not(:disabled):is(:hover,:focus,:focus-visible,.gpfocus,.gpfocuswithin){background:#d0fafb!important;color:#062532!important;border-color:#d0fafb!important;outline:none!important;box-shadow:0 0 0 2px #5ddbe766!important;position:relative;z-index:1}
.eclipse-qam .b:is(:hover,:focus,.gpfocus,.gpfocuswithin) :is(.muted,.detail,.tag,.key,.hint,.pos,.badge){color:#103949!important}
.eclipse-qam .b:is(:hover,:focus,.gpfocus,.gpfocuswithin) .tag{background:#0d68621a}
.eclipse-qam .card{background:var(--base);border:1px solid var(--border);border-radius:10px;padding:7px 9px;min-width:0}
.eclipse-qam .card.main{background:radial-gradient(ellipse at 100% 0%,#114256a1,transparent 76%),linear-gradient(115deg,#10293a,#10212f);border-color:#558e9f54}
.eclipse-qam .b.game{background:#1b2c3c!important;padding:8px 10px!important;min-height:48px;gap:10px;border-color:#ffffff0d!important}
.eclipse-qam .grow{flex:1;min-width:0;text-align:left}
.eclipse-qam .detail,.eclipse-qam .muted,.eclipse-qam .hint{font-size:12px;color:var(--dim);line-height:1.48;font-weight:400}
.eclipse-qam .pos{color:var(--mint)}
.eclipse-qam .tag{color:var(--mint);font-size:11px;font-weight:600;line-height:19px;padding:0 6px;background:#41d3c61c;border-radius:4px;white-space:nowrap}
.eclipse-qam .heading{font-size:14px;font-weight:650;min-height:29px;padding:2px 3px}
.eclipse-qam .b {height:auto!important}
.eclipse-qam .b.game {justify-content:flex-start;scroll-margin-block:10px}
.eclipse-qam .b.tab {gap:4px;flex-wrap:wrap;padding:4px 1px!important;min-height:39px;white-space:nowrap!important}
.eclipse-qam .b.tab .count {font-size:11px;font-variant-numeric:tabular-nums}
.eclipse-qam .spread {display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap}
.eclipse-qam .name {font-size:14px;line-height:1.35;overflow-wrap:anywhere}
.eclipse-qam .meta {display:flex;align-items:center;gap:7px;flex-wrap:wrap;font-size:12px;margin-top:4px}
.eclipse-qam .b:is(:hover,:focus,.gpfocus,.gpfocuswithin) .meta {color:#103949}
.eclipse-qam .b.game .badge {font-size:12px;background:transparent}
.eclipse-qam .b:disabled {pointer-events:none}
.dfsr .eclipse-qam{padding:0}
.dfsr .eclipse-qam .tabs .tab{font-size:12px!important}
`;
