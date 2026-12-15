const env =
  (
    import.meta as ImportMeta & {
      env?: Record<string, string | undefined>;
    }
  ).env ?? {};

export const runtimeConfig = {
  appId: '<DOUBAO_APP_ID>',
  supabaseUrl: env.PUBLIC_SUPABASE_URL ?? 'https://<BRANCH_DOMAIN>',
  supabaseAnonKey: env.PUBLIC_SUPABASE_ANON_KEY ?? '<SUPABASE_ANON_KEY>'
};
