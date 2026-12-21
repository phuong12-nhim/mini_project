import { NextResponse } from "next/server";

export const dynamic = "force-dynamic";

export async function GET() {
    const apiUrl = process.env.API_URL;

    try {
        const response = await fetch(
            `${apiUrl}/ping`,
            { cache: "no-store" }
        );

        const data = await response.json();

        return NextResponse.json(data, {
            status: response.status,
        });

    } catch {
        return NextResponse.json(
            { message: "Backend connection failed" },
            { status: 502 }
        );
    }
}
