import NarrativeCard from "@/components/NarrativeCard";
import { fetchSignalPoints } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

// Ordered by latest value, highest first. `inText` is how it reads mid-sentence.
const PLACES = [
  { code: "jpn", name: "Japan", inText: "Japan", color: "var(--chart-1)" },
  { code: "euu", name: "European Union", inText: "the EU", color: "var(--chart-2)" },
  { code: "kor", name: "South Korea", inText: "South Korea", color: "var(--chart-3)" },
  { code: "usa", name: "United States", inText: "the US", color: "var(--chart-4)" },
  { code: "chn", name: "China", inText: "China", color: "var(--chart-5)" },
  { code: "wld", name: "World", inText: "the world", color: "var(--ink)", strong: true },
  { code: "ind", name: "India", inText: "India", color: "var(--chart-6)" },
];

const BASE_YEAR = 2000;

async function loadPlace(place: (typeof PLACES)[number]) {
  const points = await fetchSignalPoints(`old_age_dependency_${place.code}`, "1960-01-01");
  return {
    ...place,
    data: points.map((p) => ({
      year: Number(p.date.slice(0, 4)),
      value: p.value,
      workingAge: Number(p.metadata.working_age_population),
    })),
  };
}

export default async function AgeingPopulation() {
  const places = await Promise.all(PLACES.map(loadPlace));
  const world = places.find((p) => p.code === "wld")?.data ?? [];
  const latest = world.at(-1);
  const base = world.find((d) => d.year === BASE_YEAR);

  if (!latest || !base || places.some((p) => p.data.length === 0)) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:only:col-span-2">
        Unable to load the ageing population data right now. Please check back shortly.
      </p>
    );
  }

  // Places whose working-age population has already passed its highest year.
  const peaked = places
    .map((p) => ({
      ...p,
      peak: p.data.reduce((a, b) => (b.workingAge > a.workingAge ? b : a)).year,
    }))
    .filter((p) => p.peak < latest.year)
    .sort((a, b) => a.peak - b.peak)
    .map((p) => `${p.inText} (${p.peak})`);

  return (
    <NarrativeCard
      title="Fewer workers, more retirees"
      what={`Worldwide there were ${latest.value.toFixed(0)} people aged 65 and over for every 100 of working age in ${latest.year}, up from ${base.value.toFixed(0)} in ${BASE_YEAR}.`}
      unitLabel="People aged 65+ per 100 people aged 15–64"
      lines={places.map(({ name, color, strong, data }) => ({
        name,
        color,
        strong,
        data: data.map(({ year, value }) => ({ year, value })),
      }))}
      notes={chartNotes(
        [
            ...(peaked.length > 0
              ? [
                  `The working-age population has already peaked in ${new Intl.ListFormat("en").format(peaked)}. Growth there depends on more people working or higher output per worker.`,
                ]
              : []),
            "Pension and health costs rise while fewer people pay in, which means higher taxes, later retirement, lower benefits or more government debt.",
            "Scarcer labour gives companies a stronger reason to invest in AI and robotics.",
          ],
        [
            "Watch employment after 55, pension reform, migration and output per worker.",
            "The narrative weakens if the number of people in work keeps rising, or if productivity speeds up enough to hold GDP growth steady.",
          ],
        [
            "Growth accounting: GDP growth ≈ growth in the number of workers + growth in output per worker.",
            "The chart counts everyone aged 15–64 as working age, whether or not they have a job.",
          ],
      )}
      source={{
        label: "World Bank, age dependency ratio, old",
        href: "https://data.worldbank.org/indicator/SP.POP.DPND.OL",
      }}
    />
  );
}
