import ClientStatus from "./components/ClientStatus";

export const dynamic = "force-dynamic";

async function getBackendStatus() {
  try {
    const response = await fetch(
      `${process.env.INTERNAL_API_URL}/health`,
      { cache: "no-store" }
    );

    if (!response.ok) {
      throw new Error("Backend unavailable");
    }

    return await response.json();
  } catch {
    return { status: "offline" };
  }
}

export default async function Home() {
  const data = await getBackendStatus();

  return (
    <main className="min-h-screen bg-slate-100 p-10 text-slate-900">
      <h1 className="text-3xl font-bold">
        DevOps Lab Dashboard
      </h1>

      <p className="mt-2 text-slate-500">
        Docker Fullstack Infrastructure
      </p>

      <section className="mt-8 rounded-xl bg-white p-6 shadow">
        <h2 className="text-xl font-semibold">
          Server-Side Rendering
        </h2>

        <p className="mt-4">
          Backend status: {data.status}
        </p>
      </section>

      <ClientStatus />
    </main>
  );
}