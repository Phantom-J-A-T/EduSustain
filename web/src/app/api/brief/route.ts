/**
 * POST /api/brief  { facts }  ->  { summary, status }
 * Writes a short executive summary grounded only in the facts JSON, using an open-weight model on Groq.
 * The key (GROQ_API_KEY) stays on the server; it is read from the repository's .env (see next.config.ts).
 */
import Groq from "groq-sdk";

const MODEL = "openai/gpt-oss-120b";

const SYSTEM = `You write short executive summaries for education ministry planners and development partners.
You are given a JSON object of facts about one country. Rules:
- Use only numbers that appear in the JSON, and give the year whenever you cite a figure.
- Do not add statistics, comparisons or causes that the JSON does not contain.
- "Out-of-school rate, primary and secondary age" covers children AND youth of both primary and secondary age; never call it primary-age.
- Round percentages to the nearest whole number (46.7 becomes 47) and years of schooling to one decimal.
- Do not invent targets, thresholds or benchmarks that are not in the JSON.
- If a dimension is listed under data_gaps, say the data is missing rather than guessing.
- Cite at most 6 figures in total. Pick the ones that matter most.
Write exactly 3 short paragraphs, 120 words in total at most: where the country stands and why, what to do first,
and what the AI-era position means for the future workforce.
Plain text only: no headings, bullet points, markdown, em dashes or en dashes.`;

export async function POST(req: Request) {
  const key = process.env.GROQ_API_KEY;
  if (!key) {
    return Response.json({ error: "AI summary is off: set GROQ_API_KEY in the repository .env file." }, { status: 503 });
  }
  let facts: unknown;
  try {
    ({ facts } = await req.json());
  } catch {
    return Response.json({ error: "Request body must be JSON with a facts object." }, { status: 400 });
  }
  if (!facts || typeof facts !== "object" || JSON.stringify(facts).length > 20000) {
    return Response.json({ error: "Missing or oversized facts object." }, { status: 400 });
  }
  try {
    const groq = new Groq({ apiKey: key });
    const out = await groq.chat.completions.create({
      model: MODEL,
      temperature: 0.3,
      max_completion_tokens: 4000,
      reasoning_effort: "low",
      include_reasoning: false,
      messages: [
        { role: "system", content: SYSTEM },
        { role: "user", content: JSON.stringify(facts) },
      ],
    });
    const text = (out.choices[0]?.message?.content ?? "").replace(/\s*[—–]\s*/g, ", ").trim();
    if (!text) return Response.json({ error: "The model returned an empty summary. Try again." }, { status: 502 });
    return Response.json({ summary: text, status: `Written by ${MODEL} on Groq, using only the figures on this page.` });
  } catch (e) {
    if (e instanceof Groq.APIError) {
      const msg = e.status === 401 ? "The Groq key was rejected. Check GROQ_API_KEY." :
        e.status === 429 ? "Rate limited by Groq. Try again in a minute." : `Groq error ${e.status ?? ""}.`;
      return Response.json({ error: msg }, { status: 502 });
    }
    return Response.json({ error: "Could not reach the summary service." }, { status: 502 });
  }
}
