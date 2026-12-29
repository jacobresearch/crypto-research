import type { Metadata } from "next";
import { DM_Serif_Display, Inter } from "next/font/google";
import "./globals.css";
import Nav from "@/components/nav";
import MarketStrip from "@/components/MarketStrip";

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
  title: "Jacob Joseph — Research Analyst",
  description:
    "Independent research by Jacob Joseph on AI, robotics, payments, tokenization, fintech and macro markets.",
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
      <body className="min-h-full flex flex-col bg-bg text-ink font-sans">
        <div className="sm:sticky top-0 z-30 bg-bg/85 backdrop-blur-md">
          <Nav />
          <MarketStrip />
        </div>
        <main className="flex-1">{children}</main>
        <footer className="border-t border-line">
          <div className="max-w-5xl mx-auto px-6 py-8 flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs text-ink-4">
              © {new Date().getFullYear()} Jacob Joseph. All rights reserved.
            </p>
            <p className="text-xs text-ink-4">
              Live data from the market-terminal API, refreshed hourly.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
