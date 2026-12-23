/** Every page of the site, described in TypeScript. vite.config.ts turns each entry into its mount page at build time,
 *  so there is no hand-written HTML in the source tree. */
export interface Page {
  /** output file, relative to site/ */
  file: string;
  title: string;
  /** the React entry for this page */
  entry: string;
  /** extra <head> tags (meta, fonts), as strings */
  head?: string[];
  viewportFit?: boolean;
  noIcon?: boolean;
}

const FONTS = [
  '<link rel="preconnect" href="https://fonts.googleapis.com" />',
  '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;800&display=swap" rel="stylesheet" />',
];

export const PAGES: Page[] = [
  { file: "index.html", title: "TradeGuard", entry: "/src/console/main.tsx", viewportFit: true,
    head: ['<meta name="theme-color" content="#0b0f17" />'] },
  {
    file: "about.html",
    title: "TradeGuard expo site",
    entry: "/src/home/main.tsx",
    viewportFit: true,
    noIcon: true,
    head: [
      '<meta name="theme-color" content="#0b0d10" />',
      `<meta name="claude:search" content="Expo website for TradeGuard, a team of AI agents that checks an Indian retail trader's planned order against exchange rules and the trader's own risk limits before it is placed. Tabs for the pitch, how it works, a sample-data sandbox with a worked example, evidence and limits, and the team with a QR code, plus a login page. Dark premium look with a rotating 3D shield; also known as a pre-trade risk checker landing page." />`,
      ...FONTS,
    ],
  },
  { file: "demo.html", title: "TradeGuard demo", entry: "/src/demo/main.tsx" },
  { file: "app.html", title: "TradeGuard", entry: "/src/console/main.tsx" }, // same interface as index.html; kept so old links and the Google sign-in return address still work
  { file: "broker/index.html", title: "PROTOTYPE · TradeGuard inside a broker app", entry: "/src/main.tsx" },
  { file: "tradeguard-hero.html", title: "TradeGuard: stops the bad trade before you place it", entry: "/src/heroes/tradeguard-hero.tsx", noIcon: true },
  { file: "zapline.html", title: "Zapline: Trade Smarter, Faster, Safer", entry: "/src/heroes/zapline.tsx", noIcon: true },
];

const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");

export function renderPage(p: Page): string {
  const up = p.file.includes("/") ? "../" : "";
  const head = [
    '<meta charset="utf-8" />',
    `<meta name="viewport" content="width=device-width,initial-scale=1${p.viewportFit ? ",viewport-fit=cover" : ""}" />`,
    ...(p.noIcon ? [] : ['<link rel="icon" href="data:," />']),
    `<title>${esc(p.title)}</title>`,
    ...(p.head ?? []),
  ];
  // the broker page sits one folder down, so its entry is relative to it
  const entry = up && p.entry.startsWith("/") ? up + p.entry.slice(1) : p.entry;
  return `<!doctype html>\n<html lang="en">\n  <head>\n    ${head.join("\n    ")}\n  </head>\n  <body>\n    <div id="root"></div>\n    <script type="module" src="${entry}"></script>\n  </body>\n</html>\n`;
}
