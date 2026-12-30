import { backendMessage } from "./backend";
import { column, language } from "./language";
import { launch } from "./launch";
import { ui } from "./ui";

const phrases = { ...launch, ...ui };
type Key = keyof typeof phrases;

export function t(key: Key, ...args: (number | string)[]) {
  const lang = language();
  const text = lang === "ko" ? key : phrases[key][column[lang]];
  return args.length ? text.replace(/\{(\d+)\}/g, (_, n) => String(args[Number(n)])) : text;
}

export function filterText(key: Key) {
  return key === "빌드 다름" && language() === "en" ? "Mismatch" : t(key);
}

// Keep RPC data and job state unchanged. Resolve their language at render time.
export function messageText(value: string) {
  if (!value || language() === "ko") return value;
  const key = value.replace(/^Error: /, "");
  if (Object.prototype.hasOwnProperty.call(phrases, key)) return t(key as Key);
  return backendMessage(value);
}
