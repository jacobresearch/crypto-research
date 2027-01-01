import { ogImage, ogSize } from "@/lib/og";

export const alt = "Jacob Joseph, Research Analyst";
export const size = ogSize;
export const contentType = "image/png";

export default function Image() {
  return ogImage({
    eyebrow: "Research · Markets & Emerging Technology",
    title: "Jacob Joseph",
    summary: "Data-driven research on the technologies, companies and economic forces reshaping markets.",
  });
}
