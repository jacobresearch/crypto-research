"use client";

import { useState } from "react";
import CardActions from "@/components/CardActions";
import { asOf, platforms, products, type Platform, type Product } from "@/lib/fintech/products";
import { chartId } from "@/lib/share";

const title = "Financial super app tracker";
const id = chartId(title);
const markets = [...new Set(platforms.map(p => p.market))];

export default function SuperApps() {
  const [market, setMarket] = useState("");
  const [product, setProduct] = useState("");
  const [selection, setSelection] = useState<{platform: Platform; product: Product}>();
  const rows = platforms.filter(p => (!market || market === p.market) && (!product || p.offers[product as Product]));
  const table = rows.flatMap(p => products.map(key => {
    const item = p.offers[key];
    return { platform: p.name, market: p.market, product: key, status: !item ? "Unverified" : item.limited ? "Limited" : "Offered",
      detail: item?.detail, source: item?.url, as_of: asOf };
  }));
  const detail = selection?.platform.offers[selection.product];
  const control = "rounded border border-line bg-surface py-2 px-3 text-sm text-ink";
  return (
    <article className="card chart-card p-4 sm:p-6 mb-10 scroll-mt-36" id={id}>
      <div className="flex justify-between items-start gap-2">
        <h2 className="text-2xl font-serif"><a href={`#${id}`}>{title}</a></h2>
        <CardActions id={id} title={title} table={table} />
      </div>
      <p className="text-ink-2 mt-2 mb-5 text-sm leading-relaxed max-w-2xl">
        Coinbase and Kraken offer US equities alongside crypto. Robinhood and Interactive Brokers also offer event contracts.
        Select a product to see which platforms offer it, then select a mark for the source.
      </p>
      <div className="flex flex-wrap items-center gap-2 mb-4">
        <select className={control} aria-label="Market" value={market} onChange={e => {setMarket(e.target.value); setSelection(undefined);}}>
          <option value="">All markets</option>
          {markets.map(m => <option key={m}>{m}</option>)}
        </select>
        <select className={control} aria-label="Product" value={product} onChange={e => {setProduct(e.target.value); setSelection(undefined);}}>
          <option value="">All products</option>
          {products.map(p => <option key={p}>{p}</option>)}
        </select>
        <span className="text-sm text-ink-3 sm:ml-auto" aria-live="polite">{rows.length} of {platforms.length} platforms</span>
      </div>
      <div className="rounded bg-surface-2 px-3 py-3 text-sm mb-3 leading-relaxed" aria-live="polite">
        {selection && detail ? <>
          <strong>{selection.platform.name} · {selection.platform.market} · {selection.product}</strong>
          <span className="mx-2">/</span>{detail.detail}{" "}
          <a className="underline underline-offset-4 text-accent" href={detail.url}>Company source</a>
        </> : <span className="flex gap-x-5 flex-wrap">
          <span><b className="text-accent">●</b> Offered</span>
          <span><b className="text-warn">◐</b> Limited access</span>
          <span>– Unverified</span>
        </span>}
        {selection && <button className="ml-3 underline text-ink-3" onClick={() => setSelection(undefined)}>Show key</button>}
      </div>
      {rows.length === 0 ? <p className="py-6 text-ink-2">No documented offers for this combination. Try another market.</p> :
        <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Product availability comparison">
          <table className="w-full min-w-[620px] text-sm">
            <thead><tr className="text-ink-3">
              <th className="sticky left-0 bg-surface text-left py-2">Platform</th>
              {products.map(p => <th key={p} scope="col" className={product === p ? "text-accent" : "font-medium"}>{p}</th>)}
            </tr></thead>
            <tbody>{rows.map(p => <tr key={p.name} className="border-t border-line">
              <th className="text-left sticky left-0 bg-surface font-medium pr-2 max-w-36 sm:max-w-none" scope="row">{p.name} <span className="text-xs text-ink-3 font-normal">{p.market}</span></th>
              {products.map(k => {
                const item = p.offers[k];
                const active = selection?.platform === p && selection.product === k;
                return <td className={`text-center h-10 ${product === k ? "bg-surface-2" : ""}`} key={k}>
                  {item ? <button type="button" aria-label={`${p.name} ${k}, ${item.limited ? "limited" : "offered"}`}
                    aria-pressed={active} title={item.detail} onClick={() => setSelection(active ? undefined : {platform:p, product:k})}
                    className={`w-full h-10 rounded text-lg cursor-pointer hover:bg-accent/10 ${item.limited ? "text-warn" : "text-accent"} ${active ? "bg-accent/15 ring-1 ring-inset ring-accent" : ""}`}>{item.limited ? "◐" : "●"}</button>
                    : <span className="text-ink-4" aria-label="Unverified">–</span>}
                </td>;
              })}
            </tr>)}</tbody>
          </table>
        </div>}
      <p className="text-xs sm:hidden text-ink-3 mt-2">Scroll sideways for all products.</p>
      <p className="mt-4 text-xs leading-relaxed text-ink-3">
        From company product pages, as of 1 January 2027. Coverage includes partner products. Limited access marks a documented rollout, membership or other special restriction.
        Eligibility rules apply throughout. A dash means availability is unverified. Cards include debit and credit. Loans exclude margin and card balances. Events are prediction contracts.
        Availability says nothing about customer adoption.
      </p>
    </article>
  );
}
