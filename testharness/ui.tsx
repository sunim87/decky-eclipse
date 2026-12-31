import assert from 'node:assert/strict';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { Router as launchRouter } from '@decky/ui';
import { Content } from '../src/Content';
import { messageText, t } from '../src/locale';
import { language, languages, recognizeLanguage, selectLanguage, storageKey, syncLanguage, watchLanguage } from '../src/locale/language';
import { currentLaunchOptions, syncLaunch, verificationClock } from '../src/launch';

verificationClock.wait = async () => {};
const newer = { appid:'5', name:'Multi Game', build:'500', installed:false, mod_available:true,
  mod_slug:'newer', mod_version:'2.5', can_install:true, support_reason:'지원' };
const older = {...newer, mod_slug:'older', mod_version:'2.3', mod_title:'두 번째 배포본'};
const fixture = [
  {...newer, variants:[newer, older]},
  { appid:'6', name:'Held Game', build:'600', installed:true, mod_available:false,
    mod_slug:'held', can_install:false, blocked_reason:'신규 설치를 보류합니다.' },
  { appid:'1', path:'/games/one', name:'Supported Game', build:'100', installed:false, mod_available:true,
    mod_slug:'supported', mod_version:'1.0', installed_slug:'supported-old', installed_version:'0.8', can_install:true, support_reason:'자동 설치 가능', launch_required:true, launch_pending:false },
  { appid:'2', name:'Unsupported Game', build:'200', installed:false, mod_available:false,
    mod_slug:null, can_install:false, support_reason:'배포 목록에서 찾지 못했습니다.' },
  { appid:'3', name:'Pending Game', build:'300', installed:false, mod_available:true,
    mod_slug:'pending', verification_pending:true, can_install:false, support_reason:'자동 설치 규칙 검증 대기 중입니다.' },
  { appid:'4', name:'Mismatch Game', build:'400', installed:false, mod_available:true, build_mismatch:true,
    mod_slug:'mismatch', supported_builds:['401','402'], mod_version:'1.5. Build - 401.', can_install:true, support_reason:'지원 빌드: 401' },
];
const supportedGame=fixture.find(g=>g.appid==='1')!;
const mismatchGame=fixture.find(g=>g.appid==='4')!;
let progress = {phase:'idle', message:'대기 중', percent:0, appid:null as string | null};
let finish: (value: unknown) => void = () => {};
const calls: string[] = [];
const originalOptions = 'CUSTOM=1 %command% -user';
let options = originalOptions;
let pendingTask: {appid:string; task_id:string; phase:string; options:string; allowed:string[]} | null = null;
let firstLoad=true;
const refreshed:boolean[]=[];
(globalThis as any).SteamClient = {Apps:{
  GetAppLaunchOptions: async () => options,
  SetAppLaunchOptions: async (_appid: number, value: string) => { options = value; },
}};
(globalThis as any).backend = {
  games: async () => fixture.map(g => ({...g})),
  status: async () => ({...progress}),
  catalog: async (refresh:boolean) => {
    refreshed.push(refresh);
    if(refresh) firstLoad=false;
    return { needs_refresh:firstLoad };
  },
  launch_task: async (id:string|null) => !id || pendingTask?.appid===id ? pendingTask : null,
  finish_launch: async (id:string,taskId:string,phase:string) => {
    assert.equal(id,pendingTask?.appid);
    assert.equal(taskId,pendingTask?.task_id);
    assert.equal(phase,pendingTask?.phase);
    pendingTask=null;supportedGame.launch_pending=false;
    progress={phase:'done',message:'시작 옵션 설정 완료',percent:100,appid:'1'};
    return {ok:true};
  },
  fail_launch: async (message:string, appid:string, taskId:string) => {
    if (progress.phase==='launch' && appid===progress.appid && taskId===pendingTask?.task_id)
      progress={...progress,phase:'error',message};
    return {ok:false};
  },
  apply: async (slug: string, appid: string, launchBefore: string, allowMismatch:boolean,
                owner:number|null, build:string, path:string) => {
    if (appid === '1') assert.deepEqual([owner,build,path],[123,'100','/games/one']);
    if (appid==='5') {
      calls.push('variant:'+slug);
      return {ok:true};
    }
    if (appid==='4') {
      assert.equal(allowMismatch,true);
      calls.push('apply:mismatch:4:true');mismatchGame.installed=true;
      progress={phase:'done',message:'모드 적용 완료',percent:100,appid:'4'};
      return {ok:true};
    }
    assert.equal(allowMismatch,false);
    assert.equal(launchBefore,originalOptions);
    calls.push(`apply:${slug}:${appid}`);
    progress = {phase:'download', message:'다운로드 중 · 40 MB', percent:42, appid};
    return new Promise(resolve => { finish = resolve; });
  },
  restore: async (appid: string) => {
    calls.push(`restore:${appid}`);
    progress = {phase:'restore', message:'원본 복사 중 · game.exe', percent:67, appid};
    return new Promise(resolve => { finish = resolve; });
  },
};
(globalThis as any).g_AccountID = 123;
globalThis.requestAnimationFrame = callback => window.setTimeout(()=>callback(0), 0);
// Decky runs in the main window, but the Quick Access panel owns a separate document.
const quickAccess = window.document.createElement('iframe');
window.document.body.append(quickAccess);
const document = quickAccess.contentDocument!;
const panelWindow = document.defaultView!;
assert.notEqual(panelWindow,window);
panelWindow.HTMLElement.prototype.scrollIntoView = () => {};
const host = document.createElement('div');
document.body.append(host);
const root = createRoot(host);
const tick = () => new Promise(resolve => setTimeout(resolve, 0));
const button = (text: string) => {
  const found = [...document.querySelectorAll('button')].find(b => b.textContent?.trim() === text || b.textContent?.includes(text));
  assert.ok(found, `Button missing: ${text}`);
  return found;
};
const click = async (text: string) => { await act(async () => {button(text).click(); await tick();}); };
const poll = async () => { await act(async () => { await new Promise(resolve => setTimeout(resolve, 550)); }); };

assert.equal(recognizeLanguage('koreana'), 'ko');
assert.equal(recognizeLanguage('zh_Hant_HK.UTF-8'), 'zh-tw');
assert.equal(recognizeLanguage('schinese'), 'zh-cn');
assert.equal(recognizeLanguage('ja-JP'), 'ja');
const client = (globalThis as any).SteamClient;
let finishOldRead!: (s:string) => void;
client.Settings={GetCurrentLanguage:()=>new Promise<string>(resolve=>{finishOldRead=resolve;})};
const oldRead=syncLanguage();
client.Settings.GetCurrentLanguage=async()=>'tchinese';
await syncLanguage();
finishOldRead('japanese');
await oldRead;
assert.equal(language(),'zh-tw');
client.Settings.GetCurrentLanguage=async()=>{throw Error('offline');};
await syncLanguage();
assert.equal(language(),'zh-tw');
client.Settings.GetCurrentLanguage=async()=>'french';
await syncLanguage();
assert.equal(language(),'en');
assert.equal(messageText('Error: Steam 계정이 변경되었습니다.'),'Steam account changed.');
assert.equal(messageText('저장된 설치 규칙을 사용합니다. 저장된 배포 목록을 사용합니다.'),'Using saved install rules. Using the saved catalog.');
assert.equal(messageText('복사 중 · 설치 보류.pak'),'Copying · 설치 보류.pak');
assert.equal(messageText('복사 중 · 원본으로 복구했습니다.'),'Copying · 원본으로 복구했습니다.');
assert.equal(t('{0}분 {1}초',2,9),'2m 9s');
client.Settings.GetCurrentLanguage=async()=>'koreana';
await syncLanguage();
const stopLanguage=watchLanguage();
await act(async () => { root.render(<Content />); await tick(); });
assert.ok(host.textContent?.includes('6개 게임'));
assert.deepEqual(refreshed,[false,true]);
const green = [...host.querySelectorAll('span')].find(s => s.textContent === '지원');
const red = [...host.querySelectorAll('span')].find(s => s.textContent === '지원안함');
assert.equal(green?.style.color, 'rgb(114, 230, 160)');
assert.equal(red?.style.color, 'rgb(255, 136, 136)');
// The game can start between opening this panel and applying a mod.
launchRouter.MainRunningApp={appid:1};
await click('Supported Game');
assert.equal(button('모드 다운로드 및 설치').disabled,true);
assert.equal(button('다운로드만 하기').disabled,false);
await click('설치된 게임 목록');
launchRouter.MainRunningApp=undefined;
const orange = [...host.querySelectorAll('span')].find(s => s.textContent === '빌드 다름');
assert.equal(orange?.style.color, 'rgb(255, 180, 84)');
await click('빌드 다름 1');
assert.equal(host.querySelectorAll('[data-eclipse-id]').length,1);
assert.ok(host.textContent?.includes('Mismatch Game'));
await click('전체 6');
const search = async (text:string) => act(async () => {
  const input = host.querySelector('input')!;
  Object.getOwnPropertyDescriptor(panelWindow.HTMLInputElement.prototype, 'value')!.set!.call(input, text);
  input.dispatchEvent(new panelWindow.Event('input', {bubbles:true}));
  await tick();
});
await search('Ｍｕｌｔｉ™-Ｇａｍｅ');
assert.equal(host.querySelectorAll('[data-eclipse-id]').length,1);
assert.ok(host.textContent?.includes('Multi Game'));
await search('두번째');
assert.equal(host.querySelectorAll('[data-eclipse-id]').length,1);
assert.ok(host.textContent?.includes('Multi Game'));
await search('2.3');
assert.equal(host.querySelectorAll('[data-eclipse-id]').length,1);
assert.ok(host.textContent?.includes('Multi Game'));
await search('402');
assert.ok(host.textContent?.includes('Mismatch Game'));
// Change language while filtered. Neither the query nor an in-flight task should reset.
async function chooseLanguage(option: string) {
  await act(async () => { host.querySelector<HTMLButtonElement>('.eclipseLanguage')!.click(); await tick(); });
  const rows = [...document.querySelectorAll<HTMLButtonElement>('[role=dialog] .b')];
  assert.equal(rows.length,6);
  const choice=rows.find(row=>row.textContent===option);
  assert.ok(choice);
  await act(async () => { choice.click(); await tick(); });
  assert.equal(document.querySelector('[role=dialog]'),null);
}
for (const [id,title] of Object.entries(languages)) {
  await chooseLanguage(title);
  assert.equal(localStorage.getItem(storageKey),id);
  assert.equal(host.querySelector('.eclipse-qam')?.getAttribute('lang'),id);
  assert.equal(host.querySelector('input')?.value,'402');
  assert.equal(host.querySelector('.game .name')?.textContent,'Mismatch Game');
  assert.equal(host.querySelector('.eclipseRefresh')?.textContent,t('새로고침'));
  if(id!=='ko') {
    assert.doesNotMatch(host.textContent!,/[가-힣]/);
    assert.doesNotMatch(messageText('다운로드 중 · 120 / 250 MiB'),/[가-힣]/);
    assert.doesNotMatch(messageText('Error: 시작 옵션 기록 응답이 지연됩니다. 다시 시도하세요.'),/[가-힣]/);
  }
}
await chooseLanguage('English');
client.Settings.GetCurrentLanguage=async()=>'japanese';
await act(async()=>{ window.dispatchEvent(new window.Event('languagechange')); await tick(); });
assert.equal(language(),'en');
assert.equal(host.querySelector('.tab:nth-child(3)')!.textContent,'Mismatch 1');
await click('Mismatch Game');
await click('Download and install mod');
assert.match(document.querySelector('[role=dialog]')!.textContent!,/Install anyway\?.*400.*401, 402/);
await click('No');
await click('Installed games');
assert.equal(calls.length,0);
assert.deepEqual(refreshed,[false,true]);
await chooseLanguage('Steam (Auto) · 日本語');
assert.equal(language(),'ja');
assert.equal(localStorage.getItem(storageKey),'auto');
assert.equal(localStorage.getItem('decky-proton-fsr:language:1'),null);
client.Settings.GetCurrentLanguage=async()=>'koreana';
await act(async()=>{await syncLanguage();});
assert.equal(language(),'ko');
const setItem=window.Storage.prototype.setItem;
try {
  window.Storage.prototype.setItem=()=>{throw Error('storage unavailable');};
  await chooseLanguage('English');
  assert.match(host.querySelector('[role=alert]')!.textContent!,/session only/);
} finally {
  window.Storage.prototype.setItem=setItem;
}
await chooseLanguage('Steam (Auto) · 한국어');
assert.equal(host.querySelector('[role=alert]'),null);
stopLanguage();
delete client.Settings;
await search('');
assert.equal(host.querySelectorAll('[data-eclipse-id]').length,6);
await click('지원 2');
assert.ok(button('빌드 다름 1'));
await search('missing');
await click('전체 게임 보기');
assert.equal(document.activeElement,button('전체 6'));
assert.equal(host.querySelectorAll('[data-eclipse-id]').length,6);
const backend = (globalThis as any).backend;
const controls:string[]=[];
const job={phase:'download',token:'a',slug:'supported',appid:'1',percent:28,message:'다운로드 중',received:1048576};
const second={...job,slug:'newer',appid:'5',token:'b'};
backend.download_control=async(token:string,action:string)=>{controls.push(token+':'+action);return true;};
// A foreground installer can still need the network while preparing its next archive.
backend.status=async()=>({...progress,phase:'verify',appid:'4',jobs:[job,{...second,appid:'6'}],network_reserved:true});
await poll();
await click('Multi Game');
assert.equal(button('다운로드만 하기').disabled,true);
backend.status=async()=>({...progress,phase:'verify',appid:'4',jobs:[job,{...second,appid:'6'}],network_reserved:false});
await poll();
assert.equal(button('다운로드만 하기').disabled,false);
await click('설치된 게임 목록');
backend.status=async()=>({...progress,jobs:[job,second]});
await poll();
assert.equal(host.querySelectorAll('[role=progressbar]').length,2);
assert.equal(host.querySelectorAll('.transferControl').length,0);
await click('다운로드 작업 2/3');
await act(async()=>{selectLanguage('en');});
assert.equal(host.querySelectorAll('[role=progressbar]').length,2);
assert.equal(host.querySelector('.transferControl')!.textContent,'Pause');
assert.deepEqual(controls,[]);
await act(async()=>{selectLanguage('auto');});
await click('일시정지');
await click('일시정지');
assert.deepEqual(controls,['a:pause']);
backend.status=async()=>({...progress,jobs:[{...job,paused:true},second]});
await poll();
await click('취소');
assert.ok(document.querySelector('[role=dialog]')?.textContent?.includes('1.0 MiB'));
await click('돌아가기');
assert.deepEqual(controls,['a:pause']);
await click('취소');
await click('다운로드 취소');
assert.deepEqual(controls,['a:pause','a:cancel']);
backend.status=async()=>({...progress,jobs:[{...job,phase:'cancelled'}],cached:['older']});
await poll();
assert.equal(host.querySelectorAll('[role=progressbar]').length,0);
assert.match(host.textContent!,/2.3 · 다운로드 완료/);
backend.status=async()=>({...progress});
await poll();
backend.status=async()=>({...progress,jobs:[{...second,slug:'older',phase:'error',message:'파일 검사 실패'}]});
await poll();
assert.match(button('Multi Game').textContent!, /다운로드 실패/);
await click('Multi Game');
assert.equal(button('2.3').getAttribute('aria-pressed'),'true');
assert.match(host.textContent!, /파일 검사 실패/);
await click('설치된 게임 목록');
assert.equal(document.activeElement,button('Multi Game'));
backend.status=async()=>({...progress});
await poll();
await click('지원 2');
assert.ok(!host.textContent?.includes('Mismatch Game'));
assert.ok(host.textContent?.includes('Supported Game'));
await click('적용됨 1');
assert.ok(host.textContent?.includes('Held Game'));
assert.ok(!host.textContent?.includes('Supported Game'));
await click('전체 6');
await click('Supported Game');
assert.ok(host.textContent?.includes('게임 설정'));
assert.equal(button('모드 다운로드 및 설치').disabled, false);
assert.equal(host.querySelector('.eclipseRestore'),null);
let finishReading!: () => void;
const apps = (globalThis as any).SteamClient.Apps;
const readOptions = apps.GetAppLaunchOptions;
apps.GetAppLaunchOptions = () => new Promise(resolve=>{finishReading=()=>resolve(options);});
button('모드 다운로드 및 설치').focus();
await click('모드 다운로드 및 설치');
assert.equal(host.querySelector('.eclipseDownload,.eclipseInstall'),null);
assert.equal(document.activeElement,button('설치된 게임 목록'));
assert.equal(calls.length,0);
apps.GetAppLaunchOptions = readOptions;
await act(async()=>{finishReading();await tick();});
assert.equal(document.querySelector('[role=dialog]'),null);
await poll();
assert.equal(host.querySelector('[role=progressbar]')?.getAttribute('aria-valuenow'), '42');
assert.match(host.textContent!,/다운로드 후 자동 설치.*다운로드 중 · 40 MB/);
assert.equal(host.querySelector('.eclipseInstall,.eclipseDownload'),null);
assert.deepEqual(calls, ['apply:supported:1']);
await act(async () => {
  supportedGame.installed = true;
  pendingTask={appid:'1',task_id:'install',phase:'install_launch_pending',options:'SteamDeck="0" '+originalOptions,allowed:[originalOptions,'SteamDeck="0" '+originalOptions]};
  progress = {phase:'done', message:'모드 적용 완료', percent:100, appid:'1'};
  finish({ok:true}); await tick();
});
assert.equal(button('원상 복구').disabled, false);
assert.equal(options,'SteamDeck="0" '+originalOptions);
assert.equal(host.querySelector('.result')?.textContent,'시작 옵션 설정 완료');
await click('원상 복구');
assert.ok(document.querySelector('[role=dialog]')?.textContent?.includes('Supported Game'));
assert.match(document.querySelector('[role=dialog]')!.textContent!, /supported-old · 0\.8/);
assert.ok(!document.querySelector('[role=dialog]')!.textContent!.includes('1.0'));
await click('취소');
assert.ok(!calls.includes('restore:1'));
await click('원상 복구');
supportedGame.build='101';
await click('복구 실행');
assert.ok(!calls.includes('restore:1'));
assert.ok(host.textContent?.includes('설치 상태가 바뀌었습니다'));
await click('원상 복구'); await click('복구 실행'); await poll();
assert.equal(host.querySelector('[role=progressbar]')?.getAttribute('aria-valuenow'), '67');
assert.ok(host.textContent?.includes('원본 복사 중'));
await act(async () => {
  supportedGame.installed = false;
  pendingTask={appid:'1',task_id:'restore',phase:'restore_launch_pending',options:originalOptions,allowed:[originalOptions,'SteamDeck="0" '+originalOptions]};
  progress = {phase:'done', message:'원상 복구 완료', percent:100, appid:'1'};
  finish({ok:true}); await tick();
});
assert.equal(host.querySelector('.eclipseRestore'),null);
assert.equal(options,originalOptions);
await click('설치된 게임 목록');
await click('Unsupported Game');
assert.equal(host.querySelector('.eclipseInstall,.eclipseDownload'),null);
assert.equal(host.querySelector('[role=progressbar]'), null); // Other games do not inherit stale work.
assert.doesNotMatch(host.textContent!, /작업이 완료되었습니다/);
await click('설치된 게임 목록'); await click('Pending Game');
assert.ok(host.textContent?.includes('검증 대기'));
assert.equal([...host.querySelectorAll('span')].find(s => s.textContent === '검증 대기')?.style.color,'rgb(255, 180, 84)');
assert.equal(host.querySelector('.eclipseInstall,.eclipseDownload'),null);
await click('설치된 게임 목록'); await click('Mismatch Game');
assert.equal([...host.querySelectorAll('span')].find(s => s.textContent === '빌드 다름')?.style.color,'rgb(255, 180, 84)');
assert.equal(button('모드 다운로드 및 설치').disabled,false);
const beforeCancel=calls.length;
await click('모드 다운로드 및 설치');
assert.ok(document.querySelector('[role=dialog]')?.textContent?.includes('설치된 게임 버전과 모드 지원 버전이 다릅니다. 설치하시겠습니까?'));
assert.match(document.querySelector('[role=dialog]')!.textContent!, /Mismatch Game.*400.*401, 402.*1\.5/);
assert.doesNotMatch(document.querySelector('[role=dialog]')!.textContent!, /Build - 401/);
await act(tick);
assert.equal(document.activeElement,button('아니오'));
await click('아니오');
assert.equal(document.querySelector('[role=dialog]'),null);
assert.equal(calls.length,beforeCancel);
assert.equal(mismatchGame.installed,false);
await click('모드 다운로드 및 설치'); await click('예');
assert.equal(document.querySelector('[role=dialog]'),null);
assert.equal(calls.at(-1),'apply:mismatch:4:true');
assert.equal(host.querySelector('.eclipseInstall,.eclipseDownload'),null);
assert.ok(host.textContent?.includes('적용됨'));
assert.equal(button('원상 복구').disabled,false);
await click('설치된 게임 목록'); await click('Held Game');
assert.ok(host.textContent?.includes('설치 보류'));
assert.equal(host.querySelector('.eclipseInstall,.eclipseDownload'),null);
assert.ok(host.textContent?.includes('적용됨'));
assert.equal(button('원상 복구').disabled,false);
await click('설치된 게임 목록'); await click('Multi Game');
await click('2.3');
await click('모드 다운로드 및 설치');
assert.equal(calls.at(-1),'variant:older');
await act(async () => root.unmount());
// Recovery does not overwrite options that the user changed during a transaction.
pendingTask={appid:'1',task_id:'restore',phase:'restore_launch_pending',options:originalOptions,allowed:[originalOptions,'SteamDeck="0" '+originalOptions]};
options='USER CHANGED THIS';
await assert.rejects(syncLaunch('1'),/변경/);
assert.equal(options,'USER CHANGED THIS');
assert.ok(pendingTask);
// Reopening Decky with a pending task must lock restore until Steam readback completes.
const steam = (globalThis as any).SteamClient;
const originalApps = steam.Apps;
const on = 'SteamDeck="0" '+originalOptions;
options=originalOptions;
supportedGame.installed=true;
supportedGame.launch_pending=true;
progress={phase:'idle',message:'',percent:0,appid:null};
const task = {appid:'1',task_id:'a',phase:'install_launch_pending',options:on,allowed:[originalOptions,on]};
pendingTask=task;
let release: () => void;
const gate = new Promise<void>(resolve => { release=resolve; });
let reads=0;
let writes=0;
steam.Apps={
  GetAppLaunchOptions: async () => { await gate; return ++reads<3?originalOptions:options; },
  SetAppLaunchOptions: async (_id:number, value:string) => { ++writes;options=value; },
};
const reopen=createRoot(host);
await act(async () => {reopen.render(<Content />);await tick();});
await click('Supported Game');
assert.equal(button('원상 복구').disabled,true);
const previous=calls.length;
await click('원상 복구');
assert.equal(calls.length,previous);
await act(async () => { release();await new Promise(resolve=>setTimeout(resolve,200)); });
assert.equal(writes,1);
assert.equal(reads,5);
assert.equal(pendingTask,null);
assert.equal(button('원상 복구').disabled,false);
await act(async () => reopen.unmount());

// A setter returning undefined but not saving must never complete a task.
steam.Apps={...originalApps,SetAppLaunchOptions:()=>{}};
options=originalOptions;
pendingTask=task;
await assert.rejects(syncLaunch('1'),/저장을 확인하지/);
assert.equal(pendingTask,task);

// A stale read cannot apply or acknowledge another phase.
let replaced=false;
steam.Apps={
  GetAppLaunchOptions: async () => {
    pendingTask={...task,phase:'restore_launch_pending',task_id:'restore',options:originalOptions};
    return options;
  },
  SetAppLaunchOptions: () => { replaced=true; },
};
await assert.rejects(syncLaunch('1'),/작업이 변경/);
assert.equal(replaced,false);
assert.equal(pendingTask?.task_id,'restore');

// Same legacy task ID with changed options must not write.
pendingTask=task;
steam.Apps.GetAppLaunchOptions=async () => {
  pendingTask={...task,options:'-different'};
  return originalOptions;
};
await assert.rejects(syncLaunch('1'),/작업이 변경/);
assert.equal(replaced,false);

// A fast failure before the first poll still enables retry and restore.
pendingTask=null;
supportedGame.installed=false;
supportedGame.launch_pending=false;
steam.Apps={...originalApps,SetAppLaunchOptions:()=>false};
backend.apply=async () => {
  supportedGame.installed=true;
  supportedGame.launch_pending=true;
  pendingTask=task;
  progress={phase:'launch',message:'설정 중',percent:99,appid:'1'};
  return {ok:true};
};
const retry=createRoot(host);
await act(async () => { retry.render(<Content />);await tick(); });
await click('Supported Game');
await click('모드 다운로드 및 설치');
assert.equal(button('시작 옵션 설정 다시 시도').disabled,false);
assert.equal(button('원상 복구').disabled,false);
assert.ok(host.textContent?.includes('설정에 실패'));
await click('설치된 게임 목록');
await click('Multi Game');
assert.doesNotMatch(host.textContent!, /설정에 실패/);
await click('설치된 게임 목록');
await click('Supported Game');
assert.match(host.textContent!, /설정에 실패/);
steam.Apps=originalApps;
await click('시작 옵션 설정 다시 시도');
assert.equal(pendingTask,null);
assert.equal(options,on);
await act(async () => retry.unmount());

// Reopen during a long download, then let the polling loop finish the launch phase.
progress={phase:'download',message:'다운로드 중',percent:10,appid:'1'};
supportedGame.installed=false;
supportedGame.launch_pending=false;
options=originalOptions;
const refreshCount=refreshed.length;
firstLoad=true;
const interrupted=createRoot(host);
await act(async()=>{ interrupted.render(<Content />);await tick(); });
await click('Supported Game');
assert.equal(host.querySelector('.eclipseInstall,.eclipseDownload'),null);
supportedGame.installed=true;
supportedGame.launch_pending=true;
pendingTask=task;
progress={phase:'launch',message:'시작 옵션 적용 중',percent:99,appid:'1'};
await poll();
assert.equal(options,on);
assert.equal(pendingTask,null);
assert.equal(button('원상 복구').disabled,false);
assert.deepEqual(refreshed.slice(refreshCount),[false,true]);
await act(async()=>interrupted.unmount());

// No pending Steam options should be changed when the SD card isn't mounted.
pendingTask={...task,appid:'999'};
const absent=createRoot(host);
await act(async()=>{ absent.render(<Content />);await tick(); });
assert.ok(host.textContent?.includes('Steam 앱 999'));
assert.equal(button('새로고침').disabled,false);
assert.equal(button('새로고침').getAttribute('aria-label'),'게임 및 배포 목록 새로고침');
assert.equal(pendingTask.appid,'999');
await act(async()=>absent.unmount());

// An offline refresh keeps the local game list usable.
pendingTask=null;
backend.catalog=async (refresh:boolean)=>refresh?{error:'저장된 배포 목록을 사용합니다.'}:{needs_refresh:true};
const offline=createRoot(host);
await act(async()=>{ offline.render(<Content />);await tick(); });
assert.ok(host.textContent?.includes('저장된 배포 목록을 사용합니다.'));
await click('Supported Game');
assert.equal(button('원상 복구').disabled,false);
await act(async()=>offline.unmount());

// A transient error in the pending-task lookup must not skip the first refresh forever.
const readPending=backend.launch_task;
let pendingReads=0, catalogUpdates=0;
backend.launch_task=async(id:string|null)=>{
  if(id===null && pendingReads++===0) throw Error('Temporary disconnect');
  return readPending(id);
};
backend.catalog=async(refresh:boolean)=>{
  if(refresh) catalogUpdates++;
  return {needs_refresh:!refresh};
};
const transient=createRoot(host);
await act(async()=>{ transient.render(<Content/>);await tick(); });
await poll();
assert.equal(catalogUpdates,1);
assert.equal(pendingReads,2);
await act(async()=>transient.unmount());
backend.launch_task=readPending;

// The list is still browsable during a refresh, but its releases may be obsolete.
let finishRefresh!: () => void;
backend.catalog=async (refresh:boolean)=>refresh
  ? new Promise(resolve=>{finishRefresh=()=>resolve({});}) : {needs_refresh:true};
const refreshing=createRoot(host);
await act(async()=>{refreshing.render(<Content/>);await tick();});
await click('Multi Game');
assert.equal(button('다운로드만 하기').disabled,true);
await act(async()=>{finishRefresh();await tick();});
assert.equal(button('다운로드만 하기').disabled,false);
await act(async()=>refreshing.unmount());

// Initial status may be hashing a large cache. Do not hide the library or start a write.
let firstStatus!: () => void;
backend.catalog=async()=>({});
backend.status=()=>new Promise(resolve=>{firstStatus=()=>resolve(progress);});
const slow=createRoot(host);
await act(async()=>{slow.render(<Content/>);await tick();});
await search('Mismatch Game');
assert.equal(host.querySelectorAll('[data-eclipse-id]').length,1);
await click('Mismatch Game');
assert.equal(button('원상 복구').disabled,true);
await act(async()=>{firstStatus();await tick();});
assert.equal(button('원상 복구').disabled,false);
await act(async()=>slow.unmount());

// The library stays searchable through a status outage. Polls recover without replaying writes.
const timeout=async()=>{throw Error('상태 응답 없음');};
backend.status=timeout;
const reconnect=createRoot(host);
await act(async()=>{reconnect.render(<Content/>); await tick();});
await click('Supported Game');
assert.equal(button('원상 복구').disabled,true);
assert.match(host.textContent!,/연결을 다시/);
backend.status=async()=>({...progress,file_busy:true});
await poll();
assert.equal(button('원상 복구').disabled,true);
backend.status=async()=>({...progress,file_busy:false});
await poll();
assert.equal(button('원상 복구').disabled,false);
assert.doesNotMatch(host.textContent!,/연결을 다시/);
await click('설치된 게임 목록');
await click('Multi Game');
backend.status=async()=>({phase:'done',appid:'5',message:'지난 작업',percent:100,jobs:[{...second,speed:1048576,eta:8}]});
await poll();
assert.match(host.textContent!,/다운로드만.*1\.00 MiB\/s/);
assert.doesNotMatch(host.textContent!,/지난 작업/);
backend.status=timeout;
await poll();
assert.match(host.textContent!,/연결을 다시/);
assert.doesNotMatch(host.textContent!,/MiB\/s/);
assert.equal(button('일시정지').disabled,true);
backend.status=async()=>({phase:'extract',appid:'5',message:'압축 해제 중',slug:'older',percent:75});
await poll();
assert.match(host.textContent!,/압축 해제 중/);
assert.doesNotMatch(host.textContent!,/다운로드 진행 중|연결을 다시/);
assert.equal(host.querySelector('.eclipseInstall,.eclipseDownload,.variantChoice'),null);
backend.status=async()=>({...progress});
await poll();
assert.equal(button('2.3').getAttribute('aria-pressed'),'true');
await act(async()=>reconnect.unmount());

// Disk fallback receives only the active account. Ambiguous reads fail closed.
steam.Apps={SetAppLaunchOptions:()=>{}};
backend.read_launch_options=async (_appid:string,account:string|null)=>account==='123'?'user':null;
await assert.rejects(currentLaunchOptions('1'),/확인하지/);
steam.WebChat={GetCurrentUserAccountID:async()=>123};
assert.equal(await currentLaunchOptions('1'),'user');
await assert.rejects(currentLaunchOptions('1',true),/확인하지/);
steam.WebChat={GetCurrentUserAccountID:async()=>456};
backend.read_launch_options=async ()=>'another account';
await assert.rejects(currentLaunchOptions('1'),/계정/);
steam.WebChat={GetCurrentUserAccountID:async()=>123};
backend.read_launch_options=async ()=>{(globalThis as any).g_AccountID=456;return 'stale';};
await assert.rejects(currentLaunchOptions('1'),/계정/);
(globalThis as any).g_AccountID=123;

// Steam can publish one optimistic echo and then revert to the previous value.
let sample=0, dispatches=0, acknowledgements=0;
backend.launch_task=async()=>task;
backend.finish_launch=async()=>{++acknowledgements;return {ok:true};};
backend.fail_launch=async()=>{throw Error('disconnected');};
launchRouter.MainRunningApp={appid:1};
steam.Apps={GetAppLaunchOptions:async()=>originalOptions,SetAppLaunchOptions:()=>{dispatches++;}};
await assert.rejects(syncLaunch('1'),/종료/);
assert.equal(dispatches,0);
assert.equal(acknowledgements,0);
launchRouter.MainRunningApp=undefined;
steam.Apps={
  GetAppLaunchOptions:async()=>++sample===3 ? on : originalOptions,
  SetAppLaunchOptions:()=>{++dispatches;},
};
await assert.rejects(syncLaunch('1'),/저장을 확인하지/);
assert.equal(dispatches,1);
assert.equal(acknowledgements,0);

// Never authorize a write when live readers disagree, even with a matching disk cache.
steam.Apps.RegisterForAppDetails=(id:number,cb:any)=>{
  cb({unAppID:id,strLaunchOptions:'stale'});
  return {unregister(){}};
};
await assert.rejects(syncLaunch('1'),/확인하지/);
assert.equal(dispatches,1);

// Both legacy signed IDs and low-ID non-Steam shortcuts require the shortcut setter.
for (const appid of ['4294967295','42']) {
  const restoreTask={...task,appid,phase:'restore_launch_pending',shortcut:appid==='42'};
  backend.launch_task=async()=>restoreTask;
  launchRouter.MainRunningApp={appid:Number(appid)|0};
  await assert.rejects(syncLaunch(appid,true),/종료/);
  launchRouter.MainRunningApp=undefined;
  let shortcut=originalOptions, count=0, unregistered=0;
  steam.Apps={
    RegisterForAppDetails:(id:number,cb:any)=>{
      cb({unAppID:id|0,strLaunchOptions:'wrong field',strShortcutLaunchOptions:shortcut});
      return {unregister(){++unregistered;}};
    },
    SetShortcutLaunchOptions:async (id:number,value:string)=>{
      assert.equal(String(id),appid);
      ++count; shortcut=value; throw Error('lost reply');
    },
  };
  await syncLaunch(appid,true);
  assert.equal(count,1);
  assert.equal(shortcut,on);
  assert.equal(unregistered,5);
}
assert.equal(acknowledgements,2);

const frameBefore='WINEDLLOVERRIDES="dxgi=n,b" ~/.lsfg %command%';
backend.launch_task=async()=>({...task,phase:'restore_launch_pending',allowed:[frameBefore],options:'mako-run %command%'});
steam.Apps={GetAppLaunchOptions:async()=>frameBefore,SetAppLaunchOptions:()=>{++dispatches;}};
await assert.rejects(syncLaunch('1',true),/프레임 생성/);
assert.equal(dispatches,1);
// Steam identity sources reconnect separately. Never write under a mixed account.
{
  let changedWrites=0;
  backend.launch_task=async()=>task;
  steam.Apps={GetAppLaunchOptions:async()=>originalOptions,SetAppLaunchOptions:()=>{++changedWrites;}};
  (globalThis as any).App={m_CurrentUser:{strSteamID:'76561197960266184',accountid:456}};
  await assert.rejects(syncLaunch('1'),/계정/);
  delete (globalThis as any).App;
  assert.equal(changedWrites,0);

  // The pending operation can change while waiting for Steam's second reply.
  let latestTask=task, liveReads=0;
  backend.launch_task=async()=>latestTask;
  steam.Apps.GetAppLaunchOptions=async()=>{
    if (++liveReads===2) latestTask={...task,task_id:'replaced'};
    return originalOptions;
  };
  await assert.rejects(syncLaunch('1'),/작업이 변경/);
  assert.equal(changedWrites,0);

  // A string is not a list of exact allowed values. In particular it always contains "".
  backend.launch_task=async()=>({...task,allowed:'unrelated'});
  steam.Apps.GetAppLaunchOptions=async()=>'';
  await assert.rejects(syncLaunch('1'),/변경|작업 정보/);
  assert.equal(changedWrites,0);
}

console.log('UI PASS: first refresh, badges, variants, progress, confirmation, task IDs, readback, retry, remount, offline SD, active user');
