import { redirect } from "next/navigation";
import { DEFAULT_WEIGHTS, scoreAll } from "@/lib/engine";

export default function Page() {
  const top = scoreAll(DEFAULT_WEIGHTS).filter((c) => c.score !== null).sort((a, b) => (b.score as number) - (a.score as number))[0];
  redirect(`/app/country/${top.iso3}`);
}
