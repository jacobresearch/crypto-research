import { dashboardOgImage, ogSize } from "@/lib/og";

export const alt = "Cybersecurity, Market Intelligence by Jacob Joseph";
export const size = ogSize;
export const contentType = "image/png";

export default function Image() {
  return dashboardOgImage("cybersecurity");
}
