// A year is the date of the particular disclosure, not necessarily the first delivery.
export const rigettiLaunch = "https://investors.rigetti.com/news-releases/news-release-details/rigetti-announces-general-availability-108-qubit-system";
export const rigettiResults = "https://www.sec.gov/Archives/edgar/data/1838359/000110465926125152/rgti-ex99d1.htm";
export type Milestone = {
  company: string; architecture: string; year: number; system: string;
  metric: string; note: string; source: string;
};
export const milestones: Milestone[] = [
  {company:"IBM", architecture:"Superconducting", year:2023, system:"Heron", metric:"133 physical qubits",
    note:"IBM introduced the first Heron generation with tunable couplers.",
    source:"https://newsroom.ibm.com/2023-12-04-IBM-Debuts-Next-Generation-Quantum-Processor-IBM-Quantum-System-Two%2C-Extends-Roadmap-to-Advance-Era-of-Quantum-Utility"},
  {company:"IBM", architecture:"Superconducting", year:2024, system:"Heron r2", metric:"156 physical qubits",
    note:"The second generation expanded the processor while IBM worked on lowering errors.",
    source:"https://newsroom.ibm.com/2024-11-13-ibm-launches-its-most-advanced-quantum-computers%2C-fueling-new-scientific-value-and-progress-towards-quantum-advantage"},
  {company:"IBM", architecture:"Superconducting", year:2026, system:"Nighthawk r2", metric:"120 programmable qubits",
    note:"IBM reported customers running circuits on r2. The larger r3 design is a separate announcement.",
    source:"https://newsroom.ibm.com/2026-11-11-ibm-quantum-nighthawk-demonstrates-new-levels-of-speed-and-quality%2C-with-plans-to-scale-beyond-1%2C000-qubits-in-2027"},
  {company:"Rigetti", architecture:"Superconducting", year:2024, system:"Ankaa-3", metric:"84 physical qubits",
    note:"Rigetti reported 99.5% median two-qubit gate fidelity for Ankaa-3.",
    source:"https://investors.rigetti.com/news-releases/news-release-details/rigetti-computing-launches-84-qubit-ankaatm-3-system-achieves"},
  {company:"Rigetti", architecture:"Superconducting", year:2026, system:"Cepheus", metric:"108 physical qubits",
    note:"The system combines twelve nine-qubit chiplets. Rigetti reported 99.5% median two-qubit gate fidelity in November.",source:rigettiResults},
  {company:"Google", architecture:"Superconducting", year:2024, system:"Willow", metric:"105 physical qubits",
    note:"Google’s specification gives a separate 103-qubit count for the application benchmark. The device count and the test size differ.",
    source:"https://quantumai.google/site-assets/downloads/willow-spec-sheet.pdf#page=1"},
  {company:"Quantinuum", architecture:"Trapped ion", year:2024, system:"H2-1", metric:"56 physical qubits",
    note:"Quantinuum expanded its H2 trapped-ion system to 56 qubits.",
    source:"https://www.quantinuum.com/press-releases/quantinuum-launches-industry-first-trapped-ion-56-qubit-quantum-computer-that-challenges-the-worlds-best-supercomputers"},
  {company:"Quantinuum", architecture:"Trapped ion", year:2025, system:"Helios", metric:"98 physical qubits",
    note:"Quantinuum reported 99.921% two-qubit gate fidelity across all pairs. It also described a 48-logical-qubit demonstration on this hardware. These are two descriptions of the same machine.",
    source:"https://www.quantinuum.com/blog/introducing-helios-the-most-accurate-quantum-computer-in-the-world"},
  {company:"IonQ", architecture:"Trapped ion", year:2024, system:"Forte", metric:"36 algorithmic qubits",
    note:"IonQ reported its own application benchmark for Forte Enterprise in Europe. The score does not count physical ions.",
    source:"https://investors.ionq.com/news/news-details/2024/IonQ-Unveils-Its-First-Quantum-Computer-in-Europe-Online-Now-at-a-Record-AQ36/default.aspx"},
  {company:"QuEra", architecture:"Neutral atom", year:2022, system:"Aquila", metric:"Up to 256 atoms",
    note:"Amazon Braket made this analogue simulator available to customers. Users can programme the geometry of the atom array.",
    source:"https://aws.amazon.com/blogs/quantum-computing/amazon-braket-launches-aquila-the-first-neutral-atom-quantum-processor-from-quera-computing/"},
  {company:"Xanadu", architecture:"Photonic", year:2022, system:"Borealis", metric:"216 optical modes",
    note:"The photonic processor performed a specialised sampling experiment. Optical modes describe the resources used for that experiment.",
    source:"https://www.xanadu.ai/press/xanadu-launches-first-public-cloud-deployed-computer-with-quantum-computational-advantage"},
  {company:"D-Wave", architecture:"Annealing", year:2025, system:"Advantage2", metric:"Over 4,400 annealing qubits",
    note:"Available through Leap for optimisation problems. Annealing and gate-based machines run different types of workloads.",
    source:"https://www.dwavequantum.com/news/d-wave-announces-general-availability-of-advantage2-quantum-computer-its-most-advanced-and-performant-system"},
];

export const roadmap = [
  {year:2027, company:"Quantinuum", system:"Sol", target:"192 physical qubits", url:"https://ir.quantinuum.com/static-files/8811fab6-01a9-4edc-bc1d-d0b5c2985767#page=8"},
  {year:2028, company:"QuEra", system:"Libra", target:"256 logical qubits on Amazon Braket", url:"https://www.quera.com/our-quantum-roadmap"},
  {year:2029, company:"IBM", system:"Starling", target:"200 error-corrected qubits and circuits of 100 million gates", url:"https://www.ibm.com/roadmaps/quantum/2030/"},
];
