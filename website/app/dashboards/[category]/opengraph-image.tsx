import { dashboardOgImage, ogSize } from "@/lib/og";

export const alt = "Market Intelligence by Jacob Joseph";
export const size = ogSize;
export const contentType = "image/png";

export default async function Image({ params }: { params: Promise<{ category: string }> }) {
  const { category } = await params;
  return dashboardOgImage(category);
}
