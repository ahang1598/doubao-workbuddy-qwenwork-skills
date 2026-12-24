// Internal bridge for OSM endpoint recovery; never imports map_mark itinerary lines.
import fs from 'node:fs/promises';
import path from 'node:path';
import { requestGateway, decode } from './entity-gateway.mjs';

export function unpack(response) {
  if (response.status !== 200) throw new Error(`map_mark HTTP ${response.status}`);
  const envelope = decode(response.body);
  if (envelope.code != null && envelope.code !== 0) throw new Error(`map_mark code=${envelope.code}`);
  const data = envelope.data ?? envelope;
  if (data.success === false) throw new Error('map_mark success=false');
  const service = decode(data.resp ?? data);
  if (service.BaseResp?.StatusCode) throw new Error(`map_mark service=${service.BaseResp.StatusCode}`);
  const payload = decode(service.entity_info || service.structured_content || service.structuredContent || service.content || service);
  if (!Array.isArray(payload.entity_list)) throw new Error('map_mark missing entity_list');
  return payload;
}

export async function lookup(request, directory, call = requestGateway, timing = {}) {
  const now = timing.now || Date.now;
  const sleep = timing.sleep || (ms => new Promise(resolve => setTimeout(resolve, ms)));
  const deadline = now() + 20000;
  const signal = () => AbortSignal.timeout(Math.max(1, deadline - now()));
  const stateFile = path.join(directory, 'task.json');
  let state;
  try { state = JSON.parse(await fs.readFile(stateFile, 'utf8')); }
  catch (error) { if (error.code !== 'ENOENT') throw error; }
  if (!state) {
    const params = { map_data: { title: `${request.name}地点定位`, scene: 'travel_plan',
      text: `仅核查一个地点的身份和坐标，不生成行程或路线。行政区划：${request.administrative_context}。地点简述：${request.description}。目标名称：${request.name}。按这些信息消歧，不用其他地区同名地点替代；景区整体位置不冒充入口。`,
      plans: [{ name: request.administrative_context, points: [{ name: request.name, level: 'recommend' }] }] } };
    // Persist before submission: an interrupted/uncertain submit must not silently duplicate work.
    state = { status: 'submitting', request };
    await fs.writeFile(stateFile, JSON.stringify(state));
    const response = await call('start_map_mark_async', params, signal());
    await fs.writeFile(path.join(directory, 'submit-response.json'), JSON.stringify(response));
    const entities = unpack(response).entity_list;
    if (entities.length !== 1 || !entities[0].entity_id) throw new Error('map_mark task identity missing');
    state = { status: 'submitted', request, entityId: entities[0].entity_id };
    await fs.writeFile(stateFile, JSON.stringify(state));
  }
  if (JSON.stringify(state.request) !== JSON.stringify(request)) throw new Error('map_mark cached request mismatch');
  if (!state.entityId) return { status: 'mapmark_submission_uncertain', next: '检查 submit-response.json 恢复任务 ID；不能自动重复提交。' };
  if (state.result) return state.result;
  let entity;
  let polls = 0;
  while (now() < deadline) {
    let response;
    try {
      response = await call('get_map_mark_task', { entity_id: state.entityId }, signal());
    } catch (error) {
      if (now() >= deadline || error.name === 'TimeoutError') break;
      throw error;
    }
    await fs.writeFile(path.join(directory, 'poll-response.json'), JSON.stringify(response));
    entity = unpack(response).entity_list.find(e => e.entity_id === state.entityId);
    if (!entity) throw new Error('map_mark mismatched task identity');
    if (entity.status === 'completed') break;
    if (entity.status === 'failed') return { status: 'mapmark_failed', entity_id: state.entityId };
    polls += 1;
    await sleep(Math.min(polls < 5 ? 1000 : 2000, Math.max(0, deadline - now())));
  }
  if (entity?.status !== 'completed') return { status: 'mapmark_timeout', entity_id: state.entityId,
    next: '地点定位超时；使用相同参数和输出目录重试可继续已有任务。' };
  const fields = ['name', 'text_name', 'address', 'province', 'city', 'district', 'poi_id', 'longitude', 'latitude', 'amap_type_name', 'type_name'];
  const points = (entity.plan ?? []).flatMap(p => p.points ?? []).map(p => Object.fromEntries(fields.filter(k => p[k] != null).map(k => [k, p[k]])));
  const result = { status: 'completed', entity_id: state.entityId, points };
  state.result = result;
  await fs.writeFile(stateFile, JSON.stringify(state));
  return result;
}

if (process.argv[1] === new URL(import.meta.url).pathname) {
  try {
    const request = JSON.parse(await fs.readFile(process.argv[2], 'utf8'));
    console.log(JSON.stringify(await lookup(request, process.argv[3])));
  } catch (error) { console.error(error.message); process.exitCode = 1; }
}
