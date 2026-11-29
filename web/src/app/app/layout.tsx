import { EngineProvider } from "@/lib/store";
import { AppFrame } from "@/components/shell";

export default function AppLayout({ children }: LayoutProps<"/app">) {
  return (
    <EngineProvider>
      <AppFrame>{children}</AppFrame>
    </EngineProvider>
  );
}
