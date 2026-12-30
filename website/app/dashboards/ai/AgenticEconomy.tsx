import MonthlyLinesCard from "@/components/MonthlyLinesCard";
import RankedBarsCard, { type RankedRow } from "@/components/RankedBarsCard";
import {
  PRODUCTS,
  type BazaarData,
  type EconomicIndexData,
  type Erc8004Data,
  type McpRegistryData,
} from "@/lib/agentic";
import { formatCount, formatMonth } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

const TOP_CHAINS = 8;

const pct = (v: number) => `${Math.round(v)}%`;
/** 1.16e6 as "1.16M" and 505138 as "505k", for bar labels. */
const compact = (v: number) =>
  v >= 1e6 ? `${Number((v / 1e6).toPrecision(3))}M` : v >= 1e4 ? `${Math.round(v / 1e3)}k` : v.toLocaleString("en-US");
const list = (items: string[]) =>
  items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;
const share = (part: number, whole: number) => (whole ? (part / whole) * 100 : 0);
const month = (m: string) => formatMonth(`${m}-01`);
const latestOf = <T,>(byMonth: Record<string, T>) => {
  const keys = Object.keys(byMonth).sort();
  return [keys[keys.length - 1], byMonth[keys[keys.length - 1]]] as const;
};

function Unavailable({ what }: { what: string }) {
  return (
    <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
      Unable to load the {what} right now. Please check back shortly.
    </p>
  );
}

function Automation({ data }: { data: EconomicIndexData | null }) {
  const sources = data?.sources ?? {};
  if (!data || PRODUCTS.some((p) => Object.keys(sources[p.key] ?? {}).length < 3)) {
    return <Unavailable what="Economic Index data" />;
  }
  const latest = Object.fromEntries(PRODUCTS.map((p) => [p.key, latestOf(sources[p.key])]));
  const [lastMonth] = latest.claude_code;
  const auto = (key: string) => latest[key][1].automation ?? 0;
  const chat = sources.claude_ai;
  const chatMonths = Object.keys(chat).sort();
  const firstChat = chatMonths[0];
  const autonomy = (key: string, m: string) => sources[key][m]?.ai_autonomy;
  const directive = latest["1p_api"][1].directive ?? 0;
  const monthNotes: Record<string, string[]> = {};
  for (const p of PRODUCTS) {
    for (const [m, note] of Object.entries(data.known_breaks[p.key] ?? {})) {
      (monthNotes[m] ??= []).push(`${p.name}: ${note}.`);
    }
  }

  return (
    <MonthlyLinesCard
      title="How much of the work Claude does on its own"
      what={`In ${month(lastMonth)}, ${pct(auto("1p_api"))} of sampled API use was automation, where Claude carries out a task, against ${pct(auto("claude_code"))} in Claude Code and ${pct(auto("claude_ai"))} in chat and Cowork. In chat the share has moved from ${pct(chat[firstChat].automation ?? 0)} in ${month(firstChat)}.`}
      unitLabel="Automation as a share of classified use, by product (the rest is augmentation)"
      unit="percent"
      monthNotes={monthNotes}
      series={PRODUCTS.map((p) => ({
        name: p.name,
        color: p.color,
        data: Object.fromEntries(
          Object.entries(sources[p.key]).flatMap(([m, v]) => (v.automation === undefined ? [] : [[m, v.automation]])),
        ),
      }))}
      notes={chartNotes(
        [
          `The closer a product is to software, the more of the work Claude does by itself. Through the API, ${pct(directive)} of use is directive: one instruction, one finished result, with no back and forth.`,
          `Developers are the first to hand over whole tasks. That is where agents will show up first in revenue: in usage billed per token or per task, not per seat.`,
          `Chat is moving the same way, more slowly. Claude's mean autonomy score in chat rose from ${autonomy("claude_ai", firstChat)?.toFixed(1)} to ${autonomy("claude_ai", latest.claude_ai[0])?.toFixed(1)} out of 5 over the period.`,
        ],
        [
          "Watch whether automation in chat and Cowork stays above half. Cowork runs longer, multi-step tasks, so its growth should lift the share.",
          "Watch the Claude Code share as long-running and background sessions grow.",
          "The narrative weakens if automation stalls or falls in the products built for agents, which would suggest people keep a closer hand on the work.",
        ],
        [
          "Anthropic classifies a fixed sample of conversations each hour. Automation means Claude was told to do a task outright (directive) or completed it through a loop of feedback from its environment; augmentation means the person iterated with Claude, learned from it or had it check their work. Conversations with no clear pattern are left out of the shares.",
          "These are shares of sampled use within each product. They do not measure how much Claude is used, and one company's products are not the whole market.",
          "Dotted lines mark months when Anthropic changed how it samples a product. Hover over a month to see what changed.",
          `Release ${data.release}, version ${data.version}, covering months to ${data.data_through}.`,
        ],
      )}
      source={{ label: "Anthropic Economic Index (CC BY)", href: data.source }}
    />
  );
}

function McpServers({ data }: { data: McpRegistryData | null }) {
  const months = Object.keys(data?.new_by_month ?? {}).sort();
  if (!data || months.length < 3) return <Unavailable what="MCP Registry data" />;
  // Running totals, so the line shows how many servers had been listed by each month.
  const all: Record<string, number> = {};
  const remote: Record<string, number> = {};
  let [a, r] = [0, 0];
  for (const m of months) {
    a += data.new_by_month[m].all;
    r += data.new_by_month[m].remote;
    all[m] = a;
    remote[m] = r;
  }
  const local = data.servers - data.remote;
  const fullMonths = months.slice(0, -1);
  const [prior, before] = [fullMonths[fullMonths.length - 1], fullMonths[fullMonths.length - 2]];

  return (
    <MonthlyLinesCard
      title="MCP servers in the official registry"
      what={`${formatCount(data.servers)} distinct servers are listed in the Model Context Protocol Registry, ${formatCount(data.new_30d)} of them first published in the last 30 days. ${pct(share(data.remote, data.servers))} offer a hosted endpoint that an agent can call over the internet.`}
      unitLabel="Distinct servers listed, by month first published (running total)"
      unit="count"
      series={[
        { name: "All servers", color: "var(--chart-1)", strong: true, data: all },
        { name: "With a hosted endpoint", color: "var(--chart-2)", data: remote },
      ]}
      notes={chartNotes(
        [
          "MCP is how an agent connects to outside software: each server exposes tools, such as searching a database or sending an invoice, that any compatible agent can use.",
          `The registry grew by ${formatCount(data.new_by_month[prior].all)} servers in ${month(prior)}, against ${formatCount(data.new_by_month[before].all)} in ${month(before)}. More tools to connect to make agents more useful, which in turn draws more companies to publish them.`,
          `${formatCount(local)} servers ship only as a package to run locally. A hosted endpoint is a sign that a company runs the integration as a service, and may charge for it.`,
        ],
        [
          "Watch the share with hosted endpoints: it shows integrations moving from developer experiments to services.",
          "Watch for well-known software companies publishing official servers, rather than third parties wrapping their APIs.",
          "The narrative weakens if new listings slow while agent use keeps growing, which would suggest agents reach software some other way.",
        ],
        [
          "Each server counts once, however many versions it publishes, in the month its first version appeared. Deleted servers are left out.",
          "A listing is supply, not use: the registry does not say how often a server is called.",
          "The current month is still under way.",
        ],
      )}
      source={{ label: "Model Context Protocol Registry", href: data.source }}
    />
  );
}

function AgentRegistry({ data }: { data: Erc8004Data | null }) {
  if (!data || data.chains.length < 3) return <Unavailable what="ERC-8004 data" />;
  const top = data.chains.slice(0, TOP_CHAINS);
  const rest = data.chains.slice(TOP_CHAINS);
  const restAgents = rest.reduce((s, c) => s + c.agents, 0);
  const rows: RankedRow[] = [
    ...top.map((c) => ({
      name: c.name,
      value: c.agents,
      label: compact(c.agents),
      details: [
        ["Share of agents", pct(share(c.agents, data.agents))],
        ["New today", c.new_agents.toLocaleString("en-US")],
        ["Feedback records", formatCount(c.feedbacks)],
        ["Advertise A2A", pct(share(c.a2a_agents, c.agents))],
        ["Advertise MCP", pct(share(c.mcp_agents, c.agents))],
      ] as [string, string][],
    })),
    ...(rest.length
      ? [{ name: `${rest.length} other networks`, value: restAgents, label: compact(restAgents), muted: true }]
      : []),
  ];
  const top3 = data.chains.slice(0, 3);
  const top3Share = share(top3.reduce((s, c) => s + c.agents, 0), data.agents);

  return (
    <RankedBarsCard
      title="AI agents registered on-chain"
      what={`${formatCount(data.agents)} agent identities are registered under the ERC-8004 standard across ${data.networks} networks, with ${data.new_agents.toLocaleString("en-US")} added in the last day. ${list(top3.map((c) => c.name))} hold ${pct(top3Share)} of them.`}
      unitLabel={`Registered agents by network, ${new Date(`${data.as_of}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })}`}
      rows={rows}
      notes={chartNotes(
        [
          "ERC-8004 gives an agent an on-chain identity that others can check and rate. An agent that will pay and be paid needs a reputation that travels with it, which is what the standard provides.",
          `Registrations are concentrated: ${pct(top3Share)} sit on three networks, which points to a few platforms registering agents in bulk rather than many independent developers.`,
          `${pct(share(data.a2a_agents, data.agents))} advertise an endpoint for the Agent2Agent (A2A) protocol and ${pct(share(data.mcp_agents, data.agents))} one for MCP, so most identities say how other agents can reach them.`,
        ],
        [
          "Watch daily registrations, which this page records from 30 December 2026, and feedback records: feedback needs an interaction, so it is closer to use than a registration is.",
          "Watch whether registrations spread across more networks.",
          "The narrative weakens if registrations keep rising while feedback stays flat, which would mean identities are being created without agents doing work.",
        ],
        [
          "Counts are identities registered on main networks. Test networks, which held a further " +
            `${formatCount(data.testnet_agents)}, are left out.`,
          "A registration is not proof of an active agent, and one agent can register on several networks, so the total overstates the number of distinct agents.",
          "8004scan indexes the registries and publishes running totals. It keeps no history, so this site records a snapshot each day.",
        ],
      )}
      source={{ label: "8004scan", href: data.source }}
    />
  );
}

function PaidResources({ data }: { data: BazaarData | null }) {
  if (!data || data.top_services.length < 3 || !data.calls_30d) return <Unavailable what="x402 Bazaar data" />;
  const rows: RankedRow[] = [
    ...data.top_services.map((s) => ({
      name: s.host,
      value: s.calls,
      label: pct(share(s.calls, data.calls_30d)),
      details: [
        ["Paid calls", formatCount(s.calls)],
        ["Resources listed", s.resources.toLocaleString("en-US")],
        ["Payers, at least", s.payers.toLocaleString("en-US")],
      ] as [string, string][],
    })),
    {
      name: `${data.other_services.services.toLocaleString("en-US")} other services`,
      value: data.other_services.calls,
      label: pct(share(data.other_services.calls, data.calls_30d)),
      muted: true,
    },
  ];
  const base = share(data.networks.Base ?? 0, data.resources);
  const price = data.median_price_usd;

  return (
    <RankedBarsCard
      title="Paid APIs for agents: x402 calls"
      what={`Coinbase's x402 Bazaar lists ${formatCount(data.resources)} pay-per-request resources from ${formatCount(data.services)} services. They took ${formatCount(data.calls_30d)} paid calls in the last 30 days, and the busiest service took ${pct(share(data.top_services[0].calls, data.calls_30d))} of them.`}
      unitLabel="Share of paid calls in the last 30 days, by service"
      rows={rows}
      notes={chartNotes(
        [
          `x402 lets an agent pay for a single API call with stablecoins, with no account or card. The median resource asks ${price === null ? "a fraction of a cent" : `$${price}`}, far below what a card payment can carry profitably once fees are paid.`,
          `Activity is far more concentrated than supply: ten services took ${pct(share(data.calls_30d - data.other_services.calls, data.calls_30d))} of calls. Most listings are not yet earning much.`,
          `${pct(base)} of resources settle on Base, Coinbase's network, so x402 is tied closely to one company's infrastructure.`,
        ],
        [
          "Watch the share of calls outside the top ten services: broad use would show demand beyond a few early adopters.",
          "Watch the number of distinct payers, as a measure of how many agents and developers actually pay.",
          "The narrative weakens if calls stay concentrated in a handful of low-priced services, such as token analysis, which suggests experimentation rather than an economy.",
        ],
        [
          "The Bazaar reports, for each resource, paid calls and distinct payers over the last 30 days. Payers cannot be added across resources without counting some twice, so a service's figure is its busiest resource's, a lower bound.",
          "Calls are reported rather than dollars, because some listings state prices in units that make calls times price meaningless.",
          "These cover resources listed in the Bazaar only, and not every call is made by an autonomous agent. They measure x402 activity in the directory, not agentic commerce as a whole. Test networks are left out.",
        ],
      )}
      source={{ label: "Coinbase x402 Bazaar", href: data.source }}
    />
  );
}

export default async function AgenticEconomy() {
  const [economicIndex, mcp, erc8004, bazaar] = await Promise.all([
    fetchSignalMetadata<EconomicIndexData>("anthropic_economic_index"),
    fetchSignalMetadata<McpRegistryData>("mcp_registry_servers"),
    fetchSignalMetadata<Erc8004Data>("erc8004_agents"),
    fetchSignalMetadata<BazaarData>("x402_bazaar"),
  ]);
  return (
    <>
      <Automation data={economicIndex} />
      <McpServers data={mcp} />
      <AgentRegistry data={erc8004} />
      <PaidResources data={bazaar} />
    </>
  );
}
