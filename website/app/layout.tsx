import type { Metadata } from "next";
import { DM_Serif_Display, Inter } from "next/font/google";
import "./globals.css";
import Nav from "@/components/nav";
import MarketStrip from "@/components/MarketStrip";
import CategorySidebar from "@/components/CategorySidebar";
import { briefings } from "@/lib/briefings";
import { SITE_URL } from "@/lib/share";
import { CONTACT_EMAIL, LINKEDIN_URL, SUBSCRIBE_URL, X_URL } from "@/lib/contact";

const dmSerifDisplay = DM_Serif_Display({
  variable: "--font-dm-serif",
  subsets: ["latin"],
  weight: "400",
});

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
  weight: ["400", "500"],
});

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  // Large preview images when a page is shared on X (images come from opengraph-image files).
  twitter: { card: "summary_large_image" },
  title: "Jacob Joseph — Research Analyst",
  description:
    "Data-driven research on the technologies, companies and economic forces reshaping markets, from digital assets and macro to AI, robotics and fintech.",
};

// Runs before first paint: applies a saved theme choice (so dark-mode visitors
// don't see a white flash) and marks JS as available for scroll animations.
const themeScript = `(function(){var d=document.documentElement;d.classList.add('js');try{var t=localStorage.getItem('theme');if(t==='light'||t==='dark')d.dataset.theme=t;}catch(e){}})();`;

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${dmSerifDisplay.variable} ${inter.variable} h-full antialiased`}
      suppressHydrationWarning
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className="min-h-full flex flex-col text-ink font-sans">
        <div className="sm:sticky top-0 z-30 bg-bg/85 backdrop-blur-md">
          <Nav showBriefing={briefings().length > 0} />
          <MarketStrip />
        </div>
        <div className="flex-1 lg:grid lg:grid-cols-[15rem_minmax(0,1fr)]">
          <aside className="border-b border-line lg:border-b-0 lg:border-r">
            <CategorySidebar />
          </aside>
          <main className="min-w-0">{children}</main>
        </div>
        <footer className="border-t border-line">
          <div className="px-6 lg:px-8 py-8 flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs text-ink-4">
              © {new Date().getFullYear()} Jacob Joseph. All rights reserved.
            </p>
            <nav className="flex flex-wrap gap-x-5 gap-y-1 text-xs text-ink-3" aria-label="Contact">
              <a className="hover:text-accent" href={SUBSCRIBE_URL} target="_blank" rel="noopener noreferrer">
                Newsletter
              </a>
              <a className="hover:text-accent" href={`mailto:${CONTACT_EMAIL}`}>
                Contact
              </a>
              <a className="hover:text-accent" href={X_URL} target="_blank" rel="noopener noreferrer">
                X
              </a>
              <a className="hover:text-accent" href={LINKEDIN_URL} target="_blank" rel="noopener noreferrer">
                LinkedIn
              </a>
            </nav>
          </div>
        </footer>
      </body>
    </html>
  );
}
