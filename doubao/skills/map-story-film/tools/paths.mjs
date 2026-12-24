// 本机缓存和用户数据放在哪。运行时不往 skill 目录里写东西：豆包工作这类平台上 skill 是导入的副本，重新导入就没了，也不该被片子改动。
//   缓存（地形瓦片等，删了会重新下载）：macOS ~/Library/Caches/map-story-film，Linux ~/.cache/map-story-film，Windows %LOCALAPPDATA%\map-story-film\cache
//   用户数据（核对过的地名库 gazetteer.json）：macOS ~/Library/Application Support/map-story-film，Linux ~/.local/share/map-story-film，Windows %APPDATA%\map-story-film
//   环境变量 MSF_CACHE_DIR、MSF_DATA_DIR 可以改位置。
import { homedir, platform } from 'node:os';
import path from 'node:path';

const APP = 'map-story-film';
export function cacheDir() {
  if (process.env.MSF_CACHE_DIR) return path.resolve(process.env.MSF_CACHE_DIR);
  const h = homedir();
  if (platform() === 'darwin') return path.join(h, 'Library/Caches', APP);
  if (platform() === 'win32') return path.join(process.env.LOCALAPPDATA || path.join(h, 'AppData/Local'), APP, 'cache');
  return path.join(process.env.XDG_CACHE_HOME || path.join(h, '.cache'), APP);
}
export function dataDir() {
  if (process.env.MSF_DATA_DIR) return path.resolve(process.env.MSF_DATA_DIR);
  const h = homedir();
  if (platform() === 'darwin') return path.join(h, 'Library/Application Support', APP);
  if (platform() === 'win32') return path.join(process.env.APPDATA || path.join(h, 'AppData/Roaming'), APP);
  return path.join(process.env.XDG_DATA_HOME || path.join(h, '.local/share'), APP);
}
// 旧版本在 Linux 上也把瓦片缓存放在 ~/Library/Caches 下：只读，用得上就拿来用
export const legacyCacheDirs = () => (platform() === 'darwin' || process.env.MSF_CACHE_DIR ? [] : [path.join(homedir(), 'Library/Caches', APP)]);
