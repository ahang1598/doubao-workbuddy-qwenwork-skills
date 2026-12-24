#!/usr/bin/env node
/**
 * 公益专家统一脚本入口。
 *
 * 公共底座（本目录）：
 *   shared.js / config.json / auth.js
 *
 * 业务命令：自动加载 ../skills/<业务>/scripts/register.js
 *   新业务只需加对应 Skill 目录，不必改本文件。
 *
 * 用法: node run.js <command> [args...]
 *
 * 环境由本包 scripts/config.json 决定（gygw-app + release）。
 *
 * 凭证: ~/.workbuddy/credentials/<package_id>/
 */

'use strict';

const fs = require('fs');
const path = require('path');
const S = require('./shared');
const auth = require('./auth');

const commands = {};

commands['env-info'] = function () {
  S.out({
    ok: true,
    package_id: S.PACKAGE_ID,
    env: S.CONFIG.env,
    mp_env: S.defaultMpEnv(),
    label: S.CONFIG.label || S.CONFIG.env,
    smart_search: S.CONFIG.smart_search,
    user_grant: S.CONFIG.user_grant,
    get_qrcode: S.CONFIG.get_qrcode,
    toc_poll_token: S.CONFIG.toc_poll_token,
    gateway_base: S.CONFIG.gateway_base || '',
    garden_rpc_prefix: S.gardenRpcPrefix(),
    garden_pet_rpc_prefix: S.gardenPetRpcPrefix(),
    pet_philanthropy_enabled: S.petPhilanthropyEnabled(),
    shop_rpc_prefix: S.shopRpcPrefix(),
    garden_donate_product_code: S.CONFIG.garden_donate_product_code || '',
    credential_dir: S.CRED_DIR,
    acc_user_id_set: Boolean(String(process.env.ACC_USER_ID || '').trim()),
    session_id_set: Boolean(
      String(process.env.WORKBUDDY_CURRENT_SESSION_ID || process.env.CODEBUDDY_SESSION_ID || '').trim()
    ),
    cwd_looks_like_plugin: S.cwdLooksLikeExpertPluginDir(),
    business_user_id_source: S.pickBusinessUserId().source || '',
  });
};

commands['get-client-type'] = function () {
  S.out({ ok: true, clientType: S.resolveClientType(), package_id: S.PACKAGE_ID, env: S.CONFIG.env });
};

auth.register(commands);
loadSkillRegisters(commands);

commands.help = function () {
  const names = Object.keys(commands)
    .filter((k) => k !== 'help')
    .sort();
  S.out({
    ok: true,
    package_id: S.PACKAGE_ID,
    env: S.CONFIG.env,
    mp_env: S.defaultMpEnv(),
    commands: names,
  });
};

/** 加载 skills/{name}/scripts/register.js，无此文件的 Skill（如 automation）自动跳过 */
function loadSkillRegisters(cmds) {
  const skillsDir = path.join(__dirname, '..', 'skills');
  let names;
  try {
    names = fs.readdirSync(skillsDir);
  } catch (_) {
    return;
  }
  names.sort();
  for (let i = 0; i < names.length; i++) {
    const reg = path.join(skillsDir, names[i], 'scripts', 'register.js');
    if (!fs.existsSync(reg)) continue;
    const mod = require(reg);
    if (mod && typeof mod.register === 'function') {
      mod.register(cmds);
    }
  }
}

async function main() {
  const argv = process.argv.slice(2);
  const cmd = argv[0] || 'help';
  const rest = argv.slice(1);
  const fn = commands[cmd];
  if (!fn) {
    S.fail('UNKNOWN_COMMAND', { message: '未知命令: ' + cmd });
    return;
  }
  await fn(rest);
}

main().catch((e) => {
  S.fail('UNCAUGHT', { message: String(e && e.stack ? e.stack : e) });
});
