import { dashboardOgImage, ogSize } from "@/lib/og";

export const alt = "Stablecoins, Market Intelligence by Jacob Joseph";
export const size = ogSize;
export const contentType = "image/png";

export default function Image() {
  return dashboardOgImage("stablecoins");
}
