import AgenticEconomy from "./AgenticEconomy";
import AiEnergy from "./AiEnergy";
import AlgorithmicProgress from "./AlgorithmicProgress";
import ChipPerformance from "./ChipPerformance";
import ChipShipments from "./ChipShipments";
import { NvidiaCustomers, NvidiaVsAmd } from "./ChipmakerCharts";
import DataCenterCapacity from "./DataCenterCapacity";
import DataCenterConstruction from "./DataCenterConstruction";
import EuAdoption from "./EuAdoption";
import ModelTraining from "./ModelTraining";
import ReasoningEffort from "./ReasoningEffort";
import TokensPerParameter from "./TokensPerParameter";

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

function Section({ id, title, intro, children }: { id: string; title?: string; intro?: string; children: React.ReactNode }) {
  return (
    <>
      {title && (
        <h2 id={id} className="text-2xl mb-4 scroll-mt-32" style={serif}>
          {title}
        </h2>
      )}
      {intro && <p className="text-sm text-ink-2 leading-relaxed mb-6 max-w-xl">{intro}</p>}
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">{children}</div>
    </>
  );
}

// AI's subsector pages, each built from the charts that were on the single AI page.

export function Models() {
  return (
    <>
      <Section id="model-training" title="Model Training">
        <ModelTraining />
      </Section>
      <Section id="algorithms-data" title="Algorithms & Data">
        <AlgorithmicProgress />
        <TokensPerParameter />
      </Section>
      <Section id="reasoning" title="Reasoning">
        <ReasoningEffort />
      </Section>
    </>
  );
}

export function Semiconductors() {
  return (
    <>
      <Section id="semiconductors">
        <ChipPerformance />
        <ChipShipments />
      </Section>
      <Section id="chipmakers" title="Chipmakers">
        <NvidiaCustomers />
        <NvidiaVsAmd />
      </Section>
    </>
  );
}

export function DataCentres() {
  return (
    <Section id="data-centres">
      <DataCenterCapacity />
      <DataCenterConstruction />
    </Section>
  );
}

export function Energy() {
  return (
    <Section id="energy">
      <AiEnergy />
    </Section>
  );
}

export function Adoption() {
  return (
    <Section id="adoption">
      <EuAdoption />
    </Section>
  );
}

export function Agentic() {
  return (
    <Section
      id="agentic-economy"
      intro="AI is moving from answering prompts to carrying out tasks, calling software and paying for what it uses. These charts track what that takes: how much work people hand to AI, the tools agents can connect to, their on-chain identities and the payments they make. Most of it measures supply and early use, not finished work."
    >
      <AgenticEconomy />
    </Section>
  );
}
