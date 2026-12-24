// envFileStore.js — 共享 config.env 的「只动自己的键」合并写入。
//
// ~/.wind-aifinmarket/config.env 是**多租户共享**的 dotenv（千问办公 / IMA 等万得产品
// 在其中存 WIND_API_KEY）。本模块**只** upsert / 摘除 WIND_ALICE_* 自己的键，
// 文件里的其它键、注释、空行、换行风格（CRLF/LF）与前导 BOM 状态一律逐字节保留；
// 写入走「临时文件 + rename」原子替换，避免与其它产品并发写产生半截文件。
//
// 写入前会把**原始内容**备份为 `<path>.alice-bak`（仅当该备份尚不存在时创建，
// 即永远保留最早的那一份），便于误删时找回。
//
// ⚠️ 不要再对本文件用 writeFileSync(path, "只有自己的行") 或 unlinkSync(path) 直接改写。
import {
  chmodSync,
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  renameSync,
  unlinkSync,
  writeFileSync,
} from "node:fs";
import { dirname } from "node:path";

const OWNED_PREFIX = "WIND_ALICE_";
const BAK_SUFFIX = ".alice-bak";

/** 取 `KEY=` 的 KEY（容忍前导空白与 BOM）；不是赋值行返回 null。 */
function keyOf(line) {
  const m = String(line).match(/^\uFEFF?\s*([A-Za-z_][A-Za-z0-9_]*)\s*=/);
  return m ? m[1] : null;
}

function isOwnedKey(k) {
  return typeof k === "string" && k.startsWith(OWNED_PREFIX);
}

/** 读文件并拆成 { exists, bom, eol, lines }；bom/eol 原样保留。 */
function readState(path) {
  const empty = { exists: false, bom: false, eol: "\n", lines: [] };
  if (!existsSync(path)) return empty;
  let raw = "";
  try {
    raw = readFileSync(path, "utf8");
  } catch {
    return empty;
  }
  const bom = raw.charCodeAt(0) === 0xfeff;
  const text = bom ? raw.slice(1) : raw;
  const eol = text.includes("\r\n") ? "\r\n" : "\n";
  const body = text.replace(/\r?\n$/, "");
  const lines = body === "" ? [] : body.split(/\r?\n/);
  return { exists: true, bom, eol, lines };
}

function backupOnce(path) {
  try {
    if (existsSync(path) && !existsSync(path + BAK_SUFFIX)) copyFileSync(path, path + BAK_SUFFIX);
  } catch {
    // 备份失败不影响主流程
  }
}

/** 原子写回；内容没变化则完全不碰文件（连 mtime 都不动）。返回是否真的写了。 */
function writeState(path, st, lines) {
  if (JSON.stringify(lines) === JSON.stringify(st.lines)) return false;
  backupOnce(path);
  mkdirSync(dirname(path), { recursive: true });
  const body = lines.join(st.eol);
  const text = body === "" ? "" : (st.bom ? "\uFEFF" : "") + body + st.eol;
  const tmp = `${path}.alice-tmp-${process.pid}-${Date.now()}`;
  writeFileSync(tmp, text, "utf8");
  if (process.platform !== "win32") { try { chmodSync(tmp, 0o600); } catch {} }
  renameSync(tmp, path);
  if (process.platform !== "win32") { try { chmodSync(path, 0o600); } catch {} }
  return true;
}

/** 文件里**不属于自己**的键（去重）。 */
function foreignKeys(lines) {
  const out = [];
  for (const l of lines) {
    const k = keyOf(l);
    if (k && !isOwnedKey(k)) out.push(k);
  }
  return [...new Set(out)];
}

/** 只读取自己的键，返回 { KEY: value }。 */
export function readOwnedEnv(path) {
  const env = {};
  for (const line of readState(path).lines) {
    const k = keyOf(line);
    if (k && isOwnedKey(k)) env[k] = line.slice(line.indexOf("=") + 1).trim().replace(/^["']|["']$/g, "");
  }
  return env;
}

/** 就地替换/追加自己的键；其余行原样保留。返回 { path, changed, preservedKeys }。 */
export function upsertOwnedEnv(path, pairs) {
  const st = readState(path);
  const map = new Map(pairs.map(([k, v]) => [k, String(v)]));
  const seen = new Set();
  const out = [];
  for (const line of st.lines) {
    const k = keyOf(line);
    if (k && map.has(k)) {
      out.push(`${k}=${map.get(k)}`);
      seen.add(k);
    } else {
      out.push(line);
    }
  }
  for (const [k, v] of map) if (!seen.has(k)) out.push(`${k}=${v}`);
  const changed = writeState(path, st, out);
  return { path, changed, preservedKeys: foreignKeys(out) };
}

/** 只摘除自己的键；返回 { path, changed, emptied, preservedKeys }。 */
export function stripOwnedEnv(path) {
  const st = readState(path);
  if (!st.exists) return { path, changed: false, emptied: true, preservedKeys: [] };
  const out = st.lines.filter((l) => !isOwnedKey(keyOf(l)));
  const changed = writeState(path, st, out);
  return { path, changed, emptied: out.every((l) => l.trim() === ""), preservedKeys: foreignKeys(out) };
}

/** 仅当文件里**不含任何他人键**时才允许整文件删除（用于本技能自己的历史文件）。 */
export function removeIfAlone(path) {
  const st = readState(path);
  if (!st.exists) return { path, removed: false };
  if (foreignKeys(st.lines).length > 0) return { path, removed: false };
  try {
    unlinkSync(path);
    return { path, removed: true };
  } catch (e) {
    return { path, removed: false, error: e.message };
  }
}
