import type { Metadata } from "next";
import { Suspense } from "react";
import { COUNTRIES, byIso } from "@/lib/engine";
import { CountryView } from "@/components/views/country";

export function generateStaticParams() {
  return COUNTRIES.map((c) => ({ iso: c.iso3 }));
}

export async function generateMetadata({ params }: PageProps<"/app/country/[iso]">): Promise<Metadata> {
  const { iso } = await params;
  return { title: byIso.get(iso.toUpperCase())?.name ?? "Country" };
}

async function Country({ params }: { params: PageProps<"/app/country/[iso]">["params"] }) {
  const { iso } = await params;
  return <CountryView key={iso.toUpperCase()} iso={iso.toUpperCase()} />;
}

function Skeleton() {
  return (
    <div className="space-y-6" aria-busy="true">
      <div className="h-9 w-56 animate-pulse rounded-full bg-surface" />
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="card h-[280px] animate-pulse lg:col-span-7" /><div className="card h-[280px] animate-pulse lg:col-span-5" />
      </div>
      <div className="card h-[320px] animate-pulse" />
    </div>
  );
}

export default function Page({ params }: PageProps<"/app/country/[iso]">) {
  return <Suspense fallback={<Skeleton />}><Country params={params} /></Suspense>;
}
