import type { ChartNote } from "@/components/ChartNotes";

/** The commentary every chart carries, in the order the buttons appear. */
export function chartNotes(soWhat: string[], nowWhat: string[], framework: string[]): ChartNote[] {
  return [
    { label: "So what", points: soWhat },
    { label: "Now what", points: nowWhat },
    { label: "Framework", points: framework },
  ];
}
