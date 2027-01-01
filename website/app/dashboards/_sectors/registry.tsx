import QuantumHardware from "./quantum/Hardware";
import QuantumCommerce from "./quantum/Commerce";
import type { ComponentType } from "react";
import AiCredit from "./ai/Credit";
import Biotech from "./biotech/page";
import DecentralisedCompute from "./ai/DecentralisedCompute";
import AiFinancials from "./ai/Financials";
import { Adoption, Agentic, DataCentres, Energy, Models, Semiconductors } from "./ai/Subsectors";
import Crypto from "./crypto/page";
import Cybersecurity from "./cybersecurity/page";
import Nuclear from "./energy/Nuclear";
import Demand from "./energy/Demand";
import PowerMarkets from "./energy/page";
import Fintech from "./fintech/page";
import Macro from "./macro/page";
import Payments from "./payments/page";
import Launch from "./space/Launch";
import Connectivity from "./space/Connectivity";
import Earth from "./space/Earth";
import Robotics from "./robotics/page";
import Stablecoins from "./stablecoins/page";
import Tokenization from "./tokenization/page";

// The component behind each dashboard page, by sector and view id (lib/sectors/views.ts).
export const dashboardPages: Record<string, Record<string, ComponentType>> = {
  ai: {
    models: Models,
    semiconductors: Semiconductors,
    "data-centres": DataCentres,
    energy: Energy,
    financials: AiFinancials,
    credit: AiCredit,
    "decentralised-compute": DecentralisedCompute,
    adoption: Adoption,
    "agentic-economy": Agentic,
  },
  "quantum-computing": { hardware: QuantumHardware, commercialisation: QuantumCommerce },
  macro: { charts: Macro },
  robotics: { charts: Robotics },
  crypto: { charts: Crypto },
  stablecoins: { charts: Stablecoins },
  tokenization: { charts: Tokenization },
  fintech: { charts: Fintech },
  "space-economy": { launch: Launch, connectivity: Connectivity, "earth-observation": Earth },
  energy: { charts: PowerMarkets, nuclear: Nuclear, "data-centres": Demand },
  payments: { charts: Payments },
  cybersecurity: { charts: Cybersecurity },
  biotech: { charts: Biotech },
};
