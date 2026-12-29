"use client";

import { useEffect, useRef } from "react";

function format(n: number, decimals: number, prefix: string, suffix: string) {
  const digits = n.toLocaleString("en-US", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
  return `${prefix}${digits}${suffix}`;
}

// Counts a number up from zero the first time it scrolls into view. The
// server renders the final value, so it reads correctly without JS and for
// visitors who prefer reduced motion. Frames write straight to the DOM to
// avoid re-rendering on every tick.
export default function CountUp({
  value,
  decimals = 0,
  prefix = "",
  suffix = "",
  duration = 1400,
}: {
  value: number;
  decimals?: number;
  prefix?: string;
  suffix?: string;
  duration?: number;
}) {
  const ref = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    let frame = 0;
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      observer.disconnect();
      const start = performance.now();
      const tick = (now: number) => {
        const t = Math.min((now - start) / duration, 1);
        const eased = 1 - Math.pow(1 - t, 3);
        el.textContent = format(value * eased, decimals, prefix, suffix);
        if (t < 1) frame = requestAnimationFrame(tick);
      };
      frame = requestAnimationFrame(tick);
    });

    el.textContent = format(0, decimals, prefix, suffix);
    observer.observe(el);
    return () => {
      observer.disconnect();
      cancelAnimationFrame(frame);
      el.textContent = format(value, decimals, prefix, suffix);
    };
  }, [value, decimals, prefix, suffix, duration]);

  return (
    <span ref={ref} className="tabular-nums">
      {format(value, decimals, prefix, suffix)}
    </span>
  );
}
