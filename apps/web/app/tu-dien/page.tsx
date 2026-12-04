import { Dictionary } from "@/components/english/dictionary";
import { EnglishShell } from "@/components/english/shell";

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ word?: string | string[] }>;
}) {
  const { word } = await searchParams;
  const initial = typeof word === "string" ? word : "";
  return (
    <EnglishShell active="/tu-dien">
      <Dictionary key={initial} initial={initial} />
    </EnglishShell>
  );
}
