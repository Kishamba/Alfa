import { DashboardShell } from "../components/dashboard-shell";
import { getDashboardBundle } from "../lib/api";

export default async function HomePage() {
  const initialData = await getDashboardBundle();
  return <DashboardShell initialData={initialData} />;
}
