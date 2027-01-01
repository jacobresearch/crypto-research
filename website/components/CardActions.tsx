"use client";

import { useEffect, useRef, useState } from "react";
import { toCsv, type TableRow } from "@/lib/share";

const iconProps = {
  width: 16,
  height: 16,
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.8,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
  "aria-hidden": true,
};

function ShareIcon() {
  return (
    <svg {...iconProps}>
      <path d="M12 3v12M7 8l5-5 5 5M5 14v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5" />
    </svg>
  );
}

function DownloadIcon() {
  return (
    <svg {...iconProps}>
      <path d="M12 3v12M7 10l5 5 5-5M5 21h14" />
    </svg>
  );
}

function saveFile(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

const buttonClass =
  "inline-flex items-center justify-center w-8 h-8 rounded-full border border-line text-ink-3 hover:text-ink hover:border-ink-4 transition-colors cursor-pointer";
const itemClass = "block w-full text-left px-3 py-2 text-sm text-ink-2 hover:bg-surface-2 hover:text-ink cursor-pointer";

// Share and download buttons in a chart card's corner. Share opens the phone's
// share sheet where there is one, otherwise a menu with X, LinkedIn and Copy link.
// Download saves the chart as a PNG, or its data as CSV when the card has a table.
export default function CardActions({ id, title, table }: { id: string; title: string; table?: TableRow[] }) {
  const [menu, setMenu] = useState<"share" | "download" | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!menu) return;
    const close = (e: MouseEvent | KeyboardEvent) => {
      if (e instanceof KeyboardEvent ? e.key === "Escape" : !ref.current?.contains(e.target as Node)) setMenu(null);
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", close);
    };
  }, [menu]);

  const flash = (text: string) => {
    setNote(text);
    setTimeout(() => setNote(null), 2000);
  };

  const link = () => `${window.location.origin}${window.location.pathname}#${id}`;

  const share = async () => {
    const url = link();
    if (navigator.share && window.matchMedia("(pointer: coarse)").matches) {
      try {
        await navigator.share({ title, url });
      } catch {
        // Closed without sharing.
      }
      return;
    }
    setMenu(menu === "share" ? null : "share");
  };

  const copy = async () => {
    setMenu(null);
    try {
      await navigator.clipboard.writeText(link());
      flash("Link copied");
    } catch {
      flash("Couldn't copy");
    }
  };

  const png = async () => {
    setMenu(null);
    const card = document.getElementById(id);
    if (!card) return;
    flash("Preparing image…");
    card.dataset.exporting = "true";
    try {
      const { toBlob } = await import("html-to-image");
      const surface = getComputedStyle(card).backgroundColor;
      const blob = await toBlob(card, {
        pixelRatio: 2,
        backgroundColor: surface,
        filter: (node) => !(node instanceof HTMLElement && node.dataset.exportHide !== undefined),
      });
      if (blob) saveFile(blob, `${id}.png`);
      setNote(null);
    } catch {
      flash("Couldn't make the image");
    } finally {
      delete card.dataset.exporting;
    }
  };

  const csv = () => {
    setMenu(null);
    if (!table) return;
    saveFile(new Blob([toCsv(table)], { type: "text/csv;charset=utf-8" }), `${id}.csv`);
  };

  const url = typeof window === "undefined" ? "" : link();

  return (
    <div ref={ref} className="relative flex items-center gap-1.5 shrink-0" data-export-hide>
      {note && (
        <span className="absolute right-0 -top-7 whitespace-nowrap rounded bg-ink px-2 py-1 text-xs text-bg" role="status">
          {note}
        </span>
      )}
      <button type="button" className={buttonClass} onClick={share} aria-label={`Share ${title}`} aria-expanded={menu === "share"}>
        <ShareIcon />
      </button>
      <button
        type="button"
        className={buttonClass}
        onClick={() => setMenu(menu === "download" ? null : "download")}
        aria-label={`Download ${title}`}
        aria-expanded={menu === "download"}
      >
        <DownloadIcon />
      </button>

      {menu && (
        <div className="absolute right-0 top-10 z-20 min-w-44 overflow-hidden rounded-md border border-line bg-surface py-1 shadow-lg">
          {menu === "share" ? (
            <>
              <a
                className={itemClass}
                href={`https://x.com/intent/post?text=${encodeURIComponent(title)}&url=${encodeURIComponent(url)}`}
                target="_blank"
                rel="noopener noreferrer"
                onClick={() => setMenu(null)}
              >
                Post on X
              </a>
              <a
                className={itemClass}
                href={`https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(url)}`}
                target="_blank"
                rel="noopener noreferrer"
                onClick={() => setMenu(null)}
              >
                Share on LinkedIn
              </a>
              <button type="button" className={itemClass} onClick={copy}>
                Copy link
              </button>
            </>
          ) : (
            <>
              <button type="button" className={itemClass} onClick={png}>
                Image (PNG)
              </button>
              {table && table.length > 0 && (
                <button type="button" className={itemClass} onClick={csv}>
                  Data (CSV)
                </button>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}
