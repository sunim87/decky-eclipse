import { callable } from '@decky/api';

type Apps = {
  GetAppLaunchOptions?: (appid: number) => Promise<string>;
  SetAppLaunchOptions?: (appid: number, options: string) => Promise<unknown> | unknown;
};
type Task = {
  owner?: number | null;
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
  try {
    const uid = client.App?.m_CurrentUser?.strSteamID;
    // A JS number cannot represent every SteamID64. Only use its exact text.
    if (typeof uid === "string" && /^\d{16,20}$/.test(uid)) {
      const n = Number(BigInt(uid) & BigInt(0xffffffff));
      if (n) return n;
    }
  } catch {}
  // These stores can reconnect separately. An unavailable getter must not
  // move the current account's settings and backups into the session namespace.
  for (const getId of accountSources) {
    try {
      const raw = getId();
      const n = typeof raw === "string" && /^\d+$/.test(raw) ? Number(raw) : raw;
      if (typeof n === "number" && Number.isInteger(n) && n > 0 && n <= 0xffffffff) return n;
    } catch {}
  }
  return 0;
}
const nativeApps = () => steam()?.Apps;
const readDisk = callable<[appid: string, account: string | null], string | null>('read_launch_options');
export const launchTask = callable<[appid: string | null], Task | null>('launch_task');
const finish = callable<[appid: string, taskId: string, phase: string], { ok: boolean; error?: string }>('finish_launch');
const fail = callable<[message: string], { ok: boolean }>('fail_launch');
const syncing = new Map<string, { id: string; work: Promise<void> }>();

export async function currentLaunchOptions(appid: string): Promise<string> {
  const apps = nativeApps();
  if (!apps?.SetAppLaunchOptions) throw new Error('이 Steam 클라이언트에서 시작 옵션 자동 설정 API를 사용할 수 없습니다.');
  try {
    const value = await apps.GetAppLaunchOptions?.(Number(appid));
    if (typeof value === 'string') return value;
  } catch { /* Try the same details store that Steam Properties uses. */ }
  const store = (globalThis as unknown as {
    appDetailsStore?: { GetAppDetails?: (id: number) => { strLaunchOptions?: string } | null }
  }).appDetailsStore;
  const value = store?.GetAppDetails?.(Number(appid))?.strLaunchOptions;
  if (typeof value === 'string') return value;
  const owner = account();
  let chatId: string | null = null;
  try {
    const id = await steam()?.WebChat?.GetCurrentUserAccountID?.();
    if (id && /^[1-9][0-9]*$/.test(String(id))) chatId = String(id);
  } catch { /* The backend refuses ambiguous account data. */ }
  if (!owner || owner !== account() || (chatId && chatId !== String(owner))) throw Error('Steam 계정이 변경되었습니다.');
  const disk = await readDisk(appid, chatId);
  if (owner !== account()) throw Error('Steam 계정이 변경되었습니다.');
  if (typeof disk !== 'string') throw new Error('원래 시작 옵션을 확인하지 못했습니다. Steam에서 게임 속성을 연 뒤 다시 시도하세요.');
  return disk;
}

const unchanged = (a: Task, b: Task | null) =>
  a.appid === b?.appid && a.task_id === b.task_id && a.phase === b.phase &&
  a.owner === b.owner && a.options === b.options && JSON.stringify(a.allowed) === JSON.stringify(b.allowed);
const conflict = '시작 옵션이 작업 중 변경되었습니다. 기존 옵션을 보호하기 위해 중단했습니다.';

async function writeAndVerify(pending: Task) {
  const owner = account();
  if (pending.owner != null && pending.owner !== owner) throw Error(conflict);
  const { appid, task_id, phase, options, allowed } = pending;
  try {
    let current = await currentLaunchOptions(appid);
    if (!allowed.includes(current)) throw new Error(conflict);
    if (!unchanged(pending, await launchTask(appid))) throw new Error('시작 옵션 작업이 변경되었습니다.');
    if (owner !== account() || (await currentLaunchOptions(appid)) !== current || owner !== account()) throw Error(conflict);
    if (current !== options) {
      const result = await nativeApps()!.SetAppLaunchOptions!(Number(appid), options);
      if (result === false) throw new Error('Steam 시작 옵션 설정에 실패했습니다.');
      // Some Steam builds return void immediately and update the details store later.
      for (const delay of [0, 100, 200, 400, 800, 1500]) {
        if (delay) await new Promise(resolve => setTimeout(resolve, delay));
        current = await currentLaunchOptions(appid);
        if (current === options) break;
        if (!allowed.includes(current)) throw new Error(conflict);
      }
      if (current !== options) throw new Error('Steam 시작 옵션 저장을 확인하지 못했습니다. 게임 속성을 확인하고 다시 시도하세요.');
    }
    if (owner !== account()) throw Error(conflict);
    const result = await finish(appid, task_id, phase);
    if (!result.ok) throw new Error(result.error || '시작 옵션 완료 기록을 저장하지 못했습니다.');
  } catch (e) {
    // A delayed response from a previous phase must not mark its successor as failed.
    if (unchanged(pending, await launchTask(appid))) await fail(String(e));
    throw e;
  }
}

export async function syncLaunch(appid: string, restoreOnly = false): Promise<void> {
  const caller = account();
  const pending = await launchTask(appid);
  if (!pending) return;
  if (!caller || caller !== account() || (pending.owner != null && pending.owner !== caller)) throw Error(conflict);
  if (pending.appid !== appid || !pending.task_id ||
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
