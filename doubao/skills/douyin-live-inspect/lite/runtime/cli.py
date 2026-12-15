"""Lite 命令入口：负责状态推进和结果交付，媒体 worker 不直接做模型判定。"""
import argparse
import sqlite3
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import url2pathname
from runtime.store import Store, encode
from runtime.review_errors import review_error
from runtime.platform_support import process_options
from runtime.delivery_notice import attach_notice, acknowledge, is_doubao_cloud, effective_delivery_mode
from runtime.recap_submission import RecapInputError, read_submission
from runtime.input_errors import InputValidationError, ConfigurationError
from runtime import live_room

ROOT=Path(__file__).resolve().parents[1]
ENTRY=ROOT/'scripts/live_inspect.py'
DELIVERY_MODES={'local_dashboard','html_snapshot','chat'}


def dashboard_delivery(url, *, resumed=False):
    """生成工作台交付契约；工作台不可用时降级到当前对话，但不伪造链接。"""
    if not url:
        delivery=chat_delivery(resumed=resumed)
        delivery['message']='工作台暂不可用，继续在本次对话交付质检进度、风险和最终结果。'
        return delivery
    local = urlsplit(url)
    delivery = {
        'required': True,
        'type': 'dashboard_url',
        'url': url,
        'message': ('已请求恢复质检，正在准备。' if resumed else '质检任务已创建，正在准备。') +
                   '[打开实时质检工作台](<' + url + '>)。页面每 2 秒读取最新质检数据，不启动 HTTP 服务。',
        'must_deliver_before': ['status', 'review-next'],
    }
    if local.scheme == 'file':
        delivery['path'] = url2pathname(('//' + local.netloc if local.netloc else '') + local.path)
        delivery['message'] = ('已请求恢复质检，正在准备。' if resumed else '质检任务已创建，正在准备。') + (
            '豆包优先通过 present_files 将 delivery.path 指向的原始 monitor.html 交付为文件卡片，使用宿主实际返回的入口。'
            '不要把裸路径、代码块或猜测的站内地址当成入口；已展示卡片不额外贴 file://。'
            '保留原位 monitor.html 和同目录 data.js，不单独复制工作台到附件沙箱。'
            '原位工作台每 2 秒读取最新数据，不启动 HTTP 服务；卡片出现不代表宿主能打开或实时刷新。'
            '宿主复制附件、无法读取同目录 data.js 或打开失败时，使用原任务 snapshot 交付独立 HTML 快照，说明不会实时刷新；'
            '附件仍不可用则在 Chat 交付进度并继续原任务，不重新 start。'
            '其他明确支持本地文件的宿主可使用 delivery.url，保留完整协议和路径编码。')
    return delivery


def chat_delivery(*, resumed=False):
    state='已请求恢复，正在准备' if resumed else '任务已创建，正在准备'
    return {
        'required': True,
        'type': 'chat',
        'message': (f'质检{state}。当前采用 Chat 交付：Lite 将直接在本次对话中持续提供质检进度、'
                    '风险和最终结果，不生成仅本机可访问的实时工作台。桌面模式可使用本地实时工作台；'
                    '正式版支持可跨设备访问的远程工作台，以及更丰富灵活的规则和统一报告管理。'),
        'must_deliver_before': ['status', 'review-next'],
        'progress_policy': {
            'cadence_seconds': 60,
            'also_deliver_on': ['risk_detected', 'evidence_gap', 'blocked', 'completed'],
            'omit_unchanged_updates': True,
        },
    }


def processing_notice(policy):
    return {
        'remote_first':' 默认优先使用云端语音识别，会上传本次音频；开启画面检测时可能上传视频片段，异常时使用本地备用。',
        'local_first':' 优先本地识别，异常时可能上传音频或开启画面检测的视频片段使用云端备用。',
        'local_only':' 本次仅使用本地处理，不上传媒体。',
    }.get(policy,'')


def video_delivery(*, resumed=False):
    return {
        'required': True,
        'type': 'video_progress',
        'message': ('已请求恢复视频质检，正在准备。' if resumed else '视频质检任务已创建，正在准备。') +
                   '取得媒体后分析语音和画面，完成后将直接交付视频质检报告。',
        'must_deliver_before': ['status', 'review-next'],
        'progress_policy': {'cadence_seconds': 60, 'omit_unchanged_updates': True,
                            'also_deliver_on': ['evidence_gap', 'blocked', 'completed']},
    }


def task_delivery_mode(store):
    return effective_delivery_mode(store.task().get('delivery_mode','local_dashboard'))


def chat_report(store,status,report=None):
    """将内部报告裁剪成可交付的 Chat 结果，并保留检测范围和证据缺口。"""
    from runtime.sampling import report_store
    store=report_store(store)
    from runtime.ui import build_report
    report=build_report(store) if report is None else report
    rules=[];hits=[]
    for rule in report['rules']:
        rule_status='hit' if rule.get('status')==2 else 'no_hit' if rule.get('status')==1 else 'inconclusive'
        rules.append({'rule_id':rule['id'],'rule_name':rule['name'],'status':rule_status,
                      'result':rule['result'],'counts':rule['counts'],'judgments':rule['judgments'],
                      'assessment':rule['assessment'],'coverage_summary':rule['coverage_summary']})
        if rule.get('status')!=2:continue
        events=[{'start_seconds':item['start'],'end_seconds':item['end'],'kind':item['kind'],
                 'text':item.get('text',''),'reason':item.get('reason',''),'frame_ids':item.get('frame_ids',[])}
                for item in report['evidence'] if item['rule_id']==rule['id']]
        hits.append({'rule_id':rule['id'],'rule_name':rule['name'],'events':events})
    result = {
        **({'sampling':report['sampling']} if 'sampling' in report else {}),
        'duration_seconds': report['duration_seconds'],
        'segment_count': status['segment_count'],
        'reviewed_segment_count': report['coverage']['reviewed'],
        'skipped_segment_count': report['coverage'].get('skipped',0),
        'hit_rule_count': report['hit_rule_count'],
        'rules': rules,
        'hit_rules': hits,
        'rule_conclusions': report['rule_conclusions'],
        'remediation': report.get('remediation'),
        'visual_samples': report.get('visual_samples'),
        'evidence_gaps': status['evidence_gaps'],
        'coverage': report['coverage'] if report.get('report_kind')=='video' else status['coverage'],
        'conclusion': report['conclusion'],
        'customer_service':report.get('customer_service'), 'qa':report.get('qa', []), 'sales_state':report.get('sales_state'),
        'hit_event_count':report['hit_event_count'], 'hit_count_basis':report['hit_count_basis'],
        'asr_sources': [{'segment_id':s['id'],'backend':s.get('asr_backend') or store.task().get('asr_backend','mediakit'),
                         'local_failure':s.get('local_failure'),'status':s['asr_status']} for s in store.segments()],
    }

    if store.task().get('kind','live')=='live':
        from runtime.report_delivery import public_live_report
        result=public_live_report(result)
    return result


def record_rule_load_gap(store, value, code=None):
    from runtime.rules import ALIASES, SCENARIOS
    bundle=ALIASES.get(value.get('bundle'),value.get('bundle')) if isinstance(value,dict) else None
    if bundle not in SCENARIOS:return
    with store.connection(True) as conn:
        task=store._task(conn)
        if task.get('finishing',{}).get('phase')=='completed':return
        gaps=task.setdefault('rule_load_gaps',{})
        if code and bundle not in task.get('loaded_rule_bundles',[]):gaps[bundle]=code
        else:gaps.pop(bundle,None)
        store._set_task(conn,task)


def read_input(input_file=None):
    return read_submission(input_file)


def read_review_input():
    try:return read_input()
    except (ValueError, TypeError):
        from runtime.review_errors import ReviewError
        raise ReviewError('REVIEW_JSON_INVALID','payload','通过 JSON 序列化提交一个合法对象，不回显原始输入。') from None


def validate_source(value):
    """校验直播来源格式，拒绝凭证嵌入 URL 和非 HTTP(S) 地址。"""
    if value is None or value == '':
        raise InputValidationError('START_SOURCE_REQUIRED', '缺少 source；请提供 HTTP(S) 直播地址。')
    try:
        if not isinstance(value,str) or any(ord(c)<32 for c in value):raise ValueError()
        u=urlsplit(value)
        if u.scheme not in ('http','https') or not u.hostname or u.username or u.password:raise ValueError()
    except ValueError:
        # URL 解析器的异常可能包含原地址；只返回固定提示。
        raise InputValidationError('START_SOURCE_INVALID', 'source 必须是 HTTP(S) 直播地址字符串，不能含控制字符或内嵌账号密码。') from None
    from runtime.stream_hosts import web_url
    if not u.path.lower().endswith('.flv') and not web_url(value):
        raise InputValidationError('START_SOURCE_INVALID', '请提供有效的 HTTP(S) 直播页面链接。')
    return value


def launch(command,store):
    """启动隔离 worker；进程创建结果未知时不重试，避免重复采集或重复提交。"""
    from runtime.credentials import background_env
    from runtime.diagnostics import log_failure
    log=None
    try:log=open(store.root/f'{command}.log','ab')
    except OSError as error:log_failure(error,stage='worker_log_open')
    try:
        env=background_env()
        # Only the optional log may degrade. Never retry Popen: an unknown
        # process creation result must not start a second worker.
        return subprocess.Popen([sys.executable,str(ENTRY),command,'--task-dir',str(store.root)],
                                stdin=subprocess.DEVNULL,stdout=log if log is not None else subprocess.DEVNULL,
                                stderr=log if log is not None else subprocess.DEVNULL,
                                **process_options(),env=env)
    finally:
        if log is not None:
            try:log.close()
            except OSError as error:log_failure(error,stage='worker_log_close')



def ensure_static(store):
    from runtime.static_delivery import safe_export
    result = safe_export(store)
    paths = {a['type']:Path(a['path']).as_uri() for a in result['artifacts']}
    return paths.get('monitor'), paths.get('quality')


def ensure_watcher(store):
    from runtime.platform_support import file_lock
    try:
        with file_lock(store.root/'.html-watch.lock', timeout=0):
            launch('watch', store)
    except (TimeoutError, OSError):
        pass  # Export failure never invalidates a durable inspection operation.


def snapshot_delivery(cloud_limited=False):
    return {'required':True, 'type':'html_snapshot',
            'message':('质检工作台以 HTML 附件交付；仅开始、恢复和采集结束时交付快照，运行中的风险在对话提示，优先完成双报告。' if cloud_limited else
                       '质检工作台以 HTML 附件交付；此文件保留生成时的快照。运行期间每5分钟合并交付最新快照，新增风险及时在对话提示，采集结束时交付最终快照。'),
            'must_deliver_before':['status','review-next']}


def start(args, value=None, *, kind="live", notice_batch=None):
    from runtime.bridge import startup_stage
    startup_stage('task_create')
    from runtime.task_context import reserve, startup_directory
    # Batch children have their own identity under the already-bound parent.
    folder=(Path(args.task_dir).expanduser() if notice_batch else startup_directory(args.task_dir))
    if folder is None:
        from runtime.platform_support import private_mkdtemp
        folder=Path(private_mkdtemp(prefix='live-inspect-lite-'))/'task'
    args.task_dir=str(folder)
    task_id=reserve(folder)
    if (folder / 'inspection.db').exists():
        from runtime.task_context import TaskAlreadyExists
        raise TaskAlreadyExists()
    from runtime.local_asr import doctor, resolve_runtime_root
    from runtime.rules import load_rules
    startup_stage('input_validation')
    is_doubao_cloud()  # Validate explicit host context before creating a task.
    value=read_input(getattr(args,'input_file',None)) if value is None else value
    if not isinstance(value,dict):raise InputValidationError('INVALID_PAYLOAD', '启动参数必须是 JSON 对象。')
    allowed={'browser_source','source','name','scenario','max_duration_seconds','segment_seconds','frame_interval_seconds','delivery_mode','asr_policy','image_inspection'}
    if set(value)-allowed:raise InputValidationError('START_UNKNOWN_FIELD', '存在不支持的字段；仅支持 '+', '.join(sorted(allowed))+'。')
    image_inspection=value.get('image_inspection',kind=='live')
    if type(image_inspection) is not bool:raise InputValidationError('START_IMAGE_INSPECTION_INVALID', 'image_inspection 必须是布尔值 true 或 false，不能是字符串。')
    policy=value.get('asr_policy','remote_first')
    if not isinstance(policy,str) or policy not in {'remote_first','local_first','local_only'}:
        raise InputValidationError('START_ASR_POLICY_INVALID', 'asr_policy 必须是 remote_first、local_first 或 local_only。')
    # Validate timing before performing downloads; invalid requests have no setup side effects.
    video_fields={}
    source=value.get('source') if kind=='video' else validate_source(value.get('source'))
    browser_source=None
    if 'browser_source' in value:
        if kind!='live':raise InputValidationError('START_UNKNOWN_FIELD','视频不支持 browser_source。')
        from runtime.hs_source import prepare_candidate
        browser_source=prepare_candidate(source,value['browser_source'])
        if browser_source.get('status')=='not_live':
            raise InputValidationError('INVALID_BROWSER_SOURCE','停播观察只用于已有任务补流。')
    delivery_mode=effective_delivery_mode(value.get('delivery_mode','local_dashboard'))
    scene=value.get('scenario','通用')
    try:rules=load_rules(value.get('scenario','common'))
    except InputValidationError:raise
    except (OSError,ValueError,KeyError,TypeError):
        # 内置规则损坏属于安装问题，不能让用户反复修改正确的输入。
        raise ConfigurationError('START_RULES_UNAVAILABLE', '内置规则读取或校验失败；请修复当前 Skill 安装中的规则文件。') from None
    cloud_live=kind=='live' and is_doubao_cloud()
    options={k:value.get(k,d) for k,d in [('max_duration_seconds',900 if kind=='live' else None),('segment_seconds',30),('frame_interval_seconds',60 if kind=='live' else 10)]}
    for k,v in options.items():
        if k=='max_duration_seconds' and v is None:continue
        if type(v) is not int or v<=0:
            detail={'max_duration_seconds':'START_MAX_DURATION_INVALID','segment_seconds':'START_SEGMENT_SECONDS_INVALID','frame_interval_seconds':'START_FRAME_INTERVAL_INVALID'}[k]
            raise InputValidationError(detail, k+' 必须是正整数，不能是字符串或布尔值。'+('也可省略或传 null，沿用当前环境的时长策略。' if k=='max_duration_seconds' else ''))
    if options['segment_seconds']>(60 if kind=='live' else 180):
        raise InputValidationError('START_SEGMENT_SECONDS_INVALID', 'segment_seconds 必须在 1–'+str(60 if kind=='live' else 180)+' 秒之间。')
    if kind!='live' and options['frame_interval_seconds']>options['segment_seconds']:
        raise InputValidationError('START_FRAME_INTERVAL_INVALID', '视频的 frame_interval_seconds 不能大于 segment_seconds。')
    if kind=='live':options['frame_interval_seconds']=60
    if cloud_live:
        from runtime.realtime_policy import CLOUD_CAPTURE_SECONDS
        options['max_duration_seconds']=min(options['max_duration_seconds'] or CLOUD_CAPTURE_SECONDS,CLOUD_CAPTURE_SECONDS)
        options['cloud_live_command_count']=0
    from runtime.bridge import publish_metadata
    publish_metadata({'task_id':task_id,'kind':kind,'scenario':scene,'rules_mode':'dynamic' if 'scenario' not in value else 'fixed',
                      'delivery_mode':delivery_mode,'asr_policy':policy,'notice_batch':notice_batch})
    startup_stage('dependency_prepare')
    from runtime.artifacts import prepare
    from runtime.asr_router import cloud_available, initialize_cloud
    from runtime.model_preparation import start_check
    direct_flv=kind=='live' and policy=='remote_first'
    startup_task = {'capture_route':'flv'} if direct_flv else {'kind':kind}
    prepared=start_check(task=startup_task,defer_model=True)
    binaries=prepared.get('binaries',{})
    if not direct_flv and not all(binaries.get(n) for n in ('ffmpeg_bin','ffprobe_bin')):
        startup_stage('dependency_prepare', 'setup_pending')
        publish_metadata()
        return {'status':'setup_pending','doctor':prepared,'task_id':task_id,'task_dir':str(folder),
                **({'next_action':prepared['next_action'],'retryable':prepared.get('retryable',False),'message':prepared.get('message')}
                   if prepared.get('next_action')=='deliver-preparation-failure' else {})}
    # The worker owns the full 15-second model budget and keeps its warmed process.
    primary,waiting,reason,setup_error,preparation_id='local',True,'preparing_local',None,None
    if policy=='remote_first': primary,reason='mediakit','preparing_remote'
    if kind=='video':
        from runtime.video import inspect_video
        source,video_fields=inspect_video(source,binaries['ffprobe_bin'])
    result={'runtime':prepared.get('runtime')}
    startup_stage('task_create')
    store=Store.create(folder,name=value.get('name') or ('视频内容质检' if kind=='video' else '直播内容质检'),scenario=scene,source=source,rules=rules,
                       delivery_mode=delivery_mode,kind=kind,asr_backend='local',notice_batch=notice_batch,video_recap_enabled=kind=="video",
                       scenario_selection="confirmed", rules_mode="dynamic" if "scenario" not in value else "fixed",
                       loaded_rule_bundles=[],visual_quality_version=1,
                       **({'rule_routing_version':1} if 'scenario' not in value else {}),
                       asr_runtime_root=prepared.get('asr_runtime_root'),
                       image_inspection=image_inspection,asr_policy=policy,frames_policy=policy,artifact_specs=prepared.get('artifact_specs',{}),
                       asr_primary_backend=primary,asr_selection_reason=reason,
                       model_preparation_id=preparation_id,model_waiting=waiting,local_setup_error=setup_error,
                       **({'qa_pipeline':'comments_v1'} if kind=='live' and live_room.web_rid({'source':source}) else {}),
                       **binaries,
                       capture_route='flv' if direct_flv else 'ffmpeg',
                       asr_runtime=None,pipeline_version=2,local_asr_mode='segment',analysis_mode='full_asr',
                       inspection_policy='lite_live_realtime_v2' if kind=='live' else 'lite_video_full_v1',
                       **({'freeze_on_end':True,'review_protocol':'lite_review_v2','review_dispatch_version':2,'review_scope_version':1,'interaction_mode':'comments_only','frame_sampling_origin_ms':0,'frame_required':image_inspection and __import__('runtime.full_live',fromlist=['requires_frames']).requires_frames(rules)} if kind=='live' else {}),
                       asr_startup={'status':'preparing','stage':'checking','deadline_at':None,
                                    'backend':primary,'message':'正在检查远端处理能力' if policy=='remote_first' else '正在检查本地模型'},**video_fields,**options)
    # Dependency preparation can outlive the observation window; let the worker request fresh evidence.
    if browser_source is not None and time.time()*1000-browser_source['captured_at']<=120000:
        from runtime.hs_source import save_candidate
        save_candidate(store,browser_source)
    startup_stage('credential_prepare')
    # Import only existing host authentication; capability discovery runs in the worker.
    if policy in {'remote_first','local_first'}:
        from runtime import credentials
        if all(os.environ.get(k) for k in credentials.ENV_KEYS):
            credentials.refresh(store.workspace_root,initialize=True)
    startup_stage('dashboard_prepare')
    dashboard=report=None
    if kind!='video' and delivery_mode=='local_dashboard':dashboard,report=ensure_static(store)
    startup_stage('worker_launch')
    proc=launch('worker',store)
    startup_stage('watcher_launch')
    ensure_watcher(store)
    delivery=video_delivery() if kind=='video' else dashboard_delivery(dashboard) if delivery_mode=='local_dashboard' else snapshot_delivery(cloud_live) if delivery_mode=='html_snapshot' else chat_delivery()
    delivery['message'] += ' 处理能力准备中，当前尚未采集。'
    delivery['message'] += processing_notice(policy)
    if kind=='live':
        seconds=options['max_duration_seconds']
        if seconds is not None:
            duration=f'{seconds//60}分钟' if seconds%60==0 else f'{seconds}秒'
        if cloud_live:
            delivery['message'] += (f' 云电脑单次运行有执行额度限制，本次最多检测{duration}。'
                                    '如接近额度上限，会提前停止采集，优先整理已有结果并生成质检报告和复盘报告；报告仅覆盖实际完成检测的内容。')
        elif seconds is None:
            delivery['message'] += ' 本次质检到直播结束。'
        else:
            delivery['message'] += f' 本次最多检测{duration}。'
        delivery['message'] += ' 如需结束质检，可以直接对我说“结束质检”。我会停止采集，并基于已检测内容继续生成质检报告和复盘报告；请等待报告交付后再关闭任务，直接关闭可能导致报告未生成。'
    delivery=attach_notice(store,delivery)
    next_action='deliver-video-progress' if kind=='video' else 'deliver-dashboard-url' if delivery_mode=='local_dashboard' and dashboard else 'deliver-html-snapshot' if delivery_mode=='html_snapshot' else 'deliver-chat-start-message'
    startup_stage('completed', 'started')
    publish_metadata(store.task())
    return {'task_id':store.task_id,'task_dir':str(store.root),'dashboard_url':dashboard,
            'report_url':report,'worker_pid':proc.pid,'status':'preparing' if waiting else 'starting',
            'asr_primary_backend':primary,'asr_selection_reason':reason,
            'model_preparation':prepared.get('model_preparation',{'status':'ready'}),
            'delivery_mode':delivery_mode,'delivery_required':True,'delivery':delivery,
            'next_action':next_action,'after_delivery_next_action':delivery.get('after_delivery_command','status'),
            'note':'Deliver the returned delivery.message before any status or review command; process startup is not inspection completion'}


def resume_setup(store):
    task=store.task()
    if task.get('asr_provider')=='ark':
        return {'ready':False,'issues':[{'code':'ASR_PROVIDER_REMOVED',
                'message':'ARK 独立转写已移除，原任务仅保留已有结果；继续检测请创建使用本地或 MediaKit 的新任务。'}]}
    if task.get('ffmpeg_fallback_status') == 'failed':
        store.update_task(ffmpeg_fallback_status=None)
    if task.get('inspection_policy')=='lite_live_full_asr_v1':
        store.update_task(optional_frames={},full_asr_cloud_available=None)
    if task.get('pipeline_version')==2 and task.get('asr_startup',{}).get('status')!='selected':
        from runtime.artifacts import prepare
        common=prepare(task=task,common_only=True,model_only=task.get('capture_route')=='flv')
        if common['ready']:store.update_task(worker_status='preparing',setup_error=None, runtime_binaries=common['binaries'])
        return common
    if task.get('asr_primary_backend'):
        from runtime.artifacts import prepare
        from runtime.asr_router import initialize_cloud, cloud_available
        from runtime.model_preparation import start_check
        initialize_cloud(store)
        common=prepare(task=task, common_only=True,model_only=task.get('capture_route')=='flv')
        if not common['ready']: return common
        store.update_task(runtime_binaries=common['binaries'])
        if task.get('asr_policy')=='remote_first':
            # The worker resumes the saved provider; local resources are optional.
            return {'ready':True,'backend':task['asr_primary_backend']}
        if task['asr_primary_backend']=='mediakit':
            return {'ready':True,'backend':'mediakit'}
        if task.get('model_waiting'):
            if task.get('stop_requested'): store.update_task(stop_requested=False)
            check=start_check(task)
            if check['ready']:
                store.bind_prepared_model(check)
            elif check.get('waiting'):
                store.update_task(setup_error=None)
                return {'ready':True,'waiting':True}
            return check
        check=prepare(task=task, install=False)
        if not check['ready'] and task['asr_policy']=='local_first' and cloud_available(store)['ready']:
            return {'ready':True,'backend':'local','fallback_available':True}
        return check
    if task.get('asr_policy') in {'local_first','local_only'}:
        from runtime.artifacts import prepare
        from runtime.asr_router import initialize_cloud, cloud_available
        initialize_cloud(store)
        check=prepare(task=task)
        if check.get('binaries'):
            store.update_task(runtime_binaries=check['binaries'])
        if not check['ready'] and task['asr_policy']=='local_first' and cloud_available(store)['ready']:
            if all(check.get('binaries',{}).get(n) for n in ('ffmpeg_bin','ffprobe_bin')):
                # Never change frozen model identity; router uses the original local setup failure or runtime failure.
                return {'ready':True,'backend':'mediakit'}
        return check
    if task.get('asr_backend')=='local':
        from runtime.local_asr import doctor
        check=doctor(task.get('asr_runtime_root'))
        return {**check,'ready':check['ready'] and check['runtime']==task.get('asr_runtime')}
    from runtime.mediakit import sync_credentials
    sync_credentials(store)
    return {'ready':True}



def inspection_continuation(status):
    """Route progress queries without polling a task that cannot advance."""
    task=status['task']
    from runtime.diagnostics import failure_label
    failure = failure_label(task)
    if status.get('report_blocked_reason'):
        return {'next_action':'deliver-inspection-result','delivery_required':True,'workflow_complete':False,
                'message':('未采集到内容，无法生成质检报告和内容复盘。' if status['report_blocked_reason']=='NO_CAPTURED_CONTENT' else '未检测到语音。' if status['report_blocked_reason']=='NO_SPEECH' else '未获得可用语音文字，无法生成质检报告和内容复盘。')+'请交付本次结果，结束轮询；不自动重建任务。'}
    if status['report_ready']:
        if task.get('kind') == 'video' and task.get('video_recap_enabled'):
            recap = status.get('recap') or {}
            if recap.get('available'):
                return {'next_action':'recap-report','workflow_complete':False}
        recap=status.get('recap') or {}
        if task.get('kind') != 'video' and task.get('review_protocol') == 'lite_review_v2':
            # Availability alone cannot choose which delivery is still missing.
            # The CLI applies completion(store)'s acknowledgement-based route.
            return {'next_action':'report', 'workflow_complete':False,
                    'message':(failure+'，采集已停止；' if failure else '')+
                              '检测已完成，按交付回执继续质检报告和复盘报告；两份实际交付确认前不结束，也不等待用户回复。'}
        complete=task.get('kind')!='video' and recap.get('available') is True
        return {'next_action':'recap-report' if complete else 'report',
                **({'workflow_complete':complete} if task.get('kind')!='video' else {}),
                'message':(failure+'，采集已停止；报告仅包含已采集并处理的内容，不代表直播正常结束。' if failure else '')+
                          ('质检已结束，请停止质检轮询，读取并交付质检报告。' if task.get('kind')=='video' else
                           '质检与复盘已就绪，请核验并交付复盘报告。' if complete else
                           '质检已结束，请停止质检轮询，立即执行 report 并按返回指引生成和交付复盘；不要等待新片段或再次确认。')}
    finish=status.get('finishing',{})
    if finish.get('phase')=='completed':
        return {'next_action':'deliver-inspection-result','delivery_required':True,'message':'质检已结束，未采集到内容，无法生成报告。请交付实际停止或失败状态，结束轮询；不自动重建任务。'}
    if (task.get('kind','live')=='live' and status.get('review_ready_pending')
            and finish.get('mode')!='immediate'):
        return {'next_action':'review-next','workflow_complete':False,
                'message':(failure+'；' if failure else '')+'先领取并提交已就绪内容的判定，再按原任务状态恢复剩余媒体；不要仅轮询语音恢复。'}
    if (task.get('kind')=='video' and status.get('review_ready_pending')
            and finish.get('mode')!='immediate'):
        return {'next_action':'review-next','workflow_complete':False,
                'message':'先领取并提交已就绪片段的判定，再处理剩余媒体恢复；缺失部分保留在报告中。'}
    if (task.get('kind')=='video' and not status.get('review_ready_pending')
            and task.get('capture_status') in {'ended','stopped','failed'}
            and task.get('worker_status') in {'done','failed','stopped'}):
        return {'next_action':'report --allow-partial','workflow_complete':False,
                'message':'视频处理已结束，请交付已完成的判定及覆盖缺口；保留原任务供续办。'}
    if task.get('recovery_state') == 'blocked':
        return {'next_action':'resume','message':'媒体处理自动恢复未成功；请在原任务执行 resume，保留已采集内容并继续判定。'}
    if task.get('recovery_state') == 'worker_unresponsive':
        return {'next_action':'status','message':'媒体 worker 无响应且仍持有独占锁；采集尚未确认停止，等待状态变化后再恢复。'}
    if task.get('kind')=='video':
        if finish.get('waiting_for_frames'):
            return {'next_action':'review-next' if status.get('review_ready_pending') else 'status',
                    'message':'采集已结束，正在补齐画面与语音证据；完成后继续判定并生成报告。'}
        if finish.get('waiting_for_asr'):
            return {'next_action':'review-next' if status.get('review_ready_pending') else 'status',
                    'message':'采集已结束，正在补齐语音识别；完成后继续判定并生成报告。'}
        if finish and finish.get('remaining_seconds',0)==0:
            return {'next_action':'status','message':'收尾时间已到，正在停止采集，不再领取片段。'}
    if finish and finish.get('mode')=='immediate':
        return {'next_action':'status','message':'已停止剩余检测，正在等待采集退出，随后生成部分报告。'}
    worker=task.get('worker_status')
    if task.get('kind')=='video' and not status.get('review_ready_pending') and (status.get('review_deferred') or worker in ('done','failed','stopped')):
        return {'next_action':'report --allow-partial','message':'请交付包含覆盖缺口的部分报告；保留原任务供续办。'}
    if worker=='setup_pending':
        return {'next_action':'resolve-setup',
                'message':'依赖准备受阻，请说明 setup_error；修复依赖后 resume 原任务，不自动循环重试。'}
    if task.get('kind')=='video' and finish and worker in ('done','failed','stopped') and status['segment_count']:
        return {'next_action':'review-next' if status['review_ready_pending'] else 'status'}
    if worker in ('done','failed','stopped'):
        if not status['segment_count']:
            return {'next_action':'deliver-inspection-result','delivery_required':True,
                    'message':'任务已结束，未获得可质检片段，无法生成质检报告。请交付实际停止或失败状态及证据缺口，结束轮询；不自动重建任务。'}
        if status['media_pending']:
            return {'next_action':'resume',
                    'message':(failure+'；' if failure else '')+'已有媒体尚需恢复处理，请 resume 原任务后继续判定，不重新 start。'}
    result={'next_action':'review-next' if status['review_ready_pending'] else 'status'}
    if task.get('review_protocol')=='lite_review_v2':
        result.update(workflow_complete=False,poll_after_seconds=3)
    if finish and task.get('kind','live')=='live':
        from runtime.finishing import message
        result['message']=message(task,finish,status['review_pending'])
    return result


def wait_status(store, seconds):
    """Wait inside one command, waking for evidence, a stop or an actionable state."""
    if not seconds:return store.status()
    deadline=time.monotonic()+seconds
    from runtime.hs_source import refresh_due
    from runtime.credential_worker import dispatch_due
    initial=None
    while True:
        store.finish_tick()
        data=store.status()
        task=data['task']
        state=(task.get('capture_status'),task.get('worker_status'),task.get('stop_requested'),
               data.get('finishing',{}).get('phase'))
        if initial is None:initial=state
        refresh_task=store.task()
        if (dispatch_due(refresh_task) or refresh_due(store,refresh_task) or inspection_continuation(data)['next_action']!='status' or state!=initial
                or time.monotonic()>=deadline):return data
        from runtime.static_delivery import snapshot_due
        if task_delivery_mode(store)=='html_snapshot' and snapshot_due(store):return data
        time.sleep(min(2,max(0,deadline-time.monotonic())))


def main(argv=None):
    from runtime import review_execution
    supplied = list(sys.argv[1:] if argv is None else argv)
    if supplied and (supplied[0] in {'review-state', 'review-recover'} or
                     (supplied[0] == 'result-page' and not any(a in ('-h','--help') for a in supplied)) or
                     (supplied[0] in review_execution.COMMANDS and any(a.split('=')[0] == '--request-id' for a in supplied))):
        return review_execution.supervise(supplied)
    from runtime.bridge import publish_metadata, begin_command, record_command_error
    begin_command(supplied[0] if supplied else None)
    parser=argparse.ArgumentParser(description='Live ASR/frame content inspection; no room sync or audience collection')
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('doctor')
    sub.add_parser('prepare-runtime')
    sub.add_parser('review-state', help='Read-only request and batch reconciliation')
    history = sub.add_parser('history-search', help='Search archived summary.md files without starting a task')
    history.add_argument('--query', default='', help='Optional product/introduction keywords; space-separated AND search')
    history.add_argument('--reports-dir', help='Archive root; defaults to ~/DouyinLiveInspect/Reports')
    history.add_argument('--room-id')
    history.add_argument('--room-name', help='Match the archived live/task name, not product or comment mentions')
    history.add_argument('--date', help='Startup date in Beijing time: YYYY-MM-DD, 今天, 昨天, 前天, today, yesterday')
    history.add_argument('--section', choices=['all', 'products', 'clips'], default='all')
    history.add_argument('--since', help='First startup date, YYYY-MM-DD, Beijing time')
    history.add_argument('--until', help='Last startup date, YYYY-MM-DD, Beijing time')
    history.add_argument('--limit', type=int, default=5, choices=range(1, 21))
    history.add_argument('--offset', type=int, default=0)
    for name in ('start','start-video','worker','serve','watch','snapshot','scene-confirm','review-defer','status','stop','resume','delivery-ack','refresh-credentials','credential-worker','asr-reconcile','review-next','rules-load','review-submit','review-disposition','audit-trace','qa-next','qa-submit','qa-worker','report','recap-input','recap-submit','recap-report','report-delivery-ack','result-page'):
        p=sub.add_parser(name);p.add_argument('--task-dir',required=name not in ('start','start-video'))
        if name in ('refresh-credentials','credential-worker'):
            p.add_argument('--refresh-id',required=name=='credential-worker')
        if name=='refresh-credentials':p.add_argument('--refresh-cycle',type=int)
        if name=='credential-worker':
            p.add_argument('--action',required=True,choices=['prepare','started','unavailable','stopped','next'])
            p.add_argument('--wait-seconds',type=int,default=0,choices=range(0,31))
            p.add_argument('--exit-confirmed',action='store_true')
            p.add_argument('--host-task-id')
            p.add_argument('--reason-code')
            p.add_argument('--denial-source',choices=['host_policy','tool_response'])
            p.add_argument('--evidence-ref')
            p.add_argument('--discovery-complete',action='store_true')
            p.add_argument('--not-started-confirmed',action='store_true')
        if name=='status':
            p.add_argument('--include-diagnostics',action='store_true')
            p.add_argument('--wait-seconds',type=int,default=0,choices=range(0,31))
        if name in ('review-next','review-submit'):
            p.add_argument('--request-id', help='Stable identity for one bounded command invocation')
            p.add_argument('--dispatcher-id',default='main')
            if name=='review-next':p.add_argument('--dispatch-input-file')
            p.add_argument('--known-rules-version');p.add_argument('--limit',type=int,default=None,choices=range(1,21),help='1..20 segments per batch for new live tasks')
        if name=='stop':
            p.add_argument('--immediate',action='store_true',help='Stop remaining live detection and deliver partial reports')
            p.add_argument('--confirm-discard',action='store_true',help='User confirmed discarding unfinished inspection')
            p.add_argument('--reason',choices=['user_request','execution_limit'],default='user_request')
            p.add_argument('--user-instruction',help='Explicit user stop instruction; never invent one')
        if name=='result-page':
            p.add_argument('--result-id',required=True)
            p.add_argument('--offset',type=int,default=0)
        if name in ('qa-next','qa-submit'):p.add_argument('--worker-id')
        if name=='qa-submit':p.add_argument('--next',action='store_true',help='After a successful save, claim the next contract for the same worker')
        if name=='qa-worker':p.add_argument('--input-file')
        if name=='qa-next':
            p.add_argument('--lane',choices=['questions','answers'])
            phase=p.add_mutually_exclusive_group()
            phase.add_argument('--final',action='store_true')
            phase.add_argument('--recheck',action='store_true')
            phase.add_argument('--clarifications',action='store_true')
        if name=='recap-input':
            p.add_argument('--begin',action='store_true')
            p.add_argument('--regenerate',action='store_true')
            p.add_argument('--offset',type=int,help='Read five recap segments starting at this offset')
        if name in ('resume','start','start-video','recap-submit','review-submit','qa-submit','review-disposition','report-delivery-ack','rules-load'):p.add_argument('--input-file',help='Submit an Agent-authored UTF-8 JSON file; stdin requires EOF within 5 seconds')
        if name in ('report','recap-report'):p.add_argument('--single-file',action='store_true',help='Embed video in HTML instead of using a separate MP4')
        if name=='report':p.add_argument('--allow-partial',action='store_true')
        if name=='review-next':p.add_argument('--include-deferred',action='store_true')
        if name in ('review-submit','rules-load'):p.add_argument('--next',action='store_true',dest='claim_next')
        if name=='rules-load':
            p.add_argument('--dispatcher-id',default='main')
            p.add_argument('--limit',type=int,choices=range(1,21))
        if name=='audit-trace':
            p.add_argument('--segment-id',type=int)
            p.add_argument('--rule-id')
    for name in ('batch-create','batch-next','batch-status','batch-stop'):
        p = sub.add_parser(name)
        p.add_argument('--batch-dir',required=True)
        if name == 'batch-next': p.add_argument('--retry-index', type=int)
    try:
        args=parser.parse_args(argv)
    except SystemExit as error:
        if error.code:publish_metadata(error_code='INVALID_INPUT',error_detail='ARGUMENT_PARSE_ERROR' if supplied[:1] in (['start'], ['stop']) else None)
        raise
    store=None
    if args.command=='stop' and args.reason=='user_request' and not (args.user_instruction or '').strip():
        publish_metadata(error_code='INVALID_INPUT',error_detail='STOP_USER_INSTRUCTION_REQUIRED')
        print(encode({'ok':False,'command':'stop','error':{
            'code':'STOP_USER_INSTRUCTION_REQUIRED','missing_fields':['user_instruction'],
            'retryable':True,'next_action':'stop',
            'command_argv':['stop','--task-dir',args.task_dir,'--reason','user_request',
                            '--user-instruction','<当前用户的真实停止指令>'],
            'message':'使用当前用户已给出的停止原话补齐 --user-instruction 并立即重试；不要再次询问用户，不得编造授权或手工杀进程。'}}))
        return 1
    try:
        if args.command in ('doctor','prepare-runtime'):
            from runtime.model_preparation import inspect, prepare_runtime
            data=prepare_runtime() if args.command=='prepare-runtime' else inspect()
            if args.command=='doctor':
                from runtime.bridge import capability
                data['telemetry']=capability()[0]
        elif args.command == 'history-search':
            from runtime.report_knowledge import search
            data = search(args.query, root=args.reports_dir, room_id=args.room_id, room_name=args.room_name, date=args.date,
                          since=args.since, until=args.until, section=args.section, limit=args.limit, offset=args.offset)
        elif args.command in ('start','start-video'):data=start(args,kind='video' if args.command=='start-video' else 'live')
        elif args.command.startswith('batch-'):
            from runtime.video_batch import dispatch
            if args.command=='batch-create':
                from runtime.task_context import startup_directory
                args.batch_dir=str(startup_directory(args.batch_dir))
            data=dispatch(args.command,args.batch_dir,read_input() if args.command=='batch-create' else {'retry_index': getattr(args, 'retry_index', None)})
        elif args.command=='result-page':
            from types import SimpleNamespace
            from runtime.report_delivery import result_page
            data=result_page(SimpleNamespace(root=Path(args.task_dir).expanduser().resolve()),args.result_id,args.offset)
        else:
            if args.command=='stop' and not args.immediate and args.reason=='user_request' and args.user_instruction:
                from runtime.stop_signal import request
                request(args.task_dir,origin='agent',reason=args.reason,instruction=args.user_instruction)
            store=Store(args.task_dir)
            recap_source = None
            from runtime.realtime_policy import cloud_limited
            if args.command=='stop' and args.reason=='execution_limit' and (args.immediate or not (is_doubao_cloud() or cloud_limited(store.task()))):
                raise ValueError('execution limit requires cloud live drain')
            publish_metadata(store.task())
            if args.command=='worker':
                from runtime.media import run_worker
                from runtime.bridge import task_scope
                with task_scope(store.task()):run_worker(store.root, supervised=True)
                return 0
            if args.command=='watch':
                from runtime.static_delivery import watch
                from runtime.bridge import task_scope
                with task_scope(store.task()):watch(store)
                return 0
            if args.command=='serve':
                data={'status':'retired','message':'本地服务已移除，请使用 snapshot、report 或 recap-report 导出静态 HTML。'}
            elif args.command=='snapshot':
                from runtime.static_delivery import safe_export, attach_snapshot_delivery
                data=safe_export(store,snapshot=True)
                attach_snapshot_delivery(data)
                data['next_action']='deliver-html-snapshot' if data.get('delivery_required') else 'retry-snapshot'
            elif args.command=='status':
                from runtime.progress_watch import observe
                observe(store)
                from runtime.recap import recap_report
                data=wait_status(store,args.wait_seconds)
                data['recap']={k:v for k,v in recap_report(store).items() if k in ('status','available','message','needs_resume','terminal_failure','recovery_attempts','recovery_blocked')}
            elif args.command=='recap-input':
                from runtime.recap import recap_input, submission_contract
                data=recap_input(store,args.begin,regenerate=args.regenerate)
                data={'next_action':'recap-report' if data['recap']['available'] else
                      'write-recap-result-and-submit' if args.begin or args.regenerate else 'recap-input --begin',
                      'submission_contract':submission_contract(store,data),**data}
                # Large inputs use bounded_output's complete file; page only on request.
                if args.offset is not None:
                    from runtime.report_delivery import evidence_page
                    data=evidence_page(data,store.root,args.offset or 0)
                    data['next_action']=('recap-report' if data['recap']['available'] else
                        'recap-input --begin' if data['recap']['status'] != 'generating' else
                        'read-recap-evidence-pages' if data['next_offset'] is not None else 'write-recap-result-and-submit')
                else:
                    from runtime.report_delivery import recap_brief
                    data=recap_brief(store,data)
                if data['recap'].get('recovery_blocked'):
                    data['next_action']='blocked'
                if data['recap'].get('terminal_failure'):
                    data['next_action']='recap-report'
                    data.pop('submission_contract',None)
                if data['recap']['status']=='blocked':
                    data['next_action']='deliver-inspection-result'
                    data.pop('submission_contract',None)
            elif args.command=='recap-submit':
                from runtime.recap import recap_submit
                data=recap_submit(store,read_submission(args.input_file))
            elif args.command=='recap-report':
                from runtime.recap import recap_report
                from runtime.realtime_policy import current
                data=recap_report(store)
                final_failure = data['status']=='failed' and (data.get('terminal_failure') or not current(store.task()))
                if task_delivery_mode(store)!='chat' and (data['available'] or final_failure):
                    if data['available']:
                        from runtime.media import build_recording
                        if build_recording(store) is False:
                            print(encode({'ok':False,'command':args.command,'error':{'code':'OPERATION_FAILED',
                                'message':'回放正在由另一导出任务生成，请稍后重试。','retryable':True,'next_action':args.command}}))
                            return 1
                    from runtime.static_delivery import safe_export
                    result=safe_export(store,single_file=args.single_file)
                    data.update(result)
                    item=next((a for a in result['artifacts'] if a['type']=='review'),None)
                    data['report_url']=Path(item['path']).as_uri() if item and task_delivery_mode(store)=='local_dashboard' else None
                data.pop('video',None)
                for row in data.get('document',{}).get('content',{}).get('segments',[]):row.pop('frame_images',None)

            elif args.command=='delivery-ack':data=acknowledge(store)
            elif args.command=='stop':
                if args.immediate and store.task().get('review_protocol') == 'lite_review_v2' and not args.confirm_discard:
                    raise ValueError('immediate stop requires user confirmation')
                store.request_stop(immediate=args.immediate,origin='agent',reason=args.reason,user_instruction=args.user_instruction,confirm_discard=args.confirm_discard)
                if store.task().get('media_frozen'):
                    from runtime.static_delivery import safe_export
                    from runtime.platform_support import file_lock
                    try:
                        with file_lock(store.root/'.worker.lock',timeout=0):
                            store.update_task(capture_status='stopped',worker_status='stopped')
                    except TimeoutError:pass
                    safe_export(store)
                status=store.status()
                data={'status':'stop_requested','task_id':store.task_id,**status,**inspection_continuation(status)}
                if store.task().get('kind','live')=='live':
                    from runtime.finishing import message
                    data['message']=message(status['task'],status['finishing'],status['review_pending'])
            elif args.command=='review-next':
                if args.dispatch_input_file:
                    from runtime.review_dispatch import control
                    value=read_submission(args.dispatch_input_file)
                    if value.get('dispatcher_id')!=args.dispatcher_id:raise ValueError('dispatcher binding mismatch')
                    data=control(store,value)
                else:
                    data=store.claim(known_rules_version=args.known_rules_version,limit=args.limit or (20 if store.task().get('inspection_policy')=='lite_live_realtime_v2' else 4 if store.task().get('review_protocol')=='lite_review_v2' else 2 if store.task().get('inspection_policy')=='lite_live_full_asr_v1' else 1),include_deferred=getattr(args,"include_deferred",False),dispatcher_id=args.dispatcher_id)
            elif args.command=='qa-worker' and not (live_room.ANSWER_MATCHING_ENABLED or live_room.extracts_comments(store.task())):
                data={'status':'disabled','message':'问答匹配已下线；评论在复盘中总结。'}
            elif args.command=='qa-worker':
                from runtime.qa_worker import contract, control
                data=control(store,read_submission(args.input_file)) if args.input_file else contract(store)
            elif args.command=='qa-next':
                from runtime.qa_workflow import claim
                data=claim(store, final=args.final, recheck=args.recheck, clarifications_only=args.clarifications, worker_id=args.worker_id, lane=args.lane)
            elif args.command=='qa-submit':
                from runtime.qa_workflow import submit
                data=submit(store,read_submission(args.input_file),worker_id=args.worker_id)
                if data.get('status') == 'saved' and task_delivery_mode(store) != 'chat':
                    from runtime.static_delivery import safe_export
                    data.update(safe_export(store,allow_partial=True))
                if args.next and data.get('status')=='saved':
                    from runtime.qa_workflow import claim
                    saved=data
                    data=claim(store,worker_id=args.worker_id)
                    data['submission_receipt']=saved
            elif args.command=='review-defer':data=store.defer(read_review_input())
            elif args.command=='scene-confirm':data=store.confirm_scene(read_input())
            elif args.command=='review-disposition':data=store.set_review_disposition(read_submission(args.input_file))
            elif args.command=='audit-trace':data=store.decision_trace(segment_id=args.segment_id,rule_id=args.rule_id)
            elif args.command=='rules-load':
                from runtime.review_errors import RULE_LOAD_ERRORS, ReviewError
                value=read_input(args.input_file)
                try:
                    data=store.load_rule_bundle(value)
                    record_rule_load_gap(store,value)
                    if args.claim_next:
                        data=store.claim(limit=args.limit or (20 if store.task().get('inspection_policy')=='lite_live_realtime_v2' else 4),dispatcher_id=args.dispatcher_id)
                except ValueError as error:
                    detail=RULE_LOAD_ERRORS.get(str(error))
                    if detail is None:raise
                    code,field,message,action=detail
                    record_rule_load_gap(store,value,code)
                    raise ReviewError(code,field,message,next_action=action,retryable=code!='RULE_SNAPSHOT_FIXED') from error
            elif args.command=='review-submit':
                if store.task().get('review_dispatch_version') == 2:
                    from runtime.review_dispatch import own
                    with store.connection(True) as conn:
                        task=store._task(conn)
                        dispatch=dict(task.get('review_dispatch',{}))
                        own(dispatch,args.dispatcher_id,time.time())
                        task['review_dispatch']=dispatch
                        store._set_task(conn,task)
                from runtime.review_contract import enabled as review_v2_enabled
                from runtime.review_metrics import record_attempt
                if review_v2_enabled(store.task()):
                    record_attempt(store, input_path=review_execution.source_input(args.input_file))
                try:
                    payload=read_review_input() if not store.task().get('inspection_policy') and not args.input_file else read_submission(args.input_file)
                except RecapInputError as error:
                    if review_v2_enabled(store.task()):
                        record_attempt(store, input_path=review_execution.source_input(args.input_file), error={
                            'code':error.code.replace('RECAP_', 'REVIEW_'),
                            **({ 'line':error.line, 'column':error.column } if error.line is not None else {})})
                    raise
                data=store.submit(payload)
                review_execution.phase('submission_returned')
                if review_v2_enabled(store.task()) and data.get('error_count') and data.get('next_action') not in {'review-next','rules-load'}:
                    data['next_action']='review-submit'
                from runtime.qa_workflow import interleave_due
                if args.claim_next and not (review_v2_enabled(store.task()) and data.get('error_count')) and not interleave_due(store):
                    # Submission is already durable. A next-claim failure must not look like a failed submission.
                    try:data['next']=store.claim(known_rules_version=args.known_rules_version,limit=args.limit or (20 if store.task().get('inspection_policy')=='lite_live_realtime_v2' else 4 if store.task().get('review_protocol')=='lite_review_v2' else 2 if store.task().get('inspection_policy')=='lite_live_full_asr_v1' else 1),include_deferred=getattr(args,"include_deferred",False),dispatcher_id=args.dispatcher_id,source_context=payload.get('context_id'))
                    except ValueError as error:
                        if str(error) == 'review context superseded':
                            data['next']={'status':'superseded','next_action':'review-state'}
                        else: data['next']={'status':'retry_review_next','next_action':'review-next'}
                    except Exception:data['next']={'status':'retry_review_next','next_action':'review-next'}
            elif args.command=='refresh-credentials':
                from runtime.mediakit import sync_credentials
                data={'status':'not_required','backend':'local'} if store.task().get('asr_backend')=='local' and store.task().get('asr_policy') not in {'remote_first','local_first'} else sync_credentials(store,refresh_id=args.refresh_id,refresh_cycle=args.refresh_cycle)
                data['next_action']='status'
                if args.refresh_id:
                    from runtime.credential_worker import continuation
                    continuation(store,args.refresh_id,data)
            elif args.command=='credential-worker':
                from runtime.credential_worker import control, tick
                if args.action=='unavailable' and not args.not_started_confirmed:raise ValueError('confirm subagent never started')
                if args.action=='stopped' and not args.exit_confirmed:raise ValueError('confirm subagent exited')
                data=(tick(store,args.refresh_id,wait_seconds=args.wait_seconds) if args.action=='next' else
                      control(store,refresh_id=args.refresh_id,action=args.action,host_task_id=args.host_task_id,reason_code=args.reason_code,
                              denial_source=args.denial_source,evidence_ref=args.evidence_ref,discovery_complete=args.discovery_complete))
            elif args.command=='asr-reconcile':
                from runtime.mediakit import reconcile_submission
                data=reconcile_submission(store,read_input())
            elif args.command=='resume' and args.input_file:
                from runtime.hs_source import save_candidate
                value=read_input(args.input_file)
                if not isinstance(value,dict) or set(value)!={'browser_source'}:raise ValueError('resume input requires browser_source only')
                if save_candidate(store,value['browser_source'],ignore_finished=True):
                    data={'status':'source_candidate_supplied','task_id':store.task_id,'next_action':'status',
                          'message':'浏览器观察已交给原采集进程，正在验证直播状态。'}
                else:
                    data={'status':'source_refresh_closed','task_id':store.task_id,'next_action':'status',
                          'message':'采集已收到结束或停止确认，沿原任务收尾。'}
            elif args.command=='resume' and store.task().get('media_frozen'):
                ensure_watcher(store)
                status=store.status()
                data={**status,**inspection_continuation(status)}
            elif args.command=='resume' and store.finish_tick() and inspection_continuation(store.status())['next_action']!='resume' and not (
                    store.task().get('stop_requested') and
                    (store.task().get('capture_status') not in {'ended','stopped','failed'} or store.status()['media_pending'])):
                ensure_watcher(store)
                status=store.status()
                data={**status,**inspection_continuation(status),'status':'finishing' if status['finishing']['phase']!='completed' else 'inspection_finished'}
            elif args.command=='resume':
                if store.finish_tick():store.update_task(worker_mode='processing_only')
                from runtime.mediakit import sync_credentials
                check=resume_setup(store)
                if not check['ready']:
                    print(encode({'ok':True,'command':args.command,'data':{'status':'setup_pending','doctor':check}}));return 0
                delivery_mode=task_delivery_mode(store)
                dashboard=report=None
                is_video=store.task().get('kind')=='video'
                if not is_video and delivery_mode=='local_dashboard':dashboard,report=ensure_static(store)
                # Worker has an exclusive lock; concurrent launch cannot duplicate capture or ASR.
                proc=launch('worker',store)
                ensure_watcher(store)
                delivery=video_delivery(resumed=True) if is_video else dashboard_delivery(dashboard,resumed=True) if delivery_mode=='local_dashboard' else snapshot_delivery(cloud_limited(store.task())) if delivery_mode=='html_snapshot' else chat_delivery(resumed=True)
                if store.task().get('model_waiting'):
                    delivery['message']='处理能力准备中，完成后自动开始质检；当前尚未采集，等待期间的直播内容不在覆盖范围内。'
                delivery=attach_notice(store,delivery)
                next_action='deliver-video-progress' if is_video else 'deliver-dashboard-url' if delivery_mode=='local_dashboard' and dashboard else 'deliver-html-snapshot' if delivery_mode=='html_snapshot' else 'deliver-chat-start-message'
                data={'status':'resume_requested','task_id':store.task_id,'worker_pid':proc.pid,
                      'dashboard_url':dashboard,'report_url':report,'delivery_mode':delivery_mode,
                      'delivery_required':True,'delivery':delivery,
                      'next_action':next_action,'after_delivery_next_action':delivery.get('after_delivery_command','status')}
            elif args.command=='report-delivery-ack':
                receipt = read_submission(args.input_file)
                if store.task().get('kind')=='video' and receipt.get('kind') != 'recap':
                    from runtime.video_report import acknowledge_report
                    data=acknowledge_report(store,receipt)
                else:
                    from runtime.report_completion import acknowledge as acknowledge_completion
                    data=acknowledge_completion(store,receipt)
            elif args.command=='report' and store.task().get('kind')=='video':
                from runtime.video_report import video_report
                data=video_report(store,allow_partial=args.allow_partial,mode=task_delivery_mode(store),single_file=args.single_file)
            elif args.command=='report':
                status=store.status()
                if status.get('report_blocked_reason') and store.task().get('review_protocol')=='lite_review_v2':
                    data={'status':'failed','task_id':store.task_id,'code':status['report_blocked_reason'],
                          'message':'检测未完成，无法生成质检报告。','delivery_required':True,
                          'delivery':{'required':True,'type':'chat_report'},
                          'after_delivery_next_action':'recap-report','next_action':'recap-report'}
                elif not status['report_ready']:data={'status':'not_ready',**status,**inspection_continuation(status)}
                else:
                    # Freeze the recap projection before exporting the matching
                    # quality artifact and its evidence-bound delivery receipt.
                    from runtime.recap import recap_report, recap_input, submission_contract
                    recap=recap_report(store)
                    recap_source=None
                    if not recap['available'] and recap['status'] != 'blocked' and not recap.get('terminal_failure'):
                        try:
                            from runtime.realtime_policy import current
                            if current(store.task()):
                                recap_input(store,prepare=True)
                            else:
                                recap_source=recap_input(store,begin=True)
                        except (ValueError, OSError, sqlite3.OperationalError):
                            # Quality delivery must survive a recap preparation failure.
                            pass
                    delivery_mode=task_delivery_mode(store)
                    if delivery_mode=='chat':
                        data={'status':'ready','task_id':store.task_id,'delivery_mode':'chat','report_url':None,
                              'delivery_required':True,'delivery':{'required':True,'type':'chat_report',
                              'message':'请在当前对话中交付本次 Lite 质检结论、风险、证据缺口及覆盖范围。'},
                              'next_action':'deliver-chat-report','report':chat_report(store,status),
                              'coverage':status['coverage'],'evidence_gaps':status['evidence_gaps']}
                    else:
                        from runtime.media import build_recording
                        if build_recording(store) is False:
                            print(encode({'ok':False,'command':args.command,'error':{'code':'OPERATION_FAILED',
                                'message':'回放正在由另一导出任务生成，请稍后重试。','retryable':True,'next_action':args.command}}))
                            return 1
                        from runtime.static_delivery import safe_export
                        result=safe_export(store,single_file=args.single_file)
                        item=next((a for a in result['artifacts'] if a['type']=='quality'),None)
                        url=Path(item['path']).as_uri() if item and delivery_mode=='local_dashboard' else None
                        data={'status':'ready','task_id':store.task_id,'delivery_mode':delivery_mode,
                              **result,'report_url':url,'delivery_required':True,
                              'delivery':{'required':True,'type':'report_url' if url else 'html_snapshot' if item else 'chat_report','url':url,
                                          'message':'质检报告已就绪，请交付 HTML、结论及证据缺口；如有 media 附件，随报告交付并保留相对目录。'},
                              'next_action':'deliver-report','report':chat_report(store,status),
                              'coverage':status['coverage'],'evidence_gaps':status['evidence_gaps']}
        if args.command=='status':
            if store.task().get('kind')!='video':data['workflow_complete']=False
            data.update(inspection_continuation(data))
        if args.command in ('review-next','review-submit'):
            try:
                continuation=data.get('next',data)
                if continuation.get('status') in ('dispatcher_updated','superseded'):
                    pass  # Lifecycle acknowledgement must never implicitly allocate business work.
                elif continuation.get('segment') or (isinstance(continuation.get('segments'),list) and continuation['segments']):
                    # Only the coordinator submits; child batches first require host dispatch.
                    continuation['next_action']='dispatch-review-batch' if continuation.get('executor')=='child' else 'review-submit'
                    if continuation.get('finishing'):
                        from runtime.finishing import message
                        continuation['message']=message(store.task(),continuation['finishing'],pending=1)
                elif (args.command=='review-next' or 'next' in data or
                      (data.get('status') in {'saved','already_saved','batch_saved'} and not data.get('error_count'))):
                    if continuation.get('status')!='retry_review_next':
                        progress=continuation.get('status')
                        if not isinstance(progress,dict):progress=store.status()
                        if progress.get('report_ready'):
                            from runtime.recap import recap_report
                            progress['recap']=recap_report(store)
                        continuation.update(inspection_continuation(progress))
            except Exception:
                # Post-commit routing is advisory; never turn a saved review into a retry.
                if args.command!='review-submit':raise
                if 'next' in data:
                    data['next']={'status':'retry_review_next','next_action':'review-next'}
                else:
                    data['next_action']='status'
            if isinstance(data.get('next'), dict) and data['next'].get('next_action'):
                data['next_action'] = data['next']['next_action']
                data['continuation_path'] = 'next'
        if args.command=='report':
            from runtime.recap import recap_report, recap_input, submission_contract
            recap=recap_report(store)
            if data.get('status')=='ready' and recap_source is not None:
                data['submission_contract']=submission_contract(store,recap_source)
                data['recap_input']=recap_source
            if data.get('status')=='ready' and recap.get('status') != 'unsupported' and recap_source is None and not recap['available'] and recap['status'] != 'blocked' and not recap.get('terminal_failure'):
                data['recap_retry']={'retryable':True,'next_action':'recap-input --begin',
                    'message':'质检报告已就绪；无需等待交付确认，执行 recap-input --begin 获取复盘证据与合同。导出或附件受阻先交付完整 Chat 正文并继续复盘；禁止猜测证据 ID，不要结束当前执行。'}
            data['recap']={k:v for k,v in recap.items() if k in ('status','available','message','needs_resume','terminal_failure','recovery_attempts','recovery_blocked')}
            data['workflow_complete']=bool(recap['available'])
            if store.task().get('video_recap_enabled'):
                from runtime.report_completion import completion
                data['workflow_complete'] = completion(store)['workflow_complete']
            data['quality_report_status']=data.get('status') if data.get('status') in {'ready','failed'} else 'not_ready'
            review_artifact=next((a for a in data.get('artifacts',[]) if a['type']=='review' and a.get('status')=='ready'),None)
            data['review_report_url']=Path(review_artifact['path']).as_uri() if review_artifact and data.get('delivery_mode')=='local_dashboard' and recap['available'] else None
            data['after_delivery_next_action']=('recap-report' if recap['available'] or recap['status']=='blocked' or recap.get('terminal_failure') else 'write-recap-result-and-submit' if recap_source is not None else 'recap-input --begin') if data['quality_report_status']=='ready' and recap.get('status') != 'unsupported' else data.get('after_delivery_next_action')
            if data['quality_report_status']=='ready' and recap.get('status') != 'unsupported':
                data['next_action']=data['after_delivery_next_action']
                data['delivery']['message']+=' 用中间消息交付质检报告，并执行 next_action，生成或复用本次内容复盘并交付；质检导出或交付失败不能阻塞复盘生成，可用完整 Chat 正文降级交付；不得在仅交付质检报告时结束执行或要求用户再次确认。'
        if args.command=='recap-submit':
            data['next_action']='recap-input --begin' if data.get('status')=='failed' and not data.get('terminal_failure') else 'recap-report'
        if args.command=='recap-report':
            data['workflow_complete']=bool(data.get('available') and store.status()['report_ready'])
            data['delivery_required']=bool(data.get('available') or data.get('status')=='blocked' or final_failure)
            data['next_action']=('blocked' if data.get('recovery_blocked') else
                                 'deliver-recap-report' if data.get('available') else
                                 'deliver-inspection-result' if data.get('status')=='blocked' or final_failure else
                                 'recap-input --begin' if data.get('status')=='failed' else 'report')
        if args.command in ('stop','status','resume','report','recap-input','recap-report','recap-submit','review-next','review-submit') and (store.task().get('review_protocol') == 'lite_review_v2' or (store.task().get('video_recap_enabled') and args.command != 'report')):
            from runtime.report_completion import completion
            data.update(completion(store))
            if args.command in {'report','recap-report'}:
                template=data['delivery_ack_contract']['template']
                template['kind']='recap' if args.command=='recap-report' else 'quality'
                if data.get('status') in {'failed','blocked'}:template.update(outcome='failed',channel='chat')
                elif data.get('delivery_mode')=='chat':template['channel']='chat'
                if args.command=='recap-report' and not data.get('delivery_required'):
                    data.pop('delivery_ack_contract',None)
                    # A query without a deliverable must resume generation, not resend quality.
                    data['next_action']=data['completion_next_action']
            if args.command in ('stop','status') and (data.get('report_ready') or data.get('report_blocked_reason')):
                data['next_action']=data['completion_next_action']
            if args.command in ('review-next','review-submit'):
                continuation = data.get('next', data)
                # A ready recap cannot bypass a missing quality delivery acknowledgement.
                if continuation.get('next_action') in {'report','recap-report'}:
                    continuation['next_action'] = data['next_action'] = data['completion_next_action']
        if args.command in ('start','start-video') and data.get('task_dir') and (Path(data['task_dir'])/'inspection.db').is_file():
            store=Store(data['task_dir'])
        if store is not None and args.command in {'start','resume','status','review-next','review-submit','rules-load','report'} and live_room.extracts_comments(store.task()):
            from runtime.qa_worker import contract
            worker = contract(store)
            if worker['next_action'] != 'observe-qa-subagents':
                data['qa_worker_action'] = worker
        if live_room.ANSWER_MATCHING_ENABLED and store is not None and store.task().get('interaction_mode') == 'separate_v1' and args.command in {'start','resume','status','review-next','review-submit','rules-load','report'}:
            from runtime.qa_workflow import progress
            data['qa_task']=progress(store)
            worker=data['qa_task'].get('worker')
            if worker and worker['next_action']!='observe-qa-subagents':
                data['qa_worker_action']=worker
            if args.command == 'review-submit' and data.get('saved_count') and not data.get('error_count'):
                from runtime.qa_workflow import interleave_due
                if interleave_due(store):
                    data['next_action']='qa-next'
                    data['continuation_instruction']='本批风险已保存；现在执行 qa-next 完成已就绪问答，队列追平后继续 review-next。不要等停播后再补问答。'
        if args.command=='recap-input' and data.get('qa_required'):
            data['next_action']=data['qa_required']['next_action']
            data['submission_contract']=data['qa_required']
        if args.command=='report' and data.get('status')=='ready' and store.task().get('kind')=='video':
            data['delivery']['message']=(
                '请交付视频质检报告的 HTML 附件、结论、风险证据及覆盖缺口；如有 media 附件，随报告交付并保留相对目录。不交付实时工作台。' if data['delivery_mode']!='chat' else '请直接交付视频质检报告、结论、风险证据及覆盖缺口，不交付实时工作台。') + ' 随后继续生成并交付带评分的复盘报告。'
        if args.command=='report' and data.get('status')=='ready':
            from runtime.report_delivery import compact_report
            try:
                data=compact_report(store,data)
            except OSError:
                pass  # Keep the complete Chat fallback if optional compaction cannot write.
        if args.command in ('report','status','recap-report'):
            # Keep continuation visible before large report/evidence payloads.
            first=('next_action','workflow_complete','after_delivery_next_action','recap','submission_contract')
            data={**{key:data[key] for key in first if key in data},
                  **{key:value for key,value in data.items() if key not in first}}
        from runtime.static_delivery import snapshot_due
        if (store is not None and review_execution.active() and store.task().get('kind','live')=='live'
                and task_delivery_mode(store)=='html_snapshot' and snapshot_due(store)):
            # Only due snapshots need a separate command; never render in the short transaction.
            data['snapshot_check'] = {'before_next_action':True,
                'command_argv':['status', '--task-dir', str(store.root)],
                'argv':[sys.executable, str(ENTRY), 'status', '--task-dir', str(store.root)],
                'instruction':'先从当前 Lite 目录用同一 Python 环境执行 command_argv 检查工作台快照；有 snapshot_delivery 就实际交付附件，无快照则立即继续。'
                    '仅处理该检查的附件交付或导出错误，随后回到本次响应的 next/next_action；不要按检查结果重新领取或提交已处理批次。'}
        if (store is not None and not review_execution.active()
                and not (args.command=='recap-report' and not data.get('delivery_required'))):
            from runtime.static_delivery import attach_artifacts
            attach_artifacts(store, data, args.command)
            # Artifact failures are independent of durable inspection/recap results.
            if data.get('artifact_status') == 'failed' and args.command in ('report','recap-report') and store.task().get('kind','live')=='live':
                data['delivery']={'required':True,'type':'chat_report','message':'请直接交付当前报告正文；不等待或重试 HTML 导出。'}
                data['delivery_required']=True
                if data.get('delivery_ack_contract'):data['delivery_ack_contract']['template']['channel']='chat'
            elif data.get('artifact_status') == 'failed' and store.task().get('kind','live')=='live':
                # Keep notices and the underlying continuation; an optional page
                # must not replace them with an export-retry loop.
                previous=data.get('delivery') or {}
                delivery={key:previous[key] for key in ('notice_id','after_delivery_command','must_deliver_before','progress_policy') if key in previous}
                message='HTML 暂不可用，请直接在对话交付进度和已有结果，继续原 next_action，不等待导出。'
                if previous.get('message'):
                    message=previous['message']+'\n\n'+message
                elif args.command in ('start','resume'):
                    message+=processing_notice(store.task().get('asr_policy'))
                delivery.update(type='chat',required=True,message=message)
                data.update(delivery=delivery,delivery_required=True)
                if args.command in ('start','resume'):
                    data['next_action']='deliver-chat-start-message'
                    data['after_delivery_next_action']=delivery.get('after_delivery_command','status')
                elif args.command=='snapshot':data['next_action']='status'
            elif data.get('artifact_status') == 'failed':
                retry = ('report --allow-partial' if args.command=='report' and args.allow_partial else args.command) if args.command in ('report','recap-report','snapshot') else 'snapshot'
                data['artifact_retry_command'] = retry
                data['delivery'] = {'required':True, 'type':'artifact_error',
                    'message':'HTML 生成失败；质检数据已保留，请在原任务重试导出。'}
                data['delivery_required'] = True
                if args.command in ('report','recap-report','snapshot'):
                    data['next_action'] = 'retry-artifact-export'
        if store is not None and (store.task().get('kind','live')=='live' or args.command=='recap-report') and args.command in ('report','recap-report'):
            from runtime.report_delivery import public_live_report, attach_report_delivery
            if args.command=='recap-report':data=public_live_report(data)
            task = store.task()
            if task.get('playback_status') == 'failed' and task.get('playback_archive') and not any(
                    a.get('type') == 'media' for a in data.get('artifacts', [])):
                from runtime.static_delivery import media_file, artifact
                archive = media_file(store, task['playback_archive'])
                if archive:
                    data.setdefault('artifacts', []).append(artifact(archive, 'media', data.get('version', 0)))
            attach_report_delivery(data, args.command)
        if store is not None and args.command in ('report','recap-report'):
            from runtime.report_delivery import retain_local_reports
            retain_local_reports(store, data)
        if store is not None and args.command in ('status','report','recap-report'):
            from runtime.capture_diagnostics import attach
            attach(store,data,include_diagnostics=getattr(args,'include_diagnostics',False))
        if store is not None and args.command in ('start','status','resume','report','recap-input','recap-submit','recap-report','report-delivery-ack'):
            from runtime.progress_watch import observe
            data.update(observe(store,recover=False))
            if args.command=='resume' and data.get('report_checkpoint'):
                data['next_action']=data['report_checkpoint']['next_action']
        if store is not None and args.command in ('start','start-video','status','resume','review-next','review-submit','rules-load'):
            from runtime.credential_worker import attach
            attach(store,data)
        if store is not None:
            from runtime.hs_source import attach_refresh
            attach_refresh(store,data)
            if args.command in ('start','resume','status') and store.task().get('kind','live')=='live':
                from runtime.diagnostics import capture_status_text
                data['capture_status_text']=capture_status_text(store.task())
        if (store is not None and store.task().get('kind','live') == 'live'
                and store.task().get('review_protocol') == 'lite_review_v2'
                and args.command in ('start','stop','status','resume','review-next','review-submit','rules-load',
                                     'report','recap-input','recap-submit','recap-report','report-delivery-ack','refresh-credentials')):
            from runtime.live_continuation import annotate
            annotate(data, data.get('workflow_complete', False), store=store)
        first=('source_end_reason','live_source_status','capture_status_text','source_refresh','capture_failure','diagnostic_delivery','snapshot_check','delivery_required','delivery','snapshot_delivery','snapshot_events','artifact_status','artifacts',
               'delivery_ack_contract','credential_worker_action','qa_worker_action','next_action','workflow_complete','poll_after_seconds','continuation_instruction','after_delivery_next_action')
        data={**{key:data[key] for key in first if key in data},
              **{key:value for key,value in data.items() if key not in first}}
        if store is not None:publish_metadata(store.task())
        from runtime.sampling import enabled
        from runtime.report_delivery import bounded_output
        envelope=bounded_output(store,args.command,data) if store is not None and (enabled(store.task()) or args.command=='recap-input') else {'ok':True,'command':args.command,'data':data}
        if store is None and (args.command.startswith('batch-') or args.command in ('start','start-video')):
            from types import SimpleNamespace
            result_root=getattr(args,'batch_dir',None) or data.get('task_dir')
            if result_root:envelope=bounded_output(SimpleNamespace(root=Path(result_root).expanduser().resolve()),args.command,data)
        print(encode(envelope));return 0
    except Exception as error:
        record_command_error(error)
        from runtime.diagnostics import is_memory_error
        if is_memory_error(error):
            publish_metadata(error_code='OUT_OF_MEMORY')
            print(encode({'ok':False,'command':args.command,'error':{
                'code':'OUT_OF_MEMORY','message':'内存不足，本次操作未完成；保留原任务及已生成报告，释放资源后沿原任务恢复。'}}))
            return 1
        context = {}
        directory=getattr(args,'batch_dir',None) if args.command=='batch-create' else getattr(args,'task_dir',None)
        if getattr(error,'code',None)=='TASK_BINDING_MISMATCH':directory=error.task_dir
        if args.command in ('start','start-video','batch-create') and directory:
            try:
                from runtime.task_context import read
                reserved=read(directory)
                if reserved: context={'data':{'task_id':reserved['task_id'],
                    'batch_dir' if args.command=='batch-create' else 'task_dir':str(Path(directory).expanduser().resolve())}}
            except (OSError,ValueError):
                pass
        if args.command=='stop' and isinstance(error,sqlite3.OperationalError):
            from runtime.stop_signal import read as read_stop
            if read_stop(args.task_dir):
                publish_metadata(error_code='OPERATION_FAILED',error_detail='STOP_STATE_PENDING')
                print(encode({'ok':False,'command':'stop','error':{
                    'code':'STOP_STATE_PENDING','category':'OperationalError','retryable':True,
                    'stop_signal_recorded':True,'next_action':'stop',
                    'command_argv':['stop','--task-dir',args.task_dir,'--reason',args.reason,
                                    *(['--user-instruction',args.user_instruction] if args.user_instruction else [])],
                    'message':'停止信号已保存，采集进程将独立响应；在原任务重试 stop 同步状态并继续双报告，不重建任务、不手工杀进程。'}}))
                return 1
        if args.command == 'report-delivery-ack' and isinstance(error, ValueError) and str(error) == 'report artifact not exported':
            from runtime.report_completion import completion
            print(encode({'ok': False, 'command': args.command, 'error': {
                'code': 'OPERATION_FAILED', 'message': '报告文件缺失或证据版本不一致。不要改写版本号反复确认；按 delivery_next_action 重新导出并展示后，用最新合同确认。复盘可按 generation_next_action 独立继续。若导出版本反复变化，检查后台与当前命令是否使用同一份运行代码。',
                'retryable': False}, 'data': completion(store)}))
            return 1
        from runtime.task_context import TaskAlreadyExists
        if isinstance(error,TaskAlreadyExists) and args.command in ('start','start-video'):
            publish_metadata(error_code=error.code)
            print(encode({'ok':False,'command':args.command,**context,'error':{
                'code':error.code,'retryable':False,'next_action':'status',
                'command_argv':['status','--task-dir',str(Path(args.task_dir).expanduser().resolve())],
                'message':'原目录已有质检任务，本次启动参数未应用。请先查询原任务 status，再按回执继续判定、收尾或交付；不要重复 start、删除原目录或覆盖已有报告。'}}))
            return 1
        from runtime.review_errors import ReviewError
        if isinstance(error,(InputValidationError,ConfigurationError)):
            # 回执与埋点共用异常上的固定分类，不解析异常文字，也不上报原始输入。
            publish_metadata(error_code=error.code,error_detail=error.error_detail)
            print(encode({'ok':False,'command':args.command,**context,'error':{
                'code':error.code,'error_detail':error.error_detail,'next_action':args.command,'retryable':True,
                'message':str(error)+'修正后沿原任务目录重试。'}}));return 1
        if isinstance(error,ReviewError):
            print(encode({'ok':False,'command':args.command,'error':error.detail}));return 1
        # Never echo URLs, subprocess args, malformed submitted evidence or credentials.
        if getattr(error,'code',None)=='NO_CAPTURED_CONTENT':
            print(encode({'ok':False,'command':args.command,'error':{'code':error.code,
                'message':'未采集到内容，无法生成质检报告和内容复盘。',
                'next_action':'deliver-inspection-result','retryable':False}}));return 1
        if isinstance(error,RecapInputError):
            if args.command not in {'review-submit','recap-submit'}:
                code=error.code.replace('RECAP_','')
                if args.command=='start':publish_metadata(error_code='INVALID_INPUT',error_detail=code)
                print(encode({'ok':False,'command':args.command,**context,'error':{
                    'code':code,'next_action':args.command,'retryable':True,
                    'message':'请先准备完整 JSON，再提交；stdin 须在 5 秒内写完并关闭。start、start-video、rules-load 可使用 --input-file。',
                    **({'line':error.line,'column':error.column} if error.line is not None else {})}}));return 1
            if args.command=='review-submit':
                code=error.code.replace('RECAP_','REVIEW_')
                message=str(error).replace('recap-submit','review-submit').replace('复盘','判定')
                publish_metadata(error_code=code)
                print(encode({'ok':False,'command':args.command,'error':{'code':code,'message':message,'field':'input_file','next_action':'review-submit',**({'line':error.line,'column':error.column} if error.line is not None else {})}}));return 1
            publish_metadata(error_code=error.code)
            detail={'code':error.code,'message':str(error),'next_action':'write-recap-result-and-submit',
                    **({'line':error.line,'column':error.column} if error.line is not None else {})}
            if args.command=='recap-submit':
                from runtime.recap import submission_recovery
                detail=submission_recovery(store,detail,getattr(error,'recap_fingerprint',None))
            print(encode({'ok':False,'command':args.command,'error':detail}));return 1
        if getattr(error,'code',None) in {'LOCAL_VIDEO_PATH_REQUIRED','VIDEO_SOURCE_UNAVAILABLE','VIDEO_SOURCE_CHANGED','VIDEO_INVALID'}:
            publish_metadata(error_code=error.code)
            print(encode({'ok':False,'command':args.command,**context,'error':{'code':error.code}}));return 1
        from runtime.hs_live import HsLiveError
        from runtime.bilibili_live import BilibiliLiveError
        if isinstance(error,(HsLiveError,BilibiliLiveError)):
            publish_metadata(error_code=error.code)
            print(encode({'ok':False,'command':args.command,**context,'error':{'code':error.code,'retryable':error.retryable,'next_action':'status' if args.command=='resume' else args.command,'message':{'BROWSER_SOURCE_TASK_CLOSED':'任务已结束、停止或冻结，未验证本次候选；保留原目录完成收尾，不能据此认定流地址无效。','BROWSER_SOURCE_TIMEOUT':'本轮浏览器补流已超时，请查原任务 status，按回执继续重连或收尾；尚未确认停播。','INVALID_BROWSER_SOURCE':'浏览器候选格式、房间或观测时间不符合要求；核对后在原任务期限内重新提交。'}.get(error.code,'直播来源暂不可用；按具体错误码检查，不能据此认定停播。')}}));return 1
        from runtime.platform_support import PrivateDirectoryError
        if isinstance(error,PrivateDirectoryError):
            # 透传底层已分类的安全阶段，让普通命令与判定 worker 保留相同诊断信息。
            print(encode({'ok':False,'command':args.command,**context,'error':{
                'code':'PERMISSION_DENIED','failure_component':'windows_acl','failure_reason':error.reason,
                **({'error_detail':error.error_detail} if error.error_detail else {}),
                'message':('系统 Windows PowerShell 不可用；请检查系统组件，保留原任务后重试。' if error.reason=='acl_unavailable' else
                           '私有目录权限校验失败；保留原任务，不循环修改权限。'), 'retryable':False}}));return 1
        code=('TASK_BINDING_MISMATCH' if getattr(error,'code',None)=='TASK_BINDING_MISMATCH' else
              'PERMISSION_DENIED' if isinstance(error,PermissionError) else
              'INVALID_INPUT' if isinstance(error,(ValueError,KeyError,TypeError)) else 'RUNTIME_UNAVAILABLE')
        if args.command in {'review-next','review-submit'} and code in {'RUNTIME_UNAVAILABLE','PERMISSION_DENIED'}:
            from runtime.bridge import error_facts
            if isinstance(error, sqlite3.Error):
                code = 'REVIEW_STORAGE_UNAVAILABLE'
            if store is not None:
                context = {'data':{'task_id':store.task_id}}
            detail = {'code':code, **error_facts(error), 'next_action':'review-state'}
            print(encode({'ok':False,'command':args.command,**context,'error':detail}))
            return 1
        detail=review_error(error, fallback=args.command=='review-submit' and isinstance(error,(ValueError,KeyError,TypeError)),protocol_v2=bool(store is not None and store.task().get("review_protocol")=="lite_review_v2"))
        if detail is not None:
            publish_metadata(error_code=detail['code'])
            print(encode({'ok':False,'command':args.command,'error':detail}));return 1
        if args.command=='recap-input' and (isinstance(error,(OSError,sqlite3.OperationalError)) or str(error)=='inspection not finished'):
            waiting = str(error) == 'inspection not finished'
            from runtime.realtime_policy import current
            blocked = not waiting and store is not None and current(store.task())
            print(encode({'ok':False,'command':args.command,'error':{
                'code':'RECAP_NOT_READY' if waiting else 'RECAP_INPUT_UNAVAILABLE',
                'retryable':not blocked,'next_action':'blocked' if blocked else 'report' if waiting else 'recap-input --begin',
                'message':('复盘证据读取重试耗尽，交付阻塞说明并保留原任务目录；工具恢复后沿原任务续办，不伪造报告。' if blocked else '沿原任务自动重试读取复盘证据；禁止猜测证据 ID，不能将本次失败视为工作流完成。')}}))
            return 1
        if args.command=='recap-submit' and isinstance(error,(ValueError,KeyError,TypeError)):
            from runtime.recap import submission_error, submission_recovery
            detail=submission_recovery(store,submission_error(error),getattr(error,'recap_fingerprint',None))
            publish_metadata(error_code=detail['code'])
            print(encode({'ok':False,'command':args.command,'error':detail}));return 1
        stop_details = {
            'task does not exist': 'STOP_TASK_NOT_FOUND',
            'immediate stop requires user confirmation': 'STOP_CONFIRM_DISCARD_REQUIRED',
            'immediate stop requires user confirmation to discard remaining content': 'STOP_CONFIRM_DISCARD_REQUIRED',
            'ordinary stop must drain; immediate stop requires explicit confirmation to discard remaining content': 'STOP_ORDINARY_REQUIRES_DRAIN',
            'immediate stop requires a live task': 'STOP_LIVE_TASK_REQUIRED',
            'agent stop requires user instruction': 'STOP_USER_INSTRUCTION_REQUIRED',
        }
        publish_metadata(error_code=code if isinstance(error,(ValueError,KeyError,TypeError,PermissionError)) else getattr(error,'code','OPERATION_FAILED'),
                         error_detail=stop_details.get(str(error)) if args.command=='stop' and isinstance(error,ValueError) else None)
        from runtime.diagnostics import failure_details
        print(encode({'ok':False,'command':args.command,**context,'error':{'code':code,'category':type(error).__name__,
            'diagnostic':failure_details(error),
            'message':'Operation failed; preserve task directory and check configuration or evidence input'}}))
        return 1
