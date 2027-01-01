import type { Metadata } from "next";
import { fetchSignalMetadata } from "@/lib/market";
import type { AiTrialsData, DesciData, DrugApprovalsData, NihFundingData, PatentCliffData, PharmaRdData, PharmaSheetsData } from "@/lib/biotech";
import {
  AiPipeline,
  AiPipelineChanges,
  DesciTokens,
  NihGrants,
  NovelApprovals,
  PatentCliff,
  PharmaCash,
  RdPerApproval,
} from "./Charts";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Biotech — Market Intelligence — Jacob Joseph",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

function Section({ id, title, intro, children }: { id: string; title: string; intro: string; children: React.ReactNode }) {
  return (
    <>
      <h2 id={id} className="text-2xl mb-4 scroll-mt-32" style={serif}>
        {title}
      </h2>
      <p className="text-sm text-ink-2 leading-relaxed mb-6 max-w-xl">{intro}</p>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">{children}</div>
    </>
  );
}

export default async function Biotech() {
  const [nih, approvals, rd, trials, cliff, sheets, desci] = await Promise.all([
    fetchSignalMetadata<NihFundingData>("nih_funding"),
    fetchSignalMetadata<DrugApprovalsData>("drug_approvals"),
    fetchSignalMetadata<PharmaRdData>("pharma_rd"),
    fetchSignalMetadata<AiTrialsData>("ai_drug_trials"),
    fetchSignalMetadata<PatentCliffData>("patent_cliff"),
    fetchSignalMetadata<PharmaSheetsData>("pharma_balance_sheets"),
    fetchSignalMetadata<DesciData>("desci_markets"),
  ]);
  return (
    <>
      <Section
        id="ai-drug-pipeline"
        title="AI Drug Pipeline"
        intro="Companies that design drugs with AI, and how their drugs are doing in clinical trials. Progress to later phases, or trials stopped, is recorded as it is registered."
      >
        <AiPipeline data={trials} />
        <AiPipelineChanges data={trials} />
      </Section>
      <Section
        id="cost-of-new-drugs"
        title="The Cost of New Drugs"
        intro="New medicines keep getting more expensive to find. How many the FDA approves each year, and what the biggest drug makers spend on research for each one."
      >
        <NovelApprovals data={approvals} />
        <RdPerApproval approvals={approvals} rd={rd} />
      </Section>
      <Section
        id="research-funding"
        title="Research Funding"
        intro="Early biology research runs on government grants long before companies or investors take a risk on it."
      >
        <NihGrants data={nih} />
      </Section>
      <Section
        id="patent-cliff"
        title="Patent Cliff and Buying Power"
        intro="When patents expire, drug makers lose sales and buy new drugs from biotechs to replace them. Which drugs lose protection when, and how much cash the largest buyers hold."
      >
        <PatentCliff data={cliff} />
        <PharmaCash data={sheets} />
      </Section>
      <Section
        id="desci"
        title="DeSci"
        intro="Decentralised science projects fund research with tokens and put the results on chain. The test, as for DePIN, is money reaching research, not token prices."
      >
        <DesciTokens data={desci} />
      </Section>
    </>
  );
}
