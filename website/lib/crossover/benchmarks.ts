// Centralised GPU prices to compare with decentralised markets: published list prices,
// per GPU per hour, as each provider states them. Checked 1 January 2027; list prices
// change, and large customers usually pay less under contract.

export type GpuPrice = {
  provider: string;
  kind: "centralised" | "decentralised";
  gpu: "H100" | "H200" | "A100" | "B200";
  usdPerGpuHour: number;
  basis: string;
  source: { label: string; href: string };
};

const coreweave = { label: "CoreWeave pricing", href: "https://www.coreweave.com/pricing" };
const aws = { label: "AWS EC2 Capacity Blocks pricing", href: "https://aws.amazon.com/ec2/capacityblocks/pricing/" };

export const CENTRALISED: GpuPrice[] = [
  { provider: "CoreWeave", kind: "centralised", gpu: "H100", usdPerGpuHour: 64.56 / 8, basis: "On-demand, HGX H100 instance of 8 GPUs at $64.56 an hour", source: coreweave },
  { provider: "CoreWeave", kind: "centralised", gpu: "H200", usdPerGpuHour: 65.12 / 8, basis: "On-demand, HGX H200 instance of 8 GPUs at $65.12 an hour", source: coreweave },
  { provider: "CoreWeave", kind: "centralised", gpu: "A100", usdPerGpuHour: 33.92 / 8, basis: "On-demand, A100 instance of 8 GPUs at $33.92 an hour", source: coreweave },
  { provider: "CoreWeave", kind: "centralised", gpu: "B200", usdPerGpuHour: 115.04 / 8, basis: "On-demand, HGX B200 instance of 8 GPUs at $115.04 an hour", source: coreweave },
  { provider: "CoreWeave spot", kind: "centralised", gpu: "H100", usdPerGpuHour: 22.24 / 8, basis: "Spot (can be interrupted; see CoreWeave's Spot Terms of Service), HGX H100 instance of 8 GPUs at $22.24 an hour", source: coreweave },
  { provider: "CoreWeave spot", kind: "centralised", gpu: "H200", usdPerGpuHour: 23.68 / 8, basis: "Spot, HGX H200 instance of 8 GPUs at $23.68 an hour", source: coreweave },
  { provider: "CoreWeave spot", kind: "centralised", gpu: "A100", usdPerGpuHour: 11.04 / 8, basis: "Spot, A100 instance of 8 GPUs at $11.04 an hour", source: coreweave },
  { provider: "CoreWeave spot", kind: "centralised", gpu: "B200", usdPerGpuHour: 40.08 / 8, basis: "Spot, HGX B200 instance of 8 GPUs at $40.08 an hour", source: coreweave },
  { provider: "AWS", kind: "centralised", gpu: "H100", usdPerGpuHour: 5.97, basis: "Capacity Blocks (reserved in advance), p5.48xlarge, US East", source: aws },
  { provider: "AWS", kind: "centralised", gpu: "H200", usdPerGpuHour: 6.866, basis: "Capacity Blocks, p5e.48xlarge", source: aws },
  { provider: "AWS", kind: "centralised", gpu: "A100", usdPerGpuHour: 1.696, basis: "Capacity Blocks, p4d.24xlarge (40 GB A100)", source: aws },
  { provider: "AWS", kind: "centralised", gpu: "B200", usdPerGpuHour: 14.208, basis: "Capacity Blocks, p6-b200.48xlarge; $15.629 from 7 January 2027 in most regions", source: aws },
];

/** Akash models (as its API names them) matched to the centralised GPU they compare with. */
export const AKASH_MATCH: Record<string, GpuPrice["gpu"]> = { h100: "H100", h200: "H200", a100: "A100", b200: "B200" };
