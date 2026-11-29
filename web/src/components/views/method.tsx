import { Card } from "@/components/ui";

const SOURCES: [string, string, string, string][] = [
  ["Out-of-school children by sex", "UNESCO UIS via Our World in Data (challenge dataset)", "out_of_school_children.csv", "to 2019"],
  ["Learning-adjusted years of school", "World Bank HCI via Our World in Data (challenge dataset)", "learning_adjusted_years.csv", "2020"],
  ["Net enrolment by sex, tertiary enrolment", "Our World in Data (challenge dataset)", "gender_edu_gap.csv", "to 2019"],
  ["Adults with no formal education", "Wittgenstein Centre / OECD via OWID (challenge dataset)", "basic_edu_share.csv", "2020"],
  ["School-age population", "World Bank / UIS", "SP.PRM.TOTL.IN, SP.SEC.TOTL.IN", "to 2024"],
  ["Lower-secondary completion, learning poverty", "World Bank / UIS", "SE.SEC.CMPT.LO.ZS, SE.LPV.PRIM", "to 2024"],
  ["Spending, pupils per teacher, GDP per capita", "World Bank WDI", "SE.XPD.TOTL.GD.ZS, SE.PRM.ENRL.TC.ZS, NY.GDP.PCAP.CD", "to 2024"],
  ["Youth NEET, internet use", "World Bank (ILO, ITU)", "SL.UEM.NEET.ZS, IT.NET.USER.ZS", "to 2024"],
  ["AI Preparedness Index and sub-indices", "IMF DataMapper (SDN/2024/001)", "AI_PI, DI, HCLMP, IEI, RE", "2023"],
];

export function MethodView() {
  return (
    <div className="space-y-6">
      <header className="enter max-w-[780px]">
        <h1 className="display text-[38px] md:text-[52px]">How Edustain works</h1>
        <p className="mt-4 max-w-[64ch] text-[16px] leading-relaxed text-muted">Built for education planners in ministries, development partners and NGOs who decide where limited money and staff go first. It replaces weeks of spreadsheet work with a ranking that explains itself and holds up when the weights change.</p>
      </header>
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="text-[19px] font-semibold tracking-[-0.025em]">The vulnerability score</h2>
          <p className="num mt-3 rounded-2xl bg-canvas px-4 py-3 text-[13.5px]">score = 0.30 E + 0.30 L + 0.20 G + 0.20 A</p>
          <dl className="mt-4 space-y-3 text-[14px] leading-relaxed">
            <div><dt className="font-medium" style={{ color: "#006b69" }}>E, exclusion</dt><dd className="text-ink/75">Out-of-school children and youth (primary and secondary age) divided by the official school-age population.</dd></div>
            <div><dt className="font-medium" style={{ color: "#b23a17" }}>L, learning</dt><dd className="text-ink/75">Learning-adjusted years of school, reversed so fewer years means more need.</dd></div>
            <div><dt className="font-medium" style={{ color: "#5640c4" }}>G, gender gap</dt><dd className="text-ink/75">The gap between girls&apos; and boys&apos; secondary net enrolment, in either direction.</dd></div>
            <div><dt className="font-medium" style={{ color: "#7d5900" }}>A, access</dt><dd className="text-ink/75">100 minus secondary net enrolment.</dd></div>
          </dl>
          <ul className="mt-5 list-disc space-y-1.5 pl-5 text-[13.5px] text-ink/75">
            <li>Rates, not counts, so large and small countries compare fairly.</li>
            <li>Each component is clipped to its 5th to 95th percentile and scaled 0 to 100.</li>
            <li>Latest value since 2012, always shown with its year. Nothing is imputed.</li>
            <li>At least 3 of 4 components are needed; missing ones are dropped and the other weights re-scaled.</li>
            <li>Tiers: Critical 60 and above, High 40 to 60, Moderate 20 to 40, Low below 20.</li>
          </ul>
        </Card>
        <Card>
          <h2 className="text-[19px] font-semibold tracking-[-0.025em]">Beyond the score</h2>
          <dl className="mt-4 space-y-4 text-[14px] leading-relaxed">
            <div><dt className="font-medium">Rank stability</dt><dd className="text-ink/75">2,000 Dirichlet-sampled weightings around the current weights give every country a rank range and the share of weightings that keep it in the top 10.</dd></div>
            <div><dt className="font-medium">Similar countries</dt><dd className="text-ink/75">Nearest neighbours on the four components, with each neighbour&apos;s progress in secondary enrolment since 2010.</dd></div>
            <div><dt className="font-medium">AI-era lens</dt><dd className="text-ink/75">The score against the IMF AI Preparedness Index sorts countries into four groups, so education plans can account for how ready each economy is for AI.</dd></div>
            <div><dt className="font-medium">Country brief</dt><dd className="text-ink/75">A Markdown brief with every figure, year and source. The optional AI summary is written by an open-weight model on Groq from those figures only, and the page says so.</dd></div>
            <div><dt className="font-medium">Checked twice</dt><dd className="text-ink/75">The Python engine is covered by 18 tests, and a parity check confirms this web app reproduces its scores to within 0.1 points.</dd></div>
          </dl>
        </Card>
      </div>
      <Card className="overflow-hidden p-0 md:p-0">
        <div className="p-6 pb-3"><h2 className="text-[19px] font-semibold tracking-[-0.025em]">Sources</h2></div>
        <div className="overflow-auto">
          <table className="w-full min-w-[760px] text-left text-[13.5px]">
            <thead className="text-[12px] text-muted"><tr className="border-b border-rule">{["Data", "Publisher", "Code or file", "Years"].map((h) => <th key={h} className="px-4 py-2.5 font-medium first:pl-6">{h}</th>)}</tr></thead>
            <tbody>{SOURCES.map((s) => <tr key={s[0]} className="border-b border-rule/60"><td className="px-4 py-2.5 pl-6">{s[0]}</td><td className="px-4 py-2.5 text-muted">{s[1]}</td><td className="num px-4 py-2.5 text-[12.5px]">{s[2]}</td><td className="px-4 py-2.5 text-muted">{s[3]}</td></tr>)}</tbody>
          </table>
        </div>
      </Card>
      <Card>
        <h2 className="text-[19px] font-semibold tracking-[-0.025em]">Limitations</h2>
        <ul className="mt-3 list-disc space-y-1.5 pl-5 text-[14px] leading-relaxed text-ink/75">
          <li>The weights are design assumptions, not estimated coefficients. The rank-stability view shows how much that matters.</li>
          <li>The challenge dataset ends in 2019 to 2020. World Bank latest signals sit beside it and are never mixed into the score.</li>
          <li>National averages hide differences between regions, income groups and schools.</li>
          <li>Sustainability and climate education (SDG 4.7, 12.8) is not measured comparably, so it is reported as a data gap.</li>
          <li>This is decision support, not a guaranteed outcome. The budget split is an illustration.</li>
        </ul>
      </Card>
    </div>
  );
}
