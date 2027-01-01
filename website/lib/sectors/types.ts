export type SectorLink = { label: string; href?: string };

export type Company = {
  name: string;
  /** Primary listing, where there is one. */
  ticker?: string;
  note: string;
};

export type ValueChainLayer = {
  layer: string;
  text: string;
  companies: Company[];
  /** Charts on this site about this layer. */
  charts?: SectorLink[];
};

export type SectorContent = {
  slug: string;
  /** Plain-English explainer: what it is, how it works, where value is made. */
  explainer: { heading: string; text: string }[];
  /** "Value chain" for most sectors; Macro uses "How it connects". */
  chainLabel?: string;
  valueChain: ValueChainLayer[];
  /** Label for the directory tab's heading, if not "Companies". */
  directoryLabel?: string;
  supply?: SectorLink[];
  demand?: SectorLink[];
  watch: string[];
};
