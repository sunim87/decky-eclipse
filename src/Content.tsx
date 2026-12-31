import { readWithin } from "./readDeadline";
import { Icon, css } from './EclipseTheme';
import { callable } from '@decky/api';
import { DialogButton, Focusable, ConfirmModal, showModal, TextField } from '@decky/ui';
import { type ReactNode, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { account, currentLaunchOptions, launchTask, needsGameExit, syncLaunch } from './launch';
import { useGameActionFocus } from './useGameActionFocus';
import { filterText, messageText, t } from './locale';
import { language, languages, type Preference, selectedLanguage, selectLanguage,
  subscribeLanguage, syncLanguage, systemLanguage } from './locale/language';

type Game = {
  appid: string; name: string; build: string; path: string; installed: boolean;
  mod_available: boolean; mod_slug: string | null; mod_title: string | null;
  mod_version: string | null; can_install: boolean; support_reason: string;
  verification_pending?: boolean; blocked_reason?: string | null; variants?: Game[];
  build_mismatch: boolean; supported_builds?: string[];
  installed_slug?: string | null; installed_version?: string | null;
  journal_revision?: string; restore_pending?: boolean;
  launch_required?: boolean; launch_pending?: boolean; notes?: string[]; download_size?: number; source?: string;
};
type Progress = { network_reserved?: boolean; file_busy?: boolean; failure_event?:string; jobs?: Progress[]; cached?: string[]; slug?:string; token?: string; paused?: boolean; cancelling?: boolean; received?: number; speed?: number; eta?: number | null; workers?: number; retries?: number; phase: string; message: string; percent: number; appid: string | null };
type Result = { ok: boolean; error?: string };
const catalog = callable<[refresh: boolean], { error?: string; needs_refresh?: boolean }>('catalog');
const fetchGames = callable<[], Game[]>('games');
const games = () => readWithin(fetchGames(), 20000, '이클립스 게임 목록');
const downloadOnly = callable<[string,string],Result>("download");
const downloadControl = callable<[string, string], boolean>("download_control");
const fetchStatus = callable<[], Progress>('status');
const status = () => readWithin(fetchStatus(), 6000, '이클립스 진행 상태');
const apply = callable<[slug: string, appid: string, launch_before: string | null, allow_build_mismatch: boolean, owner: number|null, expected_build: string, expected_path: string], Result>('apply');
const restoreFiles = callable<[appid:string,owner:number,revision:string|null],Result>("restore");
const restore = (id:string,revision?:string)=>restoreFiles(id,account(),revision??null);
const active = (p: Progress) => !['idle', 'done', 'cancelled', 'error', 'launch'].includes(p.phase);
const fileBusy = (p: Progress) => active(p) || !!p.file_busy;
function useNeedsGameExit(appid?: string) {
  const [, redraw] = useState(0);
  const blocked = !!appid && needsGameExit(appid);
  useEffect(() => {
    if (!appid) return;
    const timer = setInterval(() => {
      if (needsGameExit(appid) !== blocked) redraw(n => n + 1);
    }, 1000);
    return () => clearInterval(timer);
  }, [appid, blocked]);
  return blocked;
}

const jobState = (job?: Progress) => job && JSON.stringify([job.appid,job.token,job.phase,job.percent,job.message,job.failure_event]);
const hasLaunch = (p: Progress, g: Game[]) => p.phase === 'launch' && g.some(game => game.appid === p.appid);
let refreshing: ReturnType<typeof catalog> | undefined;
const refreshCatalog = () => refreshing ??= readWithin(catalog(true), 60000, "이클립스 목록 갱신").finally(() => { refreshing = undefined; });
const GREEN = '#72e6a0';
const RED = '#ff8888';
const ORANGE = '#ffb454';
const MINT = '#61e4d5';
const transferTone = (job: Progress) => job.phase === 'error' ? RED : job.phase === 'done' ? GREEN :
  job.paused || job.cancelling ? ORANGE : MINT;

const listed = (g: Game) => g.mod_available && !g.blocked_reason && !g.verification_pending;
const filters = [
  { label: '전체', match: () => true },
  { label: '지원', match: (g: Game) => listed(g) && !g.build_mismatch },
  { label: '빌드 다름', match: (g: Game) => listed(g) && g.build_mismatch },
  { label: '적용됨', match: (g: Game) => g.installed },
] as const;
function Info({ label, value }: { label: string; value: ReactNode }) {
  return <div style={{display: 'flex', justifyContent: 'space-between', gap: 8, marginTop: 4}}>
    <span style={{color: '#afc4d6', maxWidth: '55%'}}>{label}</span>
    <strong style={{textAlign: 'right', minWidth: 0}}>{value}</strong>
  </div>;
}
// Omit a repeated build number only when the same ID is visible on its own line.
function supportVersion(game: Game) {
  const parts = game.mod_version?.match(/^(\d+(?:\.\d+)*)[., (\-]+Build\s*-?\s*(\d+)[.)]?$/i);
  return parts && game.supported_builds?.includes(parts[2]) && (game.build_mismatch || game.build===parts[2])
    ? parts[1] : game.mod_version;
}
function sizeLabel(bytes: number) {
  return bytes >= 1024 ** 3 ? (bytes / 1024 ** 3).toFixed(2) + ' GiB'
    : bytes >= 1024 ** 2 ? (bytes / 1024 ** 2).toFixed(1) + ' MiB' : Math.ceil(bytes / 1024) + ' KiB';
}

// Repeated A presses must not stack confirmation windows. A modal can outlive
// the transfer token or game version it was opened for.
function useConfirmation(subject: Game | string | null, host: {current: HTMLElement | null}) {
  const pending=useRef<ReturnType<typeof showModal>|null>(null);
  useLayoutEffect(()=>()=>{
    const previous=pending.current;
    pending.current=null;
    previous?.Close();
  },[subject]);
  return (render:(ok:()=>void,cancel:()=>void)=>ReactNode, accept:()=>void) => {
    if (!subject || pending.current) return;
    const decide=(accepted:boolean)=>{
      if (pending.current!==modal) return;
      pending.current=null;
      modal.Close();
      if (accepted) accept();
    };
    // Opening on the main Steam window can unmount Quick Access and dismiss the dialog.
    const parent=host.current?.ownerDocument.defaultView;
    if (!parent) return;
    const modal=showModal(render(()=>decide(true),()=>decide(false)),parent,{bNeverPopOut:true});
    pending.current=modal;
    void modal.ClosedPromise?.then(()=>{if(pending.current===modal) pending.current=null;});
  };
}

function LanguagePicker() {
  const [failed, setFailed] = useState(false);
  const button = useRef<HTMLDivElement>(null);
  const ask = useConfirmation("language",button);
  const current = selectedLanguage();
  const options = { auto: t("Steam 자동") + " · " + languages[systemLanguage()], ...languages };
  function open() {
    let choice = current;
    ask((ok, close) => <ConfirmModal bAlertDialog strTitle={t("언어")} strOKButtonText={t("닫기")}
      onOK={close} onCancel={close}>
      <div className="eclipse-qam">
        <style>{css}</style>
        <Focusable className="stack" flow-children="vertical" style={{gap:4}}>
          {(Object.keys(options) as Preference[]).map(key =>
            <DialogButton key={key} className={key === current ? "b active" : "b"}
              aria-pressed={key === current} onClick={() => { choice = key; ok(); }}>
              <span className="grow" translate="no" lang={key === "auto" ? language() : key}>{options[key]}</span>
              {key === current && <Icon name="check" />}
            </DialogButton>)}
        </Focusable>
      </div>
    </ConfirmModal>, () => {
      setFailed(!selectLanguage(choice));
      if (choice === "auto") void syncLanguage();
    });
  }
  return <>
    <DialogButton ref={button} className="b eclipseLanguage" aria-haspopup="dialog" onClick={open}>
      <Icon name="globe" size={16}/><span className="grow">{t("언어")}</span>
      <span translate="no">{options[current]}</span><Icon name="right" size={14}/>
    </DialogButton>
    {failed && <div className="warn" role="alert">{t("선택한 언어를 이번에만 사용합니다. 저장 공간을 확인하세요.")}</div>}
  </>;
}

function SupportBadge({ supported, buildMismatch, pending, blocked }: { supported: boolean; buildMismatch: boolean; pending?: boolean; blocked?: string | null }) {
  const mismatch = supported && buildMismatch;
  const tone = blocked ? RED : pending || mismatch ? ORANGE : supported ? GREEN : RED;
  const label = blocked ? '설치 보류' : pending ? '검증 대기' : mismatch ? '빌드 다름' : supported ? '지원' : '지원안함';
  return <span className="badge" style={{color: tone, fontSize: 12, whiteSpace: 'normal', fontWeight: 600}}>
    <Icon name={blocked || !supported ? "stop" : pending ? "clock" : mismatch ? "warn" : "check"} size={14} />
    {t(label)}
  </span>;
}

function focusCancel(el: HTMLSpanElement | null) {
  const button = el?.closest("button");
  if (button) requestAnimationFrame(() => { if (button.isConnected) button.focus(); });
}

function WorkProgress({ progress, compactTitle, game, stale, downloadOnly = false }: { progress: Progress; stale: boolean; downloadOnly?: boolean; compactTitle?: string; game?: Game }) {
  const [problem, setProblem] = useState("");
  const [sending, setSending] = useState(false);
  const controlRequest = useRef(0);
  const pendingControl = useRef<ReturnType<typeof setTimeout>|undefined>(undefined);
  const controls=useRef<HTMLDivElement>(null);
  const confirmCancel=useConfirmation(!stale && !progress.cancelling && progress.phase==='download' ? progress.token ?? null : null,controls);
  useEffect(()=>{
    // A status poll can confirm a pause/resume before the RPC replies.
    ++controlRequest.current;
    setSending(false);
    setProblem("");
    return ()=>{
      ++controlRequest.current;
      clearTimeout(pendingControl.current);
      pendingControl.current=undefined;
    };
  },[progress.token,progress.phase,!!progress.paused,!!progress.cancelling]);
  const control = async (action:string) => {
    if (stale || !progress.token || pendingControl.current || progress.cancelling) return;
    const request=++controlRequest.current;
    setSending(true);
    setProblem("");
    // Keep the command locked until a poll confirms the change. Never replay
    // a command on timeout, even when its RPC reply was lost.
    const release = (problem: string) => {
      if (request!==controlRequest.current) return;
      ++controlRequest.current;
      clearTimeout(pendingControl.current);
      pendingControl.current=undefined;
      setSending(false);
      setProblem(problem);
    };
    pendingControl.current=setTimeout(()=>release("연결을 확인하고 다시 시도하세요."),8000);
    try {
      const ok=await downloadControl(progress.token, action);
      if (!ok) release("다운로드 상태가 변경되었습니다.");
    } catch {
      release("연결을 확인하고 다시 시도하세요.");
    }
  };
  if (["done", "cancelled", "error"].includes(progress.phase))
    return <div className="result" role="status" style={{color:transferTone(progress)}}>
      <Icon name={progress.phase === "done" ? "check" : progress.phase === "error" ? "warn" : "stop"}/>
      {messageText(progress.message)}
    </div>;
  const rate=progress.speed ?? 0, seconds=progress.eta;
  const speed=rate>=1048576 ? (rate/1048576).toFixed(2)+" MiB/s" : (rate/1024).toFixed(1)+" KiB/s";
  const eta = seconds == null ? t("계산 중") : seconds >= 3600
    ? t("{0}시간 {1}분", Math.floor(seconds / 3600), Math.floor(seconds % 3600 / 60))
    : seconds >= 60 ? t("{0}분 {1}초", Math.floor(seconds / 60), seconds % 60) : t("{0}초", seconds);
  const transferStatus = progress.cancelling ? t("취소 처리 중") : progress.paused ? t("일시정지됨") :
    rate ? speed + " · " + t("남은 시간 {0}", eta) : t("속도 측정 중");
  const caption = progress.message ?? "";
  const message = messageText(progress.paused && !progress.cancelling
    ? caption.replace(/^일시정지(?= · |$)/, "일시정지됨") : caption);
  const percent = Number.isFinite(progress.percent) ? Math.max(0, Math.min(100, Math.floor(progress.percent))) : 0;
  const tone = transferTone(progress);
  const value = <strong className="transferPercent" style={{color:tone}}>{percent}%</strong>;
  // Keep the same component mounted while folded so a pending control response
  // still reaches the correct game and any control error remains visible.
  if (compactTitle !== undefined) {
    const state = progress.cancelling ? "취소 중" : progress.paused ? "일시정지됨" :
      progress.phase === "verify" ? "검증 중" : progress.phase === "prepare" ? "준비 중…" : "";
    return <div className="transferBrief">
      <div className="h">
        <span className="grow transferTitle" translate="no">{compactTitle}</span>
        {state && <span className="detail" style={{color:tone}}>{t(state)}</span>}
        {value}
      </div>
      <div className="transferTrack" role="progressbar" aria-label={compactTitle} translate="no"
        aria-valuemin={0} aria-valuemax={100} aria-valuenow={percent}>
        <div style={{width: `${percent}%`, background:tone}} />
      </div>
      {problem && <div className="warn">{messageText(problem)}</div>}
    </div>;
  }
  const version = game?.variants?.find(v=>v.mod_slug===progress.slug)
    ?? (game?.mod_slug===progress.slug || (!progress.slug && !game?.variants?.length) ? game : undefined);
  const release = [version?.mod_title || progress.slug || version?.mod_slug, version?.mod_version].filter(Boolean).join(" · ");
  return <div className="card" style={{ fontVariantNumeric: 'tabular-nums', fontSize: 13 }}>
    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 10 }}>
      <strong style={{alignSelf: 'center'}}>{t(downloadOnly ? '다운로드만' :
        progress.phase === 'download' ? '다운로드 후 자동 설치' : '전체 진행률')}</strong>
      {value}
    </div>
    <div role="progressbar" aria-label={t("전체 작업 진행률")} aria-valuemin={0} aria-valuemax={100}
      aria-valuenow={percent} style={{ height: 10, margin: '8px 0 10px', background: '#303b49', borderRadius: 5, overflow: 'hidden' }}>
      <div style={{ height: '100%', width: `${percent}%`, background:tone,
        transition: 'width .25s ease' }} />
    </div>
    <div role="status" aria-live="polite" style={{ overflowWrap: 'anywhere', color: tone === MINT ? undefined : tone }}>
      {message}
    </div>
    {progress.phase==="download" && progress.token && <div ref={controls} className="stack transferDetails" style={{marginTop:6}}
      data-transfer-appid={progress.appid} data-transfer-token={progress.token}>
      {stale ? null : sending ? <div role="status">{t("처리 중…")}</div> : !message.startsWith(transferStatus) && <div>{transferStatus}</div>}
      {(!!progress.workers || !!progress.retries) && <div className="detail">
        {[progress.workers && t("최대 {0}개 연결", progress.workers), progress.retries && t("재시도 {0}회", progress.retries)].filter(Boolean).join(" · ")}
      </div>}
      <Focusable flow-children="horizontal" className="h">
        <DialogButton className="b grow transferControl" disabled={stale || progress.cancelling} aria-disabled={stale || sending || progress.cancelling} onClick={()=>void control(progress.paused?"resume":"pause")}>
          {t(progress.paused ? "이어받기" : "일시정지")}
        </DialogButton>
        <DialogButton className="b grow transferCancel" disabled={stale || progress.cancelling} aria-disabled={stale || sending || progress.cancelling} onClick={()=>!pendingControl.current && confirmCancel((ok,cancel)=><ConfirmModal
          strTitle={t("다운로드 취소")} bDestructiveWarning
          strOKButtonText={t("다운로드 취소")} strCancelButtonText={<span ref={focusCancel}>{t("돌아가기")}</span>} onOK={ok} onCancel={cancel}>
          <div style={{paddingInline:12,overflowWrap:"anywhere",lineHeight:1.5}}>
            <div style={{padding:10,borderRadius:8,background:"#101d29"}}>
              <strong translate="no">{game?.name || progress.appid || progress.slug}</strong>
              {release && <div translate="no" style={{fontSize:13,color:"#b7cbd9"}}>{release}</div>}
              {progress.received !== undefined && progress.received > 0 && <div style={{color:ORANGE,fontSize:14}}>{t("현재 받은 용량")} · {sizeLabel(progress.received)}</div>}
            </div>
            <p style={{fontSize:14,wordBreak:"keep-all"}}>{t("현재 파일의 다운로드 조각을 삭제합니다. 진행 상황을 유지하려면 일시정지를 선택하세요.")}</p>
          </div>
        </ConfirmModal>,()=>void control("cancel"))}>{t("취소")}</DialogButton>
      </Focusable>
      {problem && <div className="warn">{messageText(problem)}</div>}
    </div>}
  </div>;
}

type Detail = { id:string; path:string; listTop:number; variant:string|null };
/** Steam's ™ becomes the letters TM if folded first. */
function gameSearchText(text: string) {
  return text.replace(/[™®]/g, "").normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
}

function scrollContainer(node:HTMLElement) {
  const doc=node.ownerDocument;
  for(let parent=node.parentElement;parent;parent=parent.parentElement) {
    if (/auto|scroll/.test(doc.defaultView?.getComputedStyle(parent).overflowY ?? "")) return parent;
  }
  return doc.scrollingElement;
}

export function Content() {
  const [, redraw] = useState(0);
  useEffect(() => {
    const unsubscribe = subscribeLanguage(() => redraw(n => n + 1));
    void syncLanguage();
    return unsubscribe;
  }, []);
  const currentOwner=account();
  const [owner,setOwner] = useState(currentOwner);
  const [local, setLocal] = useState<Game[]>([]);
  const [progress, setProgress] = useState<Progress | null>(null);
  const jobs = progress?.jobs ?? [];
  const [detail,setDetail]=useState<Detail|null>(null);
  const selectedId=detail?.id;
  const panel = useRef<HTMLDivElement>(null);
  const previousDetail=useRef(detail);
  function open(id:string) {
    const row=local.find(g=>g.appid===id);
    if (!row || !panel.current) return;
    const listTop=scrollContainer(panel.current)?.scrollTop ?? 0;
    const failed = jobs.find(job=>job.appid===id && job.phase==="error");
    setDetail({id,path:row.path,listTop,variant:failed?.slug ?? null});
  }
  useLayoutEffect(()=>{
    const previous=previousDetail.current;
    previousDetail.current=detail;
    if (previous?.id===detail?.id) return;
    const root=panel.current;
    if (!root) return;
    let button=root.querySelector<HTMLElement>(".eclipseBack");
    if (previous && !detail) {
      const activeElement=root.ownerDocument.activeElement;
      if (activeElement && activeElement!==root.ownerDocument.body && !root.contains(activeElement)) return;
      const origin=Array.from(root.querySelectorAll<HTMLElement>("[data-eclipse-id]"))
        .find(n=>n.dataset.eclipseId===previous.id);
      button=origin?.querySelector("button") ?? root.querySelector<HTMLElement>(".tabs .tab.active");
      const scroller=scrollContainer(root);
      if (origin && scroller) scroller.scrollTop=previous.listTop;
    }
    button?.focus({preventScroll:true});
    button?.scrollIntoView({block:"nearest",behavior:"instant"});
  },[detail]);
  const [search, setSearch] = useState("");
  const [working, setWorking] = useState(true);
  const [unavailable, setUnavailable] = useState<string | null>(null);
  const inFlight = useRef(true);
  // An installer RPC can lose its reply while the status channel is still
  // live. An old terminal record alone never identifies a new request.
  const foreground = useRef<{game:Game; seen:boolean; previous?:string; nextCheck?:number; complete:(p:Progress)=>void}|null>(null);
  const [registration, setRegistration] = useState<""|"unknown"|"checking"|"busy"|"offline">("");
  const registrationTimer = useRef<ReturnType<typeof setTimeout>|undefined>(undefined);
  // Reset on receipt, even if React defers a render or the percentage is unchanged.
  function observeFileJob() {
    clearTimeout(registrationTimer.current);
    const op=foreground.current;
    setRegistration("");
    registrationTimer.current=setTimeout(()=>{
      if (op && foreground.current===op) {
        rememberListFocus();
        setRegistration("unknown");
      }
    },8000);
  }
  const setBusy = (value: boolean) => { inFlight.current = value; setWorking(value); };
  const [stale, setStale] = useState(false);
  const [changing, setChanging] = useState<string|null>(null);
  const [feedback, setFeedback] = useState<{text:string; appid?:string}>({text:'설치된 게임을 불러오는 중…'});
  const setMessage = (text:string, appid?:string) => setFeedback({text,appid});
  const message = selectedId && feedback.appid && feedback.appid!==selectedId ? '' : feedback.text;
  const [starting,setStarting] = useState<string|null>(null);
  const opening = useRef<{appid:string;slug:string;previous?:string;release:()=>void}|null>(null);
  const [downloadsExpanded, setDownloadsExpanded] = useState(false);
  const [ready, setReady] = useState(false);
  const hadActiveWork = useRef(false);
  const lastLaunch = useRef<string | null>(null);
  const backendBusy = !!progress && fileBusy(progress);
  const busy = working || backendBusy || stale || !progress;
  const game = local.find(g => g.appid === selectedId && g.path === detail?.path);
  const own = jobs.find(j=>j.appid===game?.appid);
  const transfer = own && active(own) ? own :
    progress && progress.appid===game?.appid && active(progress) ? progress : undefined;
  const requested = starting===selectedId ? opening.current?.slug :
    foreground.current?.game.appid===selectedId ? foreground.current?.game.mod_slug : undefined;
  const slug = transfer?.slug ?? requested ?? detail?.variant;
  const variant = slug && !game?.installed ?
    game?.variants?.find(v => v.appid===game.appid && v.mod_slug===slug) : undefined;
  const selected = variant ?? game;
  const waitForExit = useNeedsGameExit(selected?.appid);
  const [filter, setFilter] = useState(0);
  useLayoutEffect(()=>{
    // The Steam account can change while the initial game list is pending.
    if (owner!==currentOwner) {
      previousDetail.current=null;
      setDetail(null);
      setSearch("");
      setFilter(0);
      setDownloadsExpanded(false);
      setOwner(currentOwner);
      return;
    }
  },[owner,currentOwner]);
  useLayoutEffect(()=>{
    if (!ready || !detail || owner!==currentOwner) return;
    if (!game) setDetail(null);
    // Keep the release selected when a paused or active job finishes after re-entry.
    else if (detail.variant !== (variant?.mod_slug ?? null))
      setDetail({...detail,variant:variant?.mod_slug ?? null});
  },[ready,detail,game,variant,owner,currentOwner]);
  const query = gameSearchText(search);
  const matches = useMemo(() => {
    if (!query) return local;
    const version = search.normalize("NFKC").trim().match(/^v?(\d+(?:\.\d+)+)$/i)?.[1];
    const matchRelease = (g: Game) => version
      ? [g.mod_version,g.installed_version].some(value => value?.includes(version))
      : [g.mod_title,g.mod_version,g.mod_slug,...(g.supported_builds ?? [])]
          .some(value => value && gameSearchText(value).includes(query));
    return local.filter(g => matchRelease(g) || g.variants?.some(matchRelease) ||
      (!version && [g.name,g.appid,g.build,g.installed_slug,g.installed_version]
        .some(value => value && gameSearchText(value).includes(query))));
  }, [local, query, search]);
  const displayed = matches.filter(filters[filter].match);

  // Polls may remove the focused toggle (two jobs becoming one), a finished
  // task's buttons or a game row. Respect focus moved to search or a modal.
  const beforePoll = useRef<HTMLElement|null>(null);
  function rememberListFocus() {
    const root=panel.current;
    const focused=root?.ownerDocument.activeElement;
    beforePoll.current=root && focused && root.contains(focused) ?
      focused.closest<HTMLElement>(".eclipseRecheck,.transferToggle,.transferDetails button,[data-eclipse-id] button") : null;
  }
  useLayoutEffect(()=>{
    const root=panel.current;
    const previous=beforePoll.current;
    beforePoll.current=null;
    if (selectedId || !root || !previous || (previous.isConnected && !previous.matches(':disabled'))) return;
    const doc=root.ownerDocument;
    if (doc.activeElement!==doc.body && doc.activeElement!==previous) return;
    const fallback=root.querySelector<HTMLElement>(".eclipseRecheck,.transferControl:not(:disabled),.transferToggle") ??
      root.querySelector<HTMLElement>(".eclipseBack,.tabs .tab.active");
    fallback?.focus();
    fallback?.scrollIntoView({block:"nearest"});
  },[progress,ready,selectedId,game,registration]);

  // A slow background RPC must not replace a newer action result.
  const statusRevision = useRef(0);
  const showDownloads = (p: Progress) => {
    rememberListFocus();
    const request=opening.current;
    // A failed or cancelled job may already be terminal at the first poll.
    // Ignore stale records from an earlier attempt and every other game.
    const job=request && p.jobs?.find(j=>j.appid===request.appid && j.slug===request.slug);
    if (request && (p.cached?.includes(request.slug) ||
        (job && (active(job) || (["error","cancelled","done"].includes(job.phase) && jobState(job)!==request.previous))))) {
      request.release();
      opening.current=null;
      setStarting(null);
    }
  };
  const showStatus = (p: Progress) => {
    statusRevision.current++;
    showDownloads(p);
    setProgress(p);
    setStale(false);
    hadActiveWork.current = fileBusy(p);
    lastLaunch.current = p.phase === 'launch' ? p.appid : null;
  };

  useEffect(() => {
    let live = true;
    let polling = false;
    let initial = true;
    let initialized = false;
    let retryAfter = 0;
    const resume = async (g: Game[], p: Progress) => {
      if (fileBusy(p)) return;
      const pending = g.filter(item => item.launch_pending || (p.phase === 'launch' && p.appid === item.appid));
      if (!pending.length) return;
      let error: typeof feedback | undefined;
      for (const item of pending) {
        if (!live) break;
        if (needsGameExit(item.appid)) continue;
        try { await syncLaunch(item.appid, !!item.blocked_reason); }
        catch (e) { error = {text:String(e), appid:item.appid}; }
      }
      const [updated, state] = await Promise.all([games(), status()]);
      if (live) { setLocal(updated); showStatus(state); }
      return error;
    };
    const load = async (state?: Progress) => {
      try {
        // Keep the library searchable while the first cache check is slow.
        const pending = state ?? status().catch(() => null);
        const g = await games();
        if (!live) return;
        setLocal(g); setReady(true); setMessage('작업 상태 확인 중…');
        const p = await pending;
        if (!live) return;
        setMessage('');
        if (!p) { setStale(true); return; }
        showStatus(p);
        const missing = await launchTask(null);
        if (!live) return;
        setUnavailable(missing && !g.some(item => item.appid === missing.appid) ? missing.appid : null);
        if (fileBusy(p)) return;
        // Retry a failed lookup, but never replay a Steam write on a catalog error.
        initialized = true;
        const error = await resume(g, p);
        if (!live) return;
        if (error) setFeedback(error);
        const current = await readWithin(catalog(false), 15000, "이클립스 목록");
        if (!live) return;
        if (current.needs_refresh) {
          if (!error) setMessage('최신 배포 목록과 설치 규칙을 확인하는 중…');
          const c = await refreshCatalog();
          const updated = await games();
          if (live) { setLocal(updated); if (!error) setMessage(c.error || ''); }
        } else if (!error && current.error) setMessage(current.error);
      } catch (e) { if (live) setMessage(String(e)); }
      finally {
        initial = false;
        if (live) setBusy(false);
      }
    };
    void load();
    const timer = setInterval(async () => {
      if (initial || polling || (inFlight.current && !foreground.current)) return;
      polling = true;
      const revision = statusRevision.current;
      try {
        const p = await status();
        if (!live || revision !== statusRevision.current) return;
        if (!initialized && !fileBusy(p) && !inFlight.current && Date.now() >= retryAfter) {
          retryAfter = Date.now() + 5000;
          setBusy(true);
          await load(p);
          return;
        }
        setStale(false);
        if (inFlight.current) {
          // The install RPC includes the download. Show its live controls
          // without starting another installer or resuming launch options.
          const operation=foreground.current;
          // Other games' downloads stay controllable while this install is
          // unconfirmed. They cannot acknowledge or prolong the install.
          if (operation && (p.appid!==operation.game.appid || !active(p))) {
            showDownloads(p);
            setProgress(old=>old && {...old,jobs:p.jobs,cached:p.cached,network_reserved:p.network_reserved});
          }
          if (operation && p.appid===operation.game.appid) {
            if (active(p)) {
              observeFileJob();
              operation.seen=true;
              showStatus(p);
            } else if (p.phase==="error" || p.phase==="cancelled") {
              // Preflight may fail before a single active poll. A repeated
              // poll of the previous attempt is not a new failure.
              if (operation.seen || jobState(p)!==operation.previous) operation.complete(p);
            } else if (operation.seen && (p.phase==="done" || p.phase==="launch")) {
              operation.complete(p);
            } else if ((p.phase==="done" || p.phase==="launch") && (operation.nextCheck??0)<=Date.now()) {
              // Cached installs may finish between polls. Require a changed
              // installation record for the same game before trusting that
              // result; status may still describe an earlier operation.
              const before=operation.game;
              const after=(await games()).find(g=>g.appid===before.appid && g.path===before.path);
              if (!live || foreground.current!==operation || revision!==statusRevision.current) return;
              operation.nextCheck=Date.now()+3000;
              if (after && (after.installed!==before.installed ||
                  (!!after.launch_pending && !before.launch_pending))) operation.complete(p);
            }
          }
          return;
        }
        const finished = hadActiveWork.current && !fileBusy(p);
        const startedLaunch = p.phase === 'launch' && p.appid !== lastLaunch.current;
        showStatus(p);
        if (!inFlight.current && (finished || startedLaunch)) {
          setBusy(true);
          try {
            const g = await games();
            if (!live) return;
            setLocal(g);
            if (hasLaunch(p, g)) {
              setUnavailable(null);
              const error = await resume(g, p);
              if (live && error) setFeedback(error);
            } else if (p.phase === 'launch') setUnavailable(p.appid);
          } catch (e) {
            hadActiveWork.current = true;
            if (live) setMessage(String(e));
          } finally { if (live) setBusy(false); }
        }
      } catch { if (live && revision === statusRevision.current) setStale(true); }
      finally { polling = false; }
    }, 500);
    return () => {
      live = false;
      clearInterval(timer);
      clearTimeout(registrationTimer.current);
      opening.current?.release();
      opening.current=null;
    };
  }, []);

  const refreshFocus = useRef<{button:HTMLElement;owner:number}|null>(null);
  useLayoutEffect(()=>{
    const saved=refreshFocus.current;
    if (!saved) return;
    const doc=saved.button.ownerDocument;
    if (!working) {
      refreshFocus.current=null;
      if (saved.owner===account() && saved.button.isConnected && !saved.button.matches(":disabled")
          && doc.activeElement===doc.body) {
        saved.button.focus({preventScroll:true});
        saved.button.scrollIntoView({block:"nearest"});
      }
      return;
    }
    const cancel=()=>{refreshFocus.current=null;};
    const events=["focusin","pointerdown","wheel","keydown","vgp_ondirection","vgp_onbuttondown"];
    for (const event of events) doc.addEventListener(event,cancel,true);
    return ()=>{for (const event of events) doc.removeEventListener(event,cancel,true);};
  },[working]);
  const refresh = async () => {
    if (inFlight.current || backendBusy) return;
    const button=panel.current?.querySelector<HTMLElement>(".eclipseRefresh");
    refreshFocus.current=button && button.ownerDocument.activeElement===button ? {button,owner:account()} : null;
    statusRevision.current++;
    setBusy(true); setMessage('게임 및 배포 목록을 새로고침하는 중…');
    try {
      const c = await refreshCatalog();
      const updated = await games();
      setLocal(updated); setReady(true);
      const pending = await launchTask(null);
      setUnavailable(pending && !updated.some(g => g.appid === pending.appid) ? pending.appid : null);
      setMessage(c.error || '게임, 배포 목록 및 설치 규칙을 갱신했습니다.');
    } catch (e) { setMessage(String(e)); }
    finally { setBusy(false); }
  };

  const activeSelection = useRef<Game | undefined>(undefined);
  useLayoutEffect(() => {
    activeSelection.current = selected;
    return () => { activeSelection.current = undefined; };
  }, [selected, currentOwner]);
  const checkRegistration = async () => {
    const op = foreground.current;
    if (!op || !registration || registration==="checking") return;
    const revision = statusRevision.current;
    setRegistration("checking");
    try {
      const p = await status();
      if (foreground.current!==op || revision!==statusRevision.current) return;
      if (active(p) || p.file_busy) {
        setRegistration("busy");
      } else if (p.file_busy===false) {
        // Drop the unconfirmed wait only. The normal final read refreshes the
        // journal without replaying the file operation or writing Steam options.
        op.complete({phase:"idle", appid:op.game.appid, percent:0,
          message:"진행 중인 파일 작업이 없습니다. 설치 상태를 확인하세요."});
      } else setRegistration("offline");
    } catch {
      if (foreground.current===op && revision===statusRevision.current) setRegistration("offline");
    } finally {
      // A concurrent download can invalidate this read without resolving the install.
      if (foreground.current===op && revision!==statusRevision.current)
        setRegistration(state=>state==="checking" ? "unknown" : state);
    }
  };
  const run = async (game: Game, action?: (sent:()=>void) => Promise<Result>, restoring = false) => {
    if (inFlight.current || busy) return;
    if (owner!==account()) { setMessage("Steam 계정이 변경되었습니다."); return; }
    setBusy(true); setChanging(game.appid); setMessage('작업을 시작합니다…', game.appid);
    statusRevision.current++;
    const caller=account();
    try {
      if (restoring) {
        const fresh = (await games()).find(g=>g.appid===game.appid);
        if (!fresh?.installed || activeSelection.current!==game || fresh.path!==game.path ||
            fresh.build!==game.build || fresh.journal_revision!==game.journal_revision ||
            fresh.mod_slug!==game.mod_slug || fresh.mod_version!==game.mod_version ||
            fresh.launch_pending!==game.launch_pending || fresh.restore_pending!==game.restore_pending)
          throw Error("선택한 게임이나 설치 상태가 바뀌었습니다. 다시 확인하세요.");
        if (needsGameExit(game.appid) || caller!==account())
          throw Error("Steam 계정과 게임 종료 상태를 다시 확인하세요.");
      }
      let finish!: (p:Progress)=>void;
      const terminal = new Promise<Progress>(resolve=>{ finish=resolve; });
      const sent = () => {
        foreground.current={game, seen:false, previous:jobState(progress ?? undefined), complete:finish};
        observeFileJob();
        setProgress(p=>({ jobs:p?.jobs?.filter(j=>j.appid!==game.appid), cached:p?.cached, phase: 'prepare', message: '작업 준비 중', percent: 0, appid: game.appid }));
      };
      let result: Result | Progress;
      try {
        result = action ? await Promise.race([action(sent),terminal]) : {ok:true};
      } finally {
        clearTimeout(registrationTimer.current);
        foreground.current=null;
        rememberListFocus();
        setRegistration("");
      }
      if (caller!==account()) throw Error("Steam 계정이 변경되었습니다.");
      // File operations are never resent. Only a pending launch transaction
      // needs the same account- and task-checked follow-up as a normal reply.
      if ("phase" in result && result.phase!=="launch") {
        setMessage(result.message, game.appid);
      } else if ("ok" in result && !result.ok) {
        setMessage(result.error || '작업에 실패했습니다.', game.appid);
      } else {
        if (restoring && needsGameExit(game.appid)) throw Error("게임 종료 후 복구 가능");
        await syncLaunch(game.appid, restoring || !!game.blocked_reason);
        setMessage('작업이 완료되었습니다.', game.appid);
      }
    } catch (e) { setMessage(String(e), game.appid); }
    finally {
      statusRevision.current++;
      // The file transaction can finish before the first poll, even if Steam options fail.
      try {
        const [g, p] = await Promise.all([games(), status()]);
        setLocal(g); showStatus(p);
      } catch (e) { hadActiveWork.current = true; setMessage(String(e)); }
      setChanging(null);
      setBusy(false);
    }
  };

  const gameBusy = !!transfer || (!!selected && changing === selected.appid);
  useGameActionFocus(panel, selected?.appid, currentOwner,
    gameBusy || (!!selected && starting===selected.appid));
  const cached = !!selected?.can_install && !!selected.mod_slug && progress?.cached?.includes(selected.mod_slug);
  const transfers = jobs.filter(active);
  // Keep the slot reserved until a stalled file operation is resolved.
  const full = transfers.length + Number(progress?.network_reserved ?? (progress?.phase==="download")) >= 3;
  if (!registration && progress?.phase==="download") transfers.push(progress);
  const paused = transfers.filter(job=>job.paused && !job.cancelling).length;
  const multiple = transfers.length > 1;
  const folded = !selected && multiple && !downloadsExpanded;
  const transfersReady=progress!==null;
  useEffect(() => {
    if (transfersReady && !multiple) setDownloadsExpanded(false);
  }, [multiple,transfersReady]);
  function transferBadge(id: string) {
    const job = progress?.appid===id && active(progress) ? progress : transfers.find(t=>t.appid===id);
    if (!job) return jobs.some(j=>j.appid===id && j.phase==="error") && starting!==id && changing!==id
      ? <span className="tag stateTag" style={{color:RED}}>{t("다운로드 실패")}</span> : null;
    const label=job.cancelling ? "취소 중" : job.paused ? "일시정지됨" :
      job.phase==="download" ? "다운로드 중" : job.phase==="verify" ? "검증 중" :
      job.phase.startsWith("restore") ? "복구 중" : job.phase==="prepare" ? "준비 중" : "설치 중";
    return <span className="tag stateTag" style={{color:transferTone(job)}}><Icon name={job.paused || job.cancelling ? "clock" : "get"} size={13}/>{t(label)}</span>;
  }
  function cachedBadge(game: Game, variant = false) {
    if (game.installed) return null;
    const variants = !variant && game.variants?.length ? game.variants : [game];
    const cached = variants.filter(v=>v.can_install && v.mod_slug && progress?.cached?.includes(v.mod_slug));
    if (!cached.length) return null;
    return <span className="tag stateTag" style={{color:GREEN}}>
      <Icon name="check" size={13}/><span>
        {variants.length>1 && <span translate="no">{cached.map(v=>v.mod_version || v.mod_title || v.mod_slug).join(", ")} · </span>}
        {t("다운로드 완료")}
      </span>
    </span>;
  }
  // Catalog refresh can replace a release while download polling is suspended.
  const downloadBlocked = !!starting || !progress || stale || full || (working && !foreground.current);
  const startDownload = async (g:Game) => {
    if (!g.mod_slug || !g.can_install || g.installed || g.blocked_reason || opening.current ||
        foreground.current?.game.appid===g.appid || gameBusy || downloadBlocked) return;
    // Never replay the write. An acknowledgement can come from status()
    // before the start RPC, or the RPC may be lost altogether.
    let release!:()=>void;
    const observed = new Promise<undefined>(resolve=>{release=()=>resolve(undefined);});
    const request={appid:g.appid,slug:g.mod_slug,previous:jobState(own?.slug===g.mod_slug ? own : undefined),release};
    opening.current=request;
    statusRevision.current++;
    setStarting(g.appid);
    setMessage("");
    const timer=setTimeout(release,8000);
    try {
      const result=await Promise.race([downloadOnly(g.mod_slug,g.appid),observed]);
      if (opening.current!==request) return;
      if (result && !result.ok) setMessage(result.error || "다운로드를 시작하지 못했습니다.",g.appid);
      const revision = statusRevision.current;
      const latest = await status();
      if (opening.current!==request) return;
      if (revision === statusRevision.current && !inFlight.current) showStatus(latest);
      if (!result && opening.current===request) setMessage("연결을 확인하고 다시 시도하세요.",g.appid);
    } catch (e) {
      if (opening.current===request) setMessage(String(e),g.appid);
    } finally {
      clearTimeout(timer);
      if (opening.current===request) { opening.current=null; setStarting(null); }
    }
  };
  const showProgress = progress && progress.phase !== 'idle' &&
    (!selected || progress.appid === selected.appid) &&
    (active(progress) || progress.phase === "launch" ||
      (!progress.appid || (starting !== progress.appid && changing !== progress.appid && !jobs.some(j => j.appid === progress.appid))));
  const progressGame = showProgress ? local.find(g => g.appid === progress.appid) : undefined;
  const progressTitle = progressGame?.name;
  const visibleDownloads = folded ? [] : transfers.filter(j=>j.phase==="download" && j.token && !j.cancelling &&
    (!selected || j.appid===selected.appid));
  const confirmInstall=useConfirmation(!busy && !gameBusy && !waitForExit && !starting && (cached || !full) ? selected ?? null : null,panel);
  const confirmRestore=useConfirmation(!busy && !gameBusy && !waitForExit && selected?.installed && owner===currentOwner ? selected : null,panel);
  const requestRestore = (g: Game) => confirmRestore((ok,cancel)=>
    <ConfirmModal strTitle={t("이클립스 복구")} bDestructiveWarning
      strOKButtonText={t("복구 실행")} strCancelButtonText={<span ref={focusCancel}>{t("취소")}</span>} onOK={ok} onCancel={cancel}>
      <div style={{overflowWrap:"anywhere", lineHeight:1.5}}>
        <strong translate="no">{g.name}</strong>
        {g.installed_slug && <div translate="no">{[g.installed_slug,g.installed_version].filter(Boolean).join(" · ")}</div>}
        <div>{t(g.restore_pending ? "시작 옵션 복구 재시도" : "모드 파일 및 관련 시작 옵션을 백업에서 복구합니다.")}</div>
      </div>
    </ConfirmModal>,()=>void run(g, g.restore_pending ? undefined : sent => {
      sent();
      return restore(g.appid,g.journal_revision);
    }, true));
  const requestInstall = (game: Game) => {
    if (busy || inFlight.current || opening.current || gameBusy || (!cached && full) ||
      game.blocked_reason || !game.can_install || game.installed || !game.mod_slug) return;
    const install = (confirmed: boolean) => run(game, async sent => {
      const owner=account();
      const before = game.launch_required ? await currentLaunchOptions(game.appid,true,game.source==='shortcut') : null;
      if(before!==null && (!owner||owner!==account()))throw Error("Steam 계정이 바뀌었습니다. 다시 확인하세요.");
      if (needsGameExit(game.appid)) throw Error("게임을 완전히 종료한 뒤 다시 시도하세요.");
      sent();
      return apply(game.mod_slug!, game.appid, before, confirmed,before===null?null:owner,game.build,game.path);
    });
    if (!game.build_mismatch) { void install(false); return; }
    confirmInstall((ok,cancel)=><ConfirmModal
      strTitle={t("빌드 다름")}
      strDescription={<div>
        <strong translate="no" style={{overflowWrap:"anywhere"}}>{game.name}</strong>
        <div>{t("설치된 게임 버전과 모드 지원 버전이 다릅니다. 설치하시겠습니까?")}</div>
        <div style={{ marginTop: 12, fontSize: 14, overflowWrap: "anywhere" }}>
          {t("설치된 Steam 빌드")}: <span translate="no">{game.build}</span><br />
          {!!game.supported_builds?.length && <div>{t("지원 Steam 빌드")}: <span translate="no">{game.supported_builds.join(", ")}</span></div>}
          {t("모드 지원 버전")}: <span translate="no">{supportVersion(game)}</span>
        </div>
      </div>}
      strOKButtonText={t("예")} strCancelButtonText={<span ref={focusCancel}>{t("아니오")}</span>}
      onOK={ok} onCancel={cancel}
    />,()=>void install(true));
  };
  const transferHeading = <>
      <span className="grow">{t("다운로드 작업")} {transfers.length}/3</span>
      {paused > 0 && <span className="tag" style={{color:ORANGE}}>{t("일시정지 {0}개", paused)}</span>}
  </>;
  const work = <>
    {stale && <div className="warn" role="status">{t("연결을 다시 확인하고 있습니다. 마지막으로 확인한 상태를 표시합니다.")}</div>}
    {!selected && transfers.length > 0 && (multiple ?
      <DialogButton className="b transferToggle" aria-expanded={downloadsExpanded}
        onClick={()=>setDownloadsExpanded(value=>!value)}>
        <Icon name="get" size={16}/>{transferHeading}<Icon name="down" size={16}/>
      </DialogButton> :
      <div className="h heading">{transferHeading}</div>)}
    {jobs.map(j=>{
      if (selected && j.appid!==selected.appid) return null;
      if (!active(j)) {
        if (j.phase==="done" || j.appid===starting || j.appid===changing) return null;
        if (selected ? j.slug!==selected.mod_slug : j.phase!=="error" || local.some(g=>g.appid===j.appid)) return null;
      }
      const target = local.find(g=>g.appid===j.appid);
      const title = target?.name || j.appid || "—";
      if (!selected && j.phase === "error") return <div key={j.appid} className="warn" style={{color:RED,overflowWrap:"anywhere"}} role="status">
        <strong translate="no">{title}</strong> · {messageText(j.message || "작업에 실패했습니다.")}
      </div>;
      return <div key={j.appid} className="stack">
        {!selected && !folded && <strong className="transferTitle" translate="no">{title}</strong>}
        <WorkProgress downloadOnly stale={stale} key={j.token ?? j.phase} progress={j} game={target} compactTitle={folded ? title : undefined}/>
      </div>;
    })}
    {showProgress && (
    <div style={{width: '100%', minWidth: 0}}>
      {!selected && (registration || !folded || progress.phase!=="download") && <div style={{fontSize: 13, marginBottom: 5, overflowWrap: 'anywhere'}}>
        {progressTitle ? <span translate="no">{progressTitle}</span> : t('게임 작업')}
      </div>}
      {registration ? <div className="card stack">
        <div className="hint warntext" role="status">{t(registration==="offline" ? "연결을 확인하고 다시 시도하세요."
          : registration==="busy" ? "파일 작업이 진행 중입니다. 완료될 때까지 기다려 주세요."
          : "작업 등록을 확인하지 못했습니다. 요청을 다시 보내지 않고 상태만 확인합니다.")}</div>
        <DialogButton className="b eclipseRecheck" aria-disabled={registration==="checking"} onClick={()=>void checkRegistration()}>
          <Icon name="refresh"/>{t(registration==="checking" ? "확인 중…" : "작업 상태 다시 확인")}
        </DialogButton>
      </div> : <WorkProgress stale={stale} key={progress.token ?? progress.phase} progress={progress} game={progressGame}
        compactTitle={folded && progress.phase==="download" ? progressTitle || progress.appid || "—" : undefined} />}
    </div>
  )}
    {visibleDownloads.length>0 && <div className="hint transferHint">
      {visibleDownloads.some(j=>!j.paused) && <div>{t("Decky를 재시작하면 다운로드를 이어받습니다.")}</div>}
      {visibleDownloads.some(j=>j.paused) && <div>{t("재시작 후 일시정지한 파일을 받으려면 같은 배포본에서 ‘다운로드만 하기’를 누르세요.")}</div>}
    </div>}
  </>;
  const notice = message && !registration && !(showProgress && (message === progress.message ||
    (progress.phase === 'done' && message === '작업이 완료되었습니다.'))) &&
    (!showProgress || !backendBusy || folded) &&
      <div role="status" style={{fontSize: 13, lineHeight: 1.5, overflowWrap: 'anywhere'}}>{messageText(message)}</div>;
  const canInstall = selected?.can_install && !!selected.mod_slug && !selected.installed && !selected.blocked_reason;
  const choosing = selected && !gameBusy && starting!==selected.appid;
  return <Focusable ref={panel} className="eclipse-qam" lang={language()} flow-children="vertical" onCancel={detail ? e=>{
    if(e.defaultPrevented)return;
    e.preventDefault();e.stopPropagation();setDetail(null);
  }:undefined}>
    <style>{css}</style>
    {!ready && working ? <div className="hint" role="status" data-eclipse-loading="true">{messageText(message)}</div> :
    selected ? <div className="stack">
      <div className="spread">
        <DialogButton className="b flat eclipseBack" style={{width:'auto'}} onClick={() => setDetail(null)}>{t("← 설치된 게임 목록")}</DialogButton>
        <span className="muted">{t("게임 설정")}</span>
      </div>
      <div className="card main">
        <div className="h eclipseGameTitle">
          <span className="tile"><Icon name="pad" size={22}/></span>
          <div className="grow">
            <div className="gname" translate="no">{selected.name}</div>
            <span className="detail">{selected.source === "shortcut" ? t("비 Steam") : "Steam"} · {selected.appid}</span>
          </div>
        </div>
        <div className="spread statusLine">
          <SupportBadge supported={selected.mod_available} buildMismatch={selected.build_mismatch} pending={selected.verification_pending} blocked={selected.blocked_reason} />
          <span style={{color: selected.launch_pending ? ORANGE : selected.installed ? GREEN : undefined}}>
            {t(selected.restore_pending ? '시작 옵션 복구 대기' : selected.launch_pending ? '시작 옵션 미완료' : selected.installed ? '적용됨' : '미적용')}
          </span>
        </div>
        {selected.source !== "shortcut" && <Info label={t("Steam 빌드")} value={selected.build || t('확인 불가')} />}
        {selected.installed && <Info label={t("설치 기록")} value={<span translate="no">
          {selected.installed_version || selected.installed_slug || t("버전 미기록")}</span>}/>}
        {!!selected.supported_builds?.length && selected.build_mismatch &&
          <Info label={t("지원 빌드")} value={<span style={{color:ORANGE}}>{selected.supported_builds.join(", ")}</span>} />}
        {selected.mod_version && <Info label={t(selected.installed ? "현재 배포 버전" : "모드 지원 버전")} value={<span translate="no">{supportVersion(selected)}</span>} />}
        {!selected.installed && !!selected.download_size && <Info label={t(cached ? "받은 파일" : "다운로드")} value={sizeLabel(selected.download_size)} />}
        {(!selected.can_install || selected.blocked_reason || (selected.build_mismatch && !selected.supported_builds?.length)) &&
          <div className="warn" style={{color:selected.blocked_reason ? RED : ORANGE, marginTop:8}}>
            {messageText(selected.blocked_reason || selected.support_reason)}
          </div>}
      </div>
      {work}
      {notice}
      {starting===selected.appid && !transfer && <div role="status" className="hint">{t("다운로드 준비 중…")}</div>}
      {choosing && <>
        {!selected.installed && !!game?.variants?.length && <>
          <div className="heading">{t("설치할 배포본 선택")}</div>
          {game.variants.map(v => <DialogButton key={v.mod_slug} className={selected.mod_slug === v.mod_slug ? 'b variantChoice active' : 'b variantChoice'}
            aria-pressed={selected.mod_slug === v.mod_slug}
            onClick={() => {
              if (selected.mod_slug!==v.mod_slug)
                setDetail(current=>current?.id===v.appid ? {...current,variant:v.mod_slug} : current);
            }}>
            <span className="variantName" translate="no">{selected.mod_slug === v.mod_slug ? '✓ ' : ''}{v.mod_version || v.mod_title}</span>
            {cachedBadge(v,true)}
          </DialogButton>)}
        </>}
        {(canInstall || selected.installed) && <div className="guidance">
          {selected.notes?.map(note => <div key={note}>{messageText(note)}</div>)}
          {canInstall && selected.launch_required && <div>{t("기존 Steam 시작 옵션에 모드 설정을 추가합니다.")}</div>}
          {waitForExit ? <strong role="status" className="warntext">{selected.installed && !selected.launch_pending
            ? t("게임 종료 후 복구 가능") : messageText("게임을 완전히 종료한 뒤 다시 시도하세요.")}</strong> :
            <strong>{t(selected.installed ? "복구 전 게임을 완전히 종료하세요." : "설치 전 게임을 완전히 종료하세요.")}</strong>}
        </div>}
        {((backendBusy && !showProgress) || (starting && !selected.installed)) &&
          <div className="hint warntext" role="status">{t("다른 작업이 진행 중입니다.")}</div>}
        {canInstall && <>
          {cached && <div className="hint" style={{color:GREEN}}>{t("다운로드 완료 · 설치 전 파일을 다시 검증합니다.")}</div>}
          <DialogButton className="b primary eclipseInstall" disabled={busy || waitForExit || (!cached && full) || !!starting}
            onClick={() => requestInstall(selected)}>
            <Icon name="box" />{t(cached ? "모드 설치" : "모드 다운로드 및 설치")}
          </DialogButton>
          {!cached && <>
            <DialogButton className="b eclipseDownload" disabled={downloadBlocked} onClick={()=>void startDownload(selected)}>
              <Icon name="get" />{t("다운로드만 하기")}
            </DialogButton>
            <div className="hint">{t(full ? "다운로드 3개가 진행 중입니다. 하나가 끝나면 추가할 수 있습니다." : "파일만 받으면 게임은 그대로 유지됩니다. 최대 3개 게임을 동시에 받을 수 있습니다.")}</div>
          </>}
        </>}
        {selected.launch_pending && !selected.restore_pending && <DialogButton className="b primary eclipseRestore" disabled={busy || waitForExit}
          onClick={() => run(selected)}>{t("시작 옵션 설정 다시 시도")}</DialogButton>}
        {selected.installed && <DialogButton className="b red eclipseRestore" disabled={busy || waitForExit}
          onClick={() => requestRestore(selected)}><Icon name="restore" />{t(selected.restore_pending ? "시작 옵션 복구 재시도" : "원상 복구")}</DialogButton>}
      </>}
    </div> : <div className="stack">
      {work}
      {notice}
      <div className="spread toolbar">
        <div className="h heading"><Icon name="mark"/>{t(query ? "검색 결과 {0}개 게임" : "{0}개 게임", displayed.length)}</div>
        <DialogButton className="b eclipseRefresh" disabled={working || backendBusy} onClick={refresh} aria-label={t("게임 및 배포 목록 새로고침")}>
          <Icon name="refresh" size={16}/>{t("새로고침")}
        </DialogButton>
      </div>
      <LanguagePicker />
      {unavailable && <div className="warn">
        {t("Steam 앱 {0}의 시작 옵션이 미완료입니다. 게임 저장 장치를 다시 연결하고 목록을 새로고침하세요.", unavailable)}
      </div>}
      <Focusable flow-children="horizontal" className="h tabs">
        {filters.map(({label,match},index) => <DialogButton key={label}
          className={'b tab ' + (index === filter ? 'active' : 'flat')}
          aria-pressed={index === filter} onClick={() => setFilter(index)}>
          {filterText(label)} <span className="count">{matches.filter(match).length}</span>
        </DialogButton>)}
      </Focusable>
      <div className="search">
        <TextField bShowClearAction aria-label={t("설치된 게임 검색")} placeholder={t("게임명, App ID, 버전 또는 빌드")} value={search}
          onChange={e => setSearch(e.target.value)} />
      </div>
      {displayed.map(game => <div key={game.appid} data-eclipse-id={game.appid}><DialogButton className="b game"
        onClick={() => open(game.appid)}>
        <div className="grow">
          <div translate="no" className="name">{game.name}</div>
          <div className="meta">
            <SupportBadge supported={game.mod_available} buildMismatch={game.build_mismatch} pending={game.verification_pending} blocked={game.blocked_reason} />
            {transferBadge(game.appid) ?? cachedBadge(game) ?? (game.launch_pending ? <span className="tag stateTag" style={{color:ORANGE}}><Icon name="warn" size={13}/>{t(game.restore_pending ? "시작 옵션 복구 대기" : "시작 옵션 미완료")}</span>
              : game.installed ? <span className="tag stateTag" style={{color:GREEN}}><Icon name="box" size={13}/>{t("적용됨")}</span>
              : !!game.variants?.length ? <span className="muted">{t("배포본 {0}개", game.variants.length)}</span> : null)}
          </div>
        </div>
        <Icon name="right" size={15} />
      </DialogButton></div>)}
      {ready && !displayed.length && <div className="card empty" role="status">
        {t(!local.length ? '설치된 Steam 게임을 찾지 못했습니다.' : query ? '검색 결과가 없습니다.' : '이 항목에 해당하는 게임이 없습니다.')}
        {!!local.length && <DialogButton className="b" onClick={()=>{
          setSearch(""); setFilter(0);
          panel.current?.querySelector<HTMLElement>(".tabs button")?.focus();
        }}>{t("전체 게임 보기")}</DialogButton>}
      </div>}
    </div>}
  </Focusable>;
}
