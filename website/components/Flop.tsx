/** 9.4e26 as 9.4 × 10 to the 26, with a real superscript so the exponent stays readable. */
export default function Flop({ value }: { value: number }) {
  const [digits, exponent] = value.toExponential(1).split("e");
  return (
    <span className="whitespace-nowrap">
      {digits.replace(".0", "")} × 10<sup>{Number(exponent)}</sup> FLOP
    </span>
  );
}
