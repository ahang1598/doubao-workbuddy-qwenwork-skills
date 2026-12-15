import { defineLoginPage, useState, useSystemInfo } from '@doubao-dev/framework';
import { login, postLoginResult, request, showToast } from '@doubao-dev/framework/api';
import { runtimeConfig } from '../../config/runtime';
import './index.scss';

let session = { submitting: false, settled: false };

function record(value: unknown): Record<string, unknown> {
  return value && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

async function reportResult(activeSession: typeof session, code?: string) {
  if (activeSession.settled) {
    return false;
  }
  activeSession.settled = true;
  try {
    await postLoginResult(code ? { result: true, code } : { result: false });
    return true;
  } catch (error) {
    console.error(JSON.stringify({ event: 'doubao_login_result_report_failed', error: String(error) }));
    return false;
  }
}

async function exchangeLogin(loginCode: string) {
  const response = await request({
    url: `${runtimeConfig.supabaseUrl}/auth/v1/integrations/doubao/mcp/login?apikey=${encodeURIComponent(runtimeConfig.supabaseAnonKey)}`,
    method: 'POST',
    header: {
      'content-type': 'application/json',
      apikey: runtimeConfig.supabaseAnonKey
    },
    data: {
      app_id: runtimeConfig.appId,
      login_code: loginCode
    }
  });
  const body = record(response.data);
  if (response.statusCode < 200 || response.statusCode >= 300) {
    throw new Error(typeof body.msg === 'string' ? body.msg : `Doubao auth failed: ${response.statusCode}`);
  }
  const payload = record(body.data ?? body);
  const developerCode =
    (typeof payload.developer_login_code === 'string' && payload.developer_login_code) ||
    (typeof payload.code === 'string' && payload.code) ||
    (typeof body.developer_login_code === 'string' && body.developer_login_code) ||
    (typeof body.code === 'string' && body.code) ||
    '';
  if (!developerCode) {
    throw new Error('Supabase Doubao Auth returned no developer code');
  }
  return developerCode;
}

function LoginPage() {
  const activeSession = session;
  const [status, setStatus] = useState<'ready' | 'submitting' | 'finished' | 'unconfirmed'>('ready');
  const systemInfo = useSystemInfo();
  const topInset = Math.max(systemInfo.safeArea?.top ?? 0, systemInfo.statusBarHeight ?? 0);
  const bottomInset = Math.max(
    systemInfo.screenHeight - (systemInfo.safeArea?.bottom ?? systemInfo.screenHeight),
    16
  );

  const handleLogin = async () => {
    if (activeSession.submitting || activeSession.settled) {
      return;
    }
    activeSession.submitting = true;
    setStatus('submitting');
    try {
      const { code: loginCode } = await login({ timeout: 30000 });
      if (activeSession.settled) {
        return;
      }
      if (!loginCode) {
        throw new Error('Doubao did not return a login code');
      }
      const developerCode = await exchangeLogin(loginCode);
      if (activeSession.settled) {
        return;
      }
      const reported = await reportResult(activeSession, developerCode);
      setStatus(reported ? 'finished' : 'unconfirmed');
    } catch (error) {
      if (activeSession.settled) {
        return;
      }
      setStatus('ready');
      console.error(JSON.stringify({ event: 'doubao_login_failed', error: String(error) }));
      void showToast({ message: '豆包账号授权失败，请重试', type: 'error' }).catch(() => {});
    } finally {
      activeSession.submitting = false;
    }
  };

  const handleCancel = () => {
    if (activeSession.settled) {
      return;
    }
    setStatus('finished');
    void reportResult(activeSession);
  };

  return (
    <view
      className="memo-login"
      style={{ paddingTop: `${topInset + 24}px`, paddingBottom: `${bottomInset + 24}px` }}
    >
      <view className="memo-login__shell">
        <text className="memo-login__eyebrow">豆包小程序插件</text>
        <text className="memo-login__title">豆包私有备忘录</text>
        <text className="memo-login__description">
          使用当前豆包账号继续，无需邮箱、密码或注册。每个豆包账号只能看到自己的备忘录。
        </text>
        {status === 'finished' || status === 'unconfirmed' ? (
          <text>
            {status === 'unconfirmed'
              ? '未能确认登录结果。请关闭此页，检查连接状态后重新发起登录。'
              : '本次登录已结束。如需重试，请关闭此页后重新发起登录。'}
          </text>
        ) : (
          <view>
            <view className="memo-login__button" bindtap={handleLogin}>
              <text>{status === 'submitting' ? '登录中…' : '使用豆包账号继续'}</text>
            </view>
            <view bindtap={handleCancel}>
              <text>取消登录</text>
            </view>
          </view>
        )}
      </view>
    </view>
  );
}

export default defineLoginPage({
  onCreated() {
    session = { submitting: false, settled: false };
  },
  onDestroy() {
    void reportResult(session);
  },
  render() {
    return <LoginPage />;
  }
});
