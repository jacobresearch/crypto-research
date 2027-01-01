import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { ImageResponse } from "next/og";
import { categories } from "./categories";

export const ogSize = { width: 1200, height: 630 };

// The preview image shown when a page is shared on X, LinkedIn or in messages:
// Sky Silk colours, an eyebrow, a serif title and a line of description.
export async function ogImage({ eyebrow, title, summary }: { eyebrow: string; title: string; summary: string }) {
  const [serif, sans] = await Promise.all([
    readFile(join(process.cwd(), "assets/DMSerifDisplay-Regular.ttf")),
    readFile(join(process.cwd(), "assets/Inter-Medium.otf")),
  ]);
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "72px 80px",
          color: "#0E1A33",
          fontFamily: "Inter",
          backgroundColor: "#EEF2F8",
          backgroundImage:
            "radial-gradient(circle at 85% 15%, rgba(133,168,233,0.75), rgba(133,168,233,0) 55%), radial-gradient(circle at 10% 90%, rgba(47,91,183,0.35), rgba(47,91,183,0) 50%), linear-gradient(135deg, #F6F8FC 0%, #DDE4EF 100%)",
        }}
      >
        <div style={{ display: "flex", fontSize: 26, letterSpacing: 4, textTransform: "uppercase", color: "#2F5BB7" }}>
          {eyebrow}
        </div>
        <div style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ display: "flex", fontFamily: "DM Serif", fontSize: title.length > 28 ? 76 : 100, lineHeight: 1.05 }}>
            {title}
          </div>
          <div style={{ display: "flex", marginTop: 28, fontSize: 30, lineHeight: 1.4, color: "#3A4A6B", maxWidth: 960 }}>
            {summary}
          </div>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", fontSize: 24, color: "#3A4A6B" }}>
          <span>Jacob Joseph · Research Analyst</span>
          <span>jacobjoseph.net</span>
        </div>
      </div>
    ),
    {
      ...ogSize,
      fonts: [
        { name: "DM Serif", data: serif, weight: 400, style: "normal" },
        { name: "Inter", data: sans, weight: 500, style: "normal" },
      ],
    },
  );
}

/** The preview image for one dashboard, named and described from the category list. */
export function dashboardOgImage(slug: string) {
  const c = categories.find((category) => category.slug === slug);
  return ogImage({
    eyebrow: "Market Intelligence",
    title: c?.name ?? "Market Intelligence",
    summary: c?.summary ?? "Tracking the narratives shaping markets, and the data behind them.",
  });
}
