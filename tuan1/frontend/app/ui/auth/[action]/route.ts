export async function POST(request: Request, context: RouteContext<"/ui/auth/[action]">) {
    const { action } = await context.params;
    if (action !== "register" && action !== "login") {
        return new Response(null, { status: 404 });
    }

    const apiUrl = process.env.API_URL || "http://127.0.0.1:8000";

    try {
        const upstream = await fetch(`${apiUrl.replace(/\/$/, "")}/${action}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: await request.text(),
            cache: "no-store",
            signal: AbortSignal.timeout(10_000),
        });

        if (!upstream.ok) {
            return new Response(null, { status: upstream.status });
        }

        if (action === "register") {
            return new Response(null, { status: upstream.status });
        }

        const { user } = await upstream.json();
        if (typeof user?.full_name !== "string" || typeof user?.email !== "string") {
            return new Response(null, { status: 502 });
        }

        return Response.json(
            { full_name: user.full_name, email: user.email },
            { headers: { "Cache-Control": "no-store" } },
        );
    } catch {
        return new Response(null, { status: 502 });
    }
}
