import { dashboardOgImage, ogSize } from "@/lib/og";

export const alt = "Robotics, Market Intelligence by Jacob Joseph";
export const size = ogSize;
export const contentType = "image/png";

export default function Image() {
  return dashboardOgImage("robotics");
}
