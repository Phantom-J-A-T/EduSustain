import { Suspense } from "react";
import { CompareView } from "@/components/views/compare";

export const metadata = { title: "Compare" };

export default function Page() {
  return (
    <Suspense fallback={<div className="card h-[420px] animate-pulse" aria-busy="true" />}>
      <CompareView />
    </Suspense>
  );
}
