"use client";

import { useEffect } from "react";
import { legacyHref } from "@/lib/sectors/views";

// Chart links shared before the sector pages existed pointed at
// /dashboards/<sector>#<chart>. Those charts now live on the sector's
// dashboard pages, so send such a link on to the chart.
export default function LegacyAnchorRedirect({ slug }: { slug: string }) {
  useEffect(() => {
    const anchor = decodeURIComponent(window.location.hash.slice(1));
    if (!anchor || document.getElementById(anchor)) return;
    const target = legacyHref(slug, anchor);
    if (target) window.location.replace(target);
  }, [slug]);
  return null;
}
