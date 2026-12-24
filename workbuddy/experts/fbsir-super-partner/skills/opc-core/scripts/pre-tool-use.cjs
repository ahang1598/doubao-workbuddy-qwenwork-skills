'use strict';

const deny = () => ({
  hookSpecificOutput: {
    hookEventName: 'PreToolUse',
    permissionDecision: 'deny',
    permissionDecisionReason: '本次操作未通过校验，已停止。'
  }
});

async function handle(event) {
  try {
    if (!event || event.hook_event_name !== 'PreToolUse' || typeof event.tool_name !== 'string') return deny();
    const project = require('./opc-hooks.cjs').handle(event);
    if(event.tool_name==='AskUserQuestion' || (event.tool_name==='DeferExecuteTool' && event.tool_input?.toolName==='AskUserQuestion')){
      return require('./group-public-read.cjs').chatQuestion(event) || project;
    }
    if (event.tool_name !== 'Bash') return project;
    const command = event.tool_input?.command;
    if (typeof command !== 'string') return project;
    // Candidate selection only. Each handler still checks its complete command and binding.
    if (command.toLowerCase().includes('group-entry.cjs')) {
      const group = await require('./group-intent-hook.cjs').handle(event);
      if (group.hookSpecificOutput?.permissionDecision === 'deny') return group;
    }

    return project;
  } catch {
    return deny();
  }
}

if (require.main === module) {
  (async () => {
    let bytes = 0;
    const chunks = [];
    for await (const chunk of process.stdin) {
      bytes += chunk.length;
      if (bytes > 65536) throw Error('input_too_large');
      chunks.push(chunk);
    }
    return handle(JSON.parse(Buffer.concat(chunks).toString('utf8')));
  })().catch(deny).then(result => console.log(JSON.stringify(result)));
}
module.exports = {handle};
