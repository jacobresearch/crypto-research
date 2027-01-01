import { ogImage, ogSize } from "@/lib/og";

export const alt = "Market Intelligence by Jacob Joseph";
export const size = ogSize;
export const contentType = "image/png";

export default function Image() {
  return ogImage({
    eyebrow: "Jacob Joseph",
    title: "Market Intelligence",
    summary: "Live data and analysis across AI, macro, crypto, stablecoins, tokenization, payments and more.",
  });
}
