/* The Supabase publishable key is public by design; never put a service_role key here. */
export const CONFIG = {
  SUPABASE_URL: "https://xyoovrvsimuppirqltex.supabase.co",
  SUPABASE_ANON_KEY: "sb_publishable_JvHP8SL0FzXB-947BJulkg_HB9hrK5I",
  REQUIRE_LOGIN: false, // true hides the whole site until sign-in; false keeps it open and sign-in unlocks the live console
  BOOTH: "",
  TEAM_EMAIL: "",
  SITE_URL: "https://isp-repo-1-six.vercel.app/",
  REPO: "https://github.com/RV-claude/isp-repo-1",
  DEMO: "https://claude.ai/artifact/3LNe8V2TWNMrpj4sboSSnm",
  SLIDES: "https://claude.ai/artifact/EgTFXfRYTRyHkGprJTwjER",
};
export const CONFIGURED = !!(CONFIG.SUPABASE_URL && CONFIG.SUPABASE_ANON_KEY);
export const PAGES = ["home", "how", "trust", "about", "try", "login", "dashboard"];
// hosts where sign-in works
export const LIVE = /^isp-repo-1-six\.vercel\.app$|^isp-repo-1-mupdyjkwp-ispclaude20-7113\.vercel\.app$|^localhost$/.test(location.hostname);
