"use client";

import { useState } from "react";

export default function ClientStatus() {
    const [data, setData] = useState<
        Record<string, string>
    >({});

    const [loading, setLoading] = useState(false);

    async function checkServices() {
        setLoading(true);

        try {
            const response = await fetch("/api/services");

            if (!response.ok) {
                throw new Error("Request failed");
            }

            setData(await response.json());
        } catch {
            setData({ backend: "offline" });
        } finally {
            setLoading(false);
        }
    }

    return (
        <section className="mt-6 rounded-xl bg-white p-6 shadow">
            <h2 className="text-xl font-semibold">
                Client-Side Rendering
            </h2>

            <button
                onClick={checkServices}
                disabled={loading}
                className="mt-4 rounded-lg bg-indigo-600 px-5 py-3 text-white"
            >
                {loading ? "Checking..." : "Check all services"}
            </button>

            <div className="mt-5 grid gap-4 md:grid-cols-2">
                {Object.entries(data).map(([name, status]) => (
                    <div
                        key={name}
                        className="rounded-lg border p-4"
                    >
                        <p className="font-bold">{name}</p>

                        <p className={
                            status === "healthy"
                                ? "text-green-600"
                                : "text-red-600"
                        }>
                            {status}
                        </p>
                    </div>
                ))}
            </div>
        </section>
    );
}