/** One AI chip from Epoch AI. Fields Epoch has no figure for are left out. */
export type AiChip = {
  name: string;
  org: string;
  maker: string;
  date: string;
  /** Peak 16-bit matrix performance (FP16 or BF16) in FLOP/s. */
  performance: number;
  /** Rated power (TDP) in watts. */
  power?: number;
  /** The power figure is an estimate, not published by the maker. */
  power_estimated?: boolean;
  /** Bytes. */
  memory?: number;
  /** Bytes a second. */
  bandwidth?: number;
};

export type AiChipData = { chips: AiChip[] };

/** Peak 16-bit TFLOP/s per watt. */
export const performancePerWatt = (chip: AiChip) =>
  chip.power === undefined ? undefined : chip.performance / 1e12 / chip.power;
