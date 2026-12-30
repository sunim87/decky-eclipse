import { callable } from '@decky/api';
import { Router } from '@decky/ui';
import { readWithin } from './readDeadline';

type Details = {
  unAppID?: number; strLaunchOptions?: string; strShortcutLaunchOptions?: string; strShortcutExe?: string;
};
type Apps = {
  GetAppLaunchOptions?: (appid: number) => Promise<string>;
  RegisterForAppDetails?: (appid: number, handler: (details: Details) => void) => { unregister(): void };
  SetAppLaunchOptions?: (appid: number, options: string) => Promise<unknown> | unknown;
  SetShortcutLaunchOptions?: (appid: number, options: string) => Promise<unknown> | unknown;
};
type Task = {
  owner?: number | null;
  shortcut?: boolean;
  spec?: unknown;
  appid: string; task_id: string; phase: 'install_launch_pending' | 'restore_launch_pending';
  options: string; allowed: string[];
};
type Steam = {
  Apps?: Apps;
  WebChat?: { GetCurrentUserAccountID?: () => number | string | Promise<number | string> };
};
const steam = () => (globalThis as unknown as { SteamClient?: Steam }).SteamClient;
const client = globalThis as any;
const accountSources = [
  () => client.App?.m_CurrentUser?.accountid,
  () => client.g_AccountID,
  () => client.libraryUIStore?.currentUserSteamID?.GetAccountID?.(),
];
export function account() {
  let owner = 0;
  try {
    const uid = client.App?.m_CurrentUser?.strSteamID;
    // A JS number cannot represent every SteamID64. Only use its exact text.
    if (typeof uid === "string" && /^\d{16,20}$/.test(uid)) {
      owner = Number(BigInt(uid) & BigInt(0xffffffff));
    }
  } catch {}
  // Steam's stores can temporarily point to different accounts during a switch.
  for (const getId of accountSources) {
    try {
      const raw = getId();
      const n = typeof raw === "string" && /^\d+$/.test(raw) ? Number(raw) : raw;
      if (typeof n === "number" && Number.isInteger(n) && n > 0 && n <= 0xffffffff) {
        if (owner && owner !== n) return 0;
        owner = n;
      }
    } catch {}
  }
  return owner;
}
const nativeApps = () => steam()?.Apps;
const readDisk = callable<[appid: string, account: string | null], string | null>('read_launch_options');
const readTask = callable<[appid: string | null], Task | null>('launch_task');
export const launchTask = (appid: string | null) => readWithin(readTask(appid), 8000, '시작 옵션 기록');
const finish = callable<[appid: string, taskId: string, phase: string], { ok: boolean; error?: string }>('finish_launch');
const fail = callable<[message: string, appid: string, taskId: string], { ok: boolean }>('fail_launch');
const syncing = new Map<string, { id: string; work: Promise<void> }>();

function appId(value: unknown) {
  const n = typeof value === 'string' && /^(?:0|-?[1-9]\d{0,9})$/.test(value) ? Number(value) : value;
  return typeof n === 'number' && Number.isInteger(n) && n >= -0x80000000 && n <= 0xffffffff ? n >>> 0 : undefined;
}

export function needsGameExit(appid: string) {
  try {
    if (!Router) return true;
    const running = Router.MainRunningApp;
    if (!running) return false;
    const id = appId(running.appid);
    return id === undefined || id === appId(appid);
  } catch { return true; }
}

function writer(shortcut: boolean) {
  const apps = nativeApps();
  const setter = shortcut ? apps?.SetShortcutLaunchOptions : apps?.SetAppLaunchOptions;
  if (typeof setter !== 'function') throw Error('Steam 시작 옵션 저장 API를 사용할 수 없습니다.');
  return setter.bind(apps);
}

// Steam may immediately deliver cached details followed by an updated event.
async function subscribe(id: number, shortcut: boolean, timeout: number) {
  const apps = nativeApps();
  if (!apps?.RegisterForAppDetails) return;
  let reg: { unregister(): void } | undefined;
  let first: ReturnType<typeof setTimeout> | undefined, settle: ReturnType<typeof setTimeout> | undefined;
  let latest: Details | undefined, closed = false;
  try {
    return await new Promise<Details | undefined>(resolve => {
      first = setTimeout(() => resolve(undefined), timeout);
      reg = apps.RegisterForAppDetails!(id, d => {
        if (closed || !d || (d.unAppID !== undefined && appId(d.unAppID) !== id)) return;
        if (typeof (shortcut ? d.strShortcutLaunchOptions : d.strLaunchOptions) !== 'string') return;
        latest = d;
        clearTimeout(first);
        settle ??= setTimeout(() => resolve(latest), 100);
      });
    });
  } catch { return; }
  finally {
    closed = true;
    clearTimeout(first);
    clearTimeout(settle);
    try { reg?.unregister(); } catch {}
  }
}

const changed = 'Steam 계정이 변경되었습니다.';
type Readers = { conflict: boolean };
async function readLive(id: number, shortcut: boolean, owner: number, readers: Readers, timeout: number) {
  if (!owner || owner !== account()) throw Error(changed);
  const details = await subscribe(id, shortcut, timeout);
  if (owner !== account()) throw Error(changed);
  if (shortcut) {
    const value = details?.strShortcutLaunchOptions;
    if (value !== undefined && /flatpak|heroic|lutris|mako-(?:launch|run)|\.lsfg\b/i.test(
      (details?.strShortcutExe || '') + ' ' + value.replace(/.*%command%/, '')))
      throw Error('외부 런처의 시작 옵션은 자동으로 변경할 수 없습니다.');
    return value;
  }
  let direct: string | undefined;
  const apps = nativeApps();
  try {
    if (apps?.GetAppLaunchOptions) {
      const result = await readWithin(Promise.resolve(apps.GetAppLaunchOptions(id)), 1250, 'Steam 시작 옵션');
      if (typeof result === 'string') direct = result;
    }
  } catch { /* A matching details subscription may still be available. */ }
  if (owner !== account()) throw Error(changed);
  const event = details?.strLaunchOptions;
  if (typeof event === 'string' && direct !== undefined) {
    if (direct === event) return direct;
    readers.conflict = true;
  }
  if (!readers.conflict) return direct ?? event;
}

export async function currentLaunchOptions(appid: string, requireLive = false, shortcut = false): Promise<string> {
  const id = appId(appid);
  if (!id) throw Error('Steam 게임 ID를 확인하세요.');
  shortcut ||= id >= 0x80000000;
  writer(shortcut);
  const owner = account();
  const readers = { conflict: false };
  for (const timeout of [1500, 900]) {
    const value = await readLive(id, shortcut, owner, readers, timeout);
    if (owner !== account()) throw Error(changed);
    if (typeof value === 'string') return value;
  }
  // A cache or a localconfig.vdf snapshot may lag Steam. Never authorize a write from it.
  if (requireLive || readers.conflict || shortcut)
    throw Error('현재 시작 옵션을 확인하지 못했습니다. Steam 게임 속성을 열고 다시 시도하세요.');
  const details: Details | undefined = client.appDetailsStore?.GetAppDetails?.(id);
  if (details?.unAppID !== undefined && appId(details.unAppID) !== id) throw Error('Steam 게임 ID를 확인하세요.');
  if (typeof details?.strLaunchOptions === 'string') return details.strLaunchOptions;
  const chatId = await readWithin(Promise.resolve(steam()?.WebChat?.GetCurrentUserAccountID?.()), 1500, 'Steam 계정');
  if (owner !== account() || (chatId != null && String(chatId) !== String(owner))) throw Error(changed);
  if (!chatId) throw Error('Steam 계정을 확인하지 못했습니다.');
  const disk = await readWithin(readDisk(appid, String(chatId)), 3000, '시작 옵션');
  if (owner !== account()) throw Error(changed);
  if (typeof disk !== 'string') throw Error('원래 시작 옵션을 확인하지 못했습니다. Steam에서 게임 속성을 연 뒤 다시 시도하세요.');
  return disk;
}

const unchanged = (a: Task, b: Task | null) =>
  a.appid === b?.appid && a.task_id === b.task_id && a.phase === b.phase &&
  a.owner === b.owner && a.options === b.options && a.shortcut === b.shortcut &&
  JSON.stringify(a.allowed) === JSON.stringify(b.allowed) && JSON.stringify(a.spec) === JSON.stringify(b.spec);
const conflict = '시작 옵션이 작업 중 변경되었습니다. 기존 옵션을 보호하기 위해 중단했습니다.';

// An Eclipse journal must never add, remove or replace an existing frame generator.
function frameWrappers(options: string) {
  const command = options.indexOf('%command%');
  if (command < 0) return '';
  return options.slice(0, command).split(/\s+/)
    .filter(word => /(?:^|["'/])(?:mako-(?:launch|run)|\.?lsfg(?:-vk-experimental)?)["']?$/.test(word)).join(' ');
}

export const verificationClock = {
  async wait(start: number, offset: number) {
    const remaining = start + offset - performance.now();
    if (remaining > 0) await new Promise(resolve => setTimeout(resolve, remaining));
  },
};

// A setter may echo the requested value before Steam rolls it back.
async function verifyWrite(id: number, shortcut: boolean, owner: number, before: string, options: string) {
  const start = performance.now(), readers = { conflict: false };
  let matches = 0, seen = false, last = -Infinity;
  for (const offset of [0, 1000, 3000, 4000, 5000]) {
    await verificationClock.wait(start, Math.max(offset, last + 500 - start));
    const current = await readLive(id, shortcut, owner, readers, 1500);
    last = performance.now();
    if (current !== undefined && current !== before && current !== options) throw Error(conflict);
    matches = current === options ? matches + 1 : 0;
    seen ||= matches > 0;
    if (offset >= 3000 && matches >= 2) return;
    if (offset >= 3000 && !matches && (offset >= 4000 || (seen && current === before))) break;
  }
  throw Error('Steam 시작 옵션 저장을 확인하지 못했습니다. 게임 속성을 확인하고 다시 시도하세요.');
}

async function writeAndVerify(pending: Task) {
  const owner = account();
  const { appid, task_id, phase, options, allowed } = pending;
  const id = appId(appid);
  if (!id) throw Error('Steam 게임 ID를 확인하세요.');
  const shortcut = !!pending.shortcut || id >= 0x80000000;
  const blocked = () => needsGameExit(appid);
  const runningMessage = phase === 'restore_launch_pending' ? '게임 종료 후 복구 가능' : '게임을 완전히 종료한 뒤 다시 시도하세요.';
  if (blocked()) throw Error(runningMessage);
  let confirming = false;
  try {
    const current = await currentLaunchOptions(appid, true, shortcut);
    if (!allowed.includes(current)) throw Error(conflict);
    if (frameWrappers(current) !== frameWrappers(options))
      throw Error('복구 기록과 현재 프레임 생성 명령어가 다릅니다. 기존 시작 옵션을 유지합니다.');
    if (!allowed.includes(options)) throw Error(conflict);
    if (!unchanged(pending, await launchTask(appid))) throw Error('시작 옵션 작업이 변경되었습니다.');
    if (owner !== account() || (await currentLaunchOptions(appid, true, shortcut)) !== current || owner !== account())
      throw Error(conflict);
    // A delayed Steam read may span a restore that supersedes this install.
    if (!unchanged(pending, await launchTask(appid)) || owner !== account())
      throw Error('시작 옵션 작업이 변경되었습니다.');
    if (blocked()) throw Error(runningMessage);
    if (current !== options) {
      const reply = writer(shortcut)(id, options);
      // A lost response after dispatch is ambiguous. Verify without resending the setter.
      const result = await readWithin(Promise.resolve(reply), 1800, '시작 옵션 저장').catch(() => undefined);
      if (result === false) throw Error('Steam 시작 옵션 설정에 실패했습니다.');
      await verifyWrite(id, shortcut, owner, current, options);
    }
    if (owner !== account()) throw Error(changed);
    confirming = true;
    const result = await readWithin(finish(appid, task_id, phase), 8000, '시작 옵션 완료 기록')
      .catch(() => { throw Error('시작 옵션 완료 기록을 확인하지 못했습니다. 게임 목록을 새로고침하세요.'); });
    confirming = false;
    if (!result.ok) throw Error(result.error || '시작 옵션 완료 기록을 저장하지 못했습니다.');
  } catch (e) {
    try {
      if (!confirming && !blocked() && owner === account() && unchanged(pending, await launchTask(appid)) && owner === account())
        await readWithin(fail(String(e), appid, task_id), 2000, '오류 보고');
    } catch { /* Preserve Steam's original error when Decky disconnects. */ }
    throw e;
  }
}

export async function syncLaunch(appid: string, restoreOnly = false): Promise<void> {
  const caller = account();
  const pending = await launchTask(appid);
  if (!pending) return;
  if (!caller || caller !== account()) throw Error(changed);
  if (pending.owner != null && pending.owner !== caller) throw Error('이클립스를 적용한 Steam 계정에서 시작 옵션 작업을 완료하세요.');
  if (pending.appid !== appid || typeof pending.task_id !== 'string' || !pending.task_id ||
      typeof pending.options !== 'string' || !Array.isArray(pending.allowed) ||
      !pending.allowed.every(v => typeof v === 'string') ||
      !['install_launch_pending', 'restore_launch_pending'].includes(pending.phase)) {
    throw new Error('시작 옵션 작업 정보를 확인하지 못했습니다.');
  }
  if (restoreOnly && pending.phase !== 'restore_launch_pending') {
    throw new Error('설치가 보류된 모드입니다. 원상 복구를 진행하세요.');
  }
  const id = caller + "/" + pending.phase + '/' + pending.task_id;
  const existing = syncing.get(appid);
  if (existing) {
    if (existing.id === id) return existing.work;
    // A restore superseding an old install needs a fresh task and a fresh Steam value.
    await existing.work.catch(() => {});
    if (caller !== account()) throw Error(conflict);
    return syncLaunch(appid, restoreOnly);
  }
  const work = writeAndVerify(pending).finally(() => syncing.delete(appid));
  syncing.set(appid, { id, work });
  return work;
}
