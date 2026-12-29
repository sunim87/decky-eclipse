import { useLayoutEffect, useRef, type RefObject } from "react";

const actions = ".eclipseDownload,.eclipseInstall,.eclipseRestore,.eclipseRecheck,.transferControl,.transferCancel";

// A download may become active after its RPC has returned. Keep the Back
// button reachable while preparing/validating, then hand off to the relevant
// control only if the user is still waiting on this game's detail page.
export function useGameActionFocus(
  panel: RefObject<HTMLDivElement | null>,
  appid: string | undefined,
  owner: number,
  waiting: boolean,
) {
  const intent = useRef<{ source: HTMLElement; parked?: HTMLElement } | null>(null);
  useLayoutEffect(() => {
    const root = panel.current;
    if (!root || !appid) return;
    const doc = root.ownerDocument;
    const follow = () => {
      const node = doc.activeElement as HTMLElement | null;
      if (node && !root.contains(node) && node.closest('[role="dialog"]')) return;
      intent.current = node && root.contains(node) && node.matches(actions) ? {source:node} : null;
    };
    const cancel = () => {
      if (intent.current?.parked) intent.current = null;
    };
    const events = ["pointerdown","wheel","keydown","vgp_ondirection","vgp_onbuttondown"];
    follow();
    doc.addEventListener("focusin", follow, true);
    for (const event of events) doc.addEventListener(event, cancel, true);
    return () => {
      intent.current = null;
      doc.removeEventListener("focusin", follow, true);
      for (const event of events) doc.removeEventListener(event, cancel, true);
    };
  }, [panel,appid,owner]);
  useLayoutEffect(() => {
    const root = panel.current, pending = intent.current;
    if (!root || !pending || !appid) return;
    const doc = root.ownerDocument, focused = doc.activeElement;
    if (focused !== doc.body && focused !== pending.source && focused !== pending.parked) return;
    if (!pending.parked && pending.source.isConnected && !pending.source.matches(":disabled") &&
        focused === pending.source) return;
    if (Array.from(doc.querySelectorAll('[role="dialog"]')).some(d=>!d.contains(root) && d.getClientRects().length)) return;
    // A cancelled/completed transfer may have disappeared, or the button
    // which started it may have been replaced by Install. Never focus Restore.
    const control = Array.from(root.querySelectorAll<HTMLElement>(".transferControl:enabled"))
      .find(button=>button.closest<HTMLElement>("[data-transfer-appid]")?.dataset.transferAppid===appid);
    const next = control ?? root.querySelector<HTMLElement>(".eclipseRecheck") ??
      (!waiting && root.querySelector<HTMLElement>(".eclipseDownload:enabled,.eclipseInstall:enabled"));
    const target = next || root.querySelector<HTMLElement>(".eclipseBack");
    if (!target) return;
    if (target!==focused) {
      target.focus({preventScroll:true});
      target.scrollIntoView({block:"nearest"});
    }
    if (!next) intent.current = waiting ? {source:pending.source, parked:target} : null;
  });
}
