export const languages = {
  ko: "한국어",
  en: "English",
  ja: "日本語",
  "zh-cn": "简体中文",
  "zh-tw": "繁體中文",
} as const;
export type Language = keyof typeof languages;
export const column: Record<Exclude<Language, "ko">, number> = { en: 0, ja: 1, "zh-cn": 2, "zh-tw": 3 };
export type Preference = Language | "auto";
export const storageKey = "decky-eclipse:language:1";

export function recognizeLanguage(input: unknown): Language | undefined {
  if (typeof input !== "string") return undefined;
  const code = input.trim().toLowerCase().replace(/_/g, "-").split(/[.@]/)[0];
  if (!code) return undefined;
  if (/^(koreana?|ko|kor)(-|$)/.test(code)) return "ko";
  if (/^(japanese|ja|jp|jpn)(-|$)/.test(code)) return "ja";
  if (/^(tchinese|traditional chinese|zh-(hant|tw|hk|mo))(-|$)/.test(code)) return "zh-tw";
  if (/^(schinese|chinese|zh|sc-sc|simplified chinese)(-|$)/.test(code)) return "zh-cn";
  if (/^(en|english|eng)(-|$)/.test(code)) return "en";
  return undefined;
}

// Steam language names and Chromium locale tags differ. An unsupported explicit
// Steam language falls back to English, even if CEF itself has a different locale.
function detectedLanguage(): Language {
  try {
    const g = globalThis as { g_strLanguage?: string; g_rgAppContextData?: { language?: string } };
    const value = g.g_strLanguage || g.g_rgAppContextData?.language ||
      globalThis.document?.documentElement?.lang || globalThis.navigator?.language;
    return value ? recognizeLanguage(value) ?? "en" : "ko";
  } catch { return "en"; }
}
function stored(): Preference {
  try {
    const value = globalThis.localStorage?.getItem(storageKey);
    if (value && Object.prototype.hasOwnProperty.call(languages, value)) return value as Language;
  } catch { /* The Steam UI may be starting up. */ }
  return "auto";
}
let preference = stored();
let system = detectedLanguage();
// A transient Steam disconnect must not switch back to the browser's startup locale.
let lastSteam: { locale:Language; browser:Language } | undefined;
let generation = 0;
const listeners = new Set<() => void>();
export const selectedLanguage = () => preference;
export const systemLanguage = () => system;
export const language = (): Language => preference === "auto" ? system : preference;
function notify() {
  for (const listener of listeners) listener();
}
export function subscribeLanguage(listener: () => void) {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}
export function selectLanguage(value: Preference) {
  if (value !== "auto" && !Object.prototype.hasOwnProperty.call(languages, value)) return false;
  preference = value;
  notify();
  try {
    localStorage.setItem(storageKey, value);
    return localStorage.getItem(storageKey) === value;
  } catch { return false; }
}
export async function syncLanguage() {
  const request = ++generation;
  const browser = detectedLanguage();
  let reported: string | undefined;
  try {
    const steam = globalThis as { SteamClient?: { Settings?: { GetCurrentLanguage?: () => Promise<string> } } };
    const name = await steam.SteamClient?.Settings?.GetCurrentLanguage?.();
    if (typeof name === "string" && name.trim()) reported = name;
  } catch { /* The client can disconnect during a UI refresh. */ }
  if (request !== generation) return;
  if (reported) lastSteam = { locale: recognizeLanguage(reported) ?? "en", browser };
  else if (lastSteam?.browser !== browser) lastSteam = undefined;
  const next = lastSteam?.locale ?? browser;
  if (next === system) return;
  system = next;
  notify();
}
export function watchLanguage() {
  const sync = () => void syncLanguage();
  const changed = (event: StorageEvent) => {
    if (event.key === storageKey || event.key === null) { preference = stored(); notify(); }
  };
  sync();
  window.addEventListener("languagechange", sync);
  window.addEventListener("storage", changed);
  return () => {
    ++generation;
    window.removeEventListener("languagechange", sync);
    window.removeEventListener("storage", changed);
  };
}
