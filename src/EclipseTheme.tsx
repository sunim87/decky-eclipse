const paths = {
  globe: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM3 12h18M12 3c-5 5-5 13 0 18 5-5 5-13 0-18Z",
  mark: "M3 7.5 12 3l9 4.5-9 4.4-9-4.4ZM3 12l9 4.4 9-4.4M3 16.5 12 21l9-4.5",
  pad: "M7 6h10q3 0 4 4l1 6q0 5-4 2l-3-3H9l-3 3q-4 3-4-2l1-6q1-4 4-4ZM6 11h4m-2-2v4m7-2h.2M18 9h.2",
  box: "M3 7 12 2l9 5v10l-9 5-9-5ZM3 7l9 5 9-5m-9 5v10M7 5l9 5",
  right: "m9 5 7 7-7 7",
  down: "m5 9 7 7 7-7",
  refresh: "M20 10a8.2 8.2 0 1 0-.6 6M20 4v6h-6",
  restore: "M4 4v6h6M4 10a8 8 0 1 1 1 7",
  get: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  check: "M8 12l3 3 5-6M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0",
  stop: "M6 6l12 12M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0",
  clock: "M12 7v5l4 2M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0",
  warn: "M12 3 2 21h20ZM12 10v4m0 3v.4",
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
.eclipse-qam{color:#f1f6fc;box-sizing:border-box;min-width:0;overflow-wrap:anywhere;word-break:keep-all;font:normal 14px/1.4 "Motiva Sans","Malgun Gothic",sans-serif;letter-spacing:-.12px;text-align:left;padding:0 10px 22px;--mint:#61e4d5;--dim:#a4b9c9;--border:#ffffff15;--base:#101d29;--blue:#7fd9f7}
.eclipse-qam *{box-sizing:border-box}
.eclipse-qam .h,.eclipse-qam .b{display:flex;align-items:center;gap:7px}
.eclipse-qam .h>*{min-width:0}
.eclipse-qam .stack{display:flex;flex-direction:column;gap:9px;min-width:0}
.eclipse-qam .b{justify-content:center;background:#273b4b!important;color:inherit!important;margin:0!important;padding:6px 10px!important;min-height:39px;height:auto!important;min-width:0!important;width:100%;line-height:1.3!important;border:1px solid transparent!important;box-shadow:none!important;font-size:13px!important;font-weight:600!important;font-family:inherit!important;white-space:normal!important;cursor:pointer;border-radius:7px!important;transition:background-color .14s,color .14s}
.eclipse-qam .b::before,.eclipse-qam .b::after{display:none!important}
.eclipse-qam .b:disabled,.eclipse-qam .b.disabled,.eclipse-qam .b[aria-disabled=true]{opacity:.56;cursor:default}
.eclipse-qam .b>svg,.eclipse-qam .h>svg{flex-shrink:0}
.eclipse-qam .b.primary{background:linear-gradient(105deg,#0a796f,#106487)!important;border-color:#70f7e03d!important;color:white!important}
.eclipse-qam .b.red{background:#572836!important;color:#ffbdc2!important}
.eclipse-qam .gname{white-space:normal;overflow-wrap:anywhere;min-width:0;font-size:16px;display:block;font-weight:650}
.eclipse-qam .warn{font-size:12px;line-height:1.5;color:#ffcf8d;background:#55371963;padding:8px 9px;border-radius:7px;overflow-wrap:anywhere}
.eclipse-qam .tile{background:#2a6c7c55;border-radius:7px;color:var(--mint);height:37px;width:37px;display:flex;align-items:center;justify-content:center;flex:none}
.eclipse-qam .warntext{color:#ffcf8d}
.eclipse-qam .b.tab,.eclipse-qam .b.flat{background:transparent!important;color:var(--dim)!important}
.eclipse-qam .tabs{background:#0d1925;border-radius:10px;padding:4px;gap:2px;align-items:stretch}
.eclipse-qam .b.tab{flex:1;flex-direction:column-reverse;gap:2px;padding:5px 0!important;font-size:12px!important}
.eclipse-qam .tab .count{font-size:17px;line-height:1.15;font-weight:700;font-variant-numeric:tabular-nums;color:#ebf5fe}
.eclipse-qam .tab:nth-child(2) .count{color:#72e6a0}
.eclipse-qam .tab:nth-child(3) .count{color:#ffb454}
.eclipse-qam .tab.active .count{color:inherit}
.eclipse-qam .b.active{background:#1a4050!important;color:#92f4eb!important;border-color:#67dfec33!important}
.eclipse-qam .b:not(:disabled):is(:hover,:focus,:focus-visible,.gpfocus,.gpfocuswithin){background:#d0fafb!important;color:#062532!important;border-color:#d0fafb!important;outline:none!important;box-shadow:0 0 0 2px #5ddbe766!important;position:relative;z-index:1}
.eclipse-qam .b:is(:hover,:focus,.gpfocus,.gpfocuswithin) :is(.muted,.detail,.tag,.count,.hint,.badge){color:#103949!important}
.eclipse-qam .b:is(:hover,:focus,.gpfocus,.gpfocuswithin) .tag{background:#0d68621a}
.eclipse-qam .card{background:var(--base);border:1px solid var(--border);border-radius:10px;padding:7px 9px;min-width:0}
.eclipse-qam .card.main{font-size:13px;padding:12px;font-variant-numeric:tabular-nums;background:radial-gradient(ellipse at 100% 0%,#114256a1,transparent 76%),linear-gradient(115deg,#10293a,#10212f);border-color:#558e9f54}
.eclipse-qam .b.game{background:#203445!important;justify-content:flex-start;scroll-margin-block:10px;padding:9px 12px!important;gap:9px;border-color:#ffffff0d!important}
.eclipse-qam .game>svg{opacity:.69}
.eclipse-qam .statusLine{margin:10px 0 8px;padding-bottom:9px;border-bottom:1px solid #ffffff21;font-size:12px;color:var(--dim)}
.eclipse-qam .guidance{display:grid;gap:4px;font-size:13px;color:#c0d1e1;line-height:1.5;padding:1px 2px}
.eclipse-qam .guidance strong:not(.warntext){color:#edf6ff;font-weight:600}
.eclipse-qam .result{display:flex;gap:7px;align-items:center;padding:9px 10px;border-radius:8px;background:#101e2a;font-size:13px}
.eclipse-qam .result svg{flex:none}
.eclipse-qam .toolbar .heading svg{color:var(--mint)}
.eclipse-qam .b.eclipseRefresh{width:auto;min-height:35px;background:#1c4150!important;color:#93f4eb!important;padding-inline:10px!important}
.eclipse-qam .b.eclipseLanguage{min-height:34px;background:var(--base)!important;font-size:12px!important}
.eclipse-qam .eclipseLanguage span[translate]{color:var(--mint)}
.eclipse-qam .eclipseLanguage:is(:hover,:focus,.gpfocus,.gpfocuswithin) span[translate]{color:inherit}
.eclipse-qam:lang(ja),.eclipse-qam:lang(zh){word-break:normal}
.eclipse-qam:lang(en) .tab:first-child{flex:.65}
.eclipse-qam:lang(ja) .tab:first-child{flex:.85}
.eclipse-qam:lang(en) .tab:nth-child(2){flex:1.2}
.eclipse-qam:is(:lang(en),:lang(ja)) .tab:nth-child(3){flex:1.15}
.eclipse-qam .search input{min-width:0;width:100%;font-size:13px!important}
.eclipse-qam .search input::placeholder{color:#a6bbcb}
.eclipse-qam .empty{display:grid;gap:10px;padding:16px;text-align:center;color:#c0d1e1;font-size:13px}
.eclipse-qam .grow{flex:1;min-width:0;text-align:left}
.eclipse-qam .detail,.eclipse-qam .muted,.eclipse-qam .hint{font-size:12px;color:var(--dim);line-height:1.48;font-weight:400}
.eclipse-qam .hint.warntext{color:#ffcf8d}
.eclipse-qam .tag{color:var(--mint);font-size:11px;font-weight:600;line-height:19px;padding:0 6px;background:#41d3c61c;border-radius:4px;white-space:nowrap}
.eclipse-qam .heading{font-size:14px;font-weight:650;min-height:29px;padding:2px 3px}
.eclipse-qam .spread {display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap}
.eclipse-qam .name {font-size:14px;line-height:1.35;overflow-wrap:anywhere}
.eclipse-qam .meta {display:flex;align-items:center;gap:7px;flex-wrap:wrap;font-size:12px;margin-top:4px}
.eclipse-qam .b:is(:hover,:focus,.gpfocus,.gpfocuswithin) .meta {color:#103949}
.eclipse-qam .b.game .badge {font-size:12px;background:transparent}
.eclipse-qam .b:disabled {pointer-events:none}
.eclipse-qam .transferTitle,.eclipse-qam .variantName,.eclipse-qam .transferDetails,.eclipse-qam .game .gname{min-width:0;max-width:100%;overflow-wrap:anywhere;white-space:normal}
.eclipse-qam .transferDetails .b.grow{text-align:center;padding:5px 6px!important;overflow-wrap:anywhere}
.eclipse-qam .b.transferToggle{gap:5px;padding:6px 8px!important;scroll-margin-block:10px;background:#1b3545!important;border-color:#558e9f54!important}
.eclipse-qam .transferToggle[aria-expanded=true]>svg:last-child{transform:rotate(180deg)}
.eclipse-qam .transferBrief{font-size:12px;line-height:1.35;font-variant-numeric:tabular-nums;padding:0 4px}
.eclipse-qam .transferBrief .detail{flex:0 0 auto;max-width:40%;text-align:right;overflow-wrap:anywhere}
.eclipse-qam .transferPercent{flex:none;min-width:5ch;text-align:right;white-space:nowrap;font-size:19px;font-variant-numeric:tabular-nums}
.eclipse-qam .transferBrief .transferPercent{min-width:5ch;font-size:13px}
.eclipse-qam .transferTrack{height:4px;margin-top:4px;border-radius:4px;background:#364859;overflow:hidden}
.eclipse-qam .transferTrack>div{height:100%;background:var(--mint);border-radius:inherit;transition:width .25s ease}
.eclipse-qam .meta .badge{min-width:0;max-width:100%;overflow-wrap:anywhere}
.eclipse-qam :is(.badge,.stateTag){display:inline-flex;gap:4px;align-items:center;min-width:0;max-width:100%;overflow-wrap:anywhere;white-space:normal}
.eclipse-qam :is(.badge,.stateTag)>svg{flex:none}
.eclipse-qam .b.game .stateTag{max-width:100%;word-break:keep-all;text-wrap:balance;overflow-wrap:anywhere}
.eclipse-qam .transferHint{margin-block:0;display:grid;gap:4px}
.eclipse-qam .variantChoice{flex-wrap:wrap;padding-block:6px!important}
`;
